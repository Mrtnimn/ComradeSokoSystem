from datetime import timedelta

from django.core.management.base import BaseCommand
from django.utils import timezone

from payments.models import FeaturedPayment
from payments.services import reconcile_payment_with_query


class Command(BaseCommand):
    help = 'Reconcile pending M-Pesa featured payments via STK Query and expire stale ones.'

    def add_arguments(self, parser):
        parser.add_argument(
            '--min-age-minutes',
            type=int,
            default=2,
            help='Minimum age in minutes before querying a pending payment (default: 2).',
        )
        parser.add_argument(
            '--expire-minutes',
            type=int,
            default=20,
            help='Mark still-pending payments older than this many minutes as expired (default: 20).',
        )

    def handle(self, *args, **options):
        now = timezone.now()
        min_cutoff = now - timedelta(minutes=options['min_age_minutes'])
        expire_cutoff = now - timedelta(minutes=options['expire_minutes'])

        pending_qs = FeaturedPayment.objects.filter(
            status=FeaturedPayment.Status.PENDING,
            created_at__lte=min_cutoff,
        ).order_by('created_at')

        queried = 0
        updated = 0
        expired = 0

        for payment in pending_qs:
            queried += 1
            reconciled = reconcile_payment_with_query(payment)
            if reconciled.status != FeaturedPayment.Status.PENDING:
                updated += 1
                continue

            if reconciled.created_at <= expire_cutoff:
                reconciled.status = FeaturedPayment.Status.EXPIRED
                reconciled.result_desc = 'Expired after awaiting M-Pesa confirmation.'
                reconciled.save(update_fields=['status', 'result_desc', 'updated_at'])
                expired += 1

        self.stdout.write(
            self.style.SUCCESS(
                f'Reconciled {queried} pending payments: {updated} resolved, {expired} expired.'
            )
        )
