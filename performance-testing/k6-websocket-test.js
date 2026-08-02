import ws from 'k6/ws';
import { check, sleep } from 'k6';
import { Counter, Trend, Gauge } from 'k6/metrics';

// WebSocket metrics
const wsConnectDuration = new Trend('ws_connect_duration');
const wsMessageLatency = new Trend('ws_message_latency');
const wsMessageCount = new Counter('ws_messages_sent');
const wsErrors = new Counter('ws_errors');
const activeWebSockets = new Gauge('active_ws_connections');

// Configuration
const BASE_URL = __ENV.BASE_URL || 'http://localhost:8000';
const WS_URL = BASE_URL.replace('http', 'ws') + '/ws';

// Test options
export const options = {
  scenarios: {
    // WebSocket connectivity test
    ws_connect: {
      executor: 'ramping-vus',
      startVUs: 0,
      stages: [
        { duration: '30s', target: 10 },
        { duration: '1m', target: 10 },
        { duration: '30s', target: 25 },
        { duration: '1m', target: 25 },
        { duration: '30s', target: 0 },
      ],
      tags: { test_type: 'websocket' },
    },
    
    // Message throughput test
    ws_throughput: {
      executor: 'constant-vus',
      vus: 20,
      duration: '5m',
      tags: { test_type: 'throughput' },
    },
  },
  
  thresholds: {
    'ws_connect_duration': ['p(95)<500', 'p(99)<1000'],
    'ws_message_latency': ['p(95)<200', 'p(99)<500'],
    'ws_errors': ['count<10'],
    'ws_message_sent': ['count>100'],
  },
};

// WebSocket test configuration
const CONFIG = {
  // Message types to test
  messageTypes: [
    'ping',
    'subscribe_orders',
    'subscribe_device',
    'subscribe_audit',
  ],
  
  // Subscribe to resources
  subscriptions: [
    'orders',
    'device_events',
    'audit_events',
    'inventory_updates',
  ],
};

// Single WebSocket connection test
function testWebSocketConnection(url, userIndex, duration = '60s') {
  const startTime = Date.now();
  let messageCount = 0;
  let errorCount = 0;
  
  return new Promise((resolve) => {
    ws.connect(url, {}, function(socket) {
      wsConnectDuration.add(Date.now() - startTime);
      activeWebSockets.add(1);
      
      socket.on('open', function() {
        // Send initial authentication
        socket.send(JSON.stringify({
          type: 'auth',
          token: __ENV.TEST_TOKEN || 'test-token',
        }));
        
        // Subscribe to channels
        CONFIG.subscriptions.forEach(sub => {
          socket.send(JSON.stringify({
            type: 'subscribe',
            channel: sub,
          }));
        });
        
        // Send periodic messages
        const interval = setInterval(() => {
          const msgType = CONFIG.messageTypes[Math.floor(Math.random() * CONFIG.messageTypes.length)];
          const msgStart = Date.now();
          
          socket.send(JSON.stringify({
            type: msgType,
            timestamp: new Date().toISOString(),
            client_id: `k6-${userIndex}`,
          }));
          
          wsMessageCount.add(1);
          messageCount++;
        }, 1000);  // Send message every second
      });
      
      socket.on('message', function(msg) {
        wsMessageLatency.add(Date.now() - startTime);
        
        // Parse message and check
        try {
          const data = JSON.parse(msg);
          check(data, {
            'valid message format': (m) => m.type !== undefined,
          });
        } catch (e) {
          errorCount++;
          wsErrors.add(1);
        }
      });
      
      socket.on('error', function(e) {
        console.error('WebSocket error:', e);
        wsErrors.add(1);
        errorCount++;
      });
      
      socket.on('close', function() {
        clearInterval(interval);
        activeWebSockets.add(-1);
        resolve({ messageCount, errorCount });
      });
    });
  });
}

// Main WebSocket test
export default function(data) {
  const url = `${WS_URL}?token=${__ENV.TEST_TOKEN || 'test'}`;
  const vuId = __VU;
  
  // Run WebSocket connection test
  testWebSocketConnection(url, vuId);
  
  // Random sleep
  sleep(Math.random() * 2 + 1);
}

// WebSocket stress test - many connections
export function handleTest() {
  return function() {
    const vuId = __VU;
    const numConnections = Math.floor(Math.random() * 3) + 1;
    
    const connections = [];
    for (let i = 0; i < numConnections; i++) {
      connections.push(testWebSocketConnection(WS_URL, `${vuId}-${i}`));
    }
    
    Promise.all(connections);
    sleep(Math.random() * 3);
  };
}

// Summary
export function handleSummary(data) {
  const wsMetrics = data.metrics || {};
  
  let output = '\n' + '='.repeat(60) + '\n';
  output += '  WEBSOCKET PERFORMANCE RESULTS\n';
  output += '='.repeat(60) + '\n\n';
  
  output += `  Active Connections:    ${wsMetrics.active_ws_connections?.values?.value || 0}\n`;
  output += `  Messages Sent:        ${wsMetrics.ws_messages_sent?.values?.count || 0}\n`;
  output += `  Errors:              ${wsMetrics.ws_errors?.values?.count || 0}\n\n`;
  
  const connectDuration = wsMetrics.ws_connect_duration?.values || {};
  output += '  Connection Duration:\n';
  output += `    P95: ${connectDuration['p(95)']?.toFixed(2) || 0}ms\n`;
  output += `    P99: ${connectDuration['p(99)']?.toFixed(2) || 0}ms\n\n`;
  
  const msgLatency = wsMetrics.ws_message_latency?.values || {};
  output += '  Message Latency:\n';
  output += `    P95: ${msgLatency['p(95)']?.toFixed(2) || 0}ms\n`;
  output += `    P99: ${msgLatency['p(99)']?.toFixed(2) || 0}ms\n\n`;
  
  output += '='.repeat(60) + '\n';
  
  return {
    'stdout': output,
    'ws-results.json': JSON.stringify(data, null, 2),
  };
}
