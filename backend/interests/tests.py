from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.core import mail
from django.core.cache import cache
from django.urls import reverse
from rest_framework import status
from rest_framework.test import APITestCase

from accounts.models import Institution
from catalog.models import Category, Listing
from interests.models import Interest
from interests.services import normalize_kenyan_phone

User = get_user_model()


class InterestsAPITests(APITestCase):
    def setUp(self):
        self.institution = Institution.objects.create(
            name='Kenyatta University',
            institution_type=Institution.InstitutionType.UNIVERSITY,
            county='Kiambu',
            town='Kahawa',
        )
        self.category = Category.objects.create(name='Hostel & Furniture')
        self.seller = User.objects.create_user(
            email='seller@ku.ac.ke',
            password='StrongPassword123!',
            first_name='Faith',
            last_name='Wanjiku',
            phone='0712345678',
            institution=self.institution,
            is_email_verified=True,
        )
        self.buyer = User.objects.create_user(
            email='buyer@ku.ac.ke',
            password='StrongPassword123!',
            first_name='Kevin',
            last_name='Omondi',
            phone='0798765432',
            institution=self.institution,
            is_email_verified=True,
        )
        self.other = User.objects.create_user(
            email='other@ku.ac.ke',
            password='StrongPassword123!',
            first_name='Mercy',
            last_name='Chebet',
            institution=self.institution,
        )
        self.listing = Listing.objects.create(
            seller=self.seller,
            institution=self.institution,
            category=self.category,
            title='3x6 Mattress',
            description='Clean mattress at Kahawa Sukari.',
            price_kes=3200,
            pickup_area='Kahawa Sukari',
        )

    def test_phone_normalization(self):
        self.assertEqual(normalize_kenyan_phone('0712345678'), '254712345678')
        self.assertEqual(normalize_kenyan_phone('+254712345678'), '254712345678')
        self.assertEqual(normalize_kenyan_phone('254 712 345 678'), '254712345678')
        self.assertEqual(normalize_kenyan_phone('0112345678'), '254112345678')

    def test_create_interest_sends_email_and_returns_wa_link(self):
        self.client.force_authenticate(user=self.buyer)
        res = self.client.post(
            reverse('interest-create'),
            {'listing': self.listing.id, 'message': 'Can I pick it up tomorrow?'},
            format='json',
        )
        self.assertEqual(res.status_code, status.HTTP_201_CREATED)
        self.assertTrue(res.data['whatsapp_url'].startswith('https://wa.me/254712345678?text='))
        self.assertEqual(Interest.objects.count(), 1)
        self.assertEqual(len(mail.outbox), 1)
        self.assertEqual(mail.outbox[0].to, [self.seller.email])
        self.assertIn('3x6 Mattress', mail.outbox[0].subject)

    def test_duplicate_and_self_interest_rejected(self):
        self.client.force_authenticate(user=self.buyer)
        first = self.client.post(
            reverse('interest-create'),
            {'listing': self.listing.id},
            format='json',
        )
        self.assertEqual(first.status_code, status.HTTP_201_CREATED)

        dup = self.client.post(
            reverse('interest-create'),
            {'listing': self.listing.id},
            format='json',
        )
        self.assertEqual(dup.status_code, status.HTTP_400_BAD_REQUEST)

        self.client.force_authenticate(user=self.seller)
        self_res = self.client.post(
            reverse('interest-create'),
            {'listing': self.listing.id},
            format='json',
        )
        self.assertEqual(self_res.status_code, status.HTTP_400_BAD_REQUEST)

    def test_seller_inbox_only_shows_own_listing_interests_and_bounded_queries(self):
        Interest.objects.create(listing=self.listing, buyer=self.buyer, message='Hi!')
        other_listing = Listing.objects.create(
            seller=self.other,
            institution=self.institution,
            category=self.category,
            title='Other Desk',
            description='Desk',
            price_kes=2000,
            pickup_area='KM',
        )
        Interest.objects.create(listing=other_listing, buyer=self.buyer, message='Other')

        self.client.force_authenticate(user=self.seller)
        with self.assertNumQueries(2):
            res = self.client.get(reverse('interest-inbox'))
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        self.assertEqual(res.data['count'], 1)
        self.assertEqual(res.data['results'][0]['listing_title'], '3x6 Mattress')

    def test_sold_listing_rejects_new_interest(self):
        self.listing.status = Listing.Status.SOLD
        self.listing.save(update_fields=['status'])
        self.client.force_authenticate(user=self.buyer)
        res = self.client.post(
            reverse('interest-create'),
            {'listing': self.listing.id},
            format='json',
        )
        self.assertEqual(res.status_code, status.HTTP_400_BAD_REQUEST)

    def test_interest_create_is_throttled(self):
        cache.clear()
        second_listing = Listing.objects.create(
            seller=self.seller,
            institution=self.institution,
            category=self.category,
            title='Study Desk',
            description='Wooden desk',
            price_kes=2500,
            pickup_area='Kahawa',
        )
        self.client.force_authenticate(user=self.buyer)
        with patch(
            'rest_framework.throttling.ScopedRateThrottle.THROTTLE_RATES',
            {'interest_create': '1/hour'},
        ):
            first = self.client.post(
                reverse('interest-create'),
                {'listing': self.listing.id},
                format='json',
            )
            second = self.client.post(
                reverse('interest-create'),
                {'listing': second_listing.id},
                format='json',
            )
        self.assertEqual(first.status_code, status.HTTP_201_CREATED)
        self.assertEqual(second.status_code, status.HTTP_429_TOO_MANY_REQUESTS)
        cache.clear()
