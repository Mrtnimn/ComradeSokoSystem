from datetime import timedelta
from io import StringIO
from unittest.mock import MagicMock, patch

from django.contrib.auth import get_user_model
from django.core.cache import cache
from django.core.management import call_command
from django.test import override_settings
from django.urls import reverse
from django.utils import timezone
from rest_framework import status
from rest_framework.test import APITestCase

from accounts.models import Institution
from catalog.models import Category, Listing

from .models import DarajaToken, FeaturedPayment

User = get_user_model()

TEST_DARAJA = {
    'ENV': 'sandbox',
    'CONSUMER_KEY': 'test-key',
    'CONSUMER_SECRET': 'test-secret',
    'SHORTCODE': '174379',
    'PASSKEY': 'test-passkey',
    'CALLBACK_URL': 'https://example.com/api/payments/callback',
    'CALLBACK_TOKEN': 'secret-callback-token',
}


def _mock_response(payload, status_code=200):
    resp = MagicMock()
    resp.status_code = status_code
    resp.ok = 200 <= status_code < 300
    resp.json.return_value = payload
    return resp


@override_settings(DARAJA=TEST_DARAJA, FEATURED_PRICE_KES=20, FEATURED_DAYS=7)
class PaymentsTests(APITestCase):
    def setUp(self):
        self.institution = Institution.objects.create(
            name='University of Nairobi',
            institution_type=Institution.InstitutionType.UNIVERSITY,
            county='Nairobi',
            town='Nairobi',
        )
        self.category = Category.objects.create(name='Electronics')
        self.seller = User.objects.create_user(
            email='seller@students.uonbi.ac.ke',
            password='Password123!',
            first_name='Seller',
            last_name='One',
            phone='254712345678',
            institution=self.institution,
            is_email_verified=True,
        )
        self.other = User.objects.create_user(
            email='other@students.uonbi.ac.ke',
            password='Password123!',
            first_name='Other',
            last_name='Student',
            phone='254722222222',
            institution=self.institution,
            is_email_verified=True,
        )
        self.listing = Listing.objects.create(
            seller=self.seller,
            institution=self.institution,
            category=self.category,
            title='Casio Scientific Calculator',
            description='Clean calculator for engineering exams.',
            price_kes=1500,
            pickup_area='Main Campus',
        )

    @patch('payments.daraja.requests.post')
    @patch('payments.daraja.requests.get')
    def test_feature_listing_stk_push_and_token_retry(self, mock_get, mock_post):
        DarajaToken.objects.create(
            env='sandbox',
            access_token='stale-token',
            expires_at=timezone.now() + timedelta(minutes=30),
        )
        mock_get.return_value = _mock_response({'access_token': 'fresh-token', 'expires_in': 3599})
        mock_post.side_effect = [
            _mock_response({'errorCode': '404.001.03', 'errorMessage': 'Invalid Access Token'}, status_code=404),
            _mock_response({
                'MerchantRequestID': 'mr-1',
                'CheckoutRequestID': 'ws_CO_12345',
                'ResponseCode': '0',
                'ResponseDescription': 'Success. Request accepted for processing',
                'CustomerMessage': 'Success. Request accepted for processing',
            }),
        ]

        self.client.force_authenticate(user=self.seller)
        res = self.client.post(
            reverse('payment-feature'),
            {'listing_slug': self.listing.slug, 'phone': '0712345678'},
            format='json',
        )
        self.assertEqual(res.status_code, status.HTTP_201_CREATED)
        self.assertEqual(res.data['status'], FeaturedPayment.Status.PENDING)
        self.assertEqual(res.data['amount_kes'], 20)
        self.assertEqual(res.data['checkout_request_id'], 'ws_CO_12345')
        self.assertEqual(mock_get.call_count, 1)
        self.assertEqual(mock_post.call_count, 2)

        # Second attempt within 60s for same phone is blocked.
        res2 = self.client.post(
            reverse('payment-feature'),
            {'listing_slug': self.listing.slug, 'phone': '254712345678'},
            format='json',
        )
        self.assertEqual(res2.status_code, status.HTTP_400_BAD_REQUEST)

    def test_feature_listing_requires_owner(self):
        self.client.force_authenticate(user=self.other)
        res = self.client.post(
            reverse('payment-feature'),
            {'listing_slug': self.listing.slug, 'phone': '0722222222'},
            format='json',
        )
        self.assertEqual(res.status_code, status.HTTP_403_FORBIDDEN)

    @override_settings(DARAJA={**TEST_DARAJA, 'CONSUMER_KEY': '', 'CONSUMER_SECRET': ''})
    def test_feature_listing_missing_daraja_config_returns_503(self):
        self.client.force_authenticate(user=self.seller)
        res = self.client.post(
            reverse('payment-feature'),
            {'listing_slug': self.listing.slug, 'phone': '0712345678'},
            format='json',
        )
        self.assertEqual(res.status_code, status.HTTP_503_SERVICE_UNAVAILABLE)

    @patch('payments.daraja.requests.post')
    @patch('payments.daraja.requests.get')
    def test_feature_listing_rate_throttle_returns_429(self, mock_get, mock_post):
        cache.clear()
        self.addCleanup(cache.clear)
        mock_get.return_value = _mock_response({'access_token': 'tok-throttle', 'expires_in': 3599})
        mock_post.side_effect = [
            _mock_response({
                'MerchantRequestID': f'mr-{i}',
                'CheckoutRequestID': f'ws_CO_THROTTLE_{i}',
                'ResponseCode': '0',
                'ResponseDescription': 'Success',
                'CustomerMessage': 'Success',
            })
            for i in range(16)
        ]

        self.client.force_authenticate(user=self.seller)
        for i in range(15):
            res = self.client.post(
                reverse('payment-feature'),
                {'listing_slug': self.listing.slug, 'phone': f'07123456{i:02d}'},
                format='json',
            )
            self.assertEqual(res.status_code, status.HTTP_201_CREATED)

        res_throttled = self.client.post(
            reverse('payment-feature'),
            {'listing_slug': self.listing.slug, 'phone': '0712345699'},
            format='json',
        )
        self.assertEqual(res_throttled.status_code, status.HTTP_429_TOO_MANY_REQUESTS)

    def test_callback_malformed_amount_marks_failed(self):
        payment = FeaturedPayment.objects.create(
            listing=self.listing,
            user=self.seller,
            phone='254712345678',
            amount_kes=20,
            duration_days=7,
            checkout_request_id='ws_CO_BAD_AMT_1',
        )
        url = reverse('payment-callback', kwargs={'token': 'secret-callback-token'})
        res = self.client.post(
            url,
            {
                'Body': {
                    'stkCallback': {
                        'CheckoutRequestID': 'ws_CO_BAD_AMT_1',
                        'ResultCode': 0,
                        'ResultDesc': 'Success',
                        'CallbackMetadata': {'Item': [{'Name': 'Amount', 'Value': 'not-a-number'}]},
                    }
                }
            },
            format='json',
        )
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        payment.refresh_from_db()
        self.listing.refresh_from_db()
        self.assertEqual(payment.status, FeaturedPayment.Status.FAILED)
        self.assertIsNone(self.listing.featured_until)

    def test_callback_success_and_idempotency(self):
        payment = FeaturedPayment.objects.create(
            listing=self.listing,
            user=self.seller,
            phone='254712345678',
            amount_kes=20,
            duration_days=7,
            checkout_request_id='ws_CO_SUCCESS_1',
        )
        url = reverse('payment-callback', kwargs={'token': 'secret-callback-token'})
        payload = {
            'Body': {
                'stkCallback': {
                    'MerchantRequestID': 'mr-1',
                    'CheckoutRequestID': 'ws_CO_SUCCESS_1',
                    'ResultCode': 0,
                    'ResultDesc': 'The service request is processed successfully.',
                    'CallbackMetadata': {
                        'Item': [
                            {'Name': 'Amount', 'Value': 20.0},
                            {'Name': 'MpesaReceiptNumber', 'Value': 'NLJ7RT61SV'},
                            {'Name': 'PhoneNumber', 'Value': 254712345678},
                        ]
                    },
                }
            }
        }

        res = self.client.post(url, payload, format='json')
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        self.assertEqual(res.data, {'ResultCode': 0, 'ResultDesc': 'Accepted'})

        payment.refresh_from_db()
        self.listing.refresh_from_db()
        self.assertEqual(payment.status, FeaturedPayment.Status.PAID)
        self.assertEqual(payment.mpesa_receipt_number, 'NLJ7RT61SV')
        self.assertIsNotNone(self.listing.featured_until)
        first_featured_until = self.listing.featured_until

        # Duplicate callback must be idempotent and not extend featured_until again.
        res_dup = self.client.post(url, payload, format='json')
        self.assertEqual(res_dup.status_code, status.HTTP_200_OK)
        self.assertEqual(res_dup.data, {'ResultCode': 0, 'ResultDesc': 'Accepted'})
        self.listing.refresh_from_db()
        self.assertEqual(self.listing.featured_until, first_featured_until)

    def test_callback_invalid_token_rejected(self):
        url = reverse('payment-callback', kwargs={'token': 'wrong-token'})
        res = self.client.post(url, {}, format='json')
        self.assertEqual(res.status_code, status.HTTP_403_FORBIDDEN)

    def test_callback_cancelled_and_amount_mismatch(self):
        p_cancel = FeaturedPayment.objects.create(
            listing=self.listing,
            user=self.seller,
            phone='254712345678',
            amount_kes=20,
            duration_days=7,
            checkout_request_id='ws_CO_CANCEL_1',
        )
        url = reverse('payment-callback', kwargs={'token': 'secret-callback-token'})
        res = self.client.post(
            url,
            {
                'Body': {
                    'stkCallback': {
                        'CheckoutRequestID': 'ws_CO_CANCEL_1',
                        'ResultCode': 1032,
                        'ResultDesc': 'Request cancelled by user',
                    }
                }
            },
            format='json',
        )
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        p_cancel.refresh_from_db()
        self.assertEqual(p_cancel.status, FeaturedPayment.Status.CANCELLED)

        p_mismatch = FeaturedPayment.objects.create(
            listing=self.listing,
            user=self.seller,
            phone='254712345678',
            amount_kes=20,
            duration_days=7,
            checkout_request_id='ws_CO_LOW_1',
        )
        self.client.post(
            url,
            {
                'Body': {
                    'stkCallback': {
                        'CheckoutRequestID': 'ws_CO_LOW_1',
                        'ResultCode': 0,
                        'ResultDesc': 'Success',
                        'CallbackMetadata': {'Item': [{'Name': 'Amount', 'Value': 1.0}]},
                    }
                }
            },
            format='json',
        )
        p_mismatch.refresh_from_db()
        self.listing.refresh_from_db()
        self.assertEqual(p_mismatch.status, FeaturedPayment.Status.FAILED)
        self.assertIsNone(self.listing.featured_until)

    @patch('payments.daraja.requests.post')
    @patch('payments.daraja.requests.get')
    def test_stk_query_reconciliation_and_expire_command(self, mock_get, mock_post):
        mock_get.return_value = _mock_response({'access_token': 'tok-1', 'expires_in': 3599})
        mock_post.return_value = _mock_response({
            'ResponseCode': '0',
            'CheckoutRequestID': 'ws_CO_QUERY_1',
            'ResultCode': '0',
            'ResultDesc': 'The service request is processed successfully.',
        })

        payment = FeaturedPayment.objects.create(
            listing=self.listing,
            user=self.seller,
            phone='254712345678',
            amount_kes=20,
            duration_days=7,
            checkout_request_id='ws_CO_QUERY_1',
        )

        self.client.force_authenticate(user=self.seller)
        res = self.client.get(reverse('payment-detail', kwargs={'pk': payment.pk}) + '?reconcile=1')
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        self.assertEqual(res.data['status'], FeaturedPayment.Status.PAID)
        self.listing.refresh_from_db()
        self.assertIsNotNone(self.listing.featured_until)

        # Stale pending payment with non-definitive query response gets expired by reconcile_payments
        stale = FeaturedPayment.objects.create(
            listing=self.listing,
            user=self.seller,
            phone='254712345678',
            amount_kes=20,
            duration_days=7,
            checkout_request_id='ws_CO_STALE_1',
        )
        FeaturedPayment.objects.filter(pk=stale.pk).update(
            created_at=timezone.now() - timedelta(minutes=30)
        )
        mock_post.return_value = _mock_response(
            {'errorCode': '500.001.1001', 'errorMessage': 'The transaction is being processed'},
            status_code=500,
        )
        out = StringIO()
        call_command('reconcile_payments', stdout=out)
        stale.refresh_from_db()
        self.assertEqual(stale.status, FeaturedPayment.Status.EXPIRED)

    @patch('payments.daraja.requests.post')
    @patch('payments.daraja.requests.get')
    def test_expired_token_refreshes_and_phone_normalisation(self, mock_get, mock_post):
        DarajaToken.objects.create(
            env='sandbox',
            access_token='expired-token',
            expires_at=timezone.now() - timedelta(minutes=5),
        )
        mock_get.return_value = _mock_response({'access_token': 'refreshed-token', 'expires_in': 3599})
        mock_post.return_value = _mock_response({
            'MerchantRequestID': 'mr-exp',
            'CheckoutRequestID': 'ws_CO_NORM_1',
            'ResponseCode': '0',
            'ResponseDescription': 'Success',
            'CustomerMessage': 'Success',
        })

        self.client.force_authenticate(user=self.seller)
        res = self.client.post(
            reverse('payment-feature'),
            {'listing_slug': self.listing.slug, 'phone': '+254712345678'},
            format='json',
        )
        self.assertEqual(res.status_code, status.HTTP_201_CREATED)
        self.assertEqual(res.data['phone'], '254712345678')
        self.assertEqual(mock_get.call_count, 1)

        # 01XXXXXXXX format also normalizes to 2541XXXXXXXX
        mock_post.return_value = _mock_response({
            'MerchantRequestID': 'mr-exp2',
            'CheckoutRequestID': 'ws_CO_NORM_2',
            'ResponseCode': '0',
            'ResponseDescription': 'Success',
            'CustomerMessage': 'Success',
        })
        res2 = self.client.post(
            reverse('payment-feature'),
            {'listing_slug': self.listing.slug, 'phone': '0110123456'},
            format='json',
        )
        self.assertEqual(res2.status_code, status.HTTP_201_CREATED)
        self.assertEqual(res2.data['phone'], '254110123456')

        # Invalid phone rejected with 400
        res_bad = self.client.post(
            reverse('payment-feature'),
            {'listing_slug': self.listing.slug, 'phone': '12345'},
            format='json',
        )
        self.assertEqual(res_bad.status_code, status.HTTP_400_BAD_REQUEST)

    def test_callback_generic_failure_and_unknown_checkout_id(self):
        payment = FeaturedPayment.objects.create(
            listing=self.listing,
            user=self.seller,
            phone='254712345678',
            amount_kes=20,
            duration_days=7,
            checkout_request_id='ws_CO_FAIL_1',
        )
        url = reverse('payment-callback', kwargs={'token': 'secret-callback-token'})

        res_fail = self.client.post(
            url,
            {
                'Body': {
                    'stkCallback': {
                        'CheckoutRequestID': 'ws_CO_FAIL_1',
                        'ResultCode': 1037,
                        'ResultDesc': 'DS timeout user cannot be reached',
                    }
                }
            },
            format='json',
        )
        self.assertEqual(res_fail.status_code, status.HTTP_200_OK)
        payment.refresh_from_db()
        self.assertEqual(payment.status, FeaturedPayment.Status.FAILED)

        res_unknown = self.client.post(
            url,
            {
                'Body': {
                    'stkCallback': {
                        'CheckoutRequestID': 'ws_CO_DOES_NOT_EXIST',
                        'ResultCode': 0,
                        'ResultDesc': 'Success',
                    }
                }
            },
            format='json',
        )
        self.assertEqual(res_unknown.status_code, status.HTTP_200_OK)
        self.assertEqual(res_unknown.data, {'ResultCode': 0, 'ResultDesc': 'Accepted'})

    @override_settings(FEATURED_PRICE_KES=0)
    def test_minimum_amount_guard_and_config_endpoint(self):
        res_cfg = self.client.get(reverse('payment-config'))
        self.assertEqual(res_cfg.status_code, status.HTTP_200_OK)
        self.assertEqual(res_cfg.data['featured_price_kes'], 0)

        self.client.force_authenticate(user=self.seller)
        res = self.client.post(
            reverse('payment-feature'),
            {'listing_slug': self.listing.slug, 'phone': '0712345678'},
            format='json',
        )
        self.assertEqual(res.status_code, status.HTTP_503_SERVICE_UNAVAILABLE)

    @patch('payments.daraja.requests.post')
    @patch('payments.daraja.requests.get')
    def test_feature_listing_rate_throttle_returns_429(self, mock_get, mock_post):
        cache.clear()
        self.addCleanup(cache.clear)
        mock_get.return_value = _mock_response({'access_token': 'tok-throttle', 'expires_in': 3599})
        mock_post.side_effect = [
            _mock_response({
                'MerchantRequestID': f'mr-{i}',
                'CheckoutRequestID': f'ws_CO_THROTTLE_{i}',
                'ResponseCode': '0',
                'ResponseDescription': 'Success',
                'CustomerMessage': 'Success',
            })
            for i in range(16)
        ]

        self.client.force_authenticate(user=self.seller)
        for i in range(15):
            res = self.client.post(
                reverse('payment-feature'),
                {'listing_slug': self.listing.slug, 'phone': f'07123456{i:02d}'},
                format='json',
            )
            self.assertEqual(res.status_code, status.HTTP_201_CREATED)

        res_throttled = self.client.post(
            reverse('payment-feature'),
            {'listing_slug': self.listing.slug, 'phone': '0712345699'},
            format='json',
        )
        self.assertEqual(res_throttled.status_code, status.HTTP_429_TOO_MANY_REQUESTS)

    def test_callback_malformed_amount_marks_failed(self):
        payment = FeaturedPayment.objects.create(
            listing=self.listing,
            user=self.seller,
            phone='254712345678',
            amount_kes=20,
            duration_days=7,
            checkout_request_id='ws_CO_BAD_AMT_1',
        )
        url = reverse('payment-callback', kwargs={'token': 'secret-callback-token'})
        res = self.client.post(
            url,
            {
                'Body': {
                    'stkCallback': {
                        'CheckoutRequestID': 'ws_CO_BAD_AMT_1',
                        'ResultCode': 0,
                        'ResultDesc': 'Success',
                        'CallbackMetadata': {'Item': [{'Name': 'Amount', 'Value': 'not-a-number'}]},
                    }
                }
            },
            format='json',
        )
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        payment.refresh_from_db()
        self.listing.refresh_from_db()
        self.assertEqual(payment.status, FeaturedPayment.Status.FAILED)
        self.assertIsNone(self.listing.featured_until)
