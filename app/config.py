import os
from urllib.parse import parse_qsl, urlencode, urlparse

# Ensure SQLAlchemy Cython extension issue on Windows sandbox is circumvented cleanly
os.environ.setdefault('DISABLE_SQLALCHEMY_CEXT', '1')

from dotenv import load_dotenv

BASE_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
load_dotenv(os.path.join(BASE_DIR, '.env'))


def normalize_database_url(raw_url):
    if not raw_url:
        return 'sqlite:///local_dev.db'

    url = raw_url.strip()
    if url.startswith('postgres://'):
        url = url.replace('postgres://', 'postgresql://', 1)

    parsed = urlparse(url)
    if not parsed.scheme or not parsed.hostname:
        return 'sqlite:///local_dev.db'

    if parsed.hostname and (
        parsed.hostname.endswith('.supabase.co')
        or parsed.hostname.endswith('.supabase.com')
        or '.pooler.supabase.com' in parsed.hostname
    ):
        query = dict(parse_qsl(parsed.query, keep_blank_values=True))
        query.setdefault('sslmode', 'require')
        parsed = parsed._replace(query=urlencode(query))
        return parsed.geturl()

    return url


class Config:
    # Basic Flask config
    SECRET_KEY = os.environ.get('SECRET_KEY', 'default-dev-secret-key-ruralhub-2026')

    # Database config
    if os.environ.get('VERCEL'):
        default_db = 'sqlite:////tmp/local_dev.db'
    else:
        default_db = 'sqlite:///local_dev.db'

    SQLALCHEMY_DATABASE_URI = normalize_database_url(os.environ.get('DATABASE_URL', default_db))
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    SQLALCHEMY_ENGINE_OPTIONS = {
        'pool_pre_ping': True,
        'pool_recycle': 300,
    }

    # Cloudinary Config
    CLOUDINARY_URL = os.environ.get('CLOUDINARY_URL')

    # External APIs / Free Keys (Graceful Fallback if omitted)
    GEMINI_API_KEY = os.environ.get('GEMINI_API_KEY')
    OPENWEATHER_API_KEY = os.environ.get('OPENWEATHER_API_KEY')
    FAST2SMS_API_KEY = os.environ.get('FAST2SMS_API_KEY')
