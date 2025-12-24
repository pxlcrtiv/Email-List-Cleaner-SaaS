// DOM Elements
const uploadArea = document.getElementById('uploadArea');
const fileInput = document.getElementById('fileInput');
const proceedBtn = document.getElementById('proceedBtn');
const fileInfo = document.getElementById('fileInfo');
const fileName = document.getElementById('fileName');
const fileRows = document.getElementById('fileRows');
const filePrice = document.getElementById('filePrice');
const paymentSection = document.getElementById('paymentSection');
const statusSection = document.getElementById('statusSection');
const paymentForm = document.getElementById('paymentForm');
const emailInput = document.getElementById('emailInput');
const payBtn = document.getElementById('payButton');
const jobId = document.getElementById('jobId');
const jobStatus = document.getElementById('jobStatus');
const progressBar = document.getElementById('progressBar');
const progressText = document.getElementById('progressText');
const downloadSection = document.getElementById('downloadSection');
const statTotal = document.getElementById('statTotal');
const statValid = document.getElementById('statValid');
const statInvalid = document.getElementById('statInvalid');
const statCleaned = document.getElementById('statCleaned');
const downloadLink = document.getElementById('downloadLink');
const restartBtn = document.getElementById('restartBtn');
const currencySelect = document.getElementById('currencySelect');
const basePriceEl = document.getElementById('basePrice');

// Get sections by class since they don't have IDs
const uploadSection = document.querySelector('.upload-section');

// Global Variables
let selectedFile = null;
let jobData = null;
let pollInterval = null;
let rowCount = 0;
let price = 0;
let selectedCurrency = 'USD';

// API Endpoint - Update this with your actual backend URL
const API_BASE_URL = 'http://localhost:5000';

// Initialize App
function init() {
    setupEventListeners();
    updateBasePrice();
    
    // Add focus mode toggle
    addFocusModeToggle();
    
    // Load user preferences from localStorage
    loadUserPreferences();
    
    // Update progress bar to show overall flow progress
    updateOverallProgress(0);
}

// Add focus mode toggle to the page
function addFocusModeToggle() {
    const toggleContainer = document.createElement('div');
    toggleContainer.innerHTML = `
        <div class="position-fixed bottom-3 end-3 z-50">
            <button id="focusModeToggle" class="btn btn-secondary btn-sm" title="Toggle Focus Mode">
                <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
                    <circle cx="12" cy="12" r="10"></circle>
                    <line x1="12" y1="8" x2="12" y2="12"></line>
                    <line x1="12" y1="16" x2="12.01" y2="16"></line>
                </svg>
                <span class="ms-2">Focus Mode</span>
            </button>
        </div>
    `;
    document.body.appendChild(toggleContainer);
    
    // Add event listener for focus mode toggle
    document.getElementById('focusModeToggle').addEventListener('click', toggleFocusMode);
}

// Toggle focus mode
function toggleFocusMode() {
    document.body.classList.toggle('focus-mode');
    
    // Save focus mode preference to localStorage
    const isFocusMode = document.body.classList.contains('focus-mode');
    localStorage.setItem('focusMode', isFocusMode);
}

// Load user preferences from localStorage
function loadUserPreferences() {
    // Load focus mode preference
    const focusMode = localStorage.getItem('focusMode');
    if (focusMode === 'true') {
        document.body.classList.add('focus-mode');
    }
    
    // Load currency preference
    const savedCurrency = localStorage.getItem('selectedCurrency');
    if (savedCurrency) {
        selectedCurrency = savedCurrency;
        currencySelect.value = selectedCurrency;
        updateBasePrice();
    }
    
    // Load email preference
    const savedEmail = localStorage.getItem('userEmail');
    if (savedEmail) {
        emailInput.value = savedEmail;
    }
}

// Save user preferences to localStorage
function saveUserPreferences() {
    localStorage.setItem('selectedCurrency', selectedCurrency);
    localStorage.setItem('userEmail', emailInput.value.trim());
}

// Update overall progress bar
function updateOverallProgress(step) {
    // Steps: 0 = upload, 1 = payment, 2 = status/download
    const progressPercentage = (step / 3) * 100;
    const progressBar = document.querySelector('.progress-bar-fill');
    if (progressBar) {
        progressBar.style.width = `${progressPercentage}%`;
    }
}

// Show current section and hide others
function showSection(sectionId) {
    // Hide all sections
    hideAllSections();
    
    // Remove active class from all sections
    document.querySelectorAll('.upload-section, .payment-section, .status-section').forEach(section => {
        section.classList.remove('active');
    });
    
    // Show target section and add active class
    const section = document.getElementById(sectionId);
    if (section) {
        section.classList.remove('d-none');
        section.classList.add('active');
    }
}

// Setup Event Listeners
function setupEventListeners() {
    // File Upload Handling
    fileInput.addEventListener('change', handleFileSelect);
    uploadArea.addEventListener('dragover', handleDragOver);
    uploadArea.addEventListener('dragleave', handleDragLeave);
    uploadArea.addEventListener('drop', handleDrop);
    
    // Currency Selection
    currencySelect.addEventListener('change', (e) => {
        selectedCurrency = e.target.value;
        updateBasePrice();
        if (rowCount > 0) {
            updatePrice();
        }
        // Save currency preference
        saveUserPreferences();
    });
    
    // Email input change - save preference
    emailInput.addEventListener('input', () => {
        saveUserPreferences();
    });
    
    // Navigation
    proceedBtn.addEventListener('click', showPaymentSection);
    paymentForm.addEventListener('submit', handlePaymentSubmit);
    downloadLink.addEventListener('click', handleDownload);
    restartBtn.addEventListener('click', restart);
}

// File Upload Handlers
function handleDragOver(e) {
    e.preventDefault();
    uploadArea.classList.add('dragover');
}

function handleDragLeave(e) {
    e.preventDefault();
    uploadArea.classList.remove('dragover');
}

function handleDrop(e) {
    e.preventDefault();
    uploadArea.classList.remove('dragover');
    
    if (e.dataTransfer.files.length > 0) {
        selectedFile = e.dataTransfer.files[0];
        processSelectedFile(selectedFile);
    }
}

function handleFileSelect(e) {
    if (e.target.files.length > 0) {
        selectedFile = e.target.files[0];
        processSelectedFile(selectedFile);
    }
}

async function processSelectedFile(file) {
    // Validate file type
    if (!file.name.toLowerCase().endsWith('.csv')) {
        alert('Please select a CSV file');
        return;
    }
    
    // Validate file size (max 50MB)
    if (file.size > 50 * 1024 * 1024) {
        alert('File size cannot exceed 50MB');
        return;
    }
    
    // Show file info and loading state
    fileName.textContent = file.name;
    fileRows.textContent = 'Calculating...';
    filePrice.textContent = 'Calculating...';
    uploadArea.classList.add('d-none');
    fileInfo.classList.remove('d-none');
    
    try {
        // Send file to backend for secure row counting and price calculation
        const formData = new FormData();
        formData.append('file', file);
        formData.append('currency', selectedCurrency);
        
        const response = await fetch(`${API_BASE_URL}/upload/calculate`, {
            method: 'POST',
            body: formData
        });
        
        const result = await response.json();
        
        if (result.status === 'success') {
            // Use backend-calculated values
            rowCount = result.data.row_count;
            price = result.data.price;
            
            // Update UI with backend-calculated values
            fileRows.textContent = rowCount.toLocaleString();
            filePrice.textContent = `${selectedCurrency} ${price.toFixed(2)}`;
        } else {
            alert(result.message || 'Failed to calculate price. Please try again.');
            // Reset UI
            fileInfo.classList.add('d-none');
            uploadArea.classList.remove('d-none');
        }
    } catch (error) {
        console.error('Error calculating price:', error);
        alert('An error occurred while calculating price. Please try again.');
        // Reset UI
        fileInfo.classList.add('d-none');
        uploadArea.classList.remove('d-none');
    }
}

// Update base price display based on selected currency
function updateBasePrice() {
    const basePriceUSD = 20;
    const currencyRates = {
        USD: 1.0,
        NGN: 750.0,
        EUR: 0.92,
        GBP: 0.78
    };
    
    const basePrice = basePriceUSD * currencyRates[selectedCurrency];
    basePriceEl.textContent = `${selectedCurrency} ${basePrice.toFixed(2)}`;
}

// Show Payment Section
function showPaymentSection() {
    showSection('paymentSection');
    
    // Update payment section with file details
    document.getElementById('paymentFilename').textContent = fileName.textContent;
    document.getElementById('paymentRows').textContent = fileRows.textContent;
    document.getElementById('paymentPrice').textContent = filePrice.textContent;
    document.getElementById('paymentCurrency').textContent = selectedCurrency;
    
    // Update overall progress to payment step
    updateOverallProgress(1);
}

// Handle Payment Submit
async function handlePaymentSubmit(e) {
    e.preventDefault();
    
    const email = emailInput.value.trim();
    
    // Validate email
    if (!email || !validateEmail(email)) {
        alert('Please enter a valid email address');
        return;
    }
    
    // Upload file and create job
    payBtn.disabled = true;
    payBtn.textContent = 'Processing...';
    
    try {
        // Create FormData with file, email, and currency
        const formData = new FormData();
        formData.append('file', selectedFile);
        formData.append('email', email);
        formData.append('currency', selectedCurrency);
        
        // Upload file to backend
        const response = await fetch(`${API_BASE_URL}/upload/csv`, {
            method: 'POST',
            body: formData
        });
        
        const result = await response.json();
        
        if (result.status === 'success') {
            jobData = result.data;
            jobId.textContent = jobData.job_id;
            
            // Initialize Paystack payment
            initializePaystack(jobData.job_id, email, jobData.price, jobData.currency);
        } else {
            alert(result.message || 'Failed to create job');
            payBtn.disabled = false;
            payBtn.textContent = 'Pay with Paystack';
        }
    } catch (error) {
        console.error('Error:', error);
        alert('Failed to create job. Please try again.');
        payBtn.disabled = false;
        payBtn.textContent = 'Pay with Paystack';
    }
}

// Initialize Paystack Payment
function initializePaystack(job_id, email, amount, currency) {
    // Check if Paystack is loaded
    if (typeof PaystackPop === 'undefined') {
        alert('Paystack SDK not loaded. Please refresh and try again.');
        payBtn.disabled = false;
        payBtn.textContent = 'Pay with Paystack';
        return;
    }
    
    const handler = PaystackPop.setup({
        key: 'pk_test_your_paystack_public_key', // Replace with your Paystack public key
        email: email,
        amount: amount * 100, // Convert to kobo/cents
        currency: currency,
        ref: `job_${job_id}_${Date.now()}`,
        metadata: {
            job_id: job_id,
            custom_fields: [
                {
                    display_name: "Job ID",
                    variable_name: "job_id",
                    value: job_id
                }
            ]
        },
        callback: function(response) {
            // Verify payment
            verifyPayment(response.reference);
        },
        onClose: function() {
            payBtn.disabled = false;
            payBtn.textContent = 'Pay with Paystack';
        }
    });
    
    handler.openIframe();
}

// Verify Payment
async function verifyPayment(reference) {
    try {
        const response = await fetch(`${API_BASE_URL}/payment/verify`, {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json'
            },
            body: JSON.stringify({ reference, job_id: jobData.job_id })
        });
        
        const result = await response.json();
        
        if (result.status === 'success') {
            // Show status section and start processing
            showStatusSection();
            await startJobProcessing(jobData.job_id);
            startPolling(jobData.job_id);
        } else {
            alert(result.message || 'Payment verification failed');
            payBtn.disabled = false;
            payBtn.textContent = 'Pay with Paystack';
        }
    } catch (error) {
        console.error('Error:', error);
        alert('Payment verification failed. Please try again.');
        payBtn.disabled = false;
        payBtn.textContent = 'Pay with Paystack';
    }
}

// Start Job Processing
async function startJobProcessing(job_id) {
    try {
        const response = await fetch(`${API_BASE_URL}/jobs/${job_id}/process`, {
            method: 'POST'
        });
        
        const result = await response.json();
        
        if (result.status !== 'success') {
            alert(result.message || 'Failed to start job processing');
        }
    } catch (error) {
        console.error('Error:', error);
        alert('Failed to start job processing. Please try again.');
    }
}

// Show Status Section
function showStatusSection() {
    showSection('statusSection');
    
    // Reset status
    jobStatus.textContent = 'Processing';
    jobStatus.className = 'badge bg-info';
    progressBar.style.width = '0%';
    progressText.textContent = '0%';
    downloadSection.classList.add('d-none');
    
    // Update overall progress to status/download step
    updateOverallProgress(2);
}

// Start Polling for Job Status
function startPolling(job_id) {
    // Clear any existing interval
    if (pollInterval) {
        clearInterval(pollInterval);
    }
    
    // Poll every 3 seconds
    pollInterval = setInterval(async () => {
        try {
            const response = await fetch(`${API_BASE_URL}/jobs/${job_id}`);
            const result = await response.json();
            
            if (result.status === 'success') {
                updateJobStatus(result.data);
                
                // Stop polling if job is completed or failed
                if (result.data.status === 'completed' || result.data.status === 'failed') {
                    clearInterval(pollInterval);
                }
            }
        } catch (error) {
            console.error('Error polling job status:', error);
        }
    }, 3000);
}

// Update Job Status
function updateJobStatus(data) {
    // Update job status
    const statusText = data.status.charAt(0).toUpperCase() + data.status.slice(1);
    jobStatus.textContent = statusText;
    
    // Update status badge class
    switch (data.status) {
        case 'completed':
            jobStatus.className = 'badge bg-success';
            break;
        case 'failed':
            jobStatus.className = 'badge bg-danger';
            break;
        case 'processing':
            jobStatus.className = 'badge bg-info';
            break;
        default:
            jobStatus.className = 'badge bg-warning';
    }
    
    // Update progress
    const progress = data.progress || 0;
    progressBar.style.width = `${progress}%`;
    progressText.textContent = `${progress}%`;
    
    // If job is completed, show results
    if (data.status === 'completed') {
        showJobResults(data);
    }
    
    // If job failed, show error
    if (data.status === 'failed') {
        alert(data.error || 'Job failed to process');
    }
}

// Show Job Results
function showJobResults(data) {
    // Update stats
    statTotal.textContent = data.stats.total.toLocaleString();
    statValid.textContent = data.stats.valid.toLocaleString();
    statInvalid.textContent = data.stats.invalid.toLocaleString();
    statCleaned.textContent = data.stats.cleaned.toLocaleString();
    
    // Store job data for download
    jobData = data;
    
    // Show download section
    downloadSection.classList.remove('d-none');
    
    // Update download link
    downloadLink.href = data.cleaned_url;
    downloadLink.target = '_blank';
}

// Handle Download
function handleDownload() {
    if (jobData && jobData.cleaned_url) {
        window.open(jobData.cleaned_url, '_blank');
    }
}

// Restart the process
function restart() {
    // Clear polling interval
    if (pollInterval) {
        clearInterval(pollInterval);
        pollInterval = null;
    }
    
    // Reset variables
    selectedFile = null;
    jobData = null;
    rowCount = 0;
    price = 0;
    
    // Reset form
    fileInput.value = '';
    
    // Reset UI
    showSection('uploadSection');
    fileInfo.classList.add('d-none');
    uploadArea.classList.remove('d-none');
    
    // Reset buttons
    payBtn.disabled = false;
    payBtn.textContent = 'Pay with Paystack';
    
    // Update overall progress to initial step
    updateOverallProgress(0);
    
    // Remove active class from all sections
    document.querySelectorAll('.upload-section, .payment-section, .status-section').forEach(section => {
        section.classList.remove('active');
    });
}

// Helper Functions
function hideAllSections() {
    // Hide all sections using class selectors
    document.querySelectorAll('.upload-section, .payment-section, .status-section').forEach(section => {
        section.classList.add('d-none');
    });
}

function validateEmail(email) {
    const re = /^[^\s@]+@[^\s@]+\.[^\s@]+$/;
    return re.test(email);
}

// Initialize the app
init();
