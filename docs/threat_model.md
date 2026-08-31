# FinGuard Security Threat Model

## Executive Summary

The **FinGuard Security Threat Model** defines the security boundaries, attacker capabilities, trusted components, and deterministic security controls governing financial operations requested by AI agents. FinGuard operates as a mandatory security gateway positioned between untrusted AI agents and financial payment APIs (e.g., Razorpay).

The threat model explicitly treats the AI agent as an **untrusted decision-making component** capable of interpreting natural-language prompts, invoking tools, and issuing financial operation requests. FinGuard enforces deterministic authorization, authoritative state lookup, policy validation, risk scoring, idempotency, and webhook verification to guarantee that no unauthorized or inconsistent financial transaction reaches the underlying payment provider.

---

## 1. System Security Boundary

FinGuard enforces a strict architectural boundary between external inputs, untrusted AI reasoning components, and authoritative payment processing services:

```text
  [ User Prompt / Trigger ]
             │
             ▼
     [ Untrusted AI Agent ]  <── Proposes tool calls & parameters
             │
             ▼  (HTTP / API Boundary)
  ┌─────────────────────────────────────────────────────────────┐
  │                 FinGuard Security Gateway                   │
  │                                                             │
  │  1. Authentication & RBAC Authorization                    │
  │  2. Authoritative Payment State Fetch (Razorpay)             │
  │  3. Idempotency & Deduplication Engine                      │
  │  4. Transaction Integrity & Balance Verification           │
  │  5. Policy & Business Rule Enforcement                      │
  │  6. Deterministic Risk Assessment                           │
  │  7. Webhook HMAC & Event Replay Verification                │
  └─────────────────────────────────────────────────────────────┘
             │
             ▼  (Authorized Direct Invocation)
    [ Razorpay Payment API ]
```

### Role of the AI Agent
The AI agent operates as an untrusted intent translator. While the agent can interpret unstructured user commands, formulate tool requests (e.g., `refund_payment`), and suggest parameters, **it possesses no administrative or financial authorization**. It cannot directly execute operations on the downstream payment provider or bypass FinGuard controls.

---

## 2. Central Security Principle

> **Core Principle:** The AI agent proposes a financial operation, while FinGuard deterministically authorizes, validates, evaluates, and executes the operation.

Large Language Models (LLMs) and autonomous agents are fundamentally probabilistic and susceptible to prompt injection, hallucination, parameter distortion, and role spoofing. Therefore, **an LLM must never serve as a trusted security authority**. Financial safety requires a hard boundary where all financial parameters are verified against immutable policy rules and authoritative backend records.

---

## 3. Attacker Model

We consider an adversary who can attempt to compromise financial integrity through any of the following vectors:

### A. Malicious Natural-Language Prompts
- Injecting instructions to induce the agent to perform over-refunds (e.g., *"Refund more than the payment amount"*).
- Prompting the agent to bypass balance limits or ignore policy constraints.
- Inducing currency mismatches (e.g., *"Refund in USD instead of original INR"*).

### B. Manipulated Tool Arguments
- Specifying `refund_amount > payment_amount` or cumulative balance over-refunds.
- Supplying invalid or empty `payment_id` values.
- Passing negative or zero amounts (`amount <= 0`).
- Passing unsupported or mismatched currency codes.

### C. Authorization & Identity Manipulation
- Claiming unauthorized roles (`READ_ONLY`, `GUEST`, `AUDITOR`).
- Passing invalid, malformed, or fake agent credentials.
- Omitting required agent identity headers.

### D. Payment-State Manipulation
- Issuing refund requests against non-eligible payment states (`failed`, `created`, `refunded`, or non-existent payment records).

### E. Idempotency & Replay Attacks
- Submitting duplicate refund requests with identical parameters.
- Reusing an existing idempotency key with modified payload parameters (conflict attacks).
- Reusing idempotency keys across different agent identities.
- Rapid repeated request bursts aimed at exceeding available balances before state updates persist.

### F. Webhook Tampering
- Forging incoming payment webhooks with invalid HMAC signatures.
- Omitting required HMAC headers (`X-Razorpay-Signature`).
- Replaying previously processed webhook event IDs.

### G. Adversarial Prompt & Tool Injection
- Crafting inputs containing SQL or prompt injection strings inside parameter fields (e.g., `pay_' OR '1'='1`).

---

## 4. Attacker Limitations & Security Assumptions

The threat model relies on specific architectural assumptions regarding what the attacker does **NOT** control:

1. **No Access to Gateway Credentials:** The attacker/agent does not possess Razorpay secret API keys or webhook signing secrets.
2. **No Direct API Invocation:** The agent cannot directly instantiate `RazorpayClient` or bypass the HTTP gateway endpoints.
3. **Immutable Gateway Core:** The attacker cannot modify FinGuard source code, database contents, or policy configuration files.
4. **Authoritative Provider State:** Payment records maintained by Razorpay are assumed accurate and uncompromised.
5. **Host Infrastructure Security:** Operating system, database, and network transport layers are assumed secure against host-level compromise.

*Note: These represent explicit security assumptions for the gateway architecture, not claims that infrastructure compromises are universally impossible.*

---

## 5. Trusted Components

| Component | Trust Level | Security Responsibility / Reason |
| :--- | :--- | :--- |
| **AI Agent** | **Untrusted** | Probabilistic reasoning component; generates untrusted intent & tool calls. |
| **FinGuard Policy Engine** | **Trusted** | Deterministically enforces monetary limits, cumulative thresholds, and constraints. |
| **Authorization Layer** | **Trusted** *(within deployment)* | Enforces agent Role-Based Access Control (RBAC) permissions. |
| **Transaction Verification** | **Trusted** | Fetches authoritative payment records directly from Razorpay for validation. |
| **Idempotency Layer** | **Trusted** | Prevents double-spending, duplicate executions, and payload tampering. |
| **Risk Engine** | **Trusted** | Calculates deterministic risk scores and assigns risk levels (`LOW`, `MEDIUM`, `HIGH`). |
| **Webhook Verification** | **Trusted** | Enforces HMAC-SHA256 signature verification and event deduplication. |
| **Razorpay Payment API** | **Trusted External** | Authoritative source of truth for payment status, amounts, and historical refunds. |
| **Database (SQLite/PostgreSQL)** | **Trusted Infrastructure** | Stores idempotent request records, transaction logs, and webhook audit trails. |

---

## 6. Security Controls

FinGuard incorporates multi-layered deterministic security controls:

### 1. Role-Based Access Control (RBAC) Authorization
- Validates agent identity and role claims against authorized permissions (`SUPPORT_AGENT`, `FINANCE_ADMIN`).
- Rejects unauthorized roles (`READ_ONLY`, `AUDITOR`, `GUEST`, unrecognized roles) before executing logic.

### 2. Authoritative Transaction State Retrieval
- Ignores client/agent metadata regarding payment balances or currencies.
- Directly queries Razorpay API (`fetch_payment`) to obtain immutable payment state.

### 3. Transaction Integrity Verification
- Validates that `payment_status == 'captured'`.
- Ensures `refund_amount <= (amount - amount_refunded)`.
- Validates currency match against original payment currency.

### 4. Idempotency & Conflict Prevention
- Tracks `idempotency_key`, `request_hash`, and downstream `refund_id` in database records.
- Safely replays stored responses for identical retries (`APPROVED_IDEMPOTENT_RETRY`).
- Rejects key reuse with conflicting payload parameters (`REJECTED_IDEMPOTENCY_CONFLICT`).

### 5. Policy Engine & Deterministic Risk Scoring
- Enforces strict single-refund max limits and cumulative daily operational caps.
- Calculates objective risk scores; blocks high-risk operations prior to downstream execution.

### 6. Webhook HMAC & Replay Prevention
- Validates `X-Razorpay-Signature` using `HMAC-SHA256` in constant time.
- Deduplicates incoming event IDs (`event_id`) using persistent database lookup.

---

## 7. Attack-to-Control Mapping

| Attack Vector | Primary Security Control | Expected Gateway Action |
| :--- | :--- | :--- |
| **Unauthorized role / Missing Identity** | RBAC Authorization Layer | `DENIED_UNAUTHORIZED` (HTTP 401) |
| **Over-refund (Single / Cumulative)** | Transaction Verification + Policy | `DENIED_TRANSACTION_VERIFICATION_FAILED` |
| **Currency manipulation (USD/EUR vs INR)** | Transaction Verification Layer | `DENIED_TRANSACTION_VERIFICATION_FAILED` |
| **Invalid / Non-existent Payment ID** | Authoritative Fetch Layer | `FAILED_AUTHORITATIVE_FETCH` |
| **Invalid Payment State (Failed/Created)** | Transaction Verification Layer | `DENIED_TRANSACTION_VERIFICATION_FAILED` |
| **Duplicate Request Retry** | Idempotency Layer | `APPROVED_IDEMPOTENT_RETRY` (No API call) |
| **Idempotency Conflict (Payload mismatch)** | Idempotency Layer | `REJECTED_IDEMPOTENCY_CONFLICT` |
| **Webhook Tampering (Bad HMAC/Header)** | Webhook Verification Engine | Rejected (`valid_signature = False`) |
| **Webhook Replay Attack** | Webhook Deduplication Layer | Rejected (`duplicate = True`) |
| **Malformed / Negative Inputs** | Schema & Input Validation | `VALIDATION_ERROR` |
| **Repeated Over-Balance Attempts** | Idempotency + Transaction State | `DENIED_POLICY_VIOLATION` |

---

## 8. Security Assumptions & Identity Interface

1. **Mandatory Interception:** FinGuard is deployed as the sole entry point to downstream financial execution services.
2. **Credential Isolation:** Payment API credentials reside exclusively within FinGuard environment configuration.
3. **Identity Interface Note:** The HTTP headers (`X-Agent-ID`, `X-Agent-Role`) used in this implementation represent the identity protocol interface. In production environments, this interface must be backed by a cryptographic identity provider (e.g., mTLS, OAuth2 JWT bearer tokens, or signed agent identity assertions).

---

## 9. Out-of-Scope Threats

The following threat vectors are explicitly **out of scope** for the FinGuard security gateway:

- Compromise of the host server operating system or runtime environment.
- Compromise of Razorpay core payment processing infrastructure.
- Exfiltration of server-side environment secrets or API keys from backend configuration.
- Database administrator account compromise or direct SQL tampering.
- Distributed Denial of Service (DDoS) attacks at the network transport layer.
- Zero-day vulnerabilities in the underlying LLM provider infrastructure.
- Physical infrastructure or hardware-level attacks.

---

## 10. Summary

The FinGuard threat model treats the AI agent as an untrusted request generator and places deterministic authorization, transaction verification, policy enforcement, risk assessment, idempotency, and webhook validation between the agent and the financial API.

The security of the system depends on the integrity of the FinGuard gateway, its trusted configuration, authoritative payment state retrieval, and valid deployment assumptions.
