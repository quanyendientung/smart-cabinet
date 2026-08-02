import http from 'k6/http';
import { check, sleep } from 'k6';
import { Counter, Trend, Rate } from 'k6/metrics';

// Database stress test metrics
const dbQueryDuration = new Trend('db_query_duration');
const concurrentOpsDuration = new Trend('concurrent_ops_duration');
const transactionDuration = new Trend('transaction_duration');
const dbErrors = new Counter('db_errors');
const dbSuccess = new Counter('db_success');

// Configuration
const BASE_URL = __ENV.BASE_URL || 'http://localhost:8000';
const API_BASE = `${BASE_URL}/api/v1`;

export const options = {
  scenarios: {
    // Stress test - push beyond normal capacity
    stress: {
      executor: 'ramping-vus',
      startVUs: 0,
      stages: [
        // Ramp up
        { duration: '2m', target: 50 },
        // Sustained stress
        { duration: '5m', target: 50 },
        // Increase stress
        { duration: '2m', target: 100 },
        // Peak stress
        { duration: '5m', target: 100 },
        // Ramp down
        { duration: '2m', target: 0 },
      ],
      tags: { test_type: 'stress' },
    },
  },
  
  thresholds: {
    'db_query_duration': ['p(95)<500'],
    'concurrent_ops_duration': ['p(95)<1000'],
    'db_errors': ['count<100'],
    'http_req_duration': ['p(95)<1500'],
    'http_req_failed': ['rate<0.05'],
  },
};

// Test data
const testData = {
  orders: [],
  patients: [],
};

// Setup
export function setup() {
  const userRes = http.post(`${API_BASE}/auth/register`, JSON.stringify({
    username: 'stressuser',
    password: 'StressTest123!',
    employee_code: 'STRESS001',
    email: 'stress@test.local',
    full_name: 'Stress Test User',
    role: 'administrator',
  }), {
    headers: { 'Content-Type': 'application/json' },
  });
  
  const loginRes = http.post(`${API_BASE}/auth/login`,
    new URLSearchParams({
      username: 'stressuser',
      password: 'StressTest123!',
    }).toString(),
    { headers: { 'Content-Type': 'application/x-www-form-urlencoded' } }
  );
  
  const token = loginRes.json('access_token');
  const headers = { 'Authorization': `Bearer ${token}`, 'Content-Type': 'application/json' };
  
  // Create test orders
  const orders = [];
  for (let i = 1; i <= 200; i++) {
    orders.push({
      order_number: `STRESS-ORD-${String(i).padStart(6, '0')}`,
      patient_id: `STRESS-PAT-${String(i % 50 + 1).padStart(5, '0')}`,
      drug_code: `MED${String(i % 30 + 1).padStart(4, '0')}`,
      drug_name: `Medication ${i % 30 + 1}`,
      quantity_ordered: Math.floor(Math.random() * 10) + 1,
      controlled_level: i % 10 === 0 ? 'schedule_2' : 'none',
    });
  }
  
  return {
    token: token,
    headers: headers,
    orders: orders,
    baseUrl: BASE_URL,
    apiBase: API_BASE,
  };
}

// Concurrent database operations test
function testConcurrentOps(data) {
  // Create multiple orders concurrently
  const batchSize = 5;
  const startTime = Date.now();
  
  const requests = [];
  for (let i = 0; i < batchSize; i++) {
    const order = data.orders[Math.floor(Math.random() * data.orders.length)];
    
    const req = http.post(`${data.apiBase}/orders`, JSON.stringify(order), {
      headers: data.headers,
      tags: { name: 'create_order' },
    });
    
    requests.push(req);
  }
  
  concurrentOpsDuration.add(Date.now() - startTime);
  
  let successCount = 0;
  requests.forEach(res => {
    if (res.status === 201 || res.status === 200) {
      successCount++;
      dbSuccess.add(1);
    } else {
      dbErrors.add(1);
    }
  });
  
  return successCount;
}

// Database query heavy test
function testDatabaseQueries(data) {
  const queryTypes = [
    { method: 'GET', path: '/orders?status=pending&limit=100' },
    { method: 'GET', path: '/audit?limit=100' },
    { method: 'GET', path: '/inventory?limit=100' },
    { method: 'GET', path: '/devices' },
  ];
  
  const query = queryTypes[Math.floor(Math.random() * queryTypes.length)];
  const startTime = Date.now();
  
  const res = http.request(query.method, `${data.apiBase}${query.path}`, null, {
    headers: data.headers,
  });
  
  dbQueryDuration.add(Date.now() - startTime);
  
  return res.status === 200;
}

// Transaction test
function testTransaction(data) {
  const order = data.orders[Math.floor(Math.random() * data.orders.length)];
  const startTime = Date.now();
  
  // Create order
  const createRes = http.post(`${data.apiBase}/orders`, JSON.stringify(order), {
    headers: data.headers,
  });
  
  if (createRes.status !== 201 && createRes.status !== 200) {
    dbErrors.add(1);
    return false;
  }
  
  const createdOrder = createRes.json();
  
  // Start dispense
  const dispenseRes = http.post(`${data.apiBase}/dispense/start`, JSON.stringify({
    order_id: createdOrder.id,
    quantity: order.quantity_ordered,
  }), { headers: data.headers });
  
  if (dispenseRes.status !== 200 && dispenseRes.status !== 201) {
    dbErrors.add(1);
    return false;
  }
  
  const dispense = dispenseRes.json();
  
  // Complete dispense
  const completeRes = http.post(`${data.apiBase}/dispense/complete/${dispense.id}`, JSON.stringify({
    actual_quantity: order.quantity_ordered,
    notes: 'Stress test transaction',
  }), { headers: data.headers });
  
  transactionDuration.add(Date.now() - startTime);
  
  if (completeRes.status === 200) {
    dbSuccess.add(1);
    return true;
  }
  
  dbErrors.add(1);
  return false;
}

// Main test
export default function(data) {
  // Randomly select test type
  const testType = Math.random();
  
  if (testType < 0.4) {
    // 40% - Concurrent operations
    testConcurrentOps(data);
  } else if (testType < 0.7) {
    // 30% - Database queries
    testDatabaseQueries(data);
  } else {
    // 30% - Transactions
    testTransaction(data);
  }
  
  sleep(Math.random() * 0.5 + 0.1);
}

// Summary
export function handleSummary(data) {
  return {
    'stdout': generateStressSummary(data),
    'stress-results.json': JSON.stringify(data, null, 2),
  };
}

function generateStressSummary(data) {
  let output = '\n' + '='.repeat(70) + '\n';
  output += '  DATABASE STRESS TEST RESULTS\n';
  output += '='.repeat(70) + '\n\n';
  
  const duration = (data.state?.testRunDurationMs || 0) / 1000;
  
  output += `  Duration:       ${duration.toFixed(0)}s (${(duration/60).toFixed(1)}m)\n`;
  output += `  Max VUs:       ${data.state?.vusMax || 0}\n`;
  output += `  Total VUs:    ${data.state?.vus || 0}\n\n`;
  
  // Database metrics
  const dbQuery = data.metrics.db_query_duration?.values || {};
  const concurrentOps = data.metrics.concurrent_ops_duration?.values || {};
  const transaction = data.metrics.transaction_duration?.values || {};
  
  output += '  Database Performance:\n';
  output += '-'.repeat(50) + '\n';
  
  output += '\n  Query Duration (p95):\n';
  output += `    p50: ${dbQuery['p(50)']?.toFixed(2) || 0}ms\n`;
  output += `    p95: ${dbQuery['p(95)']?.toFixed(2) || 0}ms\n`;
  output += `    p99: ${dbQuery['p(99)']?.toFixed(2) || 0}ms\n`;
  
  output += '\n  Concurrent Ops (5 parallel):\n';
  output += `    p50: ${concurrentOps['p(50)']?.toFixed(2) || 0}ms\n`;
  output += `    p95: ${concurrentOps['p(95)']?.toFixed(2) || 0}ms\n`;
  output += `    p99: ${concurrentOps['p(99)']?.toFixed(2) || 0}ms\n`;
  
  output += '\n  Transaction Duration:\n';
  output += `    p50: ${transaction['p(50)']?.toFixed(2) || 0}ms\n`;
  output += `    p95: ${transaction['p(95)']?.toFixed(2) || 0}ms\n`;
  output += `    p99: ${transaction['p(99)']?.toFixed(2) || 0}ms\n\n`;
  
  // Success/Error counts
  const success = data.metrics.db_success?.values?.count || 0;
  const errors = data.metrics.db_errors?.values?.count || 0;
  const total = success + errors;
  
  output += '  Database Operations:\n';
  output += '-'.repeat(50) + '\n';
  output += `  Successful:     ${success}\n`;
  output += `  Errors:        ${errors}\n`;
  output += `  Success Rate:  ${total > 0 ? ((success / total) * 100).toFixed(2) : 100}%\n\n`;
  
  // HTTP metrics
  const httpDuration = data.metrics.http_req_duration?.values || {};
  output += '  HTTP Performance:\n';
  output += '-'.repeat(50) + '\n';
  output += `  Average:       ${httpDuration.avg?.toFixed(2) || 0}ms\n`;
  output += `  P95:          ${httpDuration['p(95)']?.toFixed(2) || 0}ms\n`;
  output += `  P99:          ${httpDuration['p(99)']?.toFixed(2) || 0}ms\n\n`;
  
  // Stress test phases
  output += '  Stress Test Phases:\n';
  output += '-'.repeat(50) + '\n';
  output += '  1. Ramp up: 0 → 50 VUs (2m)\n';
  output += '  2. Sustained: 50 VUs (5m)\n';
  output += '  3. Increase: 50 → 100 VUs (2m)\n';
  output += '  4. Peak stress: 100 VUs (5m)\n';
  output += '  5. Ramp down: 100 → 0 VUs (2m)\n\n';
  
  output += '='.repeat(70) + '\n';
  
  return output;
}
