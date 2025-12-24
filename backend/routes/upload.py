from flask import Blueprint, request, jsonify
from ..app import app, db, bucket, csv_processor
from ..app import get_user_country, get_currency_for_country
import os
import tempfile
import uuid
from werkzeug.utils import secure_filename
from datetime import datetime

# Create blueprint
bp = Blueprint('upload', __name__, url_prefix='/upload')

@bp.route('/calculate', methods=['POST'])
def calculate_price():
    """Calculate price for uploaded CSV file"""
    try:
        # Check if file is in request
        if 'file' not in request.files:
            return jsonify({
                'status': 'error',
                'message': 'No file part in request'
            }), 400
        
        file = request.files['file']
        
        # Check if filename is empty
        if file.filename == '':
            return jsonify({
                'status': 'error',
                'message': 'No file selected'
            }), 400
        
        # Check if file is allowed
        if not csv_processor.allowed_file(file.filename):
            return jsonify({
                'status': 'error',
                'message': 'Only CSV files are allowed'
            }), 400
        
        # Get currency from request
        currency = request.form.get('currency', 'USD')
        if currency not in app.config['SUPPORTED_CURRENCIES']:
            return jsonify({
                'status': 'error',
                'message': f'Currency {currency} not supported'
            }), 400
        
        # Save file temporarily
        temp_dir = tempfile.mkdtemp()
        filename = secure_filename(file.filename)
        file_path = os.path.join(temp_dir, filename)
        file.save(file_path)
        
        try:
            # Count rows
            row_count = csv_processor.count_rows(file_path)
            
            # Check row limit
            if row_count > app.config['MAX_ROWS']:
                return jsonify({
                    'status': 'error',
                    'message': f'File exceeds maximum row limit of {app.config['MAX_ROWS']}'
                }), 400
            
            # Calculate price using corrected logic
            price = csv_processor.calculate_price(row_count, currency)
            
            return jsonify({
                'status': 'success',
                'message': 'Price calculated successfully',
                'data': {
                    'row_count': row_count,
                    'price': price,
                    'currency': currency
                }
            }), 200
            
        finally:
            # Clean up temporary files
            if os.path.exists(file_path):
                os.remove(file_path)
            if os.path.exists(temp_dir):
                os.rmdir(temp_dir)
                
    except Exception as e:
        return jsonify({
            'status': 'error',
            'message': f'Error calculating price: {str(e)}'
        }), 500

@bp.route('/csv', methods=['POST'])
def upload_csv():
    """Upload CSV file for email validation"""
    try:
        # Check if file is in request
        if 'file' not in request.files:
            return jsonify({
                'status': 'error',
                'message': 'No file part in request'
            }), 400
        
        file = request.files['file']
        
        # Check if filename is empty
        if file.filename == '':
            return jsonify({
                'status': 'error',
                'message': 'No file selected'
            }), 400
        
        # Check if file is allowed
        if not csv_processor.allowed_file(file.filename):
            return jsonify({
                'status': 'error',
                'message': 'Only CSV files are allowed'
            }), 400
        
        # Get user IP and country
        user_ip = request.remote_addr
        country = get_user_country(user_ip)
        default_currency = get_currency_for_country(country)
        
        # Get currency from request if provided
        currency = request.form.get('currency', default_currency)
        if currency not in app.config['SUPPORTED_CURRENCIES']:
            return jsonify({
                'status': 'error',
                'message': f'Currency {currency} not supported'
            }), 400
        
        # Save file temporarily
        temp_dir = tempfile.mkdtemp()
        filename = secure_filename(file.filename)
        file_path = os.path.join(temp_dir, filename)
        file.save(file_path)
        
        try:
            # Count rows
            row_count = csv_processor.count_rows(file_path)
            
            # Check row limit
            if row_count > app.config['MAX_ROWS']:
                return jsonify({
                    'status': 'error',
                    'message': f'File exceeds maximum row limit of {app.config['MAX_ROWS']}'
                }), 400
            
            # Calculate price using corrected logic
            price = csv_processor.calculate_price(row_count, currency)
            
            # Generate job ID
            job_id = str(uuid.uuid4())
            
            # Upload file to Firebase Storage
            blob_path = f"uploads/{job_id}/{filename}"
            blob = bucket.blob(blob_path)
            blob.upload_from_filename(file_path)
            
            # Create job record in Firestore
            job_data = {
                'job_id': job_id,
                'filename': filename,
                'row_count': row_count,
                'price': price,
                'currency': currency,
                'country': country,
                'status': 'pending',
                'progress': 0,
                'created_at': datetime.utcnow(),
                'updated_at': datetime.utcnow(),
                'file_path': blob_path,
                'cleaned_url': '',
                'stats': {
                    'total': 0,
                    'valid': 0,
                    'invalid': 0,
                    'cleaned': 0
                }
            }
            
            # Save job to Firestore
            db.collection('jobs').document(job_id).set(job_data)
            
            return jsonify({
                'status': 'success',
                'message': 'File uploaded successfully',
                'data': {
                    'job_id': job_id,
                    'filename': filename,
                    'row_count': row_count,
                    'price': price,
                    'currency': currency,
                    'country': country,
                    'status': 'pending',
                    'progress': 0
                }
            }), 200
            
        finally:
            # Clean up temporary files
            if os.path.exists(file_path):
                os.remove(file_path)
            if os.path.exists(temp_dir):
                os.rmdir(temp_dir)
                
    except Exception as e:
        return jsonify({
            'status': 'error',
            'message': f'Error uploading file: {str(e)}'
        }), 500
