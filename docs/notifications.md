# Notification System

This document describes how notifications are created, scheduled, and delivered to users.

## Overview

Notifications inform users about new satellite imagery and AI-detected alerts. The system supports three delivery frequencies:

- **IMMEDIATE**: Notifications are debounced (5 min) then sent individually or batched
- **DAILY_DIGEST**: Notifications are batched and sent at most once per 24 hours
- **WEEKLY_DIGEST**: Notifications are batched and sent at most once per 7 days

## Architecture

```
Event (new scene/alert)
        │
        ▼
┌─────────────────────────┐
│  NotificationService    │  Creates PENDING notification
│  schedule_*_notification│  Sets scheduled_send_at for IMMEDIATE users
└─────────────────────────┘
        │
        ├──── IMMEDIATE ────────────────┐
        │     (scheduled_send_at set)   │
        │                               ▼
        │                   ┌───────────────────────────┐
        │                   │ScheduledNotificationJob   │ Runs every 60s
        │                   │ Sends when debounce expires│
        │                   └───────────────────────────┘
        │
        └──── DAILY/WEEKLY ─────────────┐
              (scheduled_send_at NULL)  │
                                        ▼
                            ┌───────────────────────────┐
                            │ DigestJobService          │ Runs every hour
                            │ Batches by frequency      │
                            └───────────────────────────┘
```

## Notification Creation

Notifications are created by `NotificationService`:

- `schedule_ai_alert_notification()` - For AI interpretations that trigger alerts
- `schedule_image_notification()` - For IMAGE_ONLY monitoring types

All notifications are created with `delivery_status = PENDING`. The `scheduled_send_at` field determines which job processes them:

| Effective Frequency | scheduled_send_at | Processed By |
|---------------------|-------------------|--------------|
| IMMEDIATE | now + 5 minutes | ScheduledNotificationJobService |
| DAILY_DIGEST | NULL | DigestJobService |
| WEEKLY_DIGEST | NULL | DigestJobService |

## Email Settings Hierarchy

Email settings can be configured at user and monitoring levels:

1. **User level**: `user.email_notifications_enabled`, `user.notification_frequency`
2. **Monitoring level**: `monitoring.email_notifications_enabled`, `monitoring.notification_frequency`

Resolution rules:
- If user disables emails, all notifications are disabled regardless of monitoring settings
- Monitoring settings override user settings when explicitly set
- NULL monitoring settings fall back to user settings

```python
# Effective email enabled
if not user.email_notifications_enabled:
    return False
if monitoring.email_notifications_enabled is not None:
    return monitoring.email_notifications_enabled
return user.email_notifications_enabled

# Effective frequency
if monitoring.notification_frequency is not None:
    return monitoring.notification_frequency
return user.notification_frequency
```

## ScheduledNotificationJobService

Handles IMMEDIATE frequency notifications. Runs every 60 seconds.

**Process:**

1. Find users with at least one notification where `scheduled_send_at <= now`
2. Filter by user and monitoring email settings
3. Check rate limit (15 min since last sent notification)
4. Collect ALL pending scheduled notifications for user (not just ready ones)
5. Send single email if 1 notification, digest if multiple
6. Update `delivery_status` to SENT or FAILED

**Debounce Behavior:**
The debounce window (5 min) ensures a minimum delay before sending. Once triggered, all pending notifications are included - even ones just created. This reduces email volume while ensuring users don't wait longer than necessary.

**Rate Limiting:**

- Minimum 15 minutes between sends per user
- Prevents notification fatigue during bulk processing

## DigestJobService

Handles DAILY_DIGEST and WEEKLY_DIGEST notifications. Runs every hour.

**Process:**

1. Find users with pending unscheduled notifications
2. Filter by user and monitoring email settings
3. Group notifications by effective frequency
4. For each frequency, check if ready:
   - First notification ever: send immediately
   - DAILY: send if >= 24 hours since last daily notification sent
   - WEEKLY: send if >= 7 days since last weekly notification sent
5. Combine ready notifications into single digest email
6. Max 50 notifications per digest

**Per-Frequency Timing:**
Daily and weekly digests track their last sent time independently. Sending a daily digest does not reset the weekly timer.

## Delivery Status

Notifications have three possible statuses:

- `PENDING`: Created, awaiting delivery
- `SENT`: Successfully delivered
- `FAILED`: Delivery failed (reason stored in `failure_reason`)

## Configuration

Key settings in `constants.py` and `config.py`:

```python
NOTIFICATION_DEBOUNCE_MINUTES = 5   # Delay before sending IMMEDIATE
EMAIL_RATE_LIMIT_MINUTES = 15       # Min time between sends per user
MAX_NOTIFICATIONS_PER_DIGEST = 50   # Max notifications per email
DAILY_DIGEST_HOURS = 24             # Hours between daily digests
WEEKLY_DIGEST_HOURS = 168           # Hours between weekly digests (7 days)
```

## Error Handling

- Jobs process users independently; one user's failure doesn't block others
- Failed notifications are marked with `delivery_status = FAILED`
- S3 signed URL generation failures log warnings but don't block email sending
- Database errors trigger per-user rollback

## Files

- `services/notification_service.py` - Creates and manages notifications
- `services/scheduled_notification_job.py` - Processes IMMEDIATE notifications
- `services/digest_job.py` - Processes DAILY/WEEKLY digests
- `services/scheduler.py` - Orchestrates background jobs
- `models/notification.py` - Notification model and schemas
