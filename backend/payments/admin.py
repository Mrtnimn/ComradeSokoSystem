from django.contrib import admin

from .models import DarajaToken, FeaturedPayment


@admin.register(FeaturedPayment)
class FeaturedPaymentAdmin(admin.ModelAdmin):
    list_display = (
        'id',
        'listing',
        'user',
        'phone',
        'amount_kes',
        'status',
        'mpesa_receipt_number',
        'created_at',
    )
    list_filter = ('status', 'created_at')
    search_fields = ('checkout_request_id', 'merchant_request_id', 'mpesa_receipt_number', 'phone', 'listing__title')
    readonly_fields = (
        'listing',
        'user',
        'phone',
        'amount_kes',
        'duration_days',
        'merchant_request_id',
        'checkout_request_id',
        'mpesa_receipt_number',
        'result_code',
        'result_desc',
        'raw_callback',
        'created_at',
        'updated_at',
    )


@admin.register(DarajaToken)
class DarajaTokenAdmin(admin.ModelAdmin):
    list_display = ('env', 'expires_at', 'updated_at')
    readonly_fields = ('env', 'access_token', 'expires_at', 'updated_at')
