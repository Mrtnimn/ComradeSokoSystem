from urllib.parse import urlparse

from django.contrib.auth import get_user_model
from django.core.exceptions import ImproperlyConfigured
from rest_framework import serializers

from accounts.models import Institution
from accounts.serializers import InstitutionSerializer
from .cloudinary_utils import parse_cloudinary_url
from .models import Category, Listing, ListingImage, ListingReport

User = get_user_model()


class CategorySerializer(serializers.ModelSerializer):
    class Meta:
        model = Category
        fields = ('id', 'name', 'slug')


class ListingImageSerializer(serializers.ModelSerializer):
    class Meta:
        model = ListingImage
        fields = ('id', 'image_url', 'is_primary')


class ListingSellerSummarySerializer(serializers.ModelSerializer):
    class Meta:
        model = User
        fields = ('first_name', 'last_name', 'slug', 'is_email_verified')


class ListingSerializer(serializers.ModelSerializer):
    seller = ListingSellerSummarySerializer(read_only=True)
    institution = serializers.PrimaryKeyRelatedField(
        queryset=Institution.objects.all(),
        required=False,
    )
    institution_detail = InstitutionSerializer(source='institution', read_only=True)
    category_detail = CategorySerializer(source='category', read_only=True)
    images = ListingImageSerializer(many=True, read_only=True)
    image_urls = serializers.ListField(
        child=serializers.URLField(max_length=500),
        write_only=True,
        required=False,
    )
    is_featured = serializers.BooleanField(read_only=True)

    class Meta:
        model = Listing
        fields = (
            'id',
            'slug',
            'seller',
            'institution',
            'institution_detail',
            'category',
            'category_detail',
            'title',
            'description',
            'kind',
            'listing_type',
            'lifecycle_stage',
            'available_until',
            'price_kes',
            'negotiable',
            'condition',
            'pickup_area',
            'status',
            'featured_until',
            'is_featured',
            'images',
            'image_urls',
            'created_at',
            'updated_at',
        )
        read_only_fields = ('id', 'slug', 'seller', 'featured_until', 'is_featured', 'created_at', 'updated_at')

    def validate_image_urls(self, value):
        if len(value) > 5:
            raise serializers.ValidationError('You can attach at most 5 images per listing.')

        configured_cloud = None
        try:
            configured_cloud, _, _ = parse_cloudinary_url()
        except ImproperlyConfigured:
            configured_cloud = None

        for raw_url in value:
            parsed = urlparse(raw_url)
            if parsed.scheme != 'https' or parsed.netloc.lower() != 'res.cloudinary.com':
                raise serializers.ValidationError(
                    'Images must be HTTPS URLs hosted on res.cloudinary.com.'
                )
            path_parts = [part for part in parsed.path.split('/') if part]
            if not path_parts:
                raise serializers.ValidationError('Invalid Cloudinary image path.')
            if configured_cloud and path_parts[0] != configured_cloud:
                raise serializers.ValidationError(
                    'Image URLs must belong to this application Cloudinary cloud.'
                )
        return value

    def _sync_images(self, listing, image_urls):
        listing.images.all().delete()
        ListingImage.objects.bulk_create(
            [
                ListingImage(listing=listing, image_url=url, is_primary=(idx == 0))
                for idx, url in enumerate(image_urls)
            ]
        )

    def create(self, validated_data):
        image_urls = validated_data.pop('image_urls', [])
        listing = Listing.objects.create(**validated_data)
        if image_urls:
            self._sync_images(listing, image_urls)
        return listing

    def update(self, instance, validated_data):
        image_urls = validated_data.pop('image_urls', None)
        listing = super().update(instance, validated_data)
        if image_urls is not None:
            self._sync_images(listing, image_urls)
        return listing


class ListingReportSerializer(serializers.ModelSerializer):
    class Meta:
        model = ListingReport
        fields = ('id', 'reason', 'details', 'created_at')
        read_only_fields = ('id', 'created_at')
