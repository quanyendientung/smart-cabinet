import http from 'k6/http';
import { check, sleep } from 'k6';
import { Rate, Trend } from 'k6/metrics';

// Metrics
const errorRate = new Rate('spike_errors');
const recoveryDuration = new Trend('recovery_duration');

// Configuration
const BASE_URL = __ENV.BASE_URL || 'http://localhost:8000';
const API_BASE = `${BASE_URL}/api/v1`;

export const options = {
  scenarios: {
    // Spike test - sudden traffic spikes
    spike_test: {
      executor: 'ramping-vus',
      startVUs: 5,
      stages: [
        // Normal load
        { duration: '1m', target: 5 },
        
        // First spike - moderate
        { duration: '30s', target: 50 },
        { duration: '1m', target: 50 },
        
        // Drop back
        { duration: '30s', target: 5 },
        { duration: '1m', target: 5 },
        
        // Second spike - heavy
        { duration: '30s', target: 100 },
        { duration: '2m', target: 100 },
        
        // Recovery
        { duration: '30s', target: 5 },
        { duration: '2m', target: 5 },
        
        // Third spike - peak
        { duration: '30s', target: 150 },
        { duration: '1m', target: 150 },
        
        // Graceful shutdown
        { duration: '1m', target: 0 },
      ],
      tags: { test_type: 'spike' },
    },
  },
  
  thresholds: {
    'http_req_duration': ['p(95)<2000'],
    'http_req_failed': ['rate<0.05'],
    'spike_errors': ['rate<0.1'],
  },
};

// Setup
export function setup() {
  // Create test user
  const userRes = http.post(`${API_BASE}/auth/register`, JSON.stringify({
    username: 'spikeuser',
    password: 'SpikeTest123!',
    employee_code: 'SPIKE001',
    email: 'spike@test.local',
    full_name: 'Spike Test User',
    role: 'nurse',
  }), {
    headers: { 'Content-Type': 'application/json' },
  });
  
  // Login
  const loginRes = http.post(`${API_BASE}/auth/login`,
    new URLSearchParams({
      username: 'spikeuser',
      password: 'SpikeTest123!',
    }).toString(),
    { headers: { 'Content-Type': 'application/x-www-form-urlencoded' } }
  );
  
  const token = loginRes.json('access_token');
  
  return {
    token: token,
    baseUrl: BASE_URL,
    apiBase: API_BASE,
  };
}

// Spike test function
export default function(data) {
  const headers = {
    'Authorization': `Bearer ${data.token}`,
    'Content-Type': 'application/json',
  };
  
  const endpoints = [
    ['GET', '/users/me'],
    ['GET', '/devices'],
    ['GET', '/orders?status=pending&limit=20'],
    ['GET', '/inventory'],
    ['GET', '/audit?limit=50'],
    ['GET', '/orders/active'],
  ];
  
  const endpoint = endpoints[Math.floor(Math.random() * endpoints.length)];
  
  const res = http.request(endpoint[0], `${data.apiBase}${endpoint[1]}`, null, { headers });
  
  const success = check(res, {
    [`${endpoint[0]} ${endpoint[1]} success`]: (r) => r.status === 200,
    [`${endpoint[0]} ${endpoint[1]} response time`]: (r) => r.timings.duration < 2000,
  });
  
  if (!success) {
    errorRate.add(1);
  }
  
  // Random sleep
  sleep(Math.random() * 0.5 + 0.1);
}

// Summary
export function handleSummary(data) {
  return {
    'stdout': textSummary(data),
    'spike-results.json': JSON.stringify(data, null, 2),
  };
}

function textSummary(data) {
  let output = '\n' + '='.repeat(60) + '\n';
  output += '  SPIKE TEST RESULTS\n';
  output += '='.repeat(60) + '\n\n';
  
  const duration = (data.state?.testRunDurationMs || 0) / 1000;
  const maxVUs = data.state?.vusMax || 0;
  
  output += `  Duration:       ${duration.toFixed(0)}s\n`;
  output += `  Max VUs:       ${maxVUs}\n`;
  output += `  Peak Load:     ${maxVUs} concurrent users\n\n`;
  
  const httpReqs = data.metrics.http_reqs?.values || {};
  const httpFailed = data.metrics.http_req_failed?.values || {};
  
  output += '  HTTP Metrics:\n';
  output += '-'.repeat(40) + '\n';
  output += `  Total Requests: ${httpReqs.count || 0}\n`;
  output += `  Failed:        ${httpFailed.passes || 0}\n`;
  output += `  Failure Rate:  ${((httpFailed.passes || 0) / (httpReqs.count || 1) * 100).toFixed(2)}%\n\n`;
  
  const duration2 = data.metrics.http_req_duration?.values || {};
  output += '  Response Times:\n';
  output += '-'.repeat(40) + '\n';
  output += `  Average:       ${duration2.avg?.toFixed(2) || 0}ms\n`;
  output += `  P95:          ${duration2['p(95)']?.toFixed(2) || 0}ms\n`;
  output += `  P99:          ${duration2['p(99)']?.toFixed(2) || 0}ms\n`;
  output += `  Max:          ${duration2.max?.toFixed(2) || 0}ms\n\n`;
  
  output += '  Spike Summary:\n';
  output += '-'.repeat(40) + '\n';
  output += '  Test included 3 spikes:\n';
  output += '    - Moderate spike: 50 VUs\n';
  output += '    - Heavy spike: 100 VUs\n';
  output += '    - Peak spike: 150 VUs\n\n';
  
  output += '='.repeat(60) + '\n';
  
  return output;
}
