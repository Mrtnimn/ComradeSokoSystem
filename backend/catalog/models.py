import uuid

from django.conf import settings
from django.db import models
from django.utils import timezone
from django.utils.text import slugify


class Category(models.Model):
    """Marketplace category for student goods and services."""

    name = models.CharField(max_length=120, unique=True)
    slug = models.SlugField(max_length=140, unique=True, blank=True)

    class Meta:
        verbose_name_plural = 'categories'
        ordering = ['name']

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = slugify(self.name)
        super().save(*args, **kwargs)

    def __str__(self):
        return self.name


class Listing(models.Model):
    """Campus marketplace listing tied to a student lifecycle stage."""

    class Kind(models.TextChoices):
        GOODS = 'goods', 'Goods'
        SERVICE = 'service', 'Service'

    class ListingType(models.TextChoices):
        FOR_SALE = 'for_sale', 'For Sale'
        SWAP = 'swap', 'Swap'
        WANTED = 'wanted', 'Wanted'

    class LifecycleStage(models.TextChoices):
        FRESHER_ESSENTIALS = 'fresher_essentials', 'Fresher Essentials'
        MID_STAY = 'mid_stay', 'Mid-Stay'
        LEAVING_CLEARANCE = 'leaving_clearance', 'Leaving Clearance'

    class Condition(models.TextChoices):
        NEW = 'new', 'New'
        LIKE_NEW = 'like_new', 'Like New'
        GOOD = 'good', 'Good'
        FAIR = 'fair', 'Fair'

    class Status(models.TextChoices):
        ACTIVE = 'active', 'Active'
        SOLD = 'sold', 'Sold'
        REMOVED = 'removed', 'Removed'

    seller = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='listings',
    )
    institution = models.ForeignKey(
        'accounts.Institution',
        on_delete=models.PROTECT,
        related_name='listings',
    )
    category = models.ForeignKey(
        Category,
        on_delete=models.PROTECT,
        related_name='listings',
    )
    title = models.CharField(max_length=200)
    description = models.TextField()
    kind = models.CharField(
        max_length=20,
        choices=Kind.choices,
        default=Kind.GOODS,
        db_index=True,
    )
    listing_type = models.CharField(
        max_length=20,
        choices=ListingType.choices,
        default=ListingType.FOR_SALE,
        db_index=True,
    )
    lifecycle_stage = models.CharField(
        max_length=30,
        choices=LifecycleStage.choices,
        default=LifecycleStage.MID_STAY,
        db_index=True,
    )
    available_until = models.DateField(null=True, blank=True, db_index=True)
    price_kes = models.PositiveIntegerField(db_index=True)
    negotiable = models.BooleanField(default=True)
    condition = models.CharField(max_length=20, choices=Condition.choices, blank=True)
    pickup_area = models.CharField(max_length=160)
    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.ACTIVE,
        db_index=True,
    )
    featured_until = models.DateTimeField(null=True, blank=True, db_index=True)
    slug = models.SlugField(max_length=240, unique=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True, db_index=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['status', '-featured_until', '-created_at']),
            models.Index(fields=['institution', 'status']),
            models.Index(fields=['lifecycle_stage', 'status']),
        ]

    @property
    def is_featured(self):
        return bool(self.featured_until and self.featured_until > timezone.now())

    def _generate_unique_slug(self):
        base_slug = slugify(self.title)[:220] or 'listing'
        candidate = base_slug
        while Listing.objects.filter(slug=candidate).exclude(pk=self.pk).exists():
            candidate = f'{base_slug}-{uuid.uuid4().hex[:6]}'
        return candidate

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = self._generate_unique_slug()
        super().save(*args, **kwargs)

    def __str__(self):
        return f'{self.title} (KES {self.price_kes})'


class ListingImage(models.Model):
    """Cloudinary image URL attached to a marketplace listing."""

    listing = models.ForeignKey(
        Listing,
        on_delete=models.CASCADE,
        related_name='images',
    )
    image_url = models.URLField(max_length=500)
    is_primary = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-is_primary', 'id']

    def __str__(self):
        return f'Image for {self.listing.title}'


class ListingReport(models.Model):
    """User-submitted moderation report for a marketplace listing."""

    class Reason(models.TextChoices):
        SPAM = 'spam', 'Spam or duplicate'
        SCAM = 'scam', 'Suspected scam'
        PROHIBITED = 'prohibited', 'Prohibited item or service'
        INACCURATE = 'inaccurate', 'Misleading or inaccurate info'
        OTHER = 'other', 'Other'

    listing = models.ForeignKey(
        Listing,
        on_delete=models.CASCADE,
        related_name='reports',
    )
    reporter = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='listing_reports',
    )
    reason = models.CharField(max_length=20, choices=Reason.choices)
    details = models.TextField(blank=True)
    is_resolved = models.BooleanField(default=False, db_index=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']
        constraints = [
            models.UniqueConstraint(
                fields=['listing', 'reporter'],
                name='unique_report_per_user_listing',
            ),
        ]

    def __str__(self):
        return f'Report ({self.reason}) on {self.listing.title}'
