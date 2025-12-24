import pandas as pd
import os
import uuid
from werkzeug.utils import secure_filename
import tempfile

class CSVProcessor:
    def __init__(self, config, email_validator):
        self.config = config
        self.email_validator = email_validator
        self.max_rows = config.MAX_ROWS
        self.allowed_extensions = config.ALLOWED_EXTENSIONS
    
    def allowed_file(self, filename):
        """Check if file has allowed extension"""
        return '.' in filename and \
               filename.rsplit('.', 1)[1].lower() in self.allowed_extensions
    
    def generate_unique_filename(self, filename):
        """Generate unique filename for uploaded files"""
        secure_name = secure_filename(filename)
        file_ext = secure_name.rsplit('.', 1)[1].lower()
        unique_id = str(uuid.uuid4())
        return f"{unique_id}.{file_ext}"
    
    def count_rows(self, file_path):
        """Count rows in CSV file"""
        df = pd.read_csv(file_path)
        return len(df)
    
    def calculate_price(self, row_count, currency='USD'):
        """Calculate price based on row count and currency"""
        # Calculate base price in USD
        price_usd = (row_count / 10000) * self.config.BASE_PRICE_PER_10K
        
        # Convert to target currency
        if currency != 'USD':
            # Use the currency rate to convert from USD to target currency
            price = price_usd * self.config.CURRENCY_RATES[currency]
        else:
            price = price_usd
        
        return round(price, 2)
    
    def process_csv(self, file_path, progress_callback=None):
        """Process CSV file and validate emails"""
        # Read CSV file
        df = pd.read_csv(file_path)
        total_rows = len(df)
        
        # Validate column names - case insensitive check
        email_columns = [col for col in df.columns if 'email' in col.lower()]
        if not email_columns:
            raise ValueError("CSV must contain an 'email' column")
        
        email_col = email_columns[0]
        
        # Extract emails
        emails = df[email_col].astype(str).tolist()
        
        # Validate each email
        results = []
        valid_count = 0
        invalid_count = 0
        
        for i, email in enumerate(emails):
            # Skip empty emails
            if pd.isna(email) or email.strip() == '':
                invalid_count += 1
                results.append({
                    'email': email,
                    'is_valid': False,
                    'reason': 'Empty email',
                    'score': 0,
                    'syntax_valid': False,
                    'has_mx_records': False,
                    'is_disposable': False
                })
            else:
                validation = self.email_validator.validate_email(email)
                results.append(validation)
                
                if validation['is_valid']:
                    valid_count += 1
                else:
                    invalid_count += 1
            
            # Update progress if callback provided
            if progress_callback:
                progress = int(((i + 1) / total_rows) * 100)
                progress_callback(progress)
        
        # Create results dataframe
        results_df = pd.DataFrame(results)
        
        # Merge with original dataframe
        merged_df = pd.concat([df, results_df], axis=1)
        
        # Create cleaned dataframe with only valid emails
        cleaned_df = merged_df[merged_df['is_valid'] == True].drop(columns=[
            'is_valid', 'reason', 'score', 'syntax_valid', 'has_mx_records', 'is_disposable'
        ])
        
        # Calculate stats
        stats = {
            'total': total_rows,
            'valid': valid_count,
            'invalid': invalid_count,
            'cleaned': len(cleaned_df)
        }
        
        return cleaned_df, merged_df, stats
    
    def save_csv(self, df, output_dir):
        """Save dataframe to CSV file"""
        unique_id = str(uuid.uuid4())
        output_path = os.path.join(output_dir, f"cleaned_{unique_id}.csv")
        df.to_csv(output_path, index=False)
        return output_path
