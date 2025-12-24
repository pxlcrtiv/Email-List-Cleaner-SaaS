from flask import Blueprint, request, jsonify
from ..app import app, db, paystack, scheduler, process_job
from ..app import convert_currency
import hmac
import hashlib
import json
from datetime import datetime

# Create blueprint
bp = Blueprint('payment', __name__, url_prefix='/payment')

@bp.route('/initialize', methods=['POST'])
def initialize_payment():
    """Initialize payment with Paystack"""
    try:
        # Get request data
        data = request.get_json()
        job_id = data.get('job_id')
        email = data.get('email')
        
        if not job_id or not email:
            return jsonify({
                'status': 'error',
                'message': 'Job ID and email are required'
            }), 400
        
        # Get job from Firestore
        job_ref = db.collection('jobs').document(job_id)
        job = job_ref.get()
        
        if not job.exists:
            return jsonify({
                'status': 'error',
                'message': 'Job not found'
            }), 404
        
        job_data = job.to_dict()
        
        # Initialize payment with Paystack
        response = paystack.initialize_transaction(
            email=email,
            amount=job_data['price'],
            currency=job_data['currency'],
            reference=f"job_{job_id}_{datetime.utcnow().strftime('%Y%m%d%H%M%S')}",
            metadata={
                'job_id': job_id
            }
        )
        
        if response.get('status'):
            # Update job with payment reference
            job_ref.update({
                'payment_reference': response['data']['reference'],
                'payment_status': 'initialized',
                'updated_at': datetime.utcnow()
            })
            
            return jsonify({
                'status': 'success',
                'message': 'Payment initialized successfully',
                'data': {
                    'payment_url': response['data']['authorization_url'],
                    'reference': response['data']['reference']
                }
            }), 200
        else:
            return jsonify({
                'status': 'error',
                'message': response.get('message', 'Payment initialization failed')
            }), 500
            
    except Exception as e:
        return jsonify({
            'status': 'error',
            'message': f'Error initializing payment: {str(e)}'
        }), 500

@bp.route('/verify', methods=['POST'])
def verify_payment():
    """Verify payment status"""
    try:
        # Get request data
        data = request.get_json()
        reference = data.get('reference')
        
        if not reference:
            return jsonify({
                'status': 'error',
                'message': 'Reference is required'
            }), 400
        
        # Verify payment with Paystack
        response = paystack.verify_transaction(reference)
        
        if response.get('status'):
            # Get job ID from metadata
            job_id = response['data']['metadata']['job_id']
            
            # Update job with payment status
            job_ref = db.collection('jobs').document(job_id)
            
            if response['data']['status'] == 'success':
                # Update job status
                job_ref.update({
                    'payment_status': 'completed',
                    'status': 'processing',
                    'updated_at': datetime.utcnow()
                })
                
                # Queue job processing
                scheduler.add_job(
                    process_job,
                    'date',
                    run_date=datetime.utcnow(),
                    args=[job_id],
                    id=f"process_job_{job_id}"
                )
                
                return jsonify({
                    'status': 'success',
                    'message': 'Payment verified successfully',
                    'data': {
                        'job_id': job_id,
                        'status': 'processing'
                    }
                }), 200
            else:
                # Update job with failed payment status
                job_ref.update({
                    'payment_status': 'failed',
                    'status': 'failed',
                    'error': f'Payment failed: {response['data']['status']}',
                    'updated_at': datetime.utcnow()
                })
                
                return jsonify({
                    'status': 'error',
                    'message': f'Payment failed: {response['data']['status']}'
                }), 400
        else:
            return jsonify({
                'status': 'error',
                'message': response.get('message', 'Payment verification failed')
            }), 500
            
    except Exception as e:
        return jsonify({
            'status': 'error',
            'message': f'Error verifying payment: {str(e)}'
        }), 500

@bp.route('/webhook', methods=['POST'])
def paystack_webhook():
    """Handle Paystack webhook events with IP verification"""
    try:
        # Get raw request data
        payload = request.get_data(as_text=True)
        signature = request.headers.get('X-Paystack-Signature')
        
        # Verify webhook IP address
        client_ip = request.remote_addr
        if not paystack.verify_webhook_ip(client_ip):
            return jsonify({
                'status': 'error',
                'message': 'Invalid IP address'
            }), 401
        
        # Verify webhook signature
        if not paystack.verify_webhook(payload, signature):
            return jsonify({
                'status': 'error',
                'message': 'Invalid signature'
            }), 401
        
        # Parse event data
        event = json.loads(payload)
        event_type = event['event']
        data = event['data']
        
        if event_type == 'charge.success':
            # Handle successful payment
            reference = data['reference']
            job_id = data['metadata']['job_id']
            
            # Get job from Firestore
            job_ref = db.collection('jobs').document(job_id)
            job = job_ref.get()
            
            if job.exists:
                job_data = job.to_dict()
                
                # Update job with payment details
                job_ref.update({
                    'payment_status': 'completed',
                    'status': 'processing',
                    'updated_at': datetime.utcnow()
                })
                
                # Queue job processing
                scheduler.add_job(
                    process_job,
                    'date',
                    run_date=datetime.utcnow(),
                    args=[job_id],
                    id=f"process_job_{job_id}"
                )
        
        return jsonify({
            'status': 'success',
            'message': 'Webhook processed successfully'
        }), 200
        
    except Exception as e:
        return jsonify({
            'status': 'error',
            'message': f'Error processing webhook: {str(e)}'
        }), 500
