# Smart Cabinet Performance Testing

Performance testing suite using k6 for load, stress, and spike testing.

## Overview

This directory contains k6-based performance tests for the Smart Cabinet API.

### Test Types

| Test | File | Description |
|------|------|-------------|
| **Load** | `k6-load-test.js` | Normal operating conditions (50 VUs) |
| **Stress** | `k6-stress-test.js` | Beyond normal capacity (100+ VUs) |
| **Spike** | `k6-spike-test.js` | Sudden traffic increases |
| **Workflow** | `k6-workflow-test.js` | Realistic user journeys |
| **WebSocket** | `k6-websocket-test.js` | Real-time connectivity |

## Quick Start

### Prerequisites

```bash
# Install k6
brew install k6          # macOS
choco install k6          # Windows
sudo apt install k6       # Linux

# Or use Docker
docker run -i grafana/k6 run - < test.js
```

### Run Tests

```bash
# Run all tests
./run-tests.sh all

# Run specific test
./run-tests.sh load
./run-tests.sh stress
./run-tests.sh spike

# Test against different environment
BASE_URL=http://production:8000 ./run-tests.sh load
```

## Test Scenarios

### Load Test
Simulates normal operating conditions:
- 50 concurrent virtual users
- 5-minute steady state
- Tests: login, orders, inventory, audit

### Stress Test
Pushes beyond normal capacity:
- 100 concurrent VUs
- Extended duration
- Tests database operations under load

### Spike Test
Sudden traffic increases:
- Multiple spike scenarios
- Quick recovery validation
- Tests system resilience

### Workflow Test
Realistic user journeys:
- Order to dispense flow
- Patient enrollment
- Device sync

## Configuration

### Environment Variables

```bash
BASE_URL=http://localhost:8000    # Target URL
K6_CLOUD_TOKEN=xxx               # Optional: k6 Cloud
DURATION_MULTIPLIER=1            # Test duration modifier
```

### Test Thresholds

| Metric | Threshold |
|--------|-----------|
| HTTP Duration P95 | < 500ms |
| HTTP Duration P99 | < 1000ms |
| Error Rate | < 1% |
| Login Duration P95 | < 1000ms |
| Order Creation P95 | < 2000ms |

## Results

Test results are saved to `results/` directory:
- JSON metrics for Grafana
- Human-readable summaries

### Sample Output

```
============================================================
  SMART CABINET PERFORMANCE TEST RESULTS
============================================================

Test Summary:
  Total Requests:     12,345
  Failed Requests:    12
  Duration:          300.5s
  VUs Max:          50

HTTP Performance:
  Average:           45.23ms
  P50:              32.15ms
  P95:              125.67ms
  P99:              234.89ms
  Max:              567.23ms

Check Pass Rate:
  Pass Rate:         99.9%
  Total Checks:      12,345

============================================================
```

## CI/CD Integration

Tests run automatically:
- Daily at 2 AM (schedule)
- On PR (smoke test)
- Manual trigger (all tests)

See `k6-ci.yml` for GitHub Actions configuration.

## Grafana Dashboard

Import `grafana-dashboard.json` for visualization:
- Request rate
- Response times
- Error rates
- System metrics

## Best Practices

1. **Run smoke test first** - Validate basic functionality
2. **Test in staging first** - Never load test production directly
3. **Monitor resources** - CPU, memory, database connections
4. **Review thresholds** - Adjust based on your SLAs
5. **Store results** - Track performance over time
