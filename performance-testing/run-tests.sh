#!/bin/bash
# K6 Performance Test Runner
# Executes all performance tests with proper configuration

set -e

# Colors
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m'

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
TEST_DIR="$SCRIPT_DIR"
RESULTS_DIR="$TEST_DIR/results"

# Configuration
BASE_URL="${BASE_URL:-http://localhost:8000}"
DURATION_MULTIPLIER="${DURATION_MULTIPLIER:-1}"
SCENARIO="${SCENARIO:-all}"

# Create results directory
mkdir -p "$RESULTS_DIR"

log_info() { echo -e "${GREEN}[INFO]${NC} $*"; }
log_warn() { echo -e "${YELLOW}[WARN]${NC} $*"; }
log_error() { echo -e "${RED}[ERROR]${NC} $*"; }

usage() {
    echo ""
    echo "Smart Cabinet Performance Test Runner"
    echo ""
    echo "Usage: $0 [OPTIONS] [TEST_TYPE]"
    echo ""
    echo "Test Types:"
    echo "  all           Run all tests (default)"
    echo "  load          Load test - normal operating conditions"
    echo "  stress        Stress test - beyond normal capacity"
    echo "  spike         Spike test - sudden load increases"
    echo "  workflow      Workflow test - realistic user journeys"
    echo "  websocket     WebSocket connectivity test"
    echo "  smoke         Quick smoke test"
    echo ""
    echo "Options:"
    echo "  -u, --url URL        Base URL (default: http://localhost:8000)"
    echo "  -d, --duration D     Duration multiplier (default: 1)"
    echo "  -o, --output DIR     Output directory (default: ./results)"
    echo "  -v, --verbose        Verbose output"
    echo "  -h, --help           Show this help"
    echo ""
    echo "Examples:"
    echo "  $0 all                    # Run all tests"
    echo "  $0 load                   # Run only load test"
    echo "  $0 -u http://prod:8000 load  # Test production"
    echo "  $0 -d 0.1 all            # Quick run (10% duration)"
    echo ""
}

# Parse arguments
while [[ $# -gt 0 ]]; do
    case $1 in
        -u|--url)
            BASE_URL="$2"
            shift 2
            ;;
        -d|--duration)
            DURATION_MULTIPLIER="$2"
            shift 2
            ;;
        -o|--output)
            RESULTS_DIR="$2"
            shift 2
            ;;
        -v|--verbose)
            VERBOSE="-v"
            shift
            ;;
        -h|--help)
            usage
            exit 0
            ;;
        smoke|load|stress|spike|workflow|websocket|all)
            SCENARIO="$1"
            shift
            ;;
        *)
            log_error "Unknown option: $1"
            usage
            exit 1
            ;;
    esac
done

log_info "Smart Cabinet Performance Test Runner"
log_info "=================================="
log_info "Base URL:     $BASE_URL"
log_info "Duration:      ${DURATION_MULTIPLIER}x"
log_info "Results Dir:   $RESULTS_DIR"
log_info "Scenario:      $SCENARIO"
echo ""

# Check if k6 is installed
if ! command -v k6 &> /dev/null; then
    log_error "k6 is not installed"
    echo ""
    echo "Install k6:"
    echo "  macOS:    brew install k6"
    echo "  Linux:    sudo gpg -k"
    echo "           sudo gpg --no-default-keyring --keyring /usr/share/keyrings/k6-archive-keyring.gpg --keyserver hkp://keyserver.ubuntu.com:80 --recv-keys C5AD17C747E3415A3642D57D77C6C491D556AC69"
    echo "           echo 'deb [signed-by=/usr/share/keyrings/k6-archive-keyring.gpg] https://dl.k6.io/deb stable main' | sudo tee /etc/apt/sources.list.d/k6.list"
    echo "           sudo apt-get update && sudo apt-get install k6"
    echo "  Windows:  winget install k6"
    exit 1
fi

# Check if backend is reachable
log_info "Checking backend availability..."
if ! curl -s -f "$BASE_URL/health" > /dev/null 2>&1; then
    log_warn "Backend not reachable at $BASE_URL"
    log_warn "Tests may fail. Start backend first: docker compose up -d backend"
fi

# Run tests based on scenario
run_test() {
    local test_name=$1
    local test_file=$2
    local test_options=$3
    
    log_info "Running $test_name..."
    local start_time=$(date +%s)
    local output_file="$RESULTS_DIR/${test_name,,}-$(date +%Y%m%d_%H%M%S).json"
    
    if k6 run $VERBOSE \
        --env BASE_URL="$BASE_URL" \
        --out json="$output_file" \
        $test_options \
        "$TEST_DIR/$test_file"; then
        log_info "$test_name completed successfully"
    else
        log_error "$test_name failed"
    fi
    
    local end_time=$(date +%s)
    local duration=$((end_time - start_time))
    log_info "$test_name duration: ${duration}s"
    echo ""
}

# Smoke test (quick validation)
run_smoke() {
    log_info "Running Smoke Test..."
    local start=$(date +%s)
    
    k6 run $VERBOSE \
        --env BASE_URL="$BASE_URL" \
        --out json="$RESULTS_DIR/smoke-$(date +%Y%m%d_%H%M%S).json" \
        --duration 30s \
        --vus 1 \
        "$TEST_DIR/k6-load-test.js"
    
    local end=$(date +%s)
    log_info "Smoke test completed in $((end - start))s"
}

# Load test
run_load() {
    log_info "Running Load Test..."
    log_info "Simulates normal operating conditions (50 VUs)"
    local start=$(date +%s)
    
    k6 run $VERBOSE \
        --env BASE_URL="$BASE_URL" \
        --out json="$RESULTS_DIR/load-$(date +%Y%m%d_%H%M%S).json" \
        --config <(cat "$TEST_DIR/k6-load-test.js" | sed "s/duration: '30s'/duration: '${DURATION}s'/g") \
        "$TEST_DIR/k6-load-test.js" \
        --tag "test_type=load"
    
    local end=$(date +%s)
    log_info "Load test completed in $((end - start))s"
}

# Workflow test
run_workflow() {
    log_info "Running Workflow Test..."
    log_info "Tests realistic user journeys"
    local start=$(date +%s)
    
    k6 run $VERBOSE \
        --env BASE_URL="$BASE_URL" \
        --out json="$RESULTS_DIR/workflow-$(date +%Y%m%d_%H%M%S).json" \
        "$TEST_DIR/k6-workflow-test.js"
    
    local end=$(date +%s)
    log_info "Workflow test completed in $((end - start))s"
}

# Spike test
run_spike() {
    log_info "Running Spike Test..."
    log_info "Tests sudden traffic increases"
    local start=$(date +%s)
    
    k6 run $VERBOSE \
        --env BASE_URL="$BASE_URL" \
        --out json="$RESULTS_DIR/spike-$(date +%Y%m%d_%H%M%S).json" \
        "$TEST_DIR/k6-spike-test.js"
    
    local end=$(date +%s)
    log_info "Spike test completed in $((end - start))s"
}

# Stress test
run_stress() {
    log_info "Running Stress Test..."
    log_info "Tests beyond normal capacity (100+ VUs)"
    local start=$(date +%s)
    
    k6 run $VERBOSE \
        --env BASE_URL="$BASE_URL" \
        --out json="$RESULTS_DIR/stress-$(date +%Y%m%d_%H%M%S).json" \
        "$TEST_DIR/k6-stress-test.js"
    
    local end=$(date +%s)
    log_info "Stress test completed in $((end - start))s"
}

# WebSocket test
run_websocket() {
    log_info "Running WebSocket Test..."
    log_info "Tests real-time connectivity"
    local start=$(date +%s)
    
    k6 run $VERBOSE \
        --env BASE_URL="$BASE_URL" \
        --out json="$RESULTS_DIR/websocket-$(date +%Y%m%d_%H%M%S).json" \
        "$TEST_DIR/k6-websocket-test.js"
    
    local end=$(date +%s)
    log_info "WebSocket test completed in $((end - start))s"
}

# Summary report
generate_summary() {
    log_info "Generating Test Summary..."
    
    echo ""
    echo "============================================"
    echo "  PERFORMANCE TEST SUMMARY"
    echo "============================================"
    echo ""
    echo "Results saved to: $RESULTS_DIR"
    echo ""
    
    # Find latest results
    local latest_load=$(ls -t "$RESULTS_DIR"/load-*.json 2>/dev/null | head -1)
    local latest_stress=$(ls -t "$RESULTS_DIR"/stress-*.json 2>/dev/null | head -1)
    local latest_spike=$(ls -t "$RESULTS_DIR"/spike-*.json 2>/dev/null | head -1)
    
    if [ -n "$latest_load" ]; then
        echo "Load Test: $latest_load"
        jq -r '.metrics.http_req_duration.values | "  Avg: \(.avg | . * 1000 | floor)ms, P95: \(."p(95)" | . * 1000 | floor)ms, P99: \(."p(99)" | . * 1000 | floor)ms"' "$latest_load" 2>/dev/null || true
    fi
    
    if [ -n "$latest_stress" ]; then
        echo "Stress Test: $latest_stress"
        jq -r '.metrics.http_req_duration.values | "  Avg: \(.avg | . * 1000 | floor)ms, P95: \(."p(95)" | . * 1000 | floor)ms, P99: \(."p(99)" | . * 1000 | floor)ms"' "$latest_stress" 2>/dev/null || true
    fi
    
    if [ -n "$latest_spike" ]; then
        echo "Spike Test: $latest_spike"
        jq -r '.metrics.http_req_duration.values | "  Avg: \(.avg | . * 1000 | floor)ms, P95: \(."p(95)" | . * 1000 | floor)ms, P99: \(."p(99)" | . * 1000 | floor)ms"' "$latest_spike" 2>/dev/null || true
    fi
    
    echo ""
    echo "============================================"
}

# Main execution
case $SCENARIO in
    all)
        log_info "Running all tests..."
        run_smoke
        run_load
        run_workflow
        run_spike
        run_stress
        run_websocket
        generate_summary
        ;;
    smoke)
        run_smoke
        ;;
    load)
        run_load
        ;;
    workflow)
        run_workflow
        ;;
    spike)
        run_spike
        ;;
    stress)
        run_stress
        ;;
    websocket)
        run_websocket
        ;;
esac

log_info "Performance testing complete!"
