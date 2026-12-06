from django.conf import settings
from django.db import models


class Interest(models.Model):
    """Records a buyer's interest in a listing, triggering seller email and WhatsApp contact."""

    listing = models.ForeignKey(
        'catalog.Listing',
        on_delete=models.CASCADE,
        related_name='interests',
    )
    buyer = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='sent_interests',
    )
    message = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True, db_index=True)

    class Meta:
        ordering = ['-created_at']
        constraints = [
            models.UniqueConstraint(
                fields=['listing', 'buyer'],
                name='unique_interest_per_buyer_listing',
            ),
        ]

    def __str__(self):
        return f'{self.buyer.email} -> {self.listing.title}'
