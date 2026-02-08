# Load Testing for CelestScope

This directory contains [Locust](https://locust.io/) load tests for the CelestScope API.

## Prerequisites

Create a test user or set credentials:
   ```bash
   export LOAD_TEST_USER_EMAIL="loadtest@example.com"
   export LOAD_TEST_USER_PASSWORD="your-password"
   ```

## Running Tests

### Quick Test (CLI)

```bash
cd tests/load
locust -f locustfile.py --headless -u 10 -r 2 --run-time 60s --host http://localhost:8000
```

- `-u 10`: 10 concurrent users
- `-r 2`: Spawn 2 users/second
- `--run-time 60s`: Run for 60 seconds

### Interactive Mode (Web UI)

```bash
cd tests/load
locust -f locustfile.py --host http://localhost:8000
# Open http://localhost:8089
```

### Against Production

```bash
export LOAD_TEST_API_URL="https://api.celestscope.com"
export LOAD_TEST_USER_EMAIL="your-test-user@example.com"
export LOAD_TEST_USER_PASSWORD="your-password"
cd tests/load
locust -f locustfile.py
```

## User Classes

| Class             | Weight | Description                    |
| ----------------- | ------ | ------------------------------ |
| MixedWorkloadUser | 5      | Realistic mixed usage patterns |
| SceneViewerUser   | 3      | Scene browsing and viewing     |
| MonitoringUser    | 2      | Monitoring CRUD operations     |
| NotificationUser  | 2      | Notification management        |
| HealthCheckUser   | 1      | Unauthenticated health checks  |

## Interpreting Results

Key metrics to watch:

- **p50, p95, p99 response times**: Target <200ms for p50, <500ms for p95
- **Requests/sec**: Baseline capacity
- **Failure rate**: Should be <1% under normal load
- **Response time distribution**: Look for outliers

## Monitoring During Tests

Check server metrics in Grafana during load tests:
- CPU/Memory usage
- Database connection pool
- Request latency histograms
