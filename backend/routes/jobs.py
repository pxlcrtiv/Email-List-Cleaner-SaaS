from flask import Blueprint, request, jsonify
from ..app import db, bucket, generate_signed_url
from datetime import datetime

# Create blueprint
bp = Blueprint('jobs', __name__, url_prefix='/jobs')

@bp.route('/<job_id>', methods=['GET'])
def get_job_status(job_id):
    """Get job status by ID"""
    try:
        # Get job from Firestore
        job_ref = db.collection('jobs').document(job_id)
        job = job_ref.get()
        
        if not job.exists:
            return jsonify({
                'status': 'error',
                'message': 'Job not found'
            }), 404
        
        job_data = job.to_dict()
        
        # Convert datetime objects to strings
        if isinstance(job_data.get('created_at'), datetime):
            job_data['created_at'] = job_data['created_at'].isoformat() + 'Z'
        if isinstance(job_data.get('updated_at'), datetime):
            job_data['updated_at'] = job_data['updated_at'].isoformat() + 'Z'
        
        return jsonify({
            'status': 'success',
            'message': 'Job status retrieved successfully',
            'data': job_data
        }), 200
        
    except Exception as e:
        return jsonify({
            'status': 'error',
            'message': f'Error getting job status: {str(e)}'
        }), 500

@bp.route('/<job_id>/download', methods=['GET'])
def download_job_results(job_id):
    """Get download URL for cleaned CSV"""
    try:
        # Get job from Firestore
        job_ref = db.collection('jobs').document(job_id)
        job = job_ref.get()
        
        if not job.exists:
            return jsonify({
                'status': 'error',
                'message': 'Job not found'
            }), 404
        
        job_data = job.to_dict()
        
        # Check if job is completed
        if job_data.get('status') != 'completed':
            return jsonify({
                'status': 'error',
                'message': 'Job is not completed yet'
            }), 400
        
        # Generate signed URL if not already available or expired
        if not job_data.get('cleaned_url'):
            # Generate new signed URL
            blob_path = f"cleaned/{job_id}/cleaned.csv"
            cleaned_url = generate_signed_url(blob_path)
            
            # Update job with new URL
            job_ref.update({
                'cleaned_url': cleaned_url,
                'updated_at': datetime.utcnow()
            })
            
            return jsonify({
                'status': 'success',
                'message': 'Download URL generated successfully',
                'data': {
                    'cleaned_url': cleaned_url
                }
            }), 200
        else:
            return jsonify({
                'status': 'success',
                'message': 'Download URL retrieved successfully',
                'data': {
                    'cleaned_url': job_data['cleaned_url']
                }
            }), 200
            
    except Exception as e:
        return jsonify({
            'status': 'error',
            'message': f'Error getting download URL: {str(e)}'
        }), 500
