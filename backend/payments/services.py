from datetime import timedelta
from decimal import Decimal, InvalidOperation
import logging

from django.conf import settings
from django.core.exceptions import ImproperlyConfigured
from django.db import transaction
from django.utils import timezone
from rest_framework.exceptions import PermissionDenied, ValidationError

from accounts.serializers import normalize_kenyan_phone
from catalog.models import Listing

from .daraja import DarajaError, send_stk_push, send_stk_query
from .models import FeaturedPayment

logger = logging.getLogger(__name__)

STK_LOCK_WINDOW_SECONDS = 60


def _extend_listing_featured(listing, duration_days):
    """Extend listing.featured_until from max(now, current featured_until)."""
    now = timezone.now()
    base = listing.featured_until if listing.featured_until and listing.featured_until > now else now
    listing.featured_until = base + timedelta(days=duration_days)
    listing.save(update_fields=['featured_until', 'updated_at'])


def initiate_featured_payment(*, listing, user, phone):
    """Validate ownership/cooldown, trigger STK Push, and persist FeaturedPayment."""
    if listing.seller_id != user.id and not user.is_staff:
        raise PermissionDenied('You can only feature your own listings.')
    if listing.status != Listing.Status.ACTIVE:
        raise ValidationError({'listing': 'Only active listings can be featured.'})

    try:
        normalized_phone = normalize_kenyan_phone(phone)
    except ValueError as exc:
        raise ValidationError({'phone': str(exc)}) from exc

    if not normalized_phone:
        raise ValidationError({'phone': 'Enter a valid Kenyan phone number (e.g. 0712345678).'})

    cutoff = timezone.now() - timedelta(seconds=STK_LOCK_WINDOW_SECONDS)
    recent_pending = FeaturedPayment.objects.filter(
        phone=normalized_phone,
        status=FeaturedPayment.Status.PENDING,
        created_at__gte=cutoff,
    ).exists()
    if recent_pending:
        raise ValidationError(
            {'phone': 'A payment prompt was just sent to this number. Wait 60 seconds before trying again.'}
        )

    amount_kes = int(getattr(settings, 'FEATURED_PRICE_KES', 20))
    duration_days = int(getattr(settings, 'FEATURED_DAYS', 7))
    if amount_kes < 1 or duration_days < 1:
        raise ImproperlyConfigured('FEATURED_PRICE_KES and FEATURED_DAYS must be at least 1.')

    response = send_stk_push(
        phone=normalized_phone,
        amount_kes=amount_kes,
        account_reference=f'SOKO-{listing.id}',
        transaction_desc='Feature item',
    )

    checkout_request_id = str(response.get('CheckoutRequestID') or '').strip()
    merchant_request_id = str(response.get('MerchantRequestID') or '').strip()
    if not checkout_request_id:
        raise DarajaError('M-Pesa response did not include CheckoutRequestID.')

    payment = FeaturedPayment.objects.create(
        listing=listing,
        user=user,
        phone=normalized_phone,
        amount_kes=amount_kes,
        duration_days=duration_days,
        status=FeaturedPayment.Status.PENDING,
        merchant_request_id=merchant_request_id,
        checkout_request_id=checkout_request_id,
        result_desc=str(response.get('CustomerMessage') or '')[:255],
    )
    return payment


def _parse_callback_metadata(stk_callback):
    items = stk_callback.get('CallbackMetadata', {}).get('Item') or []
    parsed = {}
    for item in items:
        if isinstance(item, dict) and 'Name' in item:
            parsed[item['Name']] = item.get('Value')
    return parsed


def _apply_final_result(*, payment, result_code, result_desc, receipt='', paid_amount=None, raw_payload=None):
    """Apply a definitive Daraja ResultCode inside an atomic transaction."""
    with transaction.atomic():
        locked = FeaturedPayment.objects.select_for_update().select_related('listing').get(pk=payment.pk)
        if locked.is_final:
            return locked

        locked.result_code = result_code
        locked.result_desc = str(result_desc or '')[:255]
        if raw_payload is not None:
            locked.raw_callback = raw_payload

        if result_code == 0:
            if paid_amount is not None:
                try:
                    paid_decimal = Decimal(str(paid_amount))
                except (InvalidOperation, TypeError, ValueError):
                    locked.status = FeaturedPayment.Status.FAILED
                    locked.result_desc = 'Invalid paid amount in callback metadata.'
                    locked.save()
                    logger.warning(
                        'Malformed callback amount CheckoutRequestID=%s',
                        locked.checkout_request_id,
                    )
                    return locked

                if paid_decimal < Decimal(locked.amount_kes):
                    locked.status = FeaturedPayment.Status.FAILED
                    locked.result_desc = (
                        f'Paid amount {paid_amount} below expected {locked.amount_kes}.'
                    )[:255]
                    locked.save()
                    logger.warning(
                        'Payment amount mismatch CheckoutRequestID=%s',
                        locked.checkout_request_id,
                    )
                    return locked

            locked.status = FeaturedPayment.Status.PAID
            locked.mpesa_receipt_number = str(receipt or '')[:60]
            locked.save()
            _extend_listing_featured(locked.listing, locked.duration_days)
            logger.info(
                'Payment paid CheckoutRequestID=%s listing=%s',
                locked.checkout_request_id,
                locked.listing_id,
            )
            return locked

        if result_code == 1032:
            locked.status = FeaturedPayment.Status.CANCELLED
        else:
            locked.status = FeaturedPayment.Status.FAILED

        locked.save()
        logger.info(
            'Payment %s CheckoutRequestID=%s ResultCode=%s',
            locked.status,
            locked.checkout_request_id,
            result_code,
        )
        return locked


def process_stk_callback(payload):
    """Validate and idempotently process a Daraja STK Push callback payload."""
    if not isinstance(payload, dict):
        raise ValidationError({'detail': 'Invalid callback payload.'})

    body = payload.get('Body')
    stk_callback = body.get('stkCallback') if isinstance(body, dict) else None
    if not isinstance(stk_callback, dict):
        raise ValidationError({'detail': 'Missing Body.stkCallback.'})

    checkout_request_id = str(stk_callback.get('CheckoutRequestID') or '').strip()
    if not checkout_request_id or 'ResultCode' not in stk_callback:
        raise ValidationError({'detail': 'Missing CheckoutRequestID or ResultCode.'})

    try:
        result_code = int(stk_callback['ResultCode'])
    except (TypeError, ValueError) as exc:
        raise ValidationError({'detail': 'ResultCode must be an integer.'}) from exc

    payment = FeaturedPayment.objects.filter(checkout_request_id=checkout_request_id).first()
    if not payment:
        logger.warning('Callback for unknown CheckoutRequestID=%s', checkout_request_id)
        return None

    if payment.is_final:
        logger.info('Duplicate callback ignored CheckoutRequestID=%s', checkout_request_id)
        return payment

    metadata = _parse_callback_metadata(stk_callback) if result_code == 0 else {}
    return _apply_final_result(
        payment=payment,
        result_code=result_code,
        result_desc=stk_callback.get('ResultDesc') or '',
        receipt=metadata.get('MpesaReceiptNumber') or '',
        paid_amount=metadata.get('Amount'),
        raw_payload=payload,
    )


def reconcile_payment_with_query(payment):
    """Query Daraja STK Query for a pending payment and apply definitive states conservatively."""
    if payment.is_final:
        return payment

    try:
        data = send_stk_query(checkout_request_id=payment.checkout_request_id)
    except DarajaError as exc:
        msg = str(exc).lower()
        if exc.error_code == '500.001.1001' and 'being processed' in msg:
            logger.info('STK Query still processing CheckoutRequestID=%s', payment.checkout_request_id)
        elif exc.error_code in {'500.003.02', '500.003.03'}:
            logger.info('STK Query rate/busy (%s) CheckoutRequestID=%s', exc.error_code, payment.checkout_request_id)
        else:
            logger.warning(
                'STK Query unresolved CheckoutRequestID=%s errorCode=%s msg=%s',
                payment.checkout_request_id,
                exc.error_code,
                exc,
            )
        return payment

    raw_code = data.get('ResultCode')
    if raw_code is None or str(raw_code).strip() == '':
        return payment

    try:
        result_code = int(raw_code)
    except (TypeError, ValueError):
        return payment

    # Conservative state transitions: only apply known definitive codes.
    # 0 = paid, 1032 = cancelled, 1/1037/2001/1025/1019 = definitive failure codes.
    definitive_failure_codes = {1, 1019, 1025, 1037, 2001}
    if result_code not in {0, 1032} and result_code not in definitive_failure_codes:
        logger.info(
            'STK Query returned non-definitive ResultCode=%s CheckoutRequestID=%s',
            result_code,
            payment.checkout_request_id,
        )
        return payment

    return _apply_final_result(
        payment=payment,
        result_code=result_code,
        result_desc=data.get('ResultDesc') or '',
        raw_payload=data,
    )
