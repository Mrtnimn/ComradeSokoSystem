from django.contrib import admin

from .models import Category, Listing, ListingImage, ListingReport


@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display = ('name', 'slug')
    search_fields = ('name',)
    prepopulated_fields = {'slug': ('name',)}


class ListingImageInline(admin.TabularInline):
    model = ListingImage
    extra = 1


@admin.register(Listing)
class ListingAdmin(admin.ModelAdmin):
    list_display = (
        'title',
        'seller',
        'institution',
        'category',
        'kind',
        'listing_type',
        'lifecycle_stage',
        'price_kes',
        'status',
        'featured_until',
        'created_at',
    )
    list_filter = (
        'status',
        'kind',
        'listing_type',
        'lifecycle_stage',
        'institution',
        'category',
    )
    search_fields = ('title', 'description', 'pickup_area', 'seller__email')
    readonly_fields = ('created_at', 'updated_at')
    inlines = [ListingImageInline]


@admin.register(ListingImage)
class ListingImageAdmin(admin.ModelAdmin):
    list_display = ('listing', 'image_url', 'is_primary', 'created_at')
    list_filter = ('is_primary',)
    search_fields = ('listing__title',)


@admin.register(ListingReport)
class ListingReportAdmin(admin.ModelAdmin):
    list_display = ('listing', 'reporter', 'reason', 'is_resolved', 'created_at')
    list_filter = ('reason', 'is_resolved')
    search_fields = ('listing__title', 'reporter__email', 'details')
    readonly_fields = ('created_at',)
