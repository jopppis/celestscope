# Notification Service

Service responsible for sending alerts and notifications to users based on interpretation results.

## Responsibilities

- Process `NEW_IMAGE_INTERPRETED` events from message queue
- Analyze interpretation results for detection events
- Send templated email notifications via Resend
- Manage user notification preferences and quiet hours
- Implement rate limiting and safeguards
- Track notification delivery and history

## Key Features

- Resend email integration with templated messages
- Rate limiting to prevent notification spam
- User preference management (frequency, quiet hours)
- Rich email templates with imagery attachments
- Webhook support for future integrations
- Delivery tracking and retry logic

## Structure

```
notification_service/
├── app/
│   ├── providers/    # Notification providers (email, webhook, etc.)
│   ├── templates/    # Email and notification templates
│   ├── preferences/  # User preference management
│   ├── rate_limit/   # Rate limiting logic
│   └── main.py       # Service entry point
├── templates/        # Email template assets
├── tests/
├── Dockerfile
└── requirements.txt
```
