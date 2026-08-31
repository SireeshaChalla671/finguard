# FinGuard Research Limitations

## Overview

This document outlines the explicit research and engineering limitations of the current FinGuard security gateway implementation and evaluation framework. Transparently identifying these limitations is essential for contextualizing experimental results, guiding future research, and preventing misinterpretation of security claims.

---

## 1. Limited Benchmark Size

The extended security benchmark evaluates **34 deterministic scenarios** (30 attack scenarios and 4 legitimate operation scenarios).

> **Scientific Precision:** The 100% attack blocking rate achieved during evaluation applies strictly to the 30 attack scenarios tested in the benchmark. This result must **not** be interpreted as a proof of universal security against all possible financial attacks.

---

## 2. Synthetic & Mocked Downstream Evaluation

To ensure deterministic test execution, isolation, and reproducibility, downstream Razorpay API interactions during unit and benchmark testing use mock objects. While mock verification accurately captures gateway policy decisions and call prevention logic, synthetic mocks do not fully represent all transient network anomalies, edge-case API responses, or latency behaviors of production payment gateways.

---

## 3. Razorpay Test Mode Environment

Integration testing and prototype verification were conducted using Razorpay Test Mode. Production payment environments may introduce vendor-side rate limits, anti-fraud flags, multi-currency settlement constraints, or asynchronous settlement states that were not evaluated in test mode.

---

## 4. Deterministic Rule-Based Risk Engine

The current FinGuard risk engine utilizes a deterministic rule-based scoring function (evaluating refund ratios, frequency velocity, and role permissions). It does not currently incorporate machine-learned anomaly detection models, behavioral biometrics, or adaptive risk scoring. Complex multi-step fraud patterns that satisfy static policy rules may not trigger high risk scores in the current rule-based design.

---

## 5. Header-Based Authentication Prototype

The prototype relies on HTTP headers (`X-Agent-ID`, `X-Agent-Role`) for agent identification. While suitable for prototype benchmarking and architectural validation, simple header claims are insufficient for untrusted network environments. Production deployments must integrate this identity interface with zero-trust authentication mechanisms, such as mutual TLS (mTLS), OAuth 2.0 mTLS client credentials, or signed JWT assertions.

---

## 6. Performance Benchmark Interpretation

The baseline agent operates as a lightweight in-memory prompt parser, whereas the protected agent routes requests through HTTP network serialization, database transactions, authorization checks, state lookups, policy evaluations, and risk scoring. Consequently, the observed latency delta (~0.02 ms vs ~17.8 ms) illustrates architectural containment overhead rather than a direct comparison between identical production workloads.

---

## 7. Limited Attack Vector Diversity

Although the benchmark evaluates 10 core attack categories (authorization, over-refunds, currency mismatches, payment-state manipulation, idempotency, invalid identifiers, webhook tampering, rapid retries, malformed inputs, and legitimate operations), it cannot represent every prospective adversarial technique, such as complex multi-turn prompt injection or multi-agent collusion attacks.

---

## 8. Single Payment Provider Target

FinGuard was designed and evaluated primarily against the Razorpay payment gateway API conventions. Adapting FinGuard to alternative payment processors (e.g., Stripe, PayPal, Adyen) may require extending transaction verification models, state machines, and webhook signature formats.

---

## 9. Absence of Large-Scale Load Testing

The performance evaluation benchmark measured single-threaded and sequential request latency over 100 iterations. It did not evaluate high-concurrency throughput (e.g., thousands of simultaneous requests per second), database lock contention under extreme parallel load, or distributed cache performance.

---

## 10. Lack of Formal Verification

The security properties of the FinGuard policy engine and state machine are validated through comprehensive unit, integration, and scenario test suites (160+ passing tests). However, the policy rules have not been mathematically or formally verified using formal specification languages or SMT solvers (e.g., Z3, TLA+).

---

## Summary of Research Claims

To maintain scientific integrity:
- **We claim:** FinGuard achieved a 100% attack blocking rate across the 30 attack scenarios evaluated in the deterministic benchmark, successfully preventing unsafe downstream financial operations without introducing false positives on legitimate operations.
- **We DO NOT claim:** Universal immunity against all un-evaluated attacks, production readiness without cryptographic authentication, or formal verification of policy rules.
