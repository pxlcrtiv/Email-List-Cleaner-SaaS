import os
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

class Config:
    # Flask configuration
    SECRET_KEY = os.getenv('SECRET_KEY', 'your-secret-key-here')
    DEBUG = os.getenv('DEBUG', 'False').lower() == 'true'
    
    # Firebase configuration
    FIREBASE_CREDENTIALS = os.getenv('FIREBASE_CREDENTIALS')  # Service account JSON string
    FIREBASE_STORAGE_BUCKET = os.getenv('FIREBASE_STORAGE_BUCKET')
    
    # Paystack configuration
    PAYSTACK_SECRET_KEY = os.getenv('PAYSTACK_SECRET_KEY')
    PAYSTACK_PUBLIC_KEY = os.getenv('PAYSTACK_PUBLIC_KEY')
    PAYSTACK_WEBHOOK_SECRET = os.getenv('PAYSTACK_WEBHOOK_SECRET')
    
    # Email validation configuration
    ZEROBOUNCE_API_KEY = os.getenv('ZEROBOUNCE_API_KEY')
    
    # CSV configuration
    MAX_ROWS = 100000  # 100k rows limit
    TEMP_FILE_EXPIRY = 3600  # 1 hour in seconds
    SIGNED_URL_EXPIRY = 86400  # 24 hours for signed URLs
    
    # Allowed file extensions
    ALLOWED_EXTENSIONS = {'csv'}
    
    # Rate limiting
    RATE_LIMIT = 10  # requests per minute
    
    # Multi-currency support
    SUPPORTED_CURRENCIES = ['USD', 'NGN', 'EUR', 'GBP']
    BASE_CURRENCY = 'USD'
    
    # Pricing (base price in USD per 10k emails)
    BASE_PRICE_PER_10K = 20.0
    
    # Currency conversion rates (base USD)
    CURRENCY_RATES = {
        'USD': 1.0,
        'NGN': 750.0,
        'EUR': 0.92,
        'GBP': 0.78
    }
    
    # Payment channels
    PAYMENT_CHANNELS = ['card', 'bank', 'ussd', 'mobile_money', 'bank_transfer']
    
    # CORS configuration
    CORS_ORIGINS = os.getenv('CORS_ORIGINS', '*').split(',')
    
    # IP geolocation
    GEOIP_DATABASE_PATH = os.getenv('GEOIP_DATABASE_PATH', '/usr/share/GeoIP/GeoLite2-Country.mmdb')
    
    # Background jobs
    JOB_POLL_INTERVAL = 5  # seconds
    
    # Google Analytics
    GA_TRACKING_ID = os.getenv('GA_TRACKING_ID')
