# Pawnshop Management Backend

A backend REST API for managing customers, pawn contracts, pledged assets, and payments. The project models core pawnshop workflows and applies business rules at the service and database layers.

Built with **Python 3.12, FastAPI, PostgreSQL, SQLAlchemy, Alembic, and Docker Compose**.

> This repository is a backend portfolio project. The public demo is provided for API exploration; do not submit real customer information, identity numbers, phone numbers, vehicle details, or other sensitive data.

## Contents

- [Live Demo](#live-demo)
- [Features](#features)
- [Technology Stack](#technology-stack)
- [Architecture](#architecture)
- [Data Model](#data-model)
- [Business Rules](#business-rules)
- [API Overview](#api-overview)
- [Project Structure](#project-structure)
- [Run Locally](#run-locally)
- [Database Migrations](#database-migrations)
- [Run Tests](#run-tests)
- [Deployment](#deployment)
- [Security Notes](#security-notes)
- [Current Scope and Future Work](#current-scope-and-future-work)
- [License](#license)

## Live Demo

- **Swagger UI:** https://demo.camdotuanly.site/docs
- **API root:** https://demo.camdotuanly.site

The API root redirects to Swagger UI. The OpenAPI document describes the available endpoints and request/response schemas. Actual operations on the public demo may be restricted by the reverse proxy; use the demo for exploration and do not assume that write operations are enabled.

## Features

### Customers

- Create, list, retrieve, update, and delete customers.
- Validate customer input using Pydantic schemas.
- Check for duplicate phone numbers and identity numbers in the service layer.

### Pawn contracts

- Create contracts together with pledged assets.
- Support a workflow that creates a customer and pledged asset(s) with a contract.
- Generate contract codes on the server.
- Calculate due dates and monthly interest from the principal amount.
- Retrieve contract details, including customer, assets, payments, and payment summary.
- Search contracts by vehicle license plate.
- Update eligible active contracts.
- Refresh overdue contract statuses and support liquidation workflows.

### Pawn assets

- Create, retrieve, update, and list assets associated with a contract.
- Check whether a license plate is already associated with an active pawn contract.

### Payments and redemption

- Record interest and principal payments.
- Calculate total payments and outstanding principal.
- Reject principal payments that exceed the outstanding principal.
- Prevent direct creation of redemption-type payments through the ordinary payment endpoint.
- Redeem an eligible contract through a dedicated redemption operation.

### Operational endpoints

- Application health check: `GET /health`.
- Database connectivity check: `GET /health/db`.

## Technology Stack

| Area | Technology |
|---|---|
| Language | Python 3.12 |
| API framework | FastAPI |
| Database | PostgreSQL |
| ORM | SQLAlchemy |
| Database migrations | Alembic |
| Validation / serialization | Pydantic |
| Testing | pytest |
| Containerization | Docker, Docker Compose |
| Reverse proxy / HTTPS | Nginx, Cloudflare, Certbot (deployment environment) |
| Server OS | Ubuntu (deployment environment) |

## Architecture

The application separates HTTP handling, business rules, database access, and persistence.

```text
HTTP Client
    |
    v
FastAPI Router  (app/api/routers)
    |
    v
Service Layer   (app/services)
    |  business rules, validation orchestration,
    |  transaction handling
    v
Repository Layer (app/repositories)
    |  SQLAlchemy queries and persistence
    v
SQLAlchemy Models
    |
    v
PostgreSQL
```

- **Routers** define HTTP endpoints, parse requests, inject database sessions, and translate service errors into HTTP responses.
- **Services** implement domain workflows and business rules.
- **Repositories** encapsulate database queries and persistence operations.
- **Models** map Python classes to database tables.
- **Schemas** validate incoming data and define API response shapes.

## Data Model

The main business relationships are:

```mermaid
erDiagram
    CUSTOMER ||--o{ PAWN_CONTRACT : owns
    PAWN_CONTRACT ||--o{ PAWN_ASSET : contains
    PAWN_CONTRACT ||--o{ PAYMENT : records

    CUSTOMER {
        int id PK
        string name
        string identity
        string phone
    }

    PAWN_CONTRACT {
        int id PK
        string contract_code
        int customer_id FK
        decimal principal_amount
        decimal monthly_interest_amount
        date start_date
        date start_date_new
        date due_date
        string status
    }

    PAWN_ASSET {
        int id PK
        int contract_id FK
        string brand
        int model_year
        string owner_storage
        string license_plate
    }

    PAYMENT {
        int id PK
        int contract_id FK
        decimal amount
        string payment_type
        date payment_date
        string note
    }
```

The codebase also contains a `users` model with username, password hash, role, active flag, and creation timestamp. The current business-entity relationships shown above do not connect `users` to customers or pawn contracts.

## Business Rules

The following rules are implemented in the current schemas and service workflows:

- Customer names must satisfy the configured length validation.
- Phone numbers are validated as 10 digits beginning with `0`; identity numbers are validated as 12 digits.
- The service checks for duplicate customer phone numbers and identity numbers when creating or updating customers.
- Principal amounts must be positive.
- Monthly interest is calculated by the interest-calculation service according to principal-amount tiers.
- Contract due dates are calculated from the contract start date.
- A contract's `start_date_new` cannot be earlier than its original `start_date`.
- Only active contracts can be edited through the contract update workflow.
- A license plate already used by an active pawn contract cannot be pawned again through the asset/contract creation checks.
- Principal payments cannot exceed the remaining principal.
- A redemption payment must be made through the dedicated redemption workflow, not the ordinary payment-creation endpoint.
- Redemption amount must equal the outstanding principal. A contract with zero outstanding principal can be formally redeemed without creating another redemption payment.
- Contract statuses used by the domain include `ACTIVE`, `OVERDUE`, `REDEEMED`, and `LIQUIDATED`.
- Payment types include `INTEREST`, `PRINCIPAL`, and `REDEMPTION`.

Business rules can evolve; refer to the service and schema code as the source of truth for the current implementation.

## API Overview

Swagger UI provides the interactive API reference:

https://demo.camdotuanly.site/docs

The current OpenAPI document includes these endpoint groups:

| Group | Example endpoints |
|---|---|
| Health | `GET /health`, `GET /health/db` |
| Customers | `POST /customers`, `GET /customers`, `GET /customers/{customer_id}`, `PATCH /customers/{customer_id}`, `DELETE /customers/{customer_id}` |
| Pawn contracts | `GET /pawn-contracts`, `GET /pawn-contracts/{contract_id}`, `PATCH /pawn-contracts/{contract_id}`, `GET /pawn-contracts/{contract_id}/details` |
| Contract creation | `POST /pawn-contracts/with-assets`, `POST /pawn-contracts/with-customer-and-assets` |
| Contract search / lifecycle | `GET /pawn-contracts/search`, `POST /pawn-contracts/refresh-overdue`, `POST /pawn-contracts/{contract_id}/liquidate` |
| Pawn assets | `POST /pawn-assets`, `GET /pawn-assets/{asset_id}`, `PATCH /pawn-assets/{asset_id}`, `GET /pawn-contracts/{contract_id}/assets` |
| Payments | `POST /payments`, `GET /payments/{payment_id}`, `GET /pawn-contracts/{contract_id}/payments`, `GET /pawn-contracts/{contract_id}/payment-summary` |
| Redemption | `POST /pawn-contracts/{contract_id}/redeem` |

**Important:** `POST /pawn-contracts` remains in the API but deliberately returns an error explaining that contract creation without assets is no longer supported. Use `/pawn-contracts/with-assets` or `/pawn-contracts/with-customer-and-assets` instead.

The OpenAPI specification lists methods implemented by the application. The public demo's reverse-proxy policy may further restrict which HTTP methods can actually be called.

## Project Structure

```text
.
├── alembic/
│   ├── versions/             # Database migration revisions
│   └── env.py
├── app/
│   ├── api/
│   │   └── routers/          # FastAPI route handlers
│   ├── core/                 # Application configuration
│   ├── db/                   # Database engine and session setup
│   ├── models/               # SQLAlchemy models
│   ├── repositories/         # Database query and persistence layer
│   ├── schemas/              # Pydantic request/response schemas
│   ├── services/             # Business logic and workflows
│   └── main.py               # FastAPI application entry point
├── scripts/                  # Project utility scripts
├── tests/                    # Automated tests
├── .env.example              # Example local environment configuration
├── Dockerfile
├── docker-compose.yml
├── docker-compose.prod.yml
├── alembic.ini
├── requirements.txt
└── README.md
```

## Run Locally

### Prerequisites

Install the following tools before starting:

- Python 3.12
- PostgreSQL, or Docker with Docker Compose
- Git

### 1. Clone the repository

```bash
git clone https://github.com/MakyJame/pawnshop-management-backend.git
cd pawnshop-management-backend
```

### 2. Create and activate a virtual environment

```bash
python3.12 -m venv venv
source venv/bin/activate
```

### 3. Install dependencies

```bash
python -m pip install --upgrade pip
pip install -r requirements.txt
```

### 4. Configure environment variables

```bash
cp .env.example .env
```

Edit `.env` and set the database connection values for your local environment. Do not commit `.env` or place production credentials in this file in a public repository. The exact variable names and defaults are defined by `.env.example` and the application configuration.

### 5. Start PostgreSQL

You can use a local PostgreSQL instance or the repository's Compose configuration. To start the Compose services:

```bash
docker compose up -d --build
```

Check service status and logs:

```bash
docker compose ps
docker compose logs --tail=100
```

If you use a separately installed PostgreSQL instance, make sure the database and role configured in `.env` already exist and are reachable.

### 6. Apply database migrations

With the virtual environment active and `.env` pointing to the intended local database:

```bash
alembic upgrade head
```

### 7. Start the API

```bash
uvicorn app.main:app --reload
```

Open the local API documentation:

- Swagger UI: http://127.0.0.1:8000/docs
- OpenAPI JSON: http://127.0.0.1:8000/openapi.json
- Health check: http://127.0.0.1:8000/health
- Database health check: http://127.0.0.1:8000/health/db

If the Compose setup already starts the API container, use the mapped address and port from `docker compose ps` instead of starting a second local Uvicorn process.

## Database Migrations

Alembic manages schema changes. After changing SQLAlchemy models, create a migration revision, review the generated migration, and apply it to the intended database.

```bash
alembic revision --autogenerate -m "describe_schema_change"
alembic upgrade head
```

To inspect the current migration revision:

```bash
alembic current
alembic history
```

Always verify the database URL before running migration commands. Do not run development migrations against production unintentionally.

## Run Tests

Activate the virtual environment and install the project dependencies first. Then run:

```bash
pytest -q
```

To run the contract concurrency tests separately:

```bash
pytest -q tests/test_contract_concurrency.py
```

The test suite uses database fixtures. Verify the test database configuration before running tests, because test setup may create, clear, or recreate database tables. Never point test configuration at production or the public demo database.

**Latest recorded test run during README preparation:** 120 tests passed; the contract concurrency test file reported 3 tests passed. Test results describe that run and may change as the code changes.

## Deployment

The project has separate local, production, and public-demo environments. The production deployment uses Docker Compose on an Ubuntu VPS, with Nginx acting as the reverse proxy and Cloudflare in front of the origin.

High-level production request flow:

```text
Internet client
      |
      v
Cloudflare
      |
      | HTTPS
      v
Nginx reverse proxy (443)
      |
      v
FastAPI container
      |
      v
Docker network
      |
      v
PostgreSQL container
```

Deployment design goals:

- Expose the web application through the reverse proxy rather than exposing PostgreSQL publicly.
- Bind the application service to the host loopback interface where configured, and let Nginx proxy requests to it.
- Keep database credentials and production environment variables outside Git.
- Use HTTPS for public access and restrict inbound server ports with the host firewall.
- Keep the public demo separate from the production application and database.

Production API hostname: `https://api.camdotuanly.site` (may require the configured access policy).

Public demo: `https://demo.camdotuanly.site/docs`.

This README intentionally does not publish server IP addresses, credentials, private configuration, or operational access details.

## Security Notes

- Never commit `.env`, `.env.production`, database dumps, private keys, or credentials.
- Use `.env.example` only for non-secret variable names and safe placeholders.
- Do not use real customer personal information in screenshots, examples, issue reports, or the public demo.
- Keep PostgreSQL inaccessible from the public internet.
- Restrict access to production endpoints through the reverse proxy and firewall.
- Confirm that demo data is anonymized before making the demo publicly accessible. Do not assume that a separate demo database automatically contains synthetic data.
- Review endpoint permissions and authentication before using this application with real business data.

## Current Scope and Future Work

The current project focuses on the core pawnshop domain, REST API design, persistence, business workflows, automated tests, and container-based deployment.

Areas for further development include:

- Authentication and role-based authorization for API users.
- More comprehensive authorization tests and endpoint access policies.
- CI/CD automation.
- Centralized logging, monitoring, and alerting.
- Documented and tested automated database backup and restore procedures.
- Additional concurrency and transaction tests for financial workflows.
- Improved operational documentation and deployment automation.

## License

This project is licensed under the MIT License. See [LICENSE](LICENSE).
