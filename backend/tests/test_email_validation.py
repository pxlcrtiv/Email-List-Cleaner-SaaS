import unittest
from ..utils.email_validator import EmailValidator

class TestEmailValidator(unittest.TestCase):
    def setUp(self):
        self.validator = EmailValidator()
    
    def test_valid_emails(self):
        """Test valid email addresses"""
        valid_emails = [
            'test@example.com',
            'user.name+tag@domain.co.uk',
            'user_name@domain.com',
            'user-name@domain.com',
            'user@sub.domain.com',
            'test123@domain.com'
        ]
        
        for email in valid_emails:
            result = self.validator.validate_email(email)
            self.assertTrue(result['is_valid'], f"{email} should be valid")
            self.assertEqual(len(result['errors']), 0, f"{email} should have no errors")
    
    def test_invalid_syntax(self):
        """Test invalid email syntax"""
        invalid_emails = [
            'test@',
            '@example.com',
            'test@.com',
            'test@example',
            'test..user@example.com',
            'test@example..com',
            'test@-example.com',
            'test@example-.com',
            'test@exam_ple.com'  # Underscore not allowed in domain part
        ]
        
        for email in invalid_emails:
            result = self.validator.validate_email(email)
            self.assertFalse(result['is_valid'], f"{email} should be invalid due to syntax")
            self.assertFalse(result['checks']['syntax']['valid'], f"{email} should have invalid syntax")
    
    def test_disposable_emails(self):
        """Test disposable email addresses"""
        disposable_emails = [
            'test@tempmail.com',
            'user@yopmail.com',
            'test@mailinator.com',
            'user@10minutemail.com',
            'test@guerrillamail.com'
        ]
        
        for email in disposable_emails:
            result = self.validator.validate_email(email)
            self.assertFalse(result['is_valid'], f"{email} should be invalid (disposable)")
            self.assertFalse(result['checks']['disposable']['valid'], f"{email} should be detected as disposable")
    
    def test_invalid_mx_records(self):
        """Test email domains with invalid MX records"""
        # Note: This test might fail if the domain ever gets MX records
        invalid_mx_emails = [
            'test@this-domain-does-not-exist-123456.com',
            'user@invalid-domain-987654321.com'
        ]
        
        for email in invalid_mx_emails:
            result = self.validator.validate_email(email)
            # The MX check might fail due to DNS issues, so we check for the MX check specifically
            self.assertFalse(result['checks']['mx']['valid'], f"{email} should have invalid MX records")
    
    def test_international_emails(self):
        """Test international email addresses"""
        international_emails = [
            'test@例子.测试',  # Chinese domain
            'test@пример.рф',  # Russian domain
            'test@παράδειγμα.δοκιμή',  # Greek domain
            'test@مثال.إختبار',  # Arabic domain
            'test@例え.テスト',  # Japanese domain
            'test@실례.테스트'  # Korean domain
        ]
        
        for email in international_emails:
            result = self.validator.validate_email(email)
            # These should have valid syntax, but MX records might fail
            self.assertTrue(result['checks']['syntax']['valid'], f"{email} should have valid syntax")
    
    def test_edge_cases(self):
        """Test edge cases"""
        # Empty string
        result = self.validator.validate_email('')
        self.assertFalse(result['is_valid'], "Empty string should be invalid")
        
        # Whitespace
        result = self.validator.validate_email('   ')
        self.assertFalse(result['is_valid'], "Whitespace should be invalid")
        
        # Very long email
        long_email = 'a' * 64 + '@example.com'
        result = self.validator.validate_email(long_email)
        self.assertTrue(result['checks']['syntax']['valid'], "Very long email should have valid syntax")
        
        # Very long domain
        long_domain = 'test@' + 'a' * 255 + '.com'
        result = self.validator.validate_email(long_domain)
        # Syntax should be valid, but MX check will fail
        self.assertTrue(result['checks']['syntax']['valid'], "Very long domain should have valid syntax")

if __name__ == '__main__':
    unittest.main()
