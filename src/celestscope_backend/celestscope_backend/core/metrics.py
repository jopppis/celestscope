"""Prometheus metrics definitions and utilities.

This module defines all Prometheus metrics used across the CelestScope backend,
providing a centralized location for metric definitions and helper functions.
"""

from prometheus_client import Counter, Gauge, Histogram, Info

from celestscope_backend import __version__
from celestscope_backend.core.config import settings

# Application Info
APP_INFO = Info("application", "Application information")
APP_INFO.info({"env": settings.ENVIRONMENT, "version": str(__version__)})

# HTTP Request Metrics
HTTP_REQUESTS_TOTAL = Counter(
    "http_requests_total",
    "Total number of HTTP requests",
    ["method", "path", "status"],
)

HTTP_REQUEST_DURATION_SECONDS = Histogram(
    "http_request_duration_seconds",
    "HTTP request duration in seconds",
    ["method", "path"],
    buckets=(0.005, 0.01, 0.025, 0.05, 0.1, 0.25, 0.5, 1.0, 2.5, 5.0, 10.0),
)

HTTP_REQUESTS_IN_PROGRESS = Gauge(
    "http_requests_in_progress",
    "Number of HTTP requests currently being processed",
    ["method", "path"],
)

# LLM Metrics
LLM_TOKENS_TOTAL = Counter(
    "llm_tokens_total",
    "Total number of LLM tokens used",
    ["model", "type"],
)

LLM_REQUESTS_TOTAL = Counter(
    "llm_requests_total",
    "Total number of LLM requests",
    ["model", "status"],
)

LLM_BUDGET_EXCEEDED_REQUESTS_TOTAL = Counter(
    "llm_budget_exceeded_requests_total",
    "Total number of LLM requests blocked due to budget limit",
)

LLM_BUDGET_USED_CENTS = Gauge(
    "llm_budget_used_cents",
    "Current month's LLM budget usage in EUR cents",
)

LLM_BUDGET_LIMIT_CENTS = Gauge(
    "llm_budget_limit_cents",
    "Monthly LLM budget limit in EUR cents",
)

# Business Metrics - Notifications
NOTIFICATIONS_SENT_TOTAL = Counter(
    "notifications_sent_total",
    "Total number of notifications sent",
    ["channel"],  # email, push
)

NOTIFICATIONS_FAILED_TOTAL = Counter(
    "notifications_failed_total",
    "Total number of failed notifications",
    ["channel"],  # email, push
)

PUSH_SUBSCRIPTIONS_EXPIRED_TOTAL = Counter(
    "push_subscriptions_expired_total",
    "Total number of expired push subscriptions removed",
)

# Scheduler Metrics
SCHEDULER_JOB_EXECUTIONS_TOTAL = Counter(
    "scheduler_job_executions_total",
    "Total number of scheduler job executions",
    ["job_name", "status"],  # status: success, failure
)

SCHEDULER_JOB_DURATION_SECONDS = Histogram(
    "scheduler_job_duration_seconds",
    "Scheduler job execution duration in seconds",
    ["job_name"],
    buckets=(0.1, 0.5, 1.0, 5.0, 10.0, 30.0, 60.0, 120.0, 300.0),
)

# Scene Processing Metrics
SCENES_PROCESSED_TOTAL = Counter(
    "scenes_processed_total",
    "Total number of scenes processed",
    ["status"],  # success, skipped, failed
)

INTERPRETATIONS_CREATED_TOTAL = Counter(
    "interpretations_created_total",
    "Total number of AI interpretations created",
    ["alert_triggered"],  # true, false
)

# Active Entity Metrics
MONITORINGS_ACTIVE = Gauge(
    "monitorings_active_total",
    "Total number of active monitorings",
)

MONITORING_AOIS_ACTIVE = Gauge(
    "monitoring_aois_active_total",
    "Total number of AOIs across active monitorings",
)

USERS_TOTAL = Gauge(
    "users_total",
    "Total number of users",
)


# Database Pool Metrics
DB_POOL_CONNECTIONS_IN_USE = Gauge(
    "db_pool_connections_in_use",
    "Number of database connections currently checked out from the pool",
)

DB_POOL_CHECKOUTS_TOTAL = Counter(
    "db_pool_checkouts_total",
    "Total number of connection checkouts from the pool",
)

DB_POOL_CHECKINS_TOTAL = Counter(
    "db_pool_checkins_total",
    "Total number of connection checkins to the pool",
)


# Storage Metrics
S3_BUCKET_SIZE_BYTES = Gauge(
    "s3_bucket_size_bytes",
    "Total size of S3 bucket in bytes",
    ["bucket_name"],
)

S3_BUCKET_OBJECTS_TOTAL = Gauge(
    "s3_bucket_objects_total",
    "Total number of objects in S3 bucket",
    ["bucket_name"],
)
