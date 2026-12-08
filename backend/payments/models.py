from django.conf import settings
from django.db import models


class DarajaToken(models.Model):
    """Shared Daraja OAuth access token cache across worker processes."""

    env = models.CharField(max_length=20, unique=True)
    access_token = models.TextField()
    expires_at = models.DateTimeField()
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = 'Daraja token'
        verbose_name_plural = 'Daraja tokens'

    def __str__(self):
        return f'DarajaToken({self.env}, expires_at={self.expires_at.isoformat()})'


class FeaturedPayment(models.Model):
    """M-Pesa Express (STK Push) payment to feature a listing."""

    class Status(models.TextChoices):
        PENDING = 'pending', 'Pending'
        PAID = 'paid', 'Paid'
        FAILED = 'failed', 'Failed'
        CANCELLED = 'cancelled', 'Cancelled'
        EXPIRED = 'expired', 'Expired'

    FINAL_STATUSES = frozenset({Status.PAID, Status.FAILED, Status.CANCELLED, Status.EXPIRED})

    listing = models.ForeignKey(
        'catalog.Listing',
        on_delete=models.CASCADE,
        related_name='featured_payments',
    )
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='featured_payments',
    )
    phone = models.CharField(max_length=20, db_index=True)
    amount_kes = models.PositiveIntegerField()
    duration_days = models.PositiveIntegerField()
    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.PENDING,
        db_index=True,
    )
    merchant_request_id = models.CharField(max_length=120, blank=True, db_index=True)
    checkout_request_id = models.CharField(max_length=120, unique=True)
    mpesa_receipt_number = models.CharField(max_length=60, blank=True)
    result_code = models.IntegerField(null=True, blank=True)
    result_desc = models.CharField(max_length=255, blank=True)
    raw_callback = models.JSONField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True, db_index=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['phone', 'status', '-created_at']),
            models.Index(fields=['status', 'created_at']),
        ]

    @property
    def is_final(self):
        return self.status in self.FINAL_STATUSES

    def __str__(self):
        return f'{self.listing_id} · KES {self.amount_kes} · {self.status}'
