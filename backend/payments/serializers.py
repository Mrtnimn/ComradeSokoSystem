from rest_framework import serializers

from .models import FeaturedPayment


class FeaturedPaymentCreateSerializer(serializers.Serializer):
    listing_slug = serializers.SlugField()
    phone = serializers.CharField(max_length=20)


class FeaturedPaymentSerializer(serializers.ModelSerializer):
    listing_slug = serializers.SlugField(source='listing.slug', read_only=True)
    listing_featured_until = serializers.DateTimeField(source='listing.featured_until', read_only=True)

    class Meta:
        model = FeaturedPayment
        fields = (
            'id',
            'listing_slug',
            'listing_featured_until',
            'phone',
            'amount_kes',
            'duration_days',
            'status',
            'checkout_request_id',
            'mpesa_receipt_number',
            'result_desc',
            'created_at',
            'updated_at',
        )
        read_only_fields = fields
