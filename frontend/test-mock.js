// Mock API for testing the frontend
// This script mocks the backend API responses to test the frontend flow

// Override the API_BASE_URL to use our mock server
const API_BASE_URL = 'http://localhost:5000';

// Mock Fetch API
const originalFetch = window.fetch;

window.fetch = async (url, options) => {
    console.log('Mock fetch called:', url);
    
    // Mock the upload/calculate endpoint
    if (url === `${API_BASE_URL}/upload/calculate`) {
        return new Response(JSON.stringify({
            status: 'success',
            data: {
                row_count: 1000,
                price: 20.00
            }
        }), { status: 200, headers: { 'Content-Type': 'application/json' } });
    }
    
    // Mock the upload/csv endpoint
    if (url === `${API_BASE_URL}/upload/csv`) {
        return new Response(JSON.stringify({
            status: 'success',
            data: {
                job_id: 'test-job-123',
                price: 20.00
            }
        }), { status: 200, headers: { 'Content-Type': 'application/json' } });
    }
    
    // Mock the payment/verify endpoint
    if (url === `${API_BASE_URL}/payment/verify`) {
        return new Response(JSON.stringify({
            status: 'success',
            data: {
                verified: true
            }
        }), { status: 200, headers: { 'Content-Type': 'application/json' } });
    }
    
    // Mock the jobs/:job_id/process endpoint
    if (url.includes('/jobs/') && url.includes('/process')) {
        return new Response(JSON.stringify({
            status: 'success'
        }), { status: 200, headers: { 'Content-Type': 'application/json' } });
    }
    
    // Mock the jobs/:job_id endpoint
    if (url.includes('/jobs/')) {
        // Simulate job status progression
        const jobStatus = sessionStorage.getItem('jobStatus') || 'processing';
        let progress = parseInt(sessionStorage.getItem('jobProgress') || '0');
        
        // Update progress
        if (jobStatus === 'processing') {
            progress += 20;
            if (progress >= 100) {
                sessionStorage.setItem('jobStatus', 'completed');
            }
            sessionStorage.setItem('jobProgress', progress.toString());
        }
        
        // Return mock job data
        return new Response(JSON.stringify({
            status: 'success',
            data: {
                status: jobStatus === 'completed' ? 'completed' : 'processing',
                progress: progress,
                stats: {
                    total: 1000,
                    valid: 850,
                    invalid: 150,
                    cleaned: 850
                },
                cleaned_url: 'https://example.com/cleaned.csv'
            }
        }), { status: 200, headers: { 'Content-Type': 'application/json' } });
    }
    
    // Fallback to original fetch if no mock matches
    return originalFetch(url, options);
};

// Mock PaystackPop for testing
window.PaystackPop = {
    setup: (options) => {
        console.log('Mock Paystack setup called');
        return {
            openIframe: () => {
                console.log('Mock Paystack iframe opened');
                // Simulate successful payment after 1 second
                setTimeout(() => {
                    options.callback({
                        reference: 'test-reference-123'
                    });
                }, 1000);
            }
        };
    }
};

console.log('Mock API initialized');
