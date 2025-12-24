from flask import Flask, request, jsonify
from flask_cors import CORS
from flask_limiter import Limiter
from flask_limiter.util import get_remote_address
from dotenv import load_dotenv
import os
import json
import firebase_admin
from firebase_admin import credentials, firestore, storage
from apscheduler.schedulers.background import BackgroundScheduler
import geoip2.database
from datetime import datetime, timedelta
from utils.csv_processor import CSVProcessor
from utils.paystack import PaystackIntegration
from utils.email_validator import EmailValidator
import uuid
import threading
import logging

# Load environment variables
load_dotenv()

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Initialize Flask app
app = Flask(__name__)
app.config.from_object('config.Config')

# Initialize CORS
CORS(app, origins=app.config['CORS_ORIGINS'], supports_credentials=True)

# Initialize rate limiting
limiter = Limiter(
    app=app,
    key_func=get_remote_address,
    default_limits=[f"{app.config['RATE_LIMIT']} per minute"]
)

# Initialize Firebase
cred = credentials.Certificate(json.loads(app.config['FIREBASE_CREDENTIALS']))
firebase_admin.initialize_app(cred, {
    'storageBucket': app.config['FIREBASE_STORAGE_BUCKET']
})

# Initialize Firestore and Storage
db = firestore.client()
bucket = storage.bucket()

# Initialize utilities
email_validator = EmailValidator(app.config['ZEROBOUNCE_API_KEY'])
csv_processor = CSVProcessor(app.config, email_validator)
paystack = PaystackIntegration(
    secret_key=app.config['PAYSTACK_SECRET_KEY'],
    webhook_secret=app.config['PAYSTACK_WEBHOOK_SECRET']
)

# Initialize IP geolocation
geoip_reader = None
if os.path.exists(app.config['GEOIP_DATABASE_PATH']):
    try:
        geoip_reader = geoip2.database.Reader(app.config['GEOIP_DATABASE_PATH'])
        logger.info("GeoIP2 database loaded successfully")
    except Exception as e:
        logger.error(f"Error loading GeoIP2 database: {e}")
else:
    logger.warning(f"GeoIP2 database not found at {app.config['GEOIP_DATABASE_PATH']}")

# Initialize background scheduler
scheduler = BackgroundScheduler()
scheduler.start()
logger.info("Background scheduler started")

# Helper functions

def get_user_country(ip_address):
    """Get user country from IP address"""
    if not geoip_reader:
        return 'US'  # Default to US if no GeoIP database
    
    try:
        response = geoip_reader.country(ip_address)
        return response.country.iso_code or 'US'
    except Exception as e:
        logger.error(f"Error getting country from IP {ip_address}: {e}")
        return 'US'


def get_currency_for_country(country):
    """Get default currency for country"""
    country_currency_map = {
        'NG': 'NGN',
        'US': 'USD',
        'GB': 'GBP',
        'EU': 'EUR',
        'FR': 'EUR',
        'DE': 'EUR',
        'IT': 'EUR',
        'ES': 'EUR'
    }
    return country_currency_map.get(country, 'USD')


def convert_currency(amount, from_currency, to_currency):
    """Convert amount between currencies"""
    if from_currency == to_currency:
        return amount
    
    # Convert to base currency (USD) first
    base_amount = amount / app.config['CURRENCY_RATES'][from_currency]
    # Convert to target currency
    return base_amount * app.config['CURRENCY_RATES'][to_currency]


def generate_signed_url(blob_path, expiration=86400):
    """Generate signed URL for Firebase Storage file"""
    blob = bucket.blob(blob_path)
    return blob.generate_signed_url(expiration=timedelta(seconds=expiration))


def update_job_progress(job_id, progress):
    """Update job progress in Firestore"""
    db.collection('jobs').document(job_id).update({
        'progress': progress,
        'updated_at': firestore.SERVER_TIMESTAMP
    })


def process_job(job_id):
    """Process a job in the background"""
    logger.info(f"Processing job {job_id}")
    
    try:
        # Update job status to processing
        db.collection('jobs').document(job_id).update({
            'status': 'processing',
            'updated_at': firestore.SERVER_TIMESTAMP
        })
        
        # Get job details
        job = db.collection('jobs').document(job_id).get().to_dict()
        if not job:
            logger.error(f"Job {job_id} not found")
            return
        
        # Download file from Firebase Storage
        blob = bucket.blob(job['file_path'])
        temp_file_path = f"/tmp/{uuid.uuid4()}.csv"
        blob.download_to_filename(temp_file_path)
        
        # Process CSV file
        def progress_callback(progress):
            update_job_progress(job_id, progress)
        
        cleaned_df, merged_df, stats = csv_processor.process_csv(
            temp_file_path, progress_callback=progress_callback
        )
        
        # Save cleaned CSV
        cleaned_file_path = f"/tmp/cleaned_{uuid.uuid4()}.csv"
        cleaned_df.to_csv(cleaned_file_path, index=False)
        
        # Upload cleaned file to Firebase Storage
        cleaned_blob_path = f"cleaned/{job_id}/cleaned.csv"
        blob = bucket.blob(cleaned_blob_path)
        blob.upload_from_filename(cleaned_file_path)
        
        # Generate signed URL for download
        cleaned_url = generate_signed_url(cleaned_blob_path, expiration=app.config['SIGNED_URL_EXPIRY'])
        
        # Update job with results
        db.collection('jobs').document(job_id).update({
            'status': 'completed',
            'progress': 100,
            'cleaned_url': cleaned_url,
            'stats': stats,
            'updated_at': firestore.SERVER_TIMESTAMP
        })
        
        logger.info(f"Job {job_id} completed successfully")
        
    except Exception as e:
        logger.error(f"Error processing job {job_id}: {e}")
        # Update job status to failed
        db.collection('jobs').document(job_id).update({
            'status': 'failed',
            'error': str(e),
            'updated_at': firestore.SERVER_TIMESTAMP
        })
    finally:
        # Clean up temporary files
        for file_path in [temp_file_path, cleaned_file_path]:
            if os.path.exists(file_path):
                os.remove(file_path)

# Routes will be imported from routes module
from routes import upload, payment, jobs

# Register blueprints
app.register_blueprint(upload.bp)
app.register_blueprint(payment.bp)
app.register_blueprint(jobs.bp)

# Import and register auth blueprint
from routes.auth import bp as auth_bp
app.register_blueprint(auth_bp)

# Health check endpoint
@app.route('/')
def health_check():
    return jsonify({
        'status': 'success',
        'message': 'Email List Cleaner API is running',
        'timestamp': datetime.utcnow().isoformat() + 'Z'
    })

if __name__ == '__main__':
    app.run(debug=app.config['DEBUG'], host='0.0.0.0', port=int(os.getenv('PORT', 5000)))
