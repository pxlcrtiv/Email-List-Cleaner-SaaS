# Email List Cleaner SaaS

A complete Email List Cleaning SaaS application that allows users to upload CSV files, pay via Paystack with multi-currency support, and get validated/cleaned email lists as downloadable CSV files.

## Features

- **File Upload**: Drag-and-drop CSV upload with client-side validation
- **Multi-Currency Support**: USD, NGN, EUR, GBP with dynamic conversion
- **IP Geolocation**: Auto-detect user country for default currency selection
- **Price Calculation**: Dynamic pricing based on row count ($20 per 10k emails)
- **Email Validation**: 
  - Syntax validation
  - MX record checking
  - Disposable email detection
  - ZeroBounce API fallback (optional)
- **Payment Processing**: Full Paystack integration with multi-channel support (card, bank, USSD, mobile money)
- **Background Job Processing**: APScheduler for long-running tasks
- **Job Tracking**: Real-time progress updates (0-100%)
- **Secure Storage**: Firebase Storage with auto-deletion (1 hour)
- **Download Options**: Direct download link for cleaned CSV with 24h access
- **Security Measures**: Rate limiting, CORS protection, input validation, max 100k rows

## Tech Stack

### Backend
- **Framework**: Flask (Python)
- **Database**: Firebase Firestore
- **Storage**: Firebase Storage
- **Email Validation**: email-validator, dnspython, ZeroBounce API
- **CSV Processing**: pandas
- **Payment**: Paystack API with multi-currency support
- **Background Processing**: APScheduler
- **Deployment**: Render or Docker

### Frontend
- **HTML/CSS/JavaScript** (vanilla with Bootstrap 5)
- **Payment Integration**: Paystack Inline JS
- **Deployment**: Netlify

## Project Structure

```
email-list-cleaner/
├── backend/
│   ├── app.py                 # Main Flask application
│   ├── config.py              # Configuration settings
│   ├── requirements.txt       # Python dependencies
│   ├── utils/
│   │   ├── email_validator.py # Email validation logic
│   │   ├── csv_processor.py   # CSV processing logic
│   │   └── paystack.py        # Paystack integration
│   ├── routes/
│   │   ├── upload.py          # File upload routes
│   │   ├── payment.py         # Payment routes
│   │   └── jobs.py            # Job status routes
│   └── tests/
│       ├── test_csv_processing.py   # CSV processing tests
│       └── test_email_validation.py # Email validation tests
├── frontend/
│   ├── index.html             # Main HTML file
│   ├── styles.css             # Styling
│   └── script.js              # JavaScript functionality
├── .env.example               # Environment variables template
├── Dockerfile                 # Docker build file
├── docker-compose.yml         # Docker Compose configuration
├── netlify.toml               # Netlify deployment config
├── render.yaml                # Render deployment config
└── README.md                  # This file
```

## Getting Started

### Prerequisites

- Python 3.9+ installed
- Firebase project with Firestore and Storage enabled
- Paystack account with API keys
- ZeroBounce API key (optional)

### Installation

1. **Clone the repository**
   ```bash
   git clone <repository-url>
   cd email-list-cleaner
   ```

2. **Backend Setup**
   ```bash
   cd backend
   python -m venv venv
   source venv/bin/activate  # On Windows: venv\Scripts\activate
   pip install -r requirements.txt
   ```

3. **Environment Variables**
   - Create a `.env` file in the backend directory
   - Copy the contents from `.env.example` and fill in your credentials
   ```bash
   cp .env.example .env
   ```

4. **Frontend Setup**
   - Update the `API_BASE_URL` in `frontend/script.js` to point to your backend URL
   - Update the Paystack public key in `frontend/script.js`

### Running Locally

1. **Start the Backend**
   ```bash
   cd backend
   source venv/bin/activate
   python app.py
   ```
   The backend will run on `http://localhost:5000`

2. **Serve the Frontend**
   ```bash
   cd frontend
   python -m http.server 8000
   ```
   The frontend will be available at `http://localhost:8000`

## Deployment

### Backend

#### Option 1: Render (Recommended for Production)

1. **Create a new Web Service** on Render
2. **Connect your repository**
3. **Configure the service**:
   - **Build Command**: `pip install -r requirements.txt`
   - **Start Command**: `python app.py`
   - **Environment Variables**: Add all variables from `.env`
4. **Deploy**

#### Option 2: Docker (Recommended for Local Development)

1. **Build the Docker image**:
   ```bash
   docker build -t email-list-cleaner-backend .
   ```

2. **Run the Docker container**:
   ```bash
   docker run -p 5000:5000 --env-file backend/.env email-list-cleaner-backend
   ```

3. **Using Docker Compose**:
   ```bash
   docker-compose up
   ```

### Frontend (Netlify)

1. **Create a new Site** on Netlify
2. **Connect your repository**
3. **Configure the site**:
   - **Build Command**: `# No build command needed`
   - **Publish Directory**: `frontend`
4. **Deploy**
5. **Set up custom domain** (optional)
6. **Update API URL**: In `frontend/script.js`, update `API_BASE_URL` to point to your backend URL

### Paystack Webhook Setup

1. **Go to your Paystack Dashboard**
2. **Navigate to Settings > Webhooks**
3. **Add a new webhook** with your backend URL: `https://<your-backend-url>/payment/webhook`
4. **Copy the webhook secret** to your `.env` file

## Usage

1. **Upload CSV File**
   - Click or drag-and-drop your CSV file
   - The file must contain an "email" column
   - Max file size: 50MB
   - Max rows: 100,000

2. **Review and Pay**
   - Check the file details and price
   - Enter your email address
   - Click "Pay with Paystack"
   - Complete the payment process

3. **Track Progress**
   - Wait for the cleaning process to complete
   - View real-time progress (0-100%)

4. **Download Results**
   - Once completed, download the cleaned CSV file
   - Results include: total emails, valid emails, invalid emails

## API Endpoints

### POST /upload/csv
**Upload a CSV file**
- **Request**: `multipart/form-data` with `file` field
- **Response**: JSON with job ID, row count, and price

### POST /payment/initialize
**Initialize a payment**
- **Request**: JSON with `job_id` and `email`
- **Response**: JSON with payment URL and reference

### POST /payment/verify
**Verify a payment**
- **Request**: JSON with `reference`
- **Response**: JSON with payment status

### GET /jobs/<job_id>
**Get job status**
- **Response**: JSON with job details and progress

### POST /jobs/<job_id>/process
**Process a job**
- **Response**: JSON with processing status

### GET /jobs/<job_id>/download
**Get download URL**
- **Response**: JSON with cleaned CSV URL

## Security

- Max file size: 50MB
- Max rows: 100,000
- Temp files auto-delete after 1 hour
- CORS protection
- Rate limiting
- Input validation

## Testing

### Unit Tests
```bash
cd backend
pytest
```

### Manual Testing
- Use the sample CSV files in the `tests/` directory
- Test with various email formats
- Test with large files

## Troubleshooting

### Common Issues

1. **File upload fails**
   - Check file size (max 50MB)
   - Ensure CSV has an "email" column
   - Check file encoding (UTF-8 recommended)

2. **Payment fails**
   - Check Paystack API keys
   - Verify webhook URL is correct
   - Ensure backend is accessible from the internet

3. **Job processing fails**
   - Check Firebase credentials
   - Verify storage bucket permissions
   - Check ZeroBounce API key (if used)

## Support

For issues and questions, please open an issue in the repository.

## License

MIT License
