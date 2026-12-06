import re
from urllib.parse import quote

from django.conf import settings
from django.core.mail import send_mail
from rest_framework.exceptions import ValidationError

from catalog.models import Listing
from .models import Interest


def normalize_kenyan_phone(phone: str) -> str:
    """Normalize a Kenyan phone number to 254XXXXXXXXX digits for wa.me links."""
    digits = re.sub(r'\D', '', phone or '')
    if digits.startswith('0') and len(digits) == 10:
        return f'254{digits[1:]}'
    if (digits.startswith('7') or digits.startswith('1')) and len(digits) == 9:
        return f'254{digits}'
    if digits.startswith('254') and len(digits) == 12:
        return digits
    return ''


def build_whatsapp_link(listing: Listing, buyer_message: str = '') -> str:
    """Build a prefilled server-side wa.me link for the listing's seller."""
    wa_phone = normalize_kenyan_phone(listing.seller.phone)
    if not wa_phone:
        return ''
    text = f"Hi, I saw your listing '{listing.title}' (KES {listing.price_kes}) on ComradeSoko."
    if buyer_message.strip():
        text = f'{text} {buyer_message.strip()}'
    return f'https://wa.me/{wa_phone}?text={quote(text)}'


def create_interest_and_notify(buyer, listing: Listing, message: str = '') -> tuple[Interest, str]:
    """Validate and record buyer interest, email the seller, and return a wa.me link."""
    if listing.seller_id == buyer.id:
        raise ValidationError({'listing': 'You cannot express interest in your own listing.'})
    if listing.status != Listing.Status.ACTIVE:
        raise ValidationError({'listing': 'This listing is no longer active.'})
    if Interest.objects.filter(listing=listing, buyer=buyer).exists():
        raise ValidationError({'listing': 'You have already expressed interest in this listing.'})

    interest = Interest.objects.create(
        listing=listing,
        buyer=buyer,
        message=message.strip(),
    )

    buyer_name = f'{buyer.first_name} {buyer.last_name}'.strip() or buyer.email
    body_lines = [
        f"Hi {listing.seller.first_name or 'Comrade'},",
        '',
        f"{buyer_name} is interested in your listing '{listing.title}' (KES {listing.price_kes}).",
    ]
    if interest.message:
        body_lines.extend(['', f'Message: "{interest.message}"'])
    body_lines.extend(['', f'Reply to buyer: {buyer.email}'])

    send_mail(
        subject=f'ComradeSoko: New interest in {listing.title}',
        message='\n'.join(body_lines),
        from_email=settings.DEFAULT_FROM_EMAIL,
        recipient_list=[listing.seller.email],
        fail_silently=False,
    )

    whatsapp_url = build_whatsapp_link(listing, interest.message)
    return interest, whatsapp_url
