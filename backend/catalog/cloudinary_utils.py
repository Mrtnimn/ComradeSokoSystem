import hashlib
import os
import time
from urllib.parse import urlparse

from django.core.exceptions import ImproperlyConfigured

DEFAULT_UPLOAD_FOLDER = 'comradesoko/listings'
ALLOWED_IMAGE_FORMATS = 'jpg,jpeg,png,webp'


def parse_cloudinary_url(raw_url: str | None = None) -> tuple[str, str, str]:
    """Parse CLOUDINARY_URL into (cloud_name, api_key, api_secret)."""
    url = (raw_url if raw_url is not None else os.environ.get('CLOUDINARY_URL', '')).strip()
    if not url:
        raise ImproperlyConfigured('CLOUDINARY_URL is not configured.')

    parsed = urlparse(url)
    if parsed.scheme != 'cloudinary' or not parsed.hostname or not parsed.username or not parsed.password:
        raise ImproperlyConfigured('CLOUDINARY_URL must be in the format cloudinary://<api_key>:<api_secret>@<cloud_name>.')

    return parsed.hostname, parsed.username, parsed.password


def build_cloudinary_upload_signature(folder: str = DEFAULT_UPLOAD_FOLDER) -> dict:
    """Return signed upload parameters for direct-to-Cloudinary image uploads."""
    cloud_name, api_key, api_secret = parse_cloudinary_url()
    timestamp = int(time.time())
    params = {
        'allowed_formats': ALLOWED_IMAGE_FORMATS,
        'folder': folder,
        'timestamp': timestamp,
    }
    to_sign = '&'.join(f'{key}={params[key]}' for key in sorted(params))
    signature = hashlib.sha1(f'{to_sign}{api_secret}'.encode('utf-8')).hexdigest()

    return {
        'cloud_name': cloud_name,
        'api_key': api_key,
        'timestamp': timestamp,
        'folder': folder,
        'allowed_formats': ALLOWED_IMAGE_FORMATS,
        'signature': signature,
        'upload_url': f'https://api.cloudinary.com/v1_1/{cloud_name}/image/upload',
    }
