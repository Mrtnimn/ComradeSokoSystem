import re

from django.contrib.auth import get_user_model
from django.contrib.auth.password_validation import validate_password
from rest_framework import serializers

from .models import Institution

User = get_user_model()


def is_academic_ke_email(email: str) -> bool:
    """Return True when the email domain ends with .ac.ke (case-insensitive)."""
    if '@' not in email:
        return False
    domain = email.strip().lower().rsplit('@', 1)[-1]
    return domain == 'ac.ke' or domain.endswith('.ac.ke')


def normalize_kenyan_phone(phone: str) -> str:
    """Normalize a Kenyan mobile number to 254XXXXXXXXX, or return '' if invalid."""
    digits = re.sub(r'\D', '', phone or '')
    if digits.startswith('0') and len(digits) == 10 and digits[1] in ('7', '1'):
        return f'254{digits[1:]}'
    if (digits.startswith('7') or digits.startswith('1')) and len(digits) == 9:
        return f'254{digits}'
    if digits.startswith('254') and len(digits) == 12 and digits[3] in ('7', '1'):
        return digits
    return ''


def validate_optional_kenyan_phone(value: str) -> str:
    """Allow blank phone numbers, or validate and normalize non-empty Kenyan numbers."""
    cleaned = (value or '').strip()
    if not cleaned:
        return ''
    normalized = normalize_kenyan_phone(cleaned)
    if not normalized:
        raise serializers.ValidationError(
            'Enter a valid Kenyan phone number (e.g. 0712345678 or 254712345678).'
        )
    return normalized


class InstitutionSerializer(serializers.ModelSerializer):
    class Meta:
        model = Institution
        fields = ('id', 'name', 'slug', 'institution_type', 'county', 'town')


class UserMeSerializer(serializers.ModelSerializer):
    institution_detail = InstitutionSerializer(source='institution', read_only=True)

    class Meta:
        model = User
        fields = (
            'id',
            'email',
            'first_name',
            'last_name',
            'phone',
            'is_email_verified',
            'institution',
            'institution_detail',
            'slug',
        )
        read_only_fields = ('id', 'email', 'is_email_verified', 'slug')

    def validate_phone(self, value):
        return validate_optional_kenyan_phone(value)


class RegisterSerializer(serializers.ModelSerializer):
    password = serializers.CharField(write_only=True, validators=[validate_password])

    class Meta:
        model = User
        fields = ('email', 'password', 'first_name', 'last_name', 'phone', 'institution')

    def validate_email(self, value):
        normalized = value.strip().lower()
        if User.objects.filter(email__iexact=normalized).exists():
            raise serializers.ValidationError('A user with this email already exists.')
        return normalized

    def validate_phone(self, value):
        return validate_optional_kenyan_phone(value)

    def create(self, validated_data):
        password = validated_data.pop('password')
        email = validated_data['email']
        validated_data['is_email_verified'] = is_academic_ke_email(email)
        return User.objects.create_user(password=password, **validated_data)


class PublicSellerSerializer(serializers.ModelSerializer):
    institution = InstitutionSerializer(read_only=True)

    class Meta:
        model = User
        fields = (
            'first_name',
            'last_name',
            'slug',
            'is_email_verified',
            'institution',
            'date_joined',
        )
