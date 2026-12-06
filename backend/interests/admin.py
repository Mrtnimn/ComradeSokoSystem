from django.contrib import admin

from .models import Interest


@admin.register(Interest)
class InterestAdmin(admin.ModelAdmin):
    list_display = ('listing', 'buyer', 'created_at')
    search_fields = ('listing__title', 'buyer__email', 'message')
    readonly_fields = ('created_at',)
