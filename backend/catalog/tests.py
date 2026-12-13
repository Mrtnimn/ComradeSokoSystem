from datetime import timedelta
import hashlib
import os
from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.core.cache import cache
from django.core.management import call_command
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone
from rest_framework import status
from rest_framework.test import APITestCase

from accounts.models import Institution
from catalog.models import Category, Listing, ListingImage

User = get_user_model()


class CatalogModelAndSeedTests(TestCase):
    def test_listing_creation_and_is_featured(self):
        inst = Institution.objects.create(
            name='JKUAT',
            institution_type=Institution.InstitutionType.UNIVERSITY,
            county='Kiambu',
            town='Juja',
        )
        seller = User.objects.create_user(
            email='seller@students.jkuat.ac.ke',
            password='TestPassword123!',
            institution=inst,
        )
        cat = Category.objects.create(name='Hostel & Furniture')
        listing = Listing.objects.create(
            seller=seller,
            institution=inst,
            category=cat,
            title='3x6 Mattress',
            description='Clean mattress at Gate B.',
            price_kes=3000,
            pickup_area='Gate B, Juja',
            featured_until=timezone.now() + timedelta(days=3),
        )
        img = ListingImage.objects.create(
            listing=listing,
            image_url='https://res.cloudinary.com/demo/image/upload/v1312461204/sample.jpg',
            is_primary=True,
        )
        self.assertEqual(cat.slug, 'hostel-furniture')
        self.assertTrue(listing.is_featured)
        self.assertEqual(listing.images.count(), 1)
        self.assertEqual(img.listing, listing)

    def test_seed_demo_is_idempotent_and_creates_40_plus_listings(self):
        call_command('seed_demo')
        first_count = Listing.objects.count()
        self.assertGreaterEqual(first_count, 40)

        call_command('seed_demo')
        self.assertEqual(Listing.objects.count(), first_count)


class CatalogAPITests(APITestCase):
    def setUp(self):
        self.uon = Institution.objects.create(
            name='University of Nairobi',
            institution_type=Institution.InstitutionType.UNIVERSITY,
            county='Nairobi',
            town='Nairobi',
        )
        self.jkuat = Institution.objects.create(
            name='JKUAT',
            institution_type=Institution.InstitutionType.UNIVERSITY,
            county='Kiambu',
            town='Juja',
        )
        self.cat_books = Category.objects.create(name='Textbooks')
        self.cat_tech = Category.objects.create(name='Electronics')

        self.owner = User.objects.create_user(
            email='owner@students.uonbi.ac.ke',
            password='StrongPassword123!',
            first_name='Owner',
            last_name='One',
            phone='254700000001',
            institution=self.uon,
            is_email_verified=True,
        )
        self.other = User.objects.create_user(
            email='other@students.jkuat.ac.ke',
            password='StrongPassword123!',
            first_name='Other',
            last_name='Two',
            phone='254700000002',
            institution=self.jkuat,
            is_email_verified=True,
        )

        self.listing = Listing.objects.create(
            seller=self.owner,
            institution=self.uon,
            category=self.cat_books,
            title='Calculus Textbook',
            description='Second edition in good shape',
            kind=Listing.Kind.GOODS,
            listing_type=Listing.ListingType.FOR_SALE,
            lifecycle_stage=Listing.LifecycleStage.FRESHER_ESSENTIALS,
            price_kes=1200,
            pickup_area='Mamlaka Hostel',
        )
        ListingImage.objects.create(
            listing=self.listing,
            image_url='https://res.cloudinary.com/demo/image/upload/v1312461204/sample.jpg',
            is_primary=True,
        )

    def test_public_listing_omits_seller_contact_and_has_bounded_queries(self):
        for i in range(15):
            l = Listing.objects.create(
                seller=self.other,
                institution=self.jkuat,
                category=self.cat_tech,
                title=f'Item {i}',
                description='Student item',
                price_kes=500 + i * 100,
                pickup_area='Juja Gate',
            )
            ListingImage.objects.create(
                listing=l,
                image_url='https://res.cloudinary.com/demo/image/upload/v1312461204/sample.jpg',
                is_primary=True,
            )

        with self.assertNumQueries(3):
            # 1: COUNT(*), 2: SELECT listings JOIN seller/institution/category, 3: prefetch images
            res = self.client.get(reverse('listing-list'))

        self.assertEqual(res.status_code, status.HTTP_200_OK)
        self.assertEqual(len(res.data['results']), 12)
        first_seller = res.data['results'][0]['seller']
        self.assertNotIn('email', first_seller)
        self.assertNotIn('phone', first_seller)

    def test_listing_filters_and_search(self):
        Listing.objects.create(
            seller=self.other,
            institution=self.jkuat,
            category=self.cat_tech,
            title='HP Laptop Charger',
            description='Original 65W charger',
            kind=Listing.Kind.GOODS,
            listing_type=Listing.ListingType.FOR_SALE,
            lifecycle_stage=Listing.LifecycleStage.LEAVING_CLEARANCE,
            price_kes=2500,
            pickup_area='Juja Square',
        )
        res = self.client.get(
            reverse('listing-list'),
            {
                'institution': self.jkuat.id,
                'lifecycle_stage': 'leaving_clearance',
                'min_price': 2000,
                'max_price': 3000,
                'search': 'Charger',
            },
        )
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        self.assertEqual(res.data['count'], 1)
        self.assertEqual(res.data['results'][0]['title'], 'HP Laptop Charger')

    def test_object_level_permissions_on_listing(self):
        url = reverse('listing-detail', kwargs={'slug': self.listing.slug})

        # Unauthenticated cannot edit
        res_unauth = self.client.patch(url, {'price_kes': 900}, format='json')
        self.assertEqual(res_unauth.status_code, status.HTTP_401_UNAUTHORIZED)

        # Non-owner cannot edit or delete
        self.client.force_authenticate(user=self.other)
        res_other_patch = self.client.patch(url, {'price_kes': 900}, format='json')
        self.assertEqual(res_other_patch.status_code, status.HTTP_403_FORBIDDEN)
        res_other_del = self.client.delete(url)
        self.assertEqual(res_other_del.status_code, status.HTTP_403_FORBIDDEN)

        # Owner can edit and delete
        self.client.force_authenticate(user=self.owner)
        res_owner_patch = self.client.patch(url, {'price_kes': 950}, format='json')
        self.assertEqual(res_owner_patch.status_code, status.HTTP_200_OK)
        self.assertEqual(res_owner_patch.data['price_kes'], 950)
        res_owner_del = self.client.delete(url)
        self.assertEqual(res_owner_del.status_code, status.HTTP_204_NO_CONTENT)

    def test_create_listing_with_images_and_mine_endpoint(self):
        self.client.force_authenticate(user=self.owner)
        fake_url = 'cloudinary://1234567890:test_secret_value@demo'
        with patch.dict(os.environ, {'CLOUDINARY_URL': fake_url}, clear=False):
            res = self.client.post(
                reverse('listing-list'),
                {
                    'category': self.cat_tech.id,
                    'title': 'Study Lamp',
                    'description': 'LED desk lamp',
                    'price_kes': 750,
                    'pickup_area': 'Mamlaka',
                    'image_urls': [
                        'https://res.cloudinary.com/demo/image/upload/v1312461204/sample.jpg',
                    ],
                },
                format='json',
            )
        self.assertEqual(res.status_code, status.HTTP_201_CREATED)
        self.assertEqual(res.data['institution'], self.uon.id)
        self.assertEqual(len(res.data['images']), 1)

        mine_res = self.client.get(reverse('listing-mine'))
        self.assertEqual(mine_res.status_code, status.HTTP_200_OK)
        self.assertEqual(mine_res.data['count'], 2)

    def test_openapi_schema_and_docs_load(self):
        schema_res = self.client.get(reverse('schema'))
        docs_res = self.client.get(reverse('swagger-ui'))
        self.assertEqual(schema_res.status_code, status.HTTP_200_OK)
        self.assertEqual(docs_res.status_code, status.HTTP_200_OK)

    def test_mark_sold_requires_owner(self):
        url = reverse('listing-mark-sold', kwargs={'slug': self.listing.slug})
        self.client.force_authenticate(user=self.other)
        res_other = self.client.post(url)
        self.assertEqual(res_other.status_code, status.HTTP_403_FORBIDDEN)

        self.client.force_authenticate(user=self.owner)
        res_owner = self.client.post(url)
        self.assertEqual(res_owner.status_code, status.HTTP_200_OK)
        self.assertEqual(res_owner.data['status'], Listing.Status.SOLD)

    def test_report_listing_and_prevent_duplicate_report(self):
        url = reverse('listing-report', kwargs={'slug': self.listing.slug})
        self.client.force_authenticate(user=self.other)
        res = self.client.post(
            url,
            {'reason': 'scam', 'details': 'Suspicious pricing'},
            format='json',
        )
        self.assertEqual(res.status_code, status.HTTP_201_CREATED)

        dup = self.client.post(url, {'reason': 'spam'}, format='json')
        self.assertEqual(dup.status_code, status.HTTP_400_BAD_REQUEST)

    def test_cloudinary_upload_signature_requires_auth_and_env(self):
        url = reverse('cloudinary-upload-signature')

        unauth = self.client.post(url)
        self.assertEqual(unauth.status_code, status.HTTP_401_UNAUTHORIZED)

        self.client.force_authenticate(user=self.owner)
        with patch.dict(os.environ, {'CLOUDINARY_URL': ''}, clear=False):
            missing_res = self.client.post(url)
        self.assertEqual(missing_res.status_code, status.HTTP_503_SERVICE_UNAVAILABLE)
        self.assertIn('CLOUDINARY_URL', missing_res.data['detail'])

        fake_url = 'cloudinary://1234567890:test_secret_value@demo_cloud'
        with patch.dict(os.environ, {'CLOUDINARY_URL': fake_url}, clear=False):
            res = self.client.post(url)

        self.assertEqual(res.status_code, status.HTTP_200_OK)
        self.assertEqual(res.data['cloud_name'], 'demo_cloud')
        self.assertEqual(res.data['api_key'], '1234567890')
        self.assertEqual(res.data['folder'], 'comradesoko/listings')
        self.assertEqual(res.data['allowed_formats'], 'jpg,jpeg,png,webp')
        self.assertNotIn('api_secret', res.data)
        self.assertNotIn('test_secret_value', str(res.data))
        self.assertEqual(
            res.data['upload_url'],
            'https://api.cloudinary.com/v1_1/demo_cloud/image/upload',
        )
        expected_to_sign = (
            f"allowed_formats=jpg,jpeg,png,webp&folder=comradesoko/listings"
            f"&timestamp={res.data['timestamp']}test_secret_value"
        )
        expected_sig = hashlib.sha1(expected_to_sign.encode('utf-8')).hexdigest()
        self.assertEqual(res.data['signature'], expected_sig)

    def test_cloudinary_signature_is_throttled(self):
        cache.clear()
        url = reverse('cloudinary-upload-signature')
        self.client.force_authenticate(user=self.owner)
        fake_url = 'cloudinary://1234567890:test_secret_value@demo_cloud'
        with patch.dict(os.environ, {'CLOUDINARY_URL': fake_url}, clear=False):
            with patch(
                'rest_framework.throttling.ScopedRateThrottle.THROTTLE_RATES',
                {'cloudinary_signature': '1/hour'},
            ):
                first = self.client.post(url)
                second = self.client.post(url)
        self.assertEqual(first.status_code, status.HTTP_200_OK)
        self.assertEqual(second.status_code, status.HTTP_429_TOO_MANY_REQUESTS)
        cache.clear()

    def test_listing_image_urls_validation(self):
        self.client.force_authenticate(user=self.owner)
        fake_url = 'cloudinary://1234567890:test_secret_value@demo_cloud'
        base_payload = {
            'category': self.cat_tech.id,
            'title': 'Desk Fan',
            'description': 'Quiet USB fan',
            'price_kes': 900,
            'pickup_area': 'Mamlaka',
        }
        with patch.dict(os.environ, {'CLOUDINARY_URL': fake_url}, clear=False):
            bad_http = self.client.post(
                reverse('listing-list'),
                {**base_payload, 'image_urls': ['http://res.cloudinary.com/demo_cloud/image/upload/a.jpg']},
                format='json',
            )
            self.assertEqual(bad_http.status_code, status.HTTP_400_BAD_REQUEST)

            bad_host = self.client.post(
                reverse('listing-list'),
                {**base_payload, 'image_urls': ['https://example.com/demo_cloud/image/upload/a.jpg']},
                format='json',
            )
            self.assertEqual(bad_host.status_code, status.HTTP_400_BAD_REQUEST)

            bad_cloud = self.client.post(
                reverse('listing-list'),
                {**base_payload, 'image_urls': ['https://res.cloudinary.com/other_cloud/image/upload/a.jpg']},
                format='json',
            )
            self.assertEqual(bad_cloud.status_code, status.HTTP_400_BAD_REQUEST)

            too_many = self.client.post(
                reverse('listing-list'),
                {
                    **base_payload,
                    'image_urls': [
                        f'https://res.cloudinary.com/demo_cloud/image/upload/{i}.jpg'
                        for i in range(6)
                    ],
                },
                format='json',
            )
            self.assertEqual(too_many.status_code, status.HTTP_400_BAD_REQUEST)

            ok = self.client.post(
                reverse('listing-list'),
                {
                    **base_payload,
                    'image_urls': ['https://res.cloudinary.com/demo_cloud/image/upload/v1/item.jpg'],
                },
                format='json',
            )
            self.assertEqual(ok.status_code, status.HTTP_201_CREATED)

    def test_create_listing_requires_seller_phone(self):
        no_phone_user = User.objects.create_user(
            email='nophone@students.uonbi.ac.ke',
            password='StrongPassword123!',
            institution=self.uon,
        )
        self.client.force_authenticate(user=no_phone_user)
        res = self.client.post(
            reverse('listing-list'),
            {
                'category': self.cat_books.id,
                'title': 'Lab Coat',
                'description': 'Size M',
                'price_kes': 600,
                'pickup_area': 'Chiromo',
            },
            format='json',
        )
        self.assertEqual(res.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn('phone', res.data)

    def test_removed_listing_returns_404_to_non_owners_and_excluded_from_list(self):
        removed = Listing.objects.create(
            seller=self.owner,
            institution=self.uon,
            category=self.cat_books,
            title='Removed Book',
            description='Removed',
            price_kes=500,
            pickup_area='Main',
            status=Listing.Status.REMOVED,
        )
        detail_url = reverse('listing-detail', kwargs={'slug': removed.slug})
        self.assertEqual(self.client.get(detail_url).status_code, status.HTTP_404_NOT_FOUND)
        self.client.force_authenticate(user=self.other)
        self.assertEqual(self.client.get(detail_url).status_code, status.HTTP_404_NOT_FOUND)
        list_res = self.client.get(reverse('listing-list'), {'seller': self.owner.slug})
        slugs = [item['slug'] for item in list_res.data['results']]
        self.assertNotIn(removed.slug, slugs)

    def test_mine_endpoint_bounded_queries(self):
        self.client.force_authenticate(user=self.owner)
        with self.assertNumQueries(3):
            res = self.client.get(reverse('listing-mine'))
        self.assertEqual(res.status_code, status.HTTP_200_OK)

    def test_ordering_available_until_and_featured_until_places_nulls_last(self):
        now = timezone.now()
        today = timezone.localdate()
        self.listing.available_until = None
        self.listing.featured_until = None
        self.listing.save(update_fields=['available_until', 'featured_until'])

        earlier = Listing.objects.create(
            seller=self.owner,
            institution=self.uon,
            category=self.cat_books,
            title='Earlier Leaver Item',
            description='Leaving soon',
            price_kes=500,
            pickup_area='Main',
            available_until=today + timedelta(days=2),
            featured_until=now + timedelta(days=2),
        )
        later = Listing.objects.create(
            seller=self.owner,
            institution=self.uon,
            category=self.cat_books,
            title='Later Leaver Item',
            description='Leaving later',
            price_kes=600,
            pickup_area='Main',
            available_until=today + timedelta(days=10),
            featured_until=now + timedelta(days=10),
        )

        for param, expected_first, expected_last in [
            ('available_until', earlier.slug, self.listing.slug),
            ('-available_until', later.slug, self.listing.slug),
            ('featured_until', earlier.slug, self.listing.slug),
            ('-featured_until', later.slug, self.listing.slug),
        ]:
            res = self.client.get(reverse('listing-list'), {'ordering': param})
            self.assertEqual(res.status_code, status.HTTP_200_OK)
            slugs = [item['slug'] for item in res.data['results']]
            self.assertEqual(slugs[0], expected_first, f'Failed first for {param}')
            self.assertEqual(slugs[-1], expected_last, f'Failed last for {param}')

    def test_health_check_endpoint(self):
        with self.assertNumQueries(0):
            res = self.client.get(reverse('health-check'))
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        self.assertEqual(res.data, {'status': 'ok'})
