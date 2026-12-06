from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin

from .models import Institution, User


@admin.register(Institution)
class InstitutionAdmin(admin.ModelAdmin):
    list_display = ('name', 'institution_type', 'county', 'town')
    list_filter = ('institution_type', 'county')
    search_fields = ('name', 'county', 'town')
    prepopulated_fields = {'slug': ('name',)}


@admin.register(User)
class UserAdmin(BaseUserAdmin):
    ordering = ('email',)
    list_display = (
        'email',
        'first_name',
        'last_name',
        'institution',
        'is_email_verified',
        'is_staff',
    )
    list_filter = ('is_email_verified', 'is_staff', 'is_superuser', 'institution')
    search_fields = ('email', 'first_name', 'last_name', 'phone')

    fieldsets = (
        (None, {'fields': ('email', 'password')}),
        (
            'Personal & Campus Info',
            {'fields': ('first_name', 'last_name', 'phone', 'institution', 'is_email_verified', 'slug')},
        ),
        (
            'Permissions',
            {'fields': ('is_active', 'is_staff', 'is_superuser', 'groups', 'user_permissions')},
        ),
        ('Important dates', {'fields': ('last_login', 'date_joined')}),
    )
    add_fieldsets = (
        (
            None,
            {
                'classes': ('wide',),
                'fields': ('email', 'password1', 'password2', 'institution', 'is_email_verified'),
            },
        ),
    )
