import base64
from datetime import datetime, timedelta
import logging
from zoneinfo import ZoneInfo

from django.conf import settings
from django.core.exceptions import ImproperlyConfigured
from django.utils import timezone
import requests

from .models import DarajaToken

logger = logging.getLogger(__name__)

NAIROBI_TZ = ZoneInfo('Africa/Nairobi')
SANDBOX_BASE_URL = 'https://sandbox.safaricom.co.ke'


class DarajaError(Exception):
    """Error returned by Daraja API or network transport."""

    def __init__(self, message, *, status_code=None, error_code=''):
        super().__init__(message)
        self.status_code = status_code
        self.error_code = error_code


def _get_daraja_config():
    return getattr(settings, 'DARAJA', {})


def _require_config(*keys):
    cfg = _get_daraja_config()
    missing = [key for key in keys if not (cfg.get(key) or '').strip()]
    if missing:
        raise ImproperlyConfigured(
            f'Missing Daraja configuration: {", ".join(missing)}.'
        )
    env = (cfg.get('ENV') or 'sandbox').strip().lower()
    if env != 'sandbox':
        raise ImproperlyConfigured('Only DARAJA_ENV=sandbox is supported.')
    return cfg, SANDBOX_BASE_URL


def _nairobi_timestamp():
    return datetime.now(NAIROBI_TZ).strftime('%Y%m%d%H%M%S')


def _build_password(shortcode, passkey, timestamp):
    raw = f'{shortcode}{passkey}{timestamp}'.encode('utf-8')
    return base64.b64encode(raw).decode('ascii')


def _build_callback_url(cfg):
    base = cfg['CALLBACK_URL'].strip().rstrip('/')
    token = cfg['CALLBACK_TOKEN'].strip().strip('/')
    if base.endswith(f'/{token}'):
        return f'{base}/'
    return f'{base}/{token}/'


def get_access_token(force_refresh=False):
    """Return a shared Daraja OAuth token, refreshing only when expired or forced."""
    cfg, base_url = _require_config('CONSUMER_KEY', 'CONSUMER_SECRET')
    env = (cfg.get('ENV') or 'sandbox').strip().lower()

    if not force_refresh:
        cached = DarajaToken.objects.filter(env=env).first()
        if cached and cached.expires_at > timezone.now() + timedelta(seconds=60):
            return cached.access_token

    url = f'{base_url}/oauth/v1/generate'
    try:
        response = requests.get(
            url,
            params={'grant_type': 'client_credentials'},
            auth=(cfg['CONSUMER_KEY'].strip(), cfg['CONSUMER_SECRET'].strip()),
            timeout=15,
        )
    except requests.RequestException as exc:
        logger.warning('Daraja OAuth request failed: %s', exc.__class__.__name__)
        raise DarajaError('Could not reach M-Pesa authorization service.') from exc

    try:
        data = response.json()
    except ValueError as exc:
        raise DarajaError(
            'Invalid JSON from M-Pesa authorization service.',
            status_code=response.status_code,
        ) from exc

    if not response.ok or not data.get('access_token'):
        error_code = str(data.get('errorCode') or '')
        error_message = str(data.get('errorMessage') or 'M-Pesa authorization failed.')
        logger.warning('Daraja OAuth error code=%s msg=%s', error_code, error_message)
        raise DarajaError(
            error_message,
            status_code=response.status_code,
            error_code=error_code,
        )

    expires_in = int(data.get('expires_in') or 3599)
    expires_at = timezone.now() + timedelta(seconds=expires_in)
    DarajaToken.objects.update_or_create(
        env=env,
        defaults={
            'access_token': data['access_token'],
            'expires_at': expires_at,
        },
    )
    return data['access_token']


def _post_daraja(path, payload):
    """POST to Daraja with Bearer token and one retry on 404.001.03 invalid token."""
    _, base_url = _require_config('CONSUMER_KEY', 'CONSUMER_SECRET')
    url = f'{base_url}{path}'

    for attempt in range(2):
        token = get_access_token(force_refresh=(attempt == 1))
        try:
            response = requests.post(
                url,
                json=payload,
                headers={
                    'Authorization': f'Bearer {token}',
                    'Content-Type': 'application/json',
                },
                timeout=20,
            )
        except requests.RequestException as exc:
            logger.warning('Daraja POST %s transport error: %s', path, exc.__class__.__name__)
            raise DarajaError('Could not reach M-Pesa service.') from exc

        try:
            data = response.json()
        except ValueError as exc:
            raise DarajaError(
                'Invalid JSON response from M-Pesa.',
                status_code=response.status_code,
            ) from exc

        error_code = str(data.get('errorCode') or '')
        if error_code == '404.001.03' and attempt == 0:
            logger.info('Daraja token rejected (404.001.03); refreshing once.')
            continue

        if not response.ok:
            error_message = str(
                data.get('errorMessage')
                or data.get('ResponseDescription')
                or 'M-Pesa request failed.'
            )
            logger.warning(
                'Daraja POST %s failed status=%s errorCode=%s errorMessage=%s',
                path,
                response.status_code,
                error_code,
                error_message,
            )
            raise DarajaError(
                error_message,
                status_code=response.status_code,
                error_code=error_code,
            )

        return data

    raise DarajaError('M-Pesa authorization retry failed.')


def send_stk_push(*, phone, amount_kes, account_reference, transaction_desc):
    """Initiate an M-Pesa Express STK Push request in sandbox."""
    cfg, _ = _require_config(
        'CONSUMER_KEY',
        'CONSUMER_SECRET',
        'SHORTCODE',
        'PASSKEY',
        'CALLBACK_URL',
        'CALLBACK_TOKEN',
    )
    shortcode = cfg['SHORTCODE'].strip()
    passkey = cfg['PASSKEY'].strip()
    timestamp = _nairobi_timestamp()
    password = _build_password(shortcode, passkey, timestamp)
    shortcode_int = int(shortcode)

    payload = {
        'BusinessShortCode': shortcode_int,
        'Password': password,
        'Timestamp': timestamp,
        'TransactionType': 'CustomerPayBillOnline',
        'Amount': int(amount_kes),
        'PartyA': phone,
        'PartyB': shortcode_int,
        'PhoneNumber': phone,
        'CallBackURL': _build_callback_url(cfg),
        'AccountReference': str(account_reference)[:12],
        'TransactionDesc': str(transaction_desc)[:13],
    }

    data = _post_daraja('/mpesa/stkpush/v1/processrequest', payload)
    response_code = str(data.get('ResponseCode') or '')
    if response_code != '0':
        desc = str(data.get('ResponseDescription') or 'STK Push was not accepted.')
        logger.warning(
            'Daraja STK Push rejected ResponseCode=%s desc=%s',
            response_code,
            desc,
        )
        raise DarajaError(desc, error_code=response_code)

    logger.info(
        'Daraja STK Push accepted CheckoutRequestID=%s MerchantRequestID=%s',
        data.get('CheckoutRequestID', ''),
        data.get('MerchantRequestID', ''),
    )
    return data


def send_stk_query(*, checkout_request_id):
    """Query M-Pesa Express status for an existing CheckoutRequestID."""
    cfg, _ = _require_config('CONSUMER_KEY', 'CONSUMER_SECRET', 'SHORTCODE', 'PASSKEY')
    shortcode = cfg['SHORTCODE'].strip()
    passkey = cfg['PASSKEY'].strip()
    timestamp = _nairobi_timestamp()
    password = _build_password(shortcode, passkey, timestamp)

    payload = {
        'BusinessShortCode': int(shortcode),
        'Password': password,
        'Timestamp': timestamp,
        'CheckoutRequestID': checkout_request_id,
    }
    data = _post_daraja('/mpesa/stkpushquery/v1/query', payload)
    response_code = str(data.get('ResponseCode') or '')
    if response_code and response_code != '0':
        desc = str(data.get('ResponseDescription') or 'STK Query was not accepted.')
        logger.warning(
            'Daraja STK Query rejected ResponseCode=%s desc=%s',
            response_code,
            desc,
        )
        raise DarajaError(desc, error_code=response_code)
    return data
