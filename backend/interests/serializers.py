from rest_framework import serializers

from catalog.models import Listing
from .models import Interest


class InterestCreateSerializer(serializers.ModelSerializer):
    listing = serializers.PrimaryKeyRelatedField(
        queryset=Listing.objects.select_related('seller', 'institution', 'category'),
    )

    class Meta:
        model = Interest
        fields = ('id', 'listing', 'message', 'created_at')
        read_only_fields = ('id', 'created_at')


class InterestInboxSerializer(serializers.ModelSerializer):
    listing_id = serializers.IntegerField(source='listing.id', read_only=True)
    listing_slug = serializers.CharField(source='listing.slug', read_only=True)
    listing_title = serializers.CharField(source='listing.title', read_only=True)
    listing_price_kes = serializers.IntegerField(source='listing.price_kes', read_only=True)
    listing_status = serializers.CharField(source='listing.status', read_only=True)
    buyer_name = serializers.SerializerMethodField()
    buyer_email = serializers.EmailField(source='buyer.email', read_only=True)
    buyer_is_verified = serializers.BooleanField(source='buyer.is_email_verified', read_only=True)
    buyer_institution = serializers.CharField(
        source='buyer.institution.name',
        default='',
        read_only=True,
    )

    class Meta:
        model = Interest
        fields = (
            'id',
            'listing_id',
            'listing_slug',
            'listing_title',
            'listing_price_kes',
            'listing_status',
            'buyer_name',
            'buyer_email',
            'buyer_is_verified',
            'buyer_institution',
            'message',
            'created_at',
        )

    def get_buyer_name(self, obj) -> str:
        return f'{obj.buyer.first_name} {obj.buyer.last_name}'.strip() or obj.buyer.email
