"""Load test configuration for CelestScope API."""

import os

# API Base URL - default to local development
API_BASE_URL = os.environ.get("LOAD_TEST_API_URL", "http://localhost:8000")

# Test user credentials - should be created before running load tests
TEST_USER_EMAIL = os.environ.get("LOAD_TEST_USER_EMAIL", "loadtest@celestscope.com")
TEST_USER_PASSWORD = os.environ.get("LOAD_TEST_USER_PASSWORD", "abc12345")

# API version prefix
API_V1 = "/api/v1"

# HTTP status codes
HTTP_OK = 200
