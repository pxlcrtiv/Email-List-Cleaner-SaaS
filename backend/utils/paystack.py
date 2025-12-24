import requests
import hmac
import hashlib
import json

class PaystackIntegration:
    def __init__(self, secret_key, webhook_secret):
        self.secret_key = secret_key
        self.webhook_secret = webhook_secret
        self.base_url = "https://api.paystack.co"
        self.headers = {
            "Authorization": f"Bearer {self.secret_key}",
            "Content-Type": "application/json"
        }
    
    def initialize_transaction(self, email, amount, currency="USD", reference=None, metadata=None):
        """Initialize a transaction with Paystack"""
        url = f"{self.base_url}/transaction/initialize"
        
        data = {
            "email": email,
            "amount": int(amount * 100),  # Convert to kobo/cents
            "currency": currency,
            "reference": reference,
            "metadata": metadata or {}
        }
        
        try:
            response = requests.post(url, headers=self.headers, data=json.dumps(data))
            response.raise_for_status()
            return response.json()
        except requests.exceptions.RequestException as e:
            return {
                "status": False,
                "message": f"Payment initialization failed: {str(e)}"
            }
    
    def verify_transaction(self, reference):
        """Verify a transaction"""
        url = f"{self.base_url}/transaction/verify/{reference}"
        
        try:
            response = requests.get(url, headers=self.headers)
            response.raise_for_status()
            return response.json()
        except requests.exceptions.RequestException as e:
            return {
                "status": False,
                "message": f"Payment verification failed: {str(e)}"
            }
    
    def verify_webhook(self, payload, signature):
        """Verify Paystack webhook signature with support for signature rotation"""
        try:
            # Try with primary secret first
            generated_signature = hmac.new(
                self.webhook_secret.encode('utf-8'),
                payload.encode('utf-8'),
                hashlib.sha512
            ).hexdigest()
            
            if hmac.compare_digest(generated_signature, signature):
                return True
            
            # If primary secret fails, try with old secret if available
            # This supports signature rotation
            if hasattr(self, 'old_webhook_secret') and self.old_webhook_secret:
                old_generated_signature = hmac.new(
                    self.old_webhook_secret.encode('utf-8'),
                    payload.encode('utf-8'),
                    hashlib.sha512
                ).hexdigest()
                
                if hmac.compare_digest(old_generated_signature, signature):
                    return True
            
            return False
        except Exception as e:
            return False
    
    def verify_webhook_ip(self, ip_address):
        """Verify that the request comes from Paystack IPs"""
        # Paystack IP addresses (as of 2025)
        paystack_ips = [
            '52.31.139.75',
            '52.49.173.169',
            '52.214.14.220'
        ]
        
        return ip_address in paystack_ips
    
    def get_transaction_status(self, reference):
        """Get transaction status"""
        verification = self.verify_transaction(reference)
        if verification.get('status'):
            return verification['data']['status']
        return None
    
    def list_transactions(self, per_page=50, page=1):
        """List transactions"""
        url = f"{self.base_url}/transaction?perPage={per_page}&page={page}"
        
        try:
            response = requests.get(url, headers=self.headers)
            response.raise_for_status()
            return response.json()
        except requests.exceptions.RequestException as e:
            return {
                "status": False,
                "message": f"Failed to list transactions: {str(e)}"
            }
    
    def charge_card(self, email, amount, currency="USD", card_details=None, reference=None):
        """Charge a card"""
        url = f"{self.base_url}/transaction/charge_authorization"
        
        data = {
            "email": email,
            "amount": int(amount * 100),
            "currency": currency,
            "reference": reference,
            "card": card_details or {}
        }
        
        try:
            response = requests.post(url, headers=self.headers, data=json.dumps(data))
            response.raise_for_status()
            return response.json()
        except requests.exceptions.RequestException as e:
            return {
                "status": False,
                "message": f"Card charge failed: {str(e)}"
            }
