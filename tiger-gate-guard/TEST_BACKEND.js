// This is a simple test script you can run to verify the backend is working
// Save this as TEST_BACKEND.js in the tiger-gate-guard directory and run with: node TEST_BACKEND.js

const http = require('http');

// Change this to match whatever port your dev server is running on
const PORT = 5173; // Update this based on what npm run dev shows

function testLogin() {
  console.log(`Testing login endpoint on port ${PORT}...`);

  const postData = JSON.stringify({
    rangerId: 'NTRA-10437',
    password: 'password123'
  });

  const options = {
    hostname: 'localhost',
    port: PORT,
    path: '/api/auth/login',
    method: 'POST',
    headers: {
      'Content-Type': 'application/json',
      'Content-Length': Buffer.byteLength(postData)
    }
  };

  const req = http.request(options, (res) => {
    console.log(`Status Code: ${res.statusCode}`);

    let data = '';
    res.on('data', chunk => {
      data += chunk;
    });

    res.on('end', () => {
      try {
        const parsed = JSON.parse(data);
        console.log('Response:', JSON.stringify(parsed, null, 2));

        if (parsed.success) {
          console.log('✅ Login test PASSED');
        } else {
          console.log('❌ Login test FAILED - API returned success:false');
        }
      } catch (e) {
        console.log('❌ Login test FAILED - Invalid JSON response');
        console.log('Raw response:', data);
      }
    });
  });

  req.on('error', (e) => {
    console.log(`❌ Login test FAILED - Connection error: ${e.message}`);
  });

  req.write(postData);
  req.end();
}

testLogin();