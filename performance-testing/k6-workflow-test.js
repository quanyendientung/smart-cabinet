import http from 'k6/http';
import { check, group, sleep } from 'k6';
import { Trend, Counter, Gauge } from 'k6/metrics';

// Custom metrics
const orderCreationDuration = new Trend('order_creation');
const dispenseDuration = new Trend('dispense_duration');
const enrollmentDuration = new Trend('enrollment_duration');
const syncDuration = new Trend('sync_duration');
const auditLogDuration = new Trend('audit_log');

const ordersCreated = new Counter('orders_created');
const dispensesCompleted = new Counter('dispenses_completed');
const enrollmentsCompleted = new Counter('enrollments_completed');
const syncOperations = new Counter('sync_operations');

const activeConnections = new Gauge('active_connections');

// Configuration
const BASE_URL = __ENV.BASE_URL || 'http://localhost:8000';
const API_BASE = `${BASE_URL}/api/v1`;

export const options = {
  scenarios: {
    // Workflow test - realistic user journeys
    workflows: {
      executor: 'per-vu-iterations',
      vus: 20,
      iterations: 100,
      maxDuration: '30m',
      tags: { test_type: 'workflow' },
    },
    
    // Concurrent users test
    concurrent: {
      executor: 'constant-vus',
      vus: 50,
      duration: '10m',
      tags: { test_type: 'concurrent' },
    },
  },
  
  thresholds: {
    'order_creation': ['p(95)<2000', 'p(99)<3000'],
    'dispense_duration': ['p(95)<1000', 'p(99)<2000'],
    'enrollment_duration': ['p(95)<3000', 'p(99)<5000'],
    'sync_duration': ['p(95)<500', 'p(99)<1000'],
    'audit_log': ['p(95)<300', 'p(99)<500'],
    'http_req_duration': ['p(95)<1000', 'p(99)<2000'],
    'http_req_failed': ['rate<0.02'],
  },
};

const testData = {
  users: [],
  devices: [],
  orders: [],
  patientIds: [],
};

// Setup
export function setup() {
  console.log('Setting up performance test data...');
  
  // Create test users
  const users = [];
  for (let i = 1; i <= 30; i++) {
    users.push({
      username: `nurse${i}`,
      password: 'NursePass123!',
      employeeCode: `NUR${String(i).padStart(4, '0')}`,
      email: `nurse${i}@hospital.local`,
      fullName: `Nurse Test ${i}`,
      role: 'nurse',
    });
  }
  
  // Register users
  for (const user of users) {
    http.post(`${API_BASE}/auth/register`, JSON.stringify({
      username: user.username,
      password: user.password,
      employee_code: user.employeeCode,
      email: user.email,
      full_name: user.fullName,
      role: user.role,
    }), {
      headers: { 'Content-Type': 'application/json' },
    });
  }
  
  // Login users to get tokens
  const tokens = users.map(user => {
    const res = http.post(`${API_BASE}/auth/login`,
      new URLSearchParams({ username: user.username, password: user.password }).toString(),
      { headers: { 'Content-Type': 'application/x-www-form-urlencoded' } }
    );
    return res.status === 200 ? res.json('access_token') : null;
  }).filter(Boolean);
  
  // Create test device
  const deviceRes = http.post(`${API_BASE}/devices`, JSON.stringify({
    device_name: 'PERF-TEST-CABINET-01',
    device_type: 'medication_cabinet',
    location: 'Test Ward A',
    bin_count: 20,
    max_weight_per_bin: 5000,
    status: 'active',
  }), {
    headers: { 
      'Content-Type': 'application/json',
      'Authorization': `Bearer ${tokens[0]}`,
    },
  });
  
  const device = deviceRes.status === 201 || deviceRes.status === 200 
    ? deviceRes.json() 
    : { id: 'test-device-1' };
  
  // Create test orders
  const orders = [];
  for (let i = 1; i <= 100; i++) {
    orders.push({
      orderNumber: `ORD-PERF-${String(i).padStart(6, '0')}`,
      patientId: `PAT${String(i % 50 + 1).padStart(5, '0')}`,
      drugCode: `MED${String(i % 20 + 1).padStart(4, '0')}`,
      drugName: `Medication ${i % 20 + 1}`,
      quantity: Math.floor(Math.random() * 10) + 1,
      controlledLevel: i % 5 === 0 ? 'schedule_2' : 'none',
    });
  }
  
  return {
    users: users.map((u, i) => ({ ...u, token: tokens[i] })),
    device: device,
    orders: orders,
    baseUrl: BASE_URL,
    apiBase: API_BASE,
  };
}

// Workflow 1: Order to Dispense
function workflowOrderToDispense(data) {
  const user = data.users[Math.floor(Math.random() * data.users.length)];
  const order = data.orders[Math.floor(Math.random() * data.orders.length)];
  
  group('Order to Dispense Workflow', () => {
    // 1. Login
    const loginRes = http.post(`${data.apiBase}/auth/login`,
      new URLSearchParams({ username: user.username, password: user.password }).toString(),
      { headers: { 'Content-Type': 'application/x-www-form-urlencoded' } }
    );
    
    check(loginRes, { 'login success': (r) => r.status === 200 });
    const token = loginRes.json('access_token');
    const headers = { 'Authorization': `Bearer ${token}`, 'Content-Type': 'application/json' };
    
    // 2. Create order
    const orderStart = Date.now();
    const createOrderRes = http.post(`${data.apiBase}/orders`, JSON.stringify({
      order_number: order.orderNumber,
      patient_id: order.patientId,
      drug_code: order.drugCode,
      drug_name: order.drugName,
      quantity_ordered: order.quantity,
      controlled_level: order.controlledLevel,
    }), { headers });
    
    orderCreationDuration.add(Date.now() - orderStart);
    check(createOrderRes, { 'order created': (r) => r.status === 201 || r.status === 200 });
    ordersCreated.add(1);
    
    if (createOrderRes.status === 201 || createOrderRes.status === 200) {
      const createdOrder = createOrderRes.json();
      
      // 3. Start dispense
      const dispenseStart = Date.now();
      const dispenseRes = http.post(`${data.apiBase}/dispense/start`, JSON.stringify({
        order_id: createdOrder.id,
        quantity: order.quantity,
      }), { headers });
      
      dispenseDuration.add(Date.now() - dispenseStart);
      check(dispenseRes, { 'dispense started': (r) => r.status === 200 || r.status === 201 });
      
      if (dispenseRes.status === 200 || dispenseRes.status === 201) {
        const dispenseEvent = dispenseRes.json();
        
        // 4. Complete dispense
        const completeRes = http.post(`${data.apiBase}/dispense/complete/${dispenseEvent.id}`, JSON.stringify({
          actual_quantity: order.quantity,
          notes: 'Performance test dispense',
        }), { headers });
        
        check(completeRes, { 'dispense completed': (r) => r.status === 200 });
        dispensesCompleted.add(1);
      }
    }
    
    // 5. Verify audit log
    const auditStart = Date.now();
    const auditRes = http.get(`${data.apiBase}/audit?order_id=${order.orderNumber}&limit=5`, { headers });
    auditLogDuration.add(Date.now() - auditStart);
    check(auditRes, { 'audit retrieved': (r) => r.status === 200 });
  });
}

// Workflow 2: Patient Enrollment
function workflowPatientEnrollment(data) {
  const user = data.users[Math.floor(Math.random() * data.users.length)];
  const patientId = `PAT${String(Math.floor(Math.random() * 100) + 1).padStart(5, '0')}`;
  
  group('Patient Enrollment Workflow', () => {
    // Login
    const loginRes = http.post(`${data.apiBase}/auth/login`,
      new URLSearchParams({ username: user.username, password: user.password }).toString(),
      { headers: { 'Content-Type': 'application/x-www-form-urlencoded' } }
    );
    
    const token = loginRes.json('access_token');
    const headers = { 'Authorization': `Bearer ${token}`, 'Content-Type': 'application/json' };
    
    // Enroll patient
    const enrollStart = Date.now();
    const enrollRes = http.post(`${data.apiBase}/patients/enroll`, JSON.stringify({
      patient_id: patientId,
      patient_name: `Test Patient ${patientId}`,
      date_of_birth: '1990-01-15',
      gender: 'M',
      device_id: data.device.id,
    }), { headers });
    
    enrollmentDuration.add(Date.now() - enrollStart);
    check(enrollRes, { 'patient enrolled': (r) => r.status === 201 || r.status === 200 });
    enrollmentsCompleted.add(1);
    
    sleep(Math.random() * 2 + 1);
  });
}

// Workflow 3: Device Sync
function workflowDeviceSync(data) {
  const user = data.users[Math.floor(Math.random() * data.users.length)];
  
  group('Device Sync Workflow', () => {
    // Login
    const loginRes = http.post(`${data.apiBase}/auth/login`,
      new URLSearchParams({ username: user.username, password: user.password }).toString(),
      { headers: { 'Content-Type': 'application/x-www-form-urlencoded' } }
    );
    
    const token = loginRes.json('access_token');
    const headers = { 'Authorization': `Bearer ${token}`, 'Content-Type': 'application/json' };
    
    // Sync device
    const syncStart = Date.now();
    const syncRes = http.post(`${data.apiBase}/sync/upload`, JSON.stringify({
      device_id: data.device.id,
      timestamp: new Date().toISOString(),
      events: [
        {
          event_type: 'weight_check',
          bin_id: 'BIN-01',
          expected_weight: 500,
          actual_weight: 495,
        },
      ],
    }), { headers });
    
    syncDuration.add(Date.now() - syncStart);
    check(syncRes, { 'sync completed': (r) => r.status === 200 });
    syncOperations.add(1);
    
    sleep(Math.random() + 0.5);
  });
}

// Main test function
export default function(data) {
  activeConnections.add(1);
  
  // Randomly select workflow
  const workflow = Math.floor(Math.random() * 3);
  
  switch (workflow) {
    case 0:
      workflowOrderToDispense(data);
      break;
    case 1:
      workflowPatientEnrollment(data);
      break;
    case 2:
      workflowDeviceSync(data);
      break;
  }
  
  activeConnections.add(-1);
  
  // Random think time
  sleep(Math.random() * 3 + 1);
}

// Summary handler
export function handleSummary(data) {
  return {
    'stdout': generateSummary(data),
    'workflow-results.json': JSON.stringify(data, null, 2),
  };
}

function generateSummary(data) {
  const duration = (data.state?.testRunDurationMs || 0) / 1000;
  
  let output = '\n' + '='.repeat(70) + '\n';
  output += '  SMART CABINET WORKFLOW PERFORMANCE RESULTS\n';
  output += '='.repeat(70) + '\n\n';
  
  output += `  Test Duration:       ${duration.toFixed(1)}s\n`;
  output += `  Total VUs:          ${data.state?.vusMax || 0}\n`;
  output += `  Iterations:         ${data.metrics?.iterations?.values?.count || 0}\n\n`;
  
  output += '  Workflow Metrics:\n';
  output += '-'.repeat(50) + '\n';
  
  const orderCreation = data.metrics.order_creation?.values || {};
  const dispenseDuration = data.metrics.dispense_duration?.values || {};
  const enrollment = data.metrics.enrollment_duration?.values || {};
  const sync = data.metrics.sync_duration?.values || {};
  
  output += `  Order Creation:     p95: ${orderCreation['p(95)']?.toFixed(0) || 0}ms, p99: ${orderCreation['p(99)']?.toFixed(0) || 0}ms\n`;
  output += `  Dispense Duration:  p95: ${dispenseDuration['p(95)']?.toFixed(0) || 0}ms, p99: ${dispenseDuration['p(99)']?.toFixed(0) || 0}ms\n`;
  output += `  Enrollment:         p95: ${enrollment['p(95)']?.toFixed(0) || 0}ms, p99: ${enrollment['p(99)']?.toFixed(0) || 0}ms\n`;
  output += `  Sync Duration:      p95: ${sync['p(95)']?.toFixed(0) || 0}ms, p99: ${sync['p(99)']?.toFixed(0) || 0}ms\n\n`;
  
  output += '  Counters:\n';
  output += '-'.repeat(50) + '\n';
  output += `  Orders Created:     ${data.metrics.orders_created?.values?.count || 0}\n`;
  output += `  Dispenses:          ${data.metrics.dispenses_completed?.values?.count || 0}\n`;
  output += `  Enrollments:        ${data.metrics.enrollments_completed?.values?.count || 0}\n`;
  output += `  Sync Operations:    ${data.metrics.sync_operations?.values?.count || 0}\n\n`;
  
  output += '='.repeat(70) + '\n';
  
  return output;
}
