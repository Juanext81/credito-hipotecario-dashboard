# Design Document

## Overview

The Crédito Hipotecario Dashboard is a full-stack web application for banking staff to manage, analyze, and export mortgage credit answers across multiple constructoras (real estate developers). The system pairs a React-based front-end with a Python API backend, a PostgreSQL relational database, and an embedded AI agent powered by LangChain and an LLM provider. All data is treated as private banking information: PII fields are encrypted at rest, masked in the UI, and never transmitted raw to external AI services.

**Key design decisions:**

| Decision | Choice | Rationale |
|---|---|---|
| Front-end framework | Next.js 14 (App Router) | Server Components reduce client bundle; TypeScript enforces data contracts |
| API framework | FastAPI (Python 3.12) | Async-first, OpenAPI 3.0 auto-generation, Pydantic v2 validation |
| Database | PostgreSQL 16 | JSONB for flexible audit fields, pgcrypto for column-level AES-256 encryption, row-level security |
| AI orchestration | LangChain + LangGraph | Tool-calling agent over anonymized/aggregated views; streaming response support |
| Auth | JWT (RS256) + refresh tokens | Short-lived access tokens (8 h), rotating refresh tokens stored server-side |
| Rate limiting | Redis + slowapi | Per-client sliding-window counter at 1 000 req/min |
| Background tasks | Celery + Redis | AI analysis runs off the request path; progress updates via SSE |

---

## Architecture

### High-Level Component Diagram

```mermaid
graph TD
    Browser["Browser\n(Next.js 14 SSR/CSR)"]
    NextServer["Next.js API Routes\n(BFF layer)"]
    FastAPI["FastAPI\n(API Gateway /v1/)"]
    AuthService["Auth Service\n(JWT / RBAC)"]
    DB[("PostgreSQL 16\n(pgcrypto, RLS)")]
    Redis[("Redis\n(rate limit, sessions, cache)")]
    Celery["Celery Worker\n(AI analysis tasks)"]
    AIAgent["LangChain Agent\n(LangGraph)"]
    LLM["LLM Provider\n(OpenAI / Azure OAI)"]
    Sentry["Sentry\n(error tracking)"]
    Prometheus["Prometheus + Grafana\n(observability)"]

    Browser -->|HTTPS / TLS 1.3| NextServer
    NextServer -->|internal REST /v1/| FastAPI
    FastAPI --> AuthService
    FastAPI --> DB
    FastAPI --> Redis
    FastAPI --> Celery
    Celery --> AIAgent
    AIAgent -->|anonymized payloads only| LLM
    AIAgent --> DB
    Browser -->|SSE progress stream| NextServer
    FastAPI -->|structured errors, no PII| Sentry
    FastAPI -->|metrics| Prometheus
```

### Request Flow

1. The browser communicates exclusively with the Next.js server over HTTPS.
2. Next.js server-side code forwards authenticated requests to FastAPI using an internal network.
3. FastAPI validates the JWT, enforces RBAC, applies rate limiting via Redis, and routes to the appropriate handler.
4. AI analysis requests are dispatched to Celery; the browser polls or receives progress via Server-Sent Events (SSE).
5. The LangChain agent queries only pre-aggregated/anonymized PostgreSQL views; it never touches raw PII columns.

---

## Components and Interfaces

### Front-End (Next.js 14)

| Component | Responsibility |
|---|---|
| `AuthProvider` | Stores access token in memory (not localStorage); persists refresh token in `HttpOnly` cookie |
| `ConstructoraTable` | Paginated, searchable list; deactivation action guarded by Admin role check |
| `CreditAnswerTable` | Filterable by constructora, status, date range; masked PII fields |
| `ExportButton` | Triggers CSV export matching current filter + visible columns |
| `AIAgentPanel` | Natural-language query input; SSE-based streaming progress and results |
| `SummaryPanel` | Aggregate counts (total constructoras, credit answers by status, last-updated) |
| `SessionWatcher` | 15-minute idle timer; calls `signOut()` and clears in-memory token on expiry |
| `ErrorBoundary` | Catches unhandled errors; sends sanitized payload to Sentry (no PII) |

**API communication:** All requests go through Next.js Route Handlers (`/api/*`) which attach the access token server-side before proxying to FastAPI.

### Back-End (FastAPI)

| Router | Base Path | Key Endpoints |
|---|---|---|
| Auth | `/v1/auth` | `POST /login`, `POST /refresh`, `POST /revoke` |
| Constructoras | `/v1/constructoras` | `GET /`, `POST /`, `PATCH /{id}`, `DELETE /{id}` (soft-deactivate) |
| Credit Answers | `/v1/credit-answers` | `GET /`, `GET /{id}`, `PATCH /{id}/status`, `GET /export` |
| AI Agent | `/v1/ai` | `POST /analyze`, `GET /analyze/{task_id}/status`, `POST /query` |
| Batch Import | `/v1/import` | `POST /credit-answers` |
| Health | `/health` | `GET /` |
| Docs | `/docs` | Auto-generated OpenAPI 3.0 (authenticated) |

**Middleware stack (in order):**

1. `TrustedHostMiddleware` — rejects unexpected `Host` headers
2. `HTTPSRedirectMiddleware` — enforces TLS in production
3. `RateLimitMiddleware` — 1 000 req/min per client via Redis
4. `JWTAuthMiddleware` — validates RS256 token; populates `request.state.user`
5. `RBACMiddleware` — checks role against endpoint permission map
6. `InputSanitizationMiddleware` — strips HTML/script from string fields; parameterized queries prevent SQL injection via SQLAlchemy

### AI Agent (LangChain / LangGraph)

The agent runs inside a Celery worker, isolated from the web request path.

**Tools available to the agent:**

| Tool | Query target | Returns |
|---|---|---|
| `get_constructora_stats` | Aggregated view `v_constructora_stats` | Approval/rejection/pending rates per constructora |
| `get_top_constructoras` | Same view, ordered + limited | Top-5 by any metric |
| `detect_anomalies` | Python computation on aggregate | Constructoras with approval rate > 2σ from mean |
| `search_credit_answers` | Anonymized view `v_credit_answers_anon` | Records matching query (no raw PII) |

The agent **never** has access to raw PII columns. It operates exclusively through PostgreSQL views that pre-aggregate data or replace PII with masked representations. Outbound LLM requests contain only the tool outputs (aggregated numbers or masked text), not raw applicant data.

---

## Data Models

### Entity-Relationship Diagram

```mermaid
erDiagram
    USER {
        uuid id PK
        varchar email
        bytea password_hash
        varchar role "user | admin"
        int failed_login_count
        timestamp locked_until
        timestamp created_at
        timestamp updated_at
    }
    CONSTRUCTORA {
        uuid id PK
        varchar name
        varchar rut UK
        varchar status "active | inactive"
        timestamp last_activity_at
        timestamp created_at
        timestamp updated_at
    }
    CREDIT_ANSWER {
        uuid id PK
        uuid constructora_id FK
        varchar application_id
        bytea applicant_name_enc "AES-256"
        bytea applicant_rut_enc "AES-256"
        numeric requested_amount
        varchar status "approved|rejected|pending|conditional"
        timestamp created_at
        timestamp updated_at
    }
    AUDIT_LOG {
        uuid id PK
        uuid actor_id FK
        varchar actor_role
        varchar action
        varchar resource_type
        uuid resource_id
        jsonb before_state
        jsonb after_state
        timestamp created_at
    }
    REFRESH_TOKEN {
        uuid id PK
        uuid user_id FK
        varchar token_hash
        timestamp expires_at
        boolean revoked
        timestamp created_at
    }

    USER ||--o{ AUDIT_LOG : "generates"
    USER ||--o{ REFRESH_TOKEN : "owns"
    CONSTRUCTORA ||--o{ CREDIT_ANSWER : "has"
```

### Key Schema Notes

- **`applicant_name_enc` / `applicant_rut_enc`**: Stored as `bytea` using `pgcrypto`'s `pgp_sym_encrypt` with AES-256. The encryption key is loaded from an environment variable (never stored in the database). Decryption happens in the application layer immediately before masking, never in SQL queries visible to logs.
- **`AUDIT_LOG`**: The table has no `UPDATE` or `DELETE` grants for any application role. Append-only enforcement is at the PostgreSQL Row-Level Security and GRANT level, not just the application layer.
- **Anonymized views**: `v_constructora_stats` and `v_credit_answers_anon` are PostgreSQL views that contain no raw PII columns. The AI agent's database user has `SELECT` access only to these views.

### Database Users and Permissions

| DB Role | Access |
|---|---|
| `app_rw` | Full CRUD on `constructora`, `credit_answer`; INSERT on `audit_log`; no DELETE/UPDATE on `audit_log` |
| `app_ai` | SELECT on `v_constructora_stats`, `v_credit_answers_anon` only |
| `app_ro` | SELECT on all tables (for read-only export queries) |

---

## Correctness Properties

*A property is a characteristic or behavior that should hold true across all valid executions of a system — essentially, a formal statement about what the system should do. Properties serve as the bridge between human-readable specifications and machine-verifiable correctness guarantees.*

### Property 1: Token Lifetime Bound

*For any* valid credential submission, the issued JWT access token's `exp` claim SHALL always be in the range `(now, now + 8 hours]`.

**Validates: Requirements 1.1**

---

### Property 2: Lockout on Third Consecutive Failure

*For any* user account and any sequence of consecutive invalid login attempts, the account SHALL be locked on exactly the third consecutive failed attempt — not before, and not after a successful intervening login resets the counter.

**Validates: Requirements 1.3**

---

### Property 3: RBAC Authorization Consistency

*For any* (user, role, endpoint, HTTP method) tuple, the authorization decision SHALL always be the same: access is granted if and only if the user's role has permission on that endpoint, with no undocumented exceptions.

**Validates: Requirements 1.4**

---

### Property 4: Unauthenticated Request Rejection

*For any* API endpoint and HTTP method, a request with no token or an invalid/expired token SHALL always receive HTTP 401, and the response body SHALL never contain stack traces, internal hostnames, or service implementation details.

**Validates: Requirements 1.5, 5.2**

---

### Property 5: Deactivated Constructora Preserves All Records

*For any* Constructora with any number of associated Credit_Answer records, deactivating that Constructora SHALL retain every previously associated record in a read-only state — no record shall be lost, and no record shall be updatable.

**Validates: Requirements 2.2**

---

### Property 6: Constructora List Contains All Required Fields

*For any* set of active Constructora records, the paginated list response SHALL always include each record's name, RUT, status, and date of last activity.

**Validates: Requirements 2.3**

---

### Property 7: Duplicate RUT Rejection

*For any* RUT value already present in the database, submitting a new Constructora record with that same RUT SHALL always produce a validation error, and the database SHALL continue to contain exactly one record with that RUT.

**Validates: Requirements 2.4**

---

### Property 8: Audit Log Completeness on Admin Updates

*For any* Admin identity and any set of field changes applied to a Constructora record, the system SHALL always produce an Audit_Log entry containing the Admin's identity, a UTC timestamp, and the exact fields that were changed.

**Validates: Requirements 2.5**

---

### Property 9: Filter Correctness

*For any* combination of filter parameters (constructora, status, date range) and any Credit_Answer dataset, every record returned by the API SHALL satisfy all active filter predicates, and no record satisfying all predicates SHALL be omitted from the results.

**Validates: Requirements 3.1**

---

### Property 10: Status Change Audit Completeness

*For any* user identity, Credit_Answer record, previous status, and new status, a status change SHALL always produce an Audit_Log entry containing all four values plus a UTC timestamp.

**Validates: Requirements 3.2**

---

### Property 11: PII Masking Invariant

*For any* Credit_Answer record with any applicant name and any RUT value, the displayed name SHALL always be in the format `"FirstName L."` (first name + first letter of last name + period), and the displayed RUT SHALL always show only the last four characters with the remainder replaced by asterisks.

**Validates: Requirements 3.3, 6.3**

---

### Property 12: CSV Export Column Consistency

*For any* Credit_Answer view configuration (set of visible columns) and any filtered dataset, the exported CSV SHALL contain exactly the columns that are visible in the current view — no additional columns, no missing columns, and the column order SHALL match the view.

**Validates: Requirements 3.4**

---

### Property 13: Pagination Covers All Records Exactly Once

*For any* Credit_Answer dataset of size N and any valid page size P ∈ {25, 50, 100}, iterating through all pages SHALL yield exactly N records with no duplicates and no omissions.

**Validates: Requirements 3.6**

---

### Property 14: AI Ranking Correctness

*For any* dataset of Constructoras with Credit_Answer records, the AI agent's top-5 rankings by approval rate, rejection rate, and pending volume SHALL always exactly match the rankings computed deterministically from the same dataset.

**Validates: Requirements 4.3**

---

### Property 15: Anomaly Detection Correctness

*For any* dataset of Constructoras, every Constructora whose approval rate deviates from the dataset mean by more than two standard deviations SHALL be flagged as anomalous, and every Constructora within two standard deviations SHALL not be flagged.

**Validates: Requirements 4.4**

---

### Property 16: AI Agent No PII Leakage

*For any* Credit_Answer dataset containing raw PII fields, every outbound request the AI agent sends to the LLM provider SHALL contain no raw PII — applicant names, RUT numbers, or any other personally identifiable fields shall not appear in LLM request payloads.

**Validates: Requirements 4.7, 6.7**

---

### Property 17: Rate Limit Enforcement

*For any* authenticated client, once that client has issued 1 000 requests within a 60-second window, every subsequent request within that same window SHALL receive HTTP 429 with a `Retry-After` header, while requests within the quota SHALL receive a non-429 response.

**Validates: Requirements 5.3**

---

### Property 18: Batch Import Validation Completeness

*For any* batch of Credit_Answer records containing a mix of valid and invalid records, every invalid record in the batch SHALL appear in the error list with a per-record error message, every valid record SHALL appear in the accepted list, and no record SHALL appear in both lists.

**Validates: Requirements 5.6**

---

### Property 19: Audit Log Immutability

*For any* Audit_Log entry already written, every attempt to update or delete that entry — regardless of the requesting user's role — SHALL be rejected by the system.

**Validates: Requirements 6.4**

---

### Property 20: Session Idle Timeout

*For any* user session, the session SHALL be terminated if and only if the session has been idle for more than 15 consecutive minutes; sessions idle for 15 minutes or less SHALL remain active.

**Validates: Requirements 6.5**

---

### Property 21: Input Sanitization

*For any* API request whose string parameters contain SQL injection, XSS, or shell injection payloads, the system SHALL either reject the request or strip the dangerous content before processing — the payload SHALL never reach the database or be reflected in a response in its original form.

**Validates: Requirements 6.6**

---

### Property 22: Summary Panel Accuracy

*For any* dataset state, the summary panel values (total active constructoras, credit answer counts by status, last-updated timestamp) SHALL equal the values computed directly from the underlying data at the time of the last refresh.

**Validates: Requirements 7.3**

---

### Property 23: Health Check Response Correctness

*For any* combination of dependent service states (database, Redis, Celery, LLM provider), the `/health` endpoint SHALL return HTTP 200 if and only if all critical dependencies are reachable, and HTTP 503 if any critical dependency is unavailable.

**Validates: Requirements 7.4**

---

### Property 24: Error Payload No PII

*For any* unhandled front-end error occurring in a context where PII data is loaded in component state, the error payload sent to the centralized error-tracking service SHALL not contain any PII fields.

**Validates: Requirements 7.5**

---

## Error Handling

### Strategy Layers

| Layer | Mechanism |
|---|---|
| Input validation | Pydantic v2 models on every request body; FastAPI returns HTTP 422 with field-level messages |
| Auth errors | `JWTAuthMiddleware` returns HTTP 401; body contains only a stable error code (e.g., `token_expired`), no internals |
| Resource not found | HTTP 404 with `{"code": "not_found", "resource": "credit_answer"}` — no internal IDs in the message |
| Downstream errors | FastAPI wraps upstream exceptions in a `{"code": "upstream_error", "message": "..."}` envelope; original exception is logged to Sentry, not surfaced to the client |
| Rate limit | HTTP 429 + `Retry-After: <seconds>` header |
| AI agent failure | Celery task stores `FAILED` state with a human-readable reason; API returns it to the front-end so the user sees the descriptive message and retry/support options |
| Batch import errors | Per-record validation; partial success is accepted; response body separates `accepted` and `rejected` arrays |
| Front-end unhandled errors | `ErrorBoundary` intercepts; logs to Sentry with PII scrubbed; displays a user-friendly message |

### Error Response Envelope

```json
{
  "code": "validation_error",
  "message": "RUT already exists",
  "details": [
    { "field": "rut", "issue": "duplicate_value" }
  ]
}
```

Stack traces, internal hostnames, database names, and service URLs are never included in any response body.

---

## Testing Strategy

### Dual Testing Approach

The testing strategy combines unit/example-based tests for specific behaviors with property-based tests for universal invariants. Both are required for complete coverage.

### Unit and Example-Based Tests

Focused on specific scenarios, integration points, and edge cases:

- Authentication flows: login, refresh, revoke, lockout, idle timeout
- CRUD operations on Constructora and Credit_Answer resources
- CSV export with various column configurations
- AI agent error paths (service failure, insufficient data)
- UI rendering at specific viewport widths (1024 px, 1440 px, 2560 px)
- Loading indicator appearance for operations exceeding 500 ms

**Front-end:** Vitest + React Testing Library; Playwright for E2E  
**Back-end:** pytest + httpx for async FastAPI tests  

### Property-Based Tests

Property-based tests cover the 24 correctness properties defined in the previous section. Each test generates random inputs via the PBT library and runs a minimum of 100 iterations.

**Library:** [Hypothesis](https://hypothesis.readthedocs.io/) (Python, back-end) and [fast-check](https://fast-check.dev/) (TypeScript, front-end)

**Test configuration:**

```python
# Example: Property 11 — PII Masking Invariant
# Feature: credito-hipotecario-dashboard, Property 11: PII masking invariant
@given(
    first_name=st.text(min_size=1, alphabet=st.characters(whitelist_categories=("L",))),
    last_name=st.text(min_size=1, alphabet=st.characters(whitelist_categories=("L",))),
    rut=st.text(min_size=5, max_size=12),
)
@settings(max_examples=100)
def test_pii_masking_invariant(first_name, last_name, rut):
    masked_name = mask_applicant_name(f"{first_name} {last_name}")
    assert masked_name == f"{first_name} {last_name[0]}."
    masked_rut = mask_rut(rut)
    assert masked_rut.endswith(rut[-4:])
    assert "*" in masked_rut
```

Each property test file includes a comment at the top referencing the design property:

```
# Feature: credito-hipotecario-dashboard, Property {N}: {property_text}
```

### Integration Tests

For infrastructure-touching behavior that does not benefit from iteration:

- `/health` endpoint against a real PostgreSQL + Redis container (1–2 examples per dependency failure scenario)
- AI analysis completion within 60 seconds for a 10 000-record dataset (Requirement 4.2)
- TLS configuration verification
- OpenAPI spec availability at `/docs`
- Deprecated endpoint version returns deprecation header

**Tool:** pytest with Docker Compose service fixtures.

### Test Coverage Targets

| Layer | Target |
|---|---|
| Core business logic (masking, filtering, ranking, pagination) | 95 % line coverage |
| API endpoint handlers | 90 % line coverage |
| Front-end components | 80 % line coverage |
| Property tests | 100 % of correctness properties have at least one test |
