from django.core.management.base import BaseCommand, CommandError

from accounts.serializers import normalize_kenyan_phone
from payments.daraja import DarajaError, get_access_token, send_stk_push, send_stk_query


class Command(BaseCommand):
    help = 'Smoke-test Daraja sandbox OAuth, STK Push, and STK Query without storing a payment.'

    def add_arguments(self, parser):
        parser.add_argument('--phone', required=True, help='Safaricom sandbox test phone (e.g. 254708374149)')
        parser.add_argument('--amount', type=int, default=1, help='Amount in KES (default: 1)')
        parser.add_argument('--query', default='', help='Optional existing CheckoutRequestID to query instead of pushing')

    def handle(self, *args, **options):
        try:
            token = get_access_token()
            self.stdout.write(self.style.SUCCESS(f'OAuth OK (token length={len(token)}).'))

            if options['query']:
                result = send_stk_query(checkout_request_id=options['query'].strip())
                self.stdout.write(f'STK Query response: {result}')
                return

            phone = normalize_kenyan_phone(options['phone'])
            result = send_stk_push(
                phone=phone,
                amount_kes=options['amount'],
                account_reference='SOKO-SMOKE',
                transaction_desc='Smoke test',
            )
            self.stdout.write(
                self.style.SUCCESS(
                    f"STK Push accepted: CheckoutRequestID={result.get('CheckoutRequestID')} "
                    f"MerchantRequestID={result.get('MerchantRequestID')}"
                )
            )
        except (ValueError, DarajaError) as exc:
            raise CommandError(str(exc)) from exc
