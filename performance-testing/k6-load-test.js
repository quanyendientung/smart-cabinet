import http from 'k6/http';
import { check, sleep } from 'k6';
import { Rate, Trend } from 'k6/metrics';

// Custom metrics
const errorRate = new Rate('errors');
const loginDuration = new Trend('login_duration');
const apiLatency = new Trend('api_latency');

// Configuration
const BASE_URL = __ENV.BASE_URL || 'http://localhost:8000';
const API_BASE = `${BASE_URL}/api/v1`;

// Test configuration
export const options = {
  scenarios: {
    // Smoke test - validate basic functionality
    smoke: {
      executor: 'constant-vus',
      vus: 1,
      duration: '30s',
      tags: { test_type: 'smoke' },
    },
    
    // Load test - normal operating conditions
    load: {
      executor: 'ramping-vus',
      startVUs: 0,
      stages: [
        { duration: '2m', target: 50 },   // Ramp up
        { duration: '5m', target: 50 },  // Steady state
        { duration: '2m', target: 0 },   // Ramp down
      ],
      tags: { test_type: 'load' },
    },
    
    // Stress test - beyond normal capacity
    stress: {
      executor: 'ramping-vus',
      startVUs: 0,
      stages: [
        { duration: '2m', target: 100 },
        { duration: '5m', target: 100 },
        { duration: '2m', target: 200 },
        { duration: '5m', target: 200 },
        { duration: '2m', target: 0 },
      ],
      tags: { test_type: 'stress' },
    },
    
    // Soak test - extended duration under load
    soak: {
      executor: 'constant-vus',
      vus: 30,
      duration: '1h',
      tags: { test_type: 'soak' },
    },
    
    // Spike test - sudden increase in load
    spike: {
      executor: 'ramping-vus',
      startVUs: 0,
      stages: [
        { duration: '30s', target: 10 },
        { duration: '1m', target: 10 },
        { duration: '30s', target: 100 },  // Spike
        { duration: '1m', target: 100 },
        { duration: '30s', target: 10 },
        { duration: '1m', target: 10 },
        { duration: '30s', target: 0 },
      ],
      tags: { test_type: 'spike' },
    },
  },
  
  thresholds: {
    // HTTP-specific thresholds
    'http_req_duration': ['p(95)<500', 'p(99)<1000'],
    'http_req_failed': ['rate<0.01'],  // Less than 1% failures
    
    // Custom metric thresholds
    'api_latency': ['p(95)<300', 'p(99)<500'],
    'login_duration': ['p(95)<1000'],
    'errors': ['rate<0.05'],  // Less than 5% error rate
    
    // Checks
    'checks': ['rate>0.95'],  // 95% of checks should pass
  },
  
  tags: {
    api: 'smartcabinet',
  },
};

// Test setup
export function setup() {
  // Create test users
  const users = [];
  const numUsers = 100;
  
  for (let i = 1; i <= numUsers; i++) {
    users.push({
      username: `perfuser${i}`,
      password: 'TestPass123!',
      employeeCode: `EMP${String(i).padStart(5, '0')}`,
    });
  }
  
  // Register test users
  const registeredUsers = [];
  for (const user of users.slice(0, 50)) {  // Register first 50
    const res = http.post(`${API_BASE}/auth/register`, JSON.stringify({
      username: user.username,
      password: user.password,
      employee_code: user.employeeCode,
      email: `${user.username}@test.local`,
      full_name: `Test User ${user.username}`,
      role: 'nurse',
    }), {
      headers: { 'Content-Type': 'application/json' },
    });
    
    if (res.status === 200 || res.status === 201) {
      registeredUsers.push(user);
    }
  }
  
  console.log(`Registered ${registeredUsers.length} test users`);
  
  return {
    users: registeredUsers,
    baseUrl: BASE_URL,
    apiBase: API_BASE,
  };
}

// Default test function - API endpoints
export default function(data) {
  const user = data.users[Math.floor(Math.random() * data.users.length)];
  
  // Login
  const loginStart = Date.now();
  const loginRes = http.post(`${data.apiBase}/auth/login`, 
    new URLSearchParams({
      username: user.username,
      password: user.password,
    }).toString(),
    {
      headers: { 'Content-Type': 'application/x-www-form-urlencoded' },
    }
  );
  loginDuration.add(Date.now() - loginStart);
  
  check(loginRes, {
    'login status 200': (r) => r.status === 200,
    'login has token': (r) => r.json('access_token') !== undefined,
  });
  
  if (loginRes.status !== 200) {
    errorRate.add(1);
    return;
  }
  
  const token = loginRes.json('access_token');
  const headers = {
    'Authorization': `Bearer ${token}`,
    'Content-Type': 'application/json',
  };
  
  // Test various API endpoints
  const endpoints = [
    { method: 'GET', path: '/users/me' },
    { method: 'GET', path: '/devices' },
    { method: 'GET', path: '/orders?status=pending&limit=10' },
    { method: 'GET', path: '/orders/active' },
    { method: 'GET', path: '/audit?limit=20' },
    { method: 'GET', path: '/inventory' },
  ];
  
  // Random endpoint selection with weighted probability
  const weights = [0.2, 0.15, 0.25, 0.15, 0.15, 0.1];
  const rand = Math.random();
  let cumulative = 0;
  let selected = endpoints[0];
  
  for (let i = 0; i < weights.length; i++) {
    cumulative += weights[i];
    if (rand <= cumulative) {
      selected = endpoints[i];
      break;
    }
  }
  
  // Make request
  const apiStart = Date.now();
  const res = http.request(selected.method, `${data.apiBase}${selected.path}`, null, { headers });
  apiLatency.add(Date.now() - apiStart);
  
  check(res, {
    [`${selected.method} ${selected.path} status 200`]: (r) => r.status === 200,
    [`${selected.method} ${selected.path} has body`]: (r) => r.body.length > 0,
  });
  
  if (res.status !== 200) {
    errorRate.add(1);
  }
  
  sleep(Math.random() * 2 + 0.5);  // Random sleep 0.5-2.5s
}

// Handle test completion
export function handleSummary(data) {
  return {
    'stdout': textSummary(data, { indent: ' ', enableColors: true }),
    'summary.json': JSON.stringify(data, null, 2),
  };
}

function textSummary(data, opts) {
  const indent = opts.indent || '';
  const enableColors = opts.enableColors || false;
  
  let output = '\n' + indent + '='.repeat(60) + '\n';
  output += indent + '  SMART CABINET PERFORMANCE TEST RESULTS\n';
  output += indent + '='.repeat(60) + '\n\n';
  
  // Summary
  output += indent + 'Test Summary:\n';
  output += indent + '-'.repeat(40) + '\n';
  output += indent + `  Total Requests:     ${data.metrics.http_reqs?.values?.count || 0}\n`;
  output += indent + `  Failed Requests:    ${data.metrics.http_req_failed?.values?.passes || 0}\n`;
  output += indent + `  Duration:           ${(data.state.testRunDurationMs / 1000).toFixed(1)}s\n`;
  output += indent + `  VUs Max:            ${data.state?.vusMax || 0}\n\n`;
  
  // HTTP metrics
  output += indent + 'HTTP Performance:\n';
  output += indent + '-'.repeat(40) + '\n';
  const httpDuration = data.metrics.http_req_duration?.values || {};
  output += indent + `  Average:            ${httpDuration.avg?.toFixed(2) || 0}ms\n`;
  output += indent + `  P50:                ${httpDuration['p(50)']?.toFixed(2) || 0}ms\n`;
  output += indent + `  P95:                ${httpDuration['p(95)']?.toFixed(2) || 0}ms\n`;
  output += indent + `  P99:                ${httpDuration['p(99)']?.toFixed(2) || 0}ms\n`;
  output += indent + `  Max:                ${httpDuration.max?.toFixed(2) || 0}ms\n\n`;
  
  // Custom metrics
  const apiLatency = data.metrics.api_latency?.values || {};
  const loginDuration = data.metrics.login_duration?.values || {};
  
  output += indent + 'API Latency:\n';
  output += indent + '-'.repeat(40) + '\n';
  output += indent + `  P50:                ${apiLatency['p(50)']?.toFixed(2) || 0}ms\n`;
  output += indent + `  P95:                ${apiLatency['p(95)']?.toFixed(2) || 0}ms\n`;
  output += indent + `  P99:                ${apiLatency['p(99)']?.toFixed(2) || 0}ms\n\n`;
  
  output += indent + 'Login Duration:\n';
  output += indent + '-'.repeat(40) + '\n';
  output += indent + `  P95:                ${loginDuration['p(95)']?.toFixed(2) || 0}ms\n`;
  output += indent + `  P99:                ${loginDuration['p(99)']?.toFixed(2) || 0}ms\n\n`;
  
  // Checks
  const checks = data.metrics.checks?.values || {};
  output += indent + 'Check Pass Rate:\n';
  output += indent + '-'.repeat(40) + '\n';
  output += indent + `  Pass Rate:          ${((checks.passes || 0) / (checks.passes + checks.fails || 1) * 100).toFixed(2)}%\n`;
  output += indent + `  Total Checks:      ${(checks.passes || 0) + (checks.fails || 0)}\n\n`;
  
  output += indent + '='.repeat(60) + '\n';
  
  return output;
}
