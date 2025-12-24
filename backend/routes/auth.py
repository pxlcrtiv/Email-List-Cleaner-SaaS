from flask import Blueprint, request, jsonify
from ..app import app, db
import uuid
from datetime import datetime, timedelta
import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
import os

# Create blueprint
bp = Blueprint('auth', __name__, url_prefix='/auth')

# Email configuration
EMAIL_SENDER = os.getenv('EMAIL_SENDER', 'no-reply@example.com')
EMAIL_PASSWORD = os.getenv('EMAIL_PASSWORD', 'your-email-password')
SMTP_SERVER = os.getenv('SMTP_SERVER', 'smtp.gmail.com')
SMTP_PORT = int(os.getenv('SMTP_PORT', 587))

@bp.route('/login', methods=['POST'])
def login():
    """Send magic link for login"""
    try:
        data = request.get_json()
        email = data.get('email')
        
        if not email:
            return jsonify({
                'status': 'error',
                'message': 'Email is required'
            }), 400
        
        # Generate magic link token
        token = str(uuid.uuid4())
        expires_at = datetime.utcnow() + timedelta(hours=1)
        
        # Save token to user document
        user_ref = db.collection('users').document(email)
        user = user_ref.get()
        
        if user.exists:
            user_data = user.to_dict()
            # Update existing user with new token
            user_ref.update({
                'magic_token': token,
                'token_expires_at': expires_at
            })
        else:
            # Create new user
            user_ref.set({
                'email': email,
                'magic_token': token,
                'token_expires_at': expires_at,
                'created_at': datetime.utcnow(),
                'updated_at': datetime.utcnow()
            })
        
        # Send magic link email
        send_magic_link(email, token)
        
        return jsonify({
            'status': 'success',
            'message': 'Magic link sent to your email'
        }), 200
        
    except Exception as e:
        return jsonify({
            'status': 'error',
            'message': f'Error sending magic link: {str(e)}'
        }), 500

@bp.route('/verify', methods=['GET'])
def verify_magic_link():
    """Verify magic link and return user info"""
    try:
        token = request.args.get('token')
        email = request.args.get('email')
        
        if not token or not email:
            return jsonify({
                'status': 'error',
                'message': 'Token and email are required'
            }), 400
        
        # Get user from Firestore
        user_ref = db.collection('users').document(email)
        user = user_ref.get()
        
        if not user.exists:
            return jsonify({
                'status': 'error',
                'message': 'User not found'
            }), 404
        
        user_data = user.to_dict()
        
        # Check token validity
        if user_data.get('magic_token') != token:
            return jsonify({
                'status': 'error',
                'message': 'Invalid token'
            }), 401
        
        # Check if token is expired
        if user_data.get('token_expires_at') < datetime.utcnow():
            return jsonify({
                'status': 'error',
                'message': 'Token has expired'
            }), 401
        
        # Generate session token
        session_token = str(uuid.uuid4())
        session_expires_at = datetime.utcnow() + timedelta(days=7)
        
        # Update user with session token
        user_ref.update({
            'session_token': session_token,
            'session_expires_at': session_expires_at,
            'magic_token': None,
            'token_expires_at': None,
            'updated_at': datetime.utcnow()
        })
        
        return jsonify({
            'status': 'success',
            'message': 'Token verified successfully',
            'data': {
                'email': email,
                'session_token': session_token,
                'expires_at': session_expires_at.isoformat() + 'Z'
            }
        }), 200
        
    except Exception as e:
        return jsonify({
            'status': 'error',
            'message': f'Error verifying magic link: {str(e)}'
        }), 500

@bp.route('/profile', methods=['GET'])
def get_user_profile():
    """Get user profile information"""
    try:
        # Get session token from headers
        session_token = request.headers.get('Authorization', '').replace('Bearer ', '')
        
        if not session_token:
            return jsonify({
                'status': 'error',
                'message': 'Authorization token is required'
            }), 401
        
        # Find user by session token
        users = db.collection('users').where('session_token', '==', session_token).get()
        
        if not users:
            return jsonify({
                'status': 'error',
                'message': 'Invalid session token'
            }), 401
        
        user = users[0].to_dict()
        
        # Check if session is expired
        if user.get('session_expires_at') < datetime.utcnow():
            return jsonify({
                'status': 'error',
                'message': 'Session has expired'
            }), 401
        
        # Get user's jobs
        jobs = []
        job_docs = db.collection('jobs').where('email', '==', user['email']).order_by('created_at', direction='DESCENDING').get()
        
        for job_doc in job_docs:
            job = job_doc.to_dict()
            jobs.append(job)
        
        return jsonify({
            'status': 'success',
            'message': 'Profile retrieved successfully',
            'data': {
                'email': user['email'],
                'created_at': user['created_at'].isoformat() + 'Z',
                'jobs': jobs
            }
        }), 200
        
    except Exception as e:
        return jsonify({
            'status': 'error',
            'message': f'Error retrieving profile: {str(e)}'
        }), 500

def send_magic_link(email, token):
    """Send magic link email"""
    # Create the verification URL
    verify_url = f"{app.config.get('FRONTEND_URL', 'http://localhost:8000')}/verify?token={token}&email={email}"
    
    # Email content
    subject = 'Your Email List Cleaner Magic Link'
    body = f"""
    <h1>Email List Cleaner</h1>
    <p>Click the link below to access your account:</p>
    <p><a href="{verify_url}" style="background-color: #007bff; color: white; padding: 10px 20px; text-decoration: none; border-radius: 5px;">Access Your Account</a></p>
    <p>This link expires in 1 hour.</p>
    <p>If you didn't request this link, please ignore this email.</p>
    """
    
    # Create message
    msg = MIMEMultipart()
    msg['From'] = EMAIL_SENDER
    msg['To'] = email
    msg['Subject'] = subject
    msg.attach(MIMEText(body, 'html'))
    
    # Send email
    with smtplib.SMTP(SMTP_SERVER, SMTP_PORT) as server:
        server.starttls()
        server.login(EMAIL_SENDER, EMAIL_PASSWORD)
        server.send_message(msg)
