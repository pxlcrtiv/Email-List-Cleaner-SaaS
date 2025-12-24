import unittest
import os
import tempfile
import pandas as pd
from utils.csv_processor import CSVProcessor
from config import Config

class TestCSVProcessor(unittest.TestCase):
    def setUp(self):
        self.config = Config()
        self.processor = CSVProcessor(self.config)
    
    def test_allowed_file(self):
        """Test allowed file extensions"""
        # Test allowed files
        self.assertTrue(self.processor.allowed_file('test.csv'))
        self.assertTrue(self.processor.allowed_file('test.CSV'))  # Case insensitive
        
        # Test disallowed files
        self.assertFalse(self.processor.allowed_file('test.txt'))
        self.assertFalse(self.processor.allowed_file('test.xlsx'))
        self.assertFalse(self.processor.allowed_file('test.docx'))
        self.assertFalse(self.processor.allowed_file('test.pdf'))
    
    def test_generate_unique_filename(self):
        """Test unique filename generation"""
        filename = self.processor.generate_unique_filename('test.csv')
        self.assertIn('.csv', filename)
        self.assertEqual(len(filename), 40 + 4)  # UUID4 (36 chars) + '.csv' (4 chars)
        
        # Test different filenames
        filename2 = self.processor.generate_unique_filename('test.csv')
        self.assertNotEqual(filename, filename2)
    
    def test_calculate_price(self):
        """Test price calculation"""
        # Test exact 10k rows
        self.assertEqual(self.processor.calculate_price(10000), 20.0)
        
        # Test less than 10k rows (should round up?)
        self.assertEqual(self.processor.calculate_price(5000), 10.0)
        self.assertEqual(self.processor.calculate_price(1000), 2.0)
        
        # Test more than 10k rows
        self.assertEqual(self.processor.calculate_price(20000), 40.0)
        self.assertEqual(self.processor.calculate_price(15000), 30.0)
        
        # Test zero rows
        self.assertEqual(self.processor.calculate_price(0), 0.0)
    
    def test_process_csv(self):
        """Test CSV processing"""
        # Create test CSV data
        test_data = {
            'email': [
                'test@example.com',  # Valid
                'invalid-email',      # Invalid syntax
                'test@tempmail.com',  # Disposable
                'test@nonexistent-domain-12345.com',  # Invalid MX
                'user@example.com',   # Valid
                '',                   # Empty
                '   ',                # Whitespace
                'valid+tag@example.co.uk'  # Valid with tag
            ],
            'name': [
                'Test User',
                'Invalid User',
                'Disposable User',
                'No MX User',
                'Valid User',
                'Empty Email User',
                'Whitespace User',
                'Tag User'
            ]
        }
        
        # Create temp CSV file
        df = pd.DataFrame(test_data)
        temp_file = tempfile.NamedTemporaryFile(suffix='.csv', delete=False)
        df.to_csv(temp_file.name, index=False)
        temp_file.close()
        
        try:
            # Process CSV
            cleaned_df, merged_df, stats = self.processor.process_csv(temp_file.name)
            
            # Check stats
            self.assertEqual(stats['total'], 8)
            self.assertEqual(stats['valid'], 2)  # Only 2 valid emails
            self.assertEqual(stats['invalid'], 6)
            self.assertEqual(len(cleaned_df), 2)
            
            # Check merged_df columns
            self.assertIn('is_valid', merged_df.columns)
            self.assertIn('reason', merged_df.columns)
            self.assertIn('score', merged_df.columns)
            
            # Check cleaned_df has no validation columns
            self.assertNotIn('is_valid', cleaned_df.columns)
            self.assertNotIn('reason', cleaned_df.columns)
            self.assertNotIn('score', cleaned_df.columns)
            
            # Check cleaned_df contains only valid emails
            valid_emails = ['test@example.com', 'valid+tag@example.co.uk']
            for email in cleaned_df['email']:
                self.assertIn(email, valid_emails)
                
        finally:
            # Clean up temp file
            os.unlink(temp_file.name)
    
    def test_process_csv_case_insensitive(self):
        """Test CSV processing with case-insensitive email column"""
        # Create test CSV data with different cases for email column
        test_data = {
            'Email': [  # Capital E
                'test@example.com',
                'invalid-email',
                'user@example.com'
            ],
            'NAME': [
                'Test User',
                'Invalid User',
                'Valid User'
            ]
        }
        
        # Create temp CSV file
        df = pd.DataFrame(test_data)
        temp_file = tempfile.NamedTemporaryFile(suffix='.csv', delete=False)
        df.to_csv(temp_file.name, index=False)
        temp_file.close()
        
        try:
            # Process CSV - should find email column regardless of case
            cleaned_df, merged_df, stats = self.processor.process_csv(temp_file.name)
            
            # Check processing succeeded
            self.assertIsNotNone(cleaned_df)
            self.assertIsNotNone(merged_df)
            self.assertIsNotNone(stats)
            
        finally:
            # Clean up temp file
            os.unlink(temp_file.name)
    
    def test_process_csv_no_email_column(self):
        """Test CSV processing without email column"""
        # Create test CSV data without email column
        test_data = {
            'name': ['Test User', 'Invalid User'],
            'age': [25, 30]
        }
        
        # Create temp CSV file
        df = pd.DataFrame(test_data)
        temp_file = tempfile.NamedTemporaryFile(suffix='.csv', delete=False)
        df.to_csv(temp_file.name, index=False)
        temp_file.close()
        
        try:
            # Should raise ValueError
            with self.assertRaises(ValueError):
                self.processor.process_csv(temp_file.name)
                
        finally:
            # Clean up temp file
            os.unlink(temp_file.name)
    
    def test_count_rows(self):
        """Test row counting"""
        # Create test CSV data
        test_data = {
            'email': [f'test{i}@example.com' for i in range(100)]
        }
        
        # Create temp CSV file
        df = pd.DataFrame(test_data)
        temp_file = tempfile.NamedTemporaryFile(suffix='.csv', delete=False)
        df.to_csv(temp_file.name, index=False)
        temp_file.close()
        
        try:
            # Count rows
            row_count = self.processor.count_rows(temp_file.name)
            self.assertEqual(row_count, 100)
            
        finally:
            # Clean up temp file
            os.unlink(temp_file.name)
    
    def test_count_rows_over_limit(self):
        """Test row counting over maximum limit"""
        # Create test CSV data with more than MAX_ROWS
        test_data = {
            'email': [f'test{i}@example.com' for i in range(self.config.MAX_ROWS + 1)]
        }
        
        # Create temp CSV file
        df = pd.DataFrame(test_data)
        temp_file = tempfile.NamedTemporaryFile(suffix='.csv', delete=False)
        df.to_csv(temp_file.name, index=False)
        temp_file.close()
        
        try:
            # Should raise ValueError
            with self.assertRaises(ValueError):
                self.processor.count_rows(temp_file.name)
                
        finally:
            # Clean up temp file
            os.unlink(temp_file.name)

if __name__ == '__main__':
    unittest.main()
