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
