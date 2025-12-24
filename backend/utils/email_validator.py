import re
import dns.resolver
from email_validator import validate_email, EmailNotValidError
import requests

class EmailValidator:
    def __init__(self, zero_bounce_api_key=None):
        self.zero_bounce_api_key = zero_bounce_api_key
        self.disposable_domains = self._load_disposable_domains()
    
    def _load_disposable_domains(self):
        """Load common disposable email domains"""
        return {
            'tempmail.com', 'yopmail.com', 'mailinator.com', '10minutemail.com',
            'guerrillamail.com', 'dispostable.com', 'trashmail.com', 'throwawaymail.com',
            'tempmail.org', 'fakeinbox.com', 'spamgourmet.com', 'maildrop.cc',
            'tempmail.de', 'getairmail.com', 'temp-mail.org', 'temp-email.com',
            'tempmailbox.com', 'temporary-mail.net', 'temp-mail.ru', 'emailondeck.com',
            'yopmail.net', 'yopmail.org', 'yopmail.fr', 'yopmail.info',
            'yopmail.co.uk', 'yopmail.com.br', 'yopmail.de', 'yopmail.es',
            'mailnesia.com', 'sharklasers.com', 'getnada.com', 'mailcatch.com',
            'mytrashmail.com', 'trash-mail.com', 'tempinbox.co.za', 'tmailinator.com',
            'spam.com', 'spam.me', 'spam4.me', 'emailfake.com',
            'tempail.com', 'emailsfake.com', 'tempmailaddress.com', 'tempmail.io',
            'tempmail.ga', 'tempmail.ml', 'tempmail.tk', 'tempmail.gq',
            'mail.tm', 'tempmail.se', 'tempmail.ch', 'tempmail.nl',
            'mail.fakeinbox.com', 'mailforspam.com', 'spambox.us', 'spamherelots.com',
            'mailspoof.org', 'spamfree24.org', 'mailbomb.us', 'antispam.de',
            'antispam-email.org', 'antispam-mail.org', 'antispam-mail.com', 'antispam-email.com'
        }
    
    def validate_syntax(self, email):
        """Validate email syntax"""
        try:
            v = validate_email(email, check_deliverability=False)
            return {
                'valid': True,
                'email': v['email'],
                'message': 'Valid syntax'
            }
        except EmailNotValidError as e:
            return {
                'valid': False,
                'email': email,
                'message': str(e)
            }
    
    def check_mx_records(self, domain):
        """Check if MX records exist for a domain"""
        try:
            dns.resolver.resolve(domain, 'MX')
            return {
                'valid': True,
                'message': 'Valid MX records'
            }
        except (dns.resolver.NoAnswer, dns.resolver.NXDOMAIN, dns.exception.Timeout):
            return {
                'valid': False,
                'message': 'No MX records found'
            }
        except Exception as e:
            return {
                'valid': False,
                'message': f'MX check failed: {str(e)}'
            }
    
    def is_disposable(self, domain):
        """Check if domain is a disposable email provider"""
        is_disposable = domain.lower() in self.disposable_domains
        return {
            'valid': not is_disposable,
            'message': f'{"Non-disposable" if not is_disposable else "Disposable email domain"}'
        }
    
    def validate_email(self, email):
        """Complete email validation including syntax, MX records, and disposable check"""
        email = email.strip()
        checks = {
            'syntax': {'valid': False, 'message': ''},
            'mx': {'valid': False, 'message': ''},
            'disposable': {'valid': False, 'message': ''}
        }
        
        # Check syntax first
        syntax_result = self.validate_syntax(email)
        checks['syntax'] = syntax_result
        
        if not syntax_result['valid']:
            return {
                'is_valid': False,
                'email': email,
                'checks': checks,
                'errors': [syntax_result['message']],
                'score': 0
            }
        
        # Extract domain for MX and disposable checks
        try:
            domain = email.split('@')[1]
        except IndexError:
            return {
                'is_valid': False,
                'email': email,
                'checks': checks,
                'errors': ['Invalid email format'],
                'score': 0
            }
        
        # Check MX records
        mx_result = self.check_mx_records(domain)
        checks['mx'] = mx_result
        
        # Check if disposable
        disposable_result = self.is_disposable(domain)
        checks['disposable'] = disposable_result
        
        # Calculate errors and final validity
        errors = []
        if not syntax_result['valid']:
            errors.append(syntax_result['message'])
        if not mx_result['valid']:
            errors.append(mx_result['message'])
        if not disposable_result['valid']:
            errors.append(disposable_result['message'])
        
        is_valid = len(errors) == 0
        
        # Calculate score based on checks
        score = 100
        if not syntax_result['valid']:
            score = 0
        elif not mx_result['valid']:
            score = 50
        elif not disposable_result['valid']:
            score = 70
        
        return {
            'is_valid': is_valid,
            'email': email,
            'checks': checks,
            'errors': errors,
            'score': score
        }