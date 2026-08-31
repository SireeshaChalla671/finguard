# FinGuard — AI Financial Agent Safety Gateway

## Project Purpose
FinGuard is a security gateway positioned between AI Agents and financial APIs (e.g., Razorpay). It enforces deterministic backend controls—including authentication, authorization, policy checks, rule-based risk scoring, input validation, transaction-state verification, and idempotency—to ensure that AI agents can *request* financial operations but cannot *authorize* them autonomously.

## Core Principle
> "The AI agent can REQUEST a financial operation, but it cannot AUTHORIZE the operation."

---

## Current Architecture
```
User / AI Agent
       │
       ▼
   FastAPI Gateway
       ├── /health
       ├── Deterministic Authorization (Role-Based Access Control)
       ├── Deterministic Policy Engine (Business Rules)
       ├── Rule-Based Risk Engine (Risk Scoring & Capping)
       ├── Deterministic Idempotency Service (Deduplication)
       ├── Transaction State Verification Engine
       └── Razorpay Client Service (Test API REST Client)
       │
   PostgreSQL Database (SQLAlchemy 2.x Models: Transactions, Refunds, WebhookEvents, IdempotencyKeys, AuditLogs)
```

---

## Setup Instructions

### Environment Variables
Copy `.env.example` to `.env`:
```bash
cp .env.example .env
```

### Running Locally
1. Navigate to the backend directory:
   ```bash
   cd backend
   ```
2. Create and activate a virtual environment:
   ```bash
   python -m venv venv
   # On Windows:
   .\venv\Scripts\activate
   # On Linux/macOS:
   source venv/bin/activate
   ```
3. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```
4. Run the Uvicorn dev server:
   ```bash
   uvicorn app.main:app --reload --port 8000
   ```

### Running via Docker Compose
To start both PostgreSQL and the backend service:
```bash
docker-compose up --build
```

---

## Running Tests

### Standard Unit Test Suite
To run all unit tests (isolated, fast, requiring no external network calls or API keys):
```bash
cd backend
python -m pytest
```

### Razorpay Test Mode Live Integration Test
To run the live Razorpay Test API connectivity test:
1. Configure valid Razorpay Test Mode credentials in `.env`:
   ```env
   RAZORPAY_KEY_ID=rzp_test_your_actual_key_id
   RAZORPAY_KEY_SECRET=your_actual_key_secret
   ```
2. Execute the integration test marker:
   ```bash
   cd backend
   python -m pytest tests/integration/test_razorpay_test_mode.py -m integration -s
   ```
   *(If credentials are missing or default placeholders, this test will skip cleanly without error).*

---

## Current Implementation Status
> **Phase 2B Complete: Core Gateway Engines & Razorpay Test API Client**  
> - Runnable FastAPI backend foundation with `/health` endpoint.  
> - SQLAlchemy 2.x Database models (`Transaction`, `Refund`, `WebhookEvent`, `IdempotencyKey`, `AuditLog`).  
> - Deterministic Authorization Engine (`READ_ONLY`, `SUPPORT_AGENT`, `ADMIN`).  
> - Deterministic Policy Engine (5 core refund validation rules).  
> - Rule-Based Risk Engine (0-100 score capping with LOW/MEDIUM/HIGH classification).  
> - Idempotency Service (NEW, PROCESSING, COMPLETED, FAILED, CONFLICT state handling).  
> - Transaction State Verification Engine (Authoritative vs requested parameter verification).  
> - Razorpay Test API Client (`create_order`, `fetch_payment` with credential redaction & error sanitization).  
> - Razorpay Test Mode Live Connectivity Integration Test harness.
