import django_filters

from .models import Listing


class ListingFilter(django_filters.FilterSet):
    institution = django_filters.NumberFilter(field_name='institution_id')
    institution_slug = django_filters.CharFilter(field_name='institution__slug')
    category = django_filters.NumberFilter(field_name='category_id')
    category_slug = django_filters.CharFilter(field_name='category__slug')
    min_price = django_filters.NumberFilter(field_name='price_kes', lookup_expr='gte')
    max_price = django_filters.NumberFilter(field_name='price_kes', lookup_expr='lte')
    seller = django_filters.CharFilter(field_name='seller__slug')
    available_before = django_filters.DateFilter(field_name='available_until', lookup_expr='lte')

    class Meta:
        model = Listing
        fields = (
            'institution',
            'institution_slug',
            'category',
            'category_slug',
            'kind',
            'listing_type',
            'lifecycle_stage',
            'min_price',
            'max_price',
            'seller',
            'available_before',
        )
