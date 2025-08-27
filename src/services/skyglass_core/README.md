# Backend API Service

FastAPI-based service providing the core API for the Skyglass platform.

## Responsibilities

- User authentication and authorization (JWT)
- CRUD operations for users, AOIs, and monitoring jobs
- GraphQL endpoint with optional REST fallback
- Signed URL generation for secure imagery access

## Key Features

- JWT-based authentication
- PostgreSQL + PostGIS integration
- GraphQL API with Strawberry
- Pydantic data validation
- Uses shared database models and schemas

## Structure

```
backend_api/
├── app/
│   ├── api/          # API routes and endpoints
│   ├── auth/         # Authentication logic
│   ├── schemas/      # Pydantic schemas for API (imports from shared)
│   └── main.py       # FastAPI application
├── tests/            # Unit and integration tests
├── Dockerfile
└── requirements.txt
```
