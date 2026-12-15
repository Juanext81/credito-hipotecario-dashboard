# Implementation Plan: Crédito Hipotecario Dashboard

## Overview

Build a full-stack mortgage credit management system: a Next.js 14 frontend, a FastAPI backend with JWT/RBAC, PostgreSQL 16 with AES-256 encrypted PII, Redis for rate limiting and session storage, Celery workers for async AI analysis, and a LangChain/LangGraph AI agent. The property-based test suite covers all 24 correctness properties defined in the design document.

## Tasks

- [x] 1. Repository structure and shared tooling
  - Initialise monorepo with two top-level workspaces: `frontend/` (Next.js 14, TypeScript) and `backend/` (Python 3.12, FastAPI)
  - Add `docker-compose.yml` defining services: `postgres`, `redis`, `celery-worker`, `api`, `frontend`
  - Create `backend/pyproject.toml` with dependencies: FastAPI, Uvicorn, SQLAlchemy 2, Alembic, psycopg[binary], redis, celery, hypothesis, httpx, pytest, pytest-asyncio, python-jose, passlib, pydantic[email], langchain, langgraph, slowapi
  - Create `frontend/package.json` with dependencies: next@14, react, react-dom, typescript, tailwindcss, @tanstack/react-table, fast-check, vitest, @testing-library/react, playwright
  - Add `.env.example` listing all required environment variables: `DATABASE_URL`, `REDIS_URL`, `JWT_PRIVATE_KEY`, `JWT_PUBLIC_KEY`, `PII_ENCRYPTION_KEY`, `LLM_API_KEY`, `LLM_PROVIDER`, `SENTRY_DSN`
  - _Requirements: 1.1, 5.1, 6.1, 6.2_

- [ ] 2. Database schema, migrations, and permissions
  - [x] 2.1 Write Alembic initial migration creating tables `user`, `constructora`, `credit_answer`, `audit_log`, `refresh_token` with all columns and constraints from the ER diagram
    - Enable `pgcrypto` extension; define `applicant_name_enc` and `applicant_rut_enc` as `BYTEA` columns
    - Add `UNIQUE` constraint on `constructora.rut`
    - _Requirements: 2.4, 6.2_
  - [x] 2.2 Write migration that creates PostgreSQL roles `app_rw`, `app_ai`, `app_ro` with the GRANT/REVOKE profile from the design; configure Row-Level Security on `audit_log` to block UPDATE and DELETE for all application roles
    - _Requirements: 6.4_
  - [x] 2.3 Write migration creating views `v_constructora_stats` and `v_credit_answers_anon` that contain no raw PII columns; grant SELECT to `app_ai` on these views only
    - _Requirements: 4.7, 6.7_
  - [ ]* 2.4 Write property test for duplicate-RUT rejection (Property 7)
    - **Property 7: Duplicate RUT Rejection**
    - **Validates: Requirements 2.4**

- [x] 3. Authentication service (backend)
  - [x] 3.1 Implement RS256 JWT issuance in `backend/app/auth/tokens.py`: `create_access_token(user_id, role) -> str` (exp = now + 8 h) and `decode_access_token(token) -> TokenPayload`
    - Load private/public key from environment variables
    - _Requirements: 1.1_
  - [ ]* 3.2 Write property test for token lifetime bound (Property 1)
    - **Property 1: Token Lifetime Bound**
    - **Validates: Requirements 1.1**
  - [x] 3.3 Implement failed-login counter and account lockout in `backend/app/auth/lockout.py`: increment counter on failure, lock account for 30 minutes on third consecutive failure, reset counter on successful login; persist state in `user.failed_login_count` and `user.locked_until`
    - _Requirements: 1.3_
  - [ ]* 3.4 Write property test for lockout on third consecutive failure (Property 2)
    - **Property 2: Lockout on Third Consecutive Failure**
    - **Validates: Requirements 1.3**
  - [x] 3.5 Implement refresh token storage and rotation in `backend/app/auth/refresh.py`: hash token before storing; invalidate old token on rotation; store server-side in `refresh_token` table
    - _Requirements: 1.1, 1.2_
  - [x] 3.6 Wire `/v1/auth/login`, `/v1/auth/refresh`, `/v1/auth/revoke` route handlers in `backend/app/routers/auth.py`
    - _Requirements: 1.1, 1.2_

- [x] 4. FastAPI middleware stack
  - [x] 4.1 Implement `JWTAuthMiddleware` in `backend/app/middleware/auth.py`: validate RS256 token on every non-public route; populate `request.state.user`; return HTTP 401 with stable error code on failure (no internals)
    - _Requirements: 1.5, 5.2_
  - [ ]* 4.2 Write property test for unauthenticated request rejection (Property 4)
    - **Property 4: Unauthenticated Request Rejection**
    - **Validates: Requirements 1.5, 5.2**
  - [x] 4.3 Implement `RBACMiddleware` in `backend/app/middleware/rbac.py`: define permission map (endpoint × method → required role); enforce consistently for every route
    - _Requirements: 1.4_
  - [ ]* 4.4 Write property test for RBAC authorization consistency (Property 3)
    - **Property 3: RBAC Authorization Consistency**
    - **Validates: Requirements 1.4**
  - [x] 4.5 Implement `RateLimitMiddleware` in `backend/app/middleware/rate_limit.py` using slowapi + Redis sliding-window counter at 1 000 req/min per authenticated client; return HTTP 429 with `Retry-After` header on breach
    - _Requirements: 5.3_
  - [ ]* 4.6 Write property test for rate limit enforcement (Property 17)
    - **Property 17: Rate Limit Enforcement**
    - **Validates: Requirements 5.3**
  - [x] 4.7 Implement `InputSanitizationMiddleware` in `backend/app/middleware/sanitize.py`: strip HTML/script from all string fields; rely on SQLAlchemy parameterized queries to prevent SQL injection
    - _Requirements: 6.6_
  - [ ]* 4.8 Write property test for input sanitization (Property 21)
    - **Property 21: Input Sanitization**
    - **Validates: Requirements 6.6**
  - [x] 4.9 Register `TrustedHostMiddleware` and `HTTPSRedirectMiddleware` in `backend/app/main.py`; assemble the full middleware stack in the order specified in the design
    - _Requirements: 6.1_

- [x] 5. Checkpoint — Auth and middleware baseline
  - Ensure all tests pass, ask the user if questions arise.

- [x] 6. Constructora CRUD (backend)
  - [x] 6.1 Implement Pydantic v2 request/response models for Constructora in `backend/app/schemas/constructora.py`
    - _Requirements: 2.1, 2.3_
  - [x] 6.2 Implement SQLAlchemy model `Constructora` in `backend/app/models/constructora.py`
    - _Requirements: 2.1_
  - [x] 6.3 Implement service layer `backend/app/services/constructora.py`: create, update, soft-deactivate (set `status = inactive`); on deactivation, freeze all associated `credit_answer` records to read-only via a `is_read_only` flag; write Audit_Log entry on every mutation
    - _Requirements: 2.1, 2.2, 2.5_
  - [ ]* 6.4 Write property test for deactivated constructora preserving all records (Property 5)
    - **Property 5: Deactivated Constructora Preserves All Records**
    - **Validates: Requirements 2.2**
  - [ ]* 6.5 Write property test for constructora list required fields (Property 6)
    - **Property 6: Constructora List Contains All Required Fields**
    - **Validates: Requirements 2.3**
  - [ ]* 6.6 Write property test for audit log completeness on admin updates (Property 8)
    - **Property 8: Audit Log Completeness on Admin Updates**
    - **Validates: Requirements 2.5**
  - [x] 6.7 Wire `GET /v1/constructoras`, `POST /v1/constructoras`, `PATCH /v1/constructoras/{id}`, `DELETE /v1/constructoras/{id}` router in `backend/app/routers/constructoras.py`; implement server-side pagination and search
    - _Requirements: 2.1, 2.3, 2.4_

- [x] 7. PII encryption and masking utilities
  - [x] 7.1 Implement `backend/app/utils/crypto.py`: `encrypt_pii(plaintext: str) -> bytes` using `pgcrypto`-compatible AES-256 symmetric encryption with the key from `PII_ENCRYPTION_KEY`; `decrypt_pii(ciphertext: bytes) -> str`
    - _Requirements: 6.2_
  - [x] 7.2 Implement `backend/app/utils/masking.py`: `mask_applicant_name(full_name: str) -> str` returning `"FirstName L."` format; `mask_rut(rut: str) -> str` returning last four characters preceded by asterisks
    - _Requirements: 3.3, 6.3_
  - [ ]* 7.3 Write property test for PII masking invariant (Property 11)
    - **Property 11: PII Masking Invariant**
    - **Validates: Requirements 3.3, 6.3**

- [x] 8. Credit Answer CRUD (backend)
  - [x] 8.1 Implement Pydantic v2 models for Credit Answer in `backend/app/schemas/credit_answer.py`; masked-output schema applies `mask_applicant_name` and `mask_rut` before serialization
    - _Requirements: 3.3_
  - [x] 8.2 Implement SQLAlchemy model `CreditAnswer` in `backend/app/models/credit_answer.py`; encrypt PII on write via `encrypt_pii`; decrypt on read via `decrypt_pii`
    - _Requirements: 6.2_
  - [x] 8.3 Implement service layer `backend/app/services/credit_answer.py`: list with filter + pagination (constructora, status, date range); status update (write Audit_Log); CSV export (columns matching filter view)
    - _Requirements: 3.1, 3.2, 3.4, 3.6_
  - [ ]* 8.4 Write property test for filter correctness (Property 9)
    - **Property 9: Filter Correctness**
    - **Validates: Requirements 3.1**
  - [ ]* 8.5 Write property test for status change audit completeness (Property 10)
    - **Property 10: Status Change Audit Completeness**
    - **Validates: Requirements 3.2**
  - [ ]* 8.6 Write property test for CSV export column consistency (Property 12)
    - **Property 12: CSV Export Column Consistency**
    - **Validates: Requirements 3.4**
  - [ ]* 8.7 Write property test for pagination covering all records exactly once (Property 13)
    - **Property 13: Pagination Covers All Records Exactly Once**
    - **Validates: Requirements 3.6**
  - [x] 8.8 Wire `GET /v1/credit-answers`, `GET /v1/credit-answers/{id}`, `PATCH /v1/credit-answers/{id}/status`, `GET /v1/credit-answers/export` router in `backend/app/routers/credit_answers.py`
    - _Requirements: 3.1, 3.2, 3.4, 3.5, 3.6_

- [x] 9. Audit Log enforcement
  - [x] 9.1 Implement `backend/app/services/audit.py`: `append_audit_entry(actor_id, role, action, resource_type, resource_id, before, after)` — INSERT only via `app_rw` role; no update or delete paths exist in this service
    - _Requirements: 6.4_
  - [ ]* 9.2 Write property test for audit log immutability (Property 19)
    - **Property 19: Audit Log Immutability**
    - **Validates: Requirements 6.4**

- [x] 10. Batch import endpoint
  - [x] 10.1 Implement `POST /v1/import/credit-answers` router in `backend/app/routers/batch_import.py`: validate each record individually with Pydantic v2; encrypt PII for valid records; return `{"accepted": [...], "rejected": [{record, errors}]}` envelope
    - _Requirements: 5.6_
  - [ ]* 10.2 Write property test for batch import validation completeness (Property 18)
    - **Property 18: Batch Import Validation Completeness**
    - **Validates: Requirements 5.6**

- [x] 11. Health check and OpenAPI spec endpoint
  - Implement `GET /health` in `backend/app/routers/health.py`: probe PostgreSQL, Redis, and Celery; return HTTP 200 with `{"status": "ok"}` if all reachable, HTTP 503 if any critical dependency is unavailable
  - Guard `GET /docs` OpenAPI endpoint with JWT auth middleware
  - Add `GET /v1/` version prefix; add deprecation warning header middleware for future deprecated versions
  - _Requirements: 5.4, 5.5, 7.4_

- [x] 12. Checkpoint — Backend API complete
  - Ensure all tests pass, ask the user if questions arise.

- [x] 13. AI Agent — Celery tasks and LangChain tools
  - [x] 13.1 Implement Celery app configuration in `backend/app/worker/celery_app.py` using Redis as broker and result backend
    - _Requirements: 4.1, 4.2_
  - [x] 13.2 Implement four LangChain tools in `backend/app/agent/tools.py`: `get_constructora_stats`, `get_top_constructoras`, `detect_anomalies`, `search_credit_answers` — each queries only `v_constructora_stats` or `v_credit_answers_anon` via `app_ai` DB role
    - _Requirements: 4.1, 4.3, 4.4, 4.7_
  - [ ]* 13.3 Write property test for AI ranking correctness (Property 14)
    - **Property 14: AI Ranking Correctness**
    - **Validates: Requirements 4.3**
  - [ ]* 13.4 Write property test for anomaly detection correctness (Property 15)
    - **Property 15: Anomaly Detection Correctness**
    - **Validates: Requirements 4.4**
  - [x] 13.5 Implement `detect_anomalies` Python function in `backend/app/agent/stats.py`: compute mean and standard deviation of approval rates across all constructoras; flag those with |rate − mean| > 2σ
    - _Requirements: 4.4_
  - [x] 13.6 Implement LangGraph agent in `backend/app/agent/graph.py`: wire the four tools; configure the agent to accept natural-language queries; ensure outbound LLM requests contain only tool outputs (aggregated/anonymized), never raw PII
    - _Requirements: 4.1, 4.5, 4.7_
  - [ ]* 13.7 Write property test for AI agent no-PII leakage (Property 16)
    - **Property 16: AI Agent No PII Leakage**
    - **Validates: Requirements 4.7, 6.7**
  - [x] 13.8 Implement Celery task `run_ai_analysis` in `backend/app/worker/tasks.py`: invoke the LangGraph agent; store progress updates and final result in Redis; mark task `FAILED` with human-readable reason on error
    - _Requirements: 4.1, 4.2, 4.6_
  - [x] 13.9 Wire `POST /v1/ai/analyze`, `GET /v1/ai/analyze/{task_id}/status`, `POST /v1/ai/query` router in `backend/app/routers/ai.py`; stream progress via Server-Sent Events on the status endpoint
    - _Requirements: 4.1, 4.2, 4.5, 4.6_

- [x] 14. Checkpoint — AI agent complete
  - Ensure all tests pass, ask the user if questions arise.

- [x] 15. Next.js project setup and authentication shell
  - [x] 15.1 Scaffold `frontend/` with Next.js 14 App Router, TypeScript, Tailwind CSS; configure `next.config.ts` to proxy `/api/*` route handlers to FastAPI internal URL
    - _Requirements: 7.1_
  - [x] 15.2 Implement `AuthProvider` in `frontend/src/providers/AuthProvider.tsx`: store access token in React context (never localStorage); store refresh token in `HttpOnly` cookie via a Next.js Route Handler; expose `signIn`, `signOut`, `refreshToken` helpers
    - _Requirements: 1.1, 1.2_
  - [x] 15.3 Implement `SessionWatcher` component in `frontend/src/components/SessionWatcher.tsx`: detect user activity events; start a 15-minute idle timer on mount; call `signOut()` and clear in-memory token on expiry
    - _Requirements: 6.5_
  - [ ]* 15.4 Write fast-check property test for session idle timeout (Property 20)
    - **Property 20: Session Idle Timeout**
    - **Validates: Requirements 6.5**
  - [x] 15.5 Implement `ErrorBoundary` component in `frontend/src/components/ErrorBoundary.tsx`: catch unhandled React errors; scrub PII fields before sending payload to Sentry; display user-friendly fallback UI
    - _Requirements: 7.5_
  - [ ]* 15.6 Write fast-check property test for error payload no-PII (Property 24)
    - **Property 24: Error Payload No PII**
    - **Validates: Requirements 7.5**
  - [x] 15.7 Implement Next.js Route Handlers in `frontend/src/app/api/` that attach the access token server-side before proxying to FastAPI; implement the refresh flow transparently
    - _Requirements: 1.1, 1.2_

- [x] 16. Constructora management UI
  - [x] 16.1 Implement `ConstructoraTable` component in `frontend/src/components/ConstructoraTable.tsx`: paginated, searchable table using `@tanstack/react-table`; columns: name, RUT, status, last activity date; deactivation action visible only to Admin role
    - _Requirements: 2.1, 2.3_
  - [x] 16.2 Implement create/edit Constructora form component with client-side Zod validation; call `POST /api/constructoras` and `PATCH /api/constructoras/{id}` through the BFF layer
    - _Requirements: 2.1, 2.4_

- [x] 17. Credit Answer management UI
  - [x] 17.1 Implement `CreditAnswerTable` component in `frontend/src/components/CreditAnswerTable.tsx`: filterable by constructora, status, date range; masked PII fields rendered using the same masking logic as the backend; pagination with 25/50/100 page-size selector
    - _Requirements: 3.1, 3.3, 3.5, 3.6_
  - [x] 17.2 Implement `ExportButton` component in `frontend/src/components/ExportButton.tsx`: read current filter state and visible column list; call `GET /api/credit-answers/export`; trigger browser file download
    - _Requirements: 3.4_
  - [ ]* 17.3 Write fast-check property test for CSV export column consistency (front-end, Property 12)
    - **Property 12 (front-end): CSV Export Column Consistency**
    - **Validates: Requirements 3.4**

- [x] 18. AI Agent panel UI
  - [x] 18.1 Implement `AIAgentPanel` component in `frontend/src/components/AIAgentPanel.tsx`: natural-language query input; call `POST /api/ai/query` or `POST /api/ai/analyze`; subscribe to SSE progress stream from `GET /api/ai/analyze/{task_id}/status`; display spinner while awaiting results
    - _Requirements: 4.1, 4.2, 4.5, 4.6_
  - [x] 18.2 Display top-5 Constructora rankings (approval rate, rejection rate, pending volume) returned by the AI analysis; visually highlight anomalous constructoras with indicator and plain-language explanation
    - _Requirements: 4.3, 4.4_

- [x] 19. Summary panel and responsive layout
  - [x] 19.1 Implement `SummaryPanel` component in `frontend/src/components/SummaryPanel.tsx`: display total active constructoras, credit answer counts by status (approved/rejected/pending/conditional), and last-updated timestamp; poll or revalidate on data mutations
    - _Requirements: 7.3_
  - [ ]* 19.2 Write fast-check property test for summary panel accuracy (Property 22)
    - **Property 22: Summary Panel Accuracy**
    - **Validates: Requirements 7.3**
  - [x] 19.3 Apply Tailwind responsive utilities to the main layout to ensure correct rendering at 1024 px, 1440 px, and 2560 px screen widths without horizontal scrolling
    - _Requirements: 7.1_
  - [x] 19.4 Implement loading indicator logic in `frontend/src/hooks/useLoadingIndicator.ts`: for any data operation exceeding 500 ms, set a loading flag visible to relevant components
    - _Requirements: 7.2_

- [x] 20. Checkpoint — Frontend complete
  - Ensure all tests pass, ask the user if questions arise.

- [x] 21. Integration wiring and E2E tests
  - [x] 21.1 Add Playwright E2E test suite in `frontend/e2e/`: cover login, constructora CRUD, credit answer filtering and export, AI analysis request, session timeout; use a dedicated test database seeded via Docker Compose
    - _Requirements: 1.1, 2.1, 3.1, 3.4, 4.1, 6.5_
  - [x]* 21.2 Write pytest integration test for `/health` endpoint against live PostgreSQL + Redis containers (Property 23)
    - **Property 23: Health Check Response Correctness**
    - **Validates: Requirements 7.4**
  - [ ]* 21.3 Write pytest integration test verifying AI analysis completes within 60 seconds for a 10 000-record dataset (Requirement 4.2)
    - _Requirements: 4.2_
  - [ ]* 21.4 Write pytest integration test verifying TLS configuration and HTTPS redirect behaviour
    - _Requirements: 6.1_
  - [x]* 21.5 Write pytest integration test verifying OpenAPI spec is accessible at `/docs` for authenticated clients and returns HTTP 401 for unauthenticated requests
    - _Requirements: 5.5_
  - [x]* 21.6 Write pytest integration test verifying deprecated version endpoint returns `Deprecation` warning header
    - _Requirements: 5.4_

- [x] 22. Final checkpoint — Ensure all tests pass
  - Ensure all tests pass, ask the user if questions arise.

- [x] 23. Frontend Design System and Full UI Styling
  - [x] 23.1 Tailwind CSS theme configuration
    - Extend `tailwind.config.ts` with the full custom color palette under `colors.brand`:
      - Primary: `#F5C500` (golden yellow), `#FFD700` (bright yellow), `#FFF3B0` (light yellow tint)
      - Danger/Accent: `#C0392B` (deep red), `#E74C3C` (medium red), `#FADBD8` (light red tint)
      - Neutral: `#0D0D0D` (near-black), `#1A1A1A` (dark background), `#2C2C2C` (card surface), `#4A4A4A` (borders), `#F5F5F5` (off-white text)
      - Status: approved = `#F5C500`, rejected = `#C0392B`, pending = `#E67E22`, conditional = `#FFF3B0`
    - Define CSS custom properties in `frontend/src/styles/globals.css` for all palette tokens
    - Configure dark-mode strategy as `"class"` with `#0D0D0D` as the default background
    - Add custom font stack: Inter for body text, Space Grotesk for headings (via `next/font`)
    - _Requirements: 7.1_

  - [x] 23.2 Design system component library (base components)
    - Create `frontend/src/components/ui/Button.tsx`: variants = primary (yellow bg, black text), danger (red bg, white text), ghost (transparent, yellow border), disabled state; hover/focus ring in yellow
    - Create `frontend/src/components/ui/Badge.tsx`: status badges using the status color map; pill shape with uppercase label
    - Create `frontend/src/components/ui/Card.tsx`: dark surface (`#2C2C2C`), yellow top-border accent (4 px), subtle shadow; accepts header slot and body slot
    - Create `frontend/src/components/ui/Input.tsx`: dark background, yellow focus ring, red error-state border + message; label above; accessible aria attributes
    - Create `frontend/src/components/ui/Modal.tsx`: dark overlay (`#0D0D0D` at 80 % opacity), Card-based dialog, close button top-right, trap focus
    - Create `frontend/src/components/ui/Table.tsx`: dark header row (black bg, yellow text), alternating dark-gray rows, yellow hover highlight, sticky header
    - Create `frontend/src/components/ui/Spinner.tsx`: yellow animated ring, configurable size (sm/md/lg)
    - Create `frontend/src/components/ui/Tooltip.tsx`: dark background, yellow text, arrow indicator
    - Create `frontend/src/components/ui/Pagination.tsx`: black bg buttons, yellow active page, red disabled state; shows "page X of Y"
    - _Requirements: 7.1, 7.2_

  - [x] 23.3 Application shell and navigation layout
    - Create `frontend/src/components/layout/Sidebar.tsx`: fixed left sidebar, black background (`#0D0D0D`), yellow active nav item highlight, icons + labels for Dashboard, Constructoras, Credit Answers, AI Agent, Settings; collapsible on mobile
    - Create `frontend/src/components/layout/Header.tsx`: top bar with app logo (yellow on black), user avatar + role badge, sign-out button; idle timer countdown displayed in amber when < 3 min remaining
    - Create `frontend/src/components/layout/PageWrapper.tsx`: main content area with consistent padding, breadcrumb bar (yellow chevrons), page title in Space Grotesk
    - Create `frontend/src/app/dashboard/layout.tsx`: compose Sidebar + Header + PageWrapper; apply responsive grid at 1024/1440/2560 px breakpoints
    - _Requirements: 7.1_

  - [x] 23.4 Login page full styling and functionality
    - Create `frontend/src/app/login/page.tsx`: full-page centered layout on black background; large yellow brand logo/wordmark; email + password inputs using `Input` component; "Iniciar Sesión" primary Button; error banner (red bg, white text) for invalid credentials; lockout warning banner (amber) showing remaining lockout minutes; loading Spinner on submit
    - Wire to `AuthProvider.signIn()`; redirect to `/dashboard` on success
    - _Requirements: 1.1, 1.3_

  - [x] 23.5 Dashboard home page (SummaryPanel full styling)
    - Restyle `SummaryPanel` using the design system: four stat cards (one per status) using Card component; approved card has yellow accent, rejected card has red accent, pending card has amber accent, conditional card has light-yellow accent; each shows count + percentage of total
    - Add a sparkline-style trend indicator (last 7 days) per status card using a minimal SVG bar chart in yellow/red
    - Last-updated timestamp displayed in muted gray at bottom right
    - _Requirements: 7.3_

  - [x] 23.6 Constructora management page full styling and functionality
    - Restyle `ConstructoraTable` with the `Table` base component; status badge per row using `Badge`; deactivation button styled as `danger` variant Button with confirmation Modal (red header, warning icon, yellow confirm button)
    - Create/edit form in a slide-over panel (from right, dark background): full Zod-validated form using `Input` components; submit Button in primary yellow; inline field-level error messages in red
    - Empty state: centered illustration placeholder + yellow CTA button "Agregar Constructora"
    - Search bar: dark input, yellow search icon, clears on ESC
    - _Requirements: 2.1, 2.2, 2.3, 2.4_

  - [x] 23.7 Credit Answer management page full styling and functionality
    - Restyle `CreditAnswerTable` with sticky filter bar (black bg, yellow filter chips); each active filter shown as a dismissible yellow tag
    - Status column uses `Badge` component with the status color map
    - Masked PII fields displayed in a slightly dimmed color (`#4A4A4A` italic) to indicate they are masked
    - Row-level status change: inline dropdown (dark bg, yellow border) restricted by role; triggers a yellow toast notification on success, red toast on failure
    - `ExportButton` styled as ghost Button with download icon; shows Spinner while generating
    - Empty/no-results state: red icon + message "No se encontraron registros"
    - _Requirements: 3.1, 3.2, 3.3, 3.4, 3.5, 3.6_

  - [x] 23.8 AI Agent panel full styling and functionality
    - Restyle `AIAgentPanel` as a two-column layout: left = query input area; right = results area
    - Query input: large dark textarea (yellow border on focus), "Consultar" primary Button below; suggested query chips (yellow outline pills) for quick prompts
    - Progress display: animated yellow progress bar + status text ("Analizando datos...") while SSE streams
    - Results area: constructora ranking table using `Table` component with medal icons (gold=yellow, silver=gray, bronze=amber) for top 3
    - Anomaly cards: red-accented Card for each anomalous constructora; shows deviation value and plain-language explanation
    - Error state: red Card with retry Button (primary yellow) and "Contactar soporte" ghost Button
    - _Requirements: 4.1, 4.2, 4.3, 4.4, 4.5, 4.6_

  - [x] 23.9 Toast notification system
    - Create `frontend/src/components/ui/Toast.tsx` and `frontend/src/hooks/useToast.ts`: success toast (yellow bg, black text), error toast (red bg, white text), info toast (dark gray, yellow icon); auto-dismiss after 4 seconds; stack up to 3 toasts; accessible `aria-live` region
    - Integrate toast notifications into all CRUD operations and status changes across Constructora and Credit Answer pages
    - _Requirements: 7.2_

  - [ ]* 23.10 Responsive layout validation and accessibility audit
    - Verify all pages render without horizontal scroll at exactly 1024 px, 1440 px, and 2560 px using Playwright visual snapshot tests
    - Ensure all interactive elements have visible yellow focus rings (`outline: 2px solid #F5C500`)
    - Confirm color contrast ratio meets WCAG AA: yellow (`#F5C500`) on black (`#0D0D0D`) = 8.5:1 ✓; white on red (`#C0392B`) = 5.1:1 ✓
    - Add `aria-label` to all icon-only buttons; add `role="status"` to all Spinners and loading indicators
    - _Requirements: 7.1_

## Notes

- Tasks marked with `*` are optional and can be skipped for a faster MVP delivery.
- Each task references specific requirements for full traceability.
- Property-based tests cover all 24 correctness properties defined in the design document; each sub-task references the property number and requirement clause.
- Hypothesis is used for all Python backend property tests; fast-check is used for all TypeScript frontend property tests.
- Encryption key (`PII_ENCRYPTION_KEY`) and JWT key pair must be provisioned before running any test that touches the database.
- The AI agent (`app_ai` DB role) has SELECT access only to anonymized views — raw PII columns are never accessible to it.

## Task Dependency Graph

```json
{
  "waves": [
    { "id": 0, "tasks": ["1"] },
    { "id": 1, "tasks": ["2.1"] },
    { "id": 2, "tasks": ["2.2", "2.3"] },
    { "id": 3, "tasks": ["2.4", "7.1"] },
    { "id": 4, "tasks": ["3.1", "7.2"] },
    { "id": 5, "tasks": ["3.2", "3.3", "7.3"] },
    { "id": 6, "tasks": ["3.4", "3.5", "9.1"] },
    { "id": 7, "tasks": ["3.6", "9.2"] },
    { "id": 8, "tasks": ["4.1", "6.1", "6.2", "8.1", "8.2"] },
    { "id": 9, "tasks": ["4.2", "4.3", "6.3", "8.3"] },
    { "id": 10, "tasks": ["4.4", "4.5", "6.4", "6.5", "6.6", "8.4", "8.5", "8.6", "8.7"] },
    { "id": 11, "tasks": ["4.6", "4.7", "6.7", "8.8", "10.1"] },
    { "id": 12, "tasks": ["4.8", "4.9", "10.2"] },
    { "id": 13, "tasks": ["11"] },
    { "id": 14, "tasks": ["5"] },
    { "id": 15, "tasks": ["13.1", "13.5"] },
    { "id": 16, "tasks": ["13.2"] },
    { "id": 17, "tasks": ["13.3", "13.4", "13.6"] },
    { "id": 18, "tasks": ["13.7", "13.8"] },
    { "id": 19, "tasks": ["13.9"] },
    { "id": 20, "tasks": ["14"] },
    { "id": 21, "tasks": ["12"] },
    { "id": 22, "tasks": ["15.1"] },
    { "id": 23, "tasks": ["23.1"] },
    { "id": 24, "tasks": ["23.2", "23.3", "23.4", "23.5", "23.6", "23.7", "23.8", "23.9"] },
    { "id": 25, "tasks": ["23.10"] },
    { "id": 26, "tasks": ["15.2", "15.3", "15.5"] },
    { "id": 27, "tasks": ["15.4", "15.6", "15.7", "16.1"] },
    { "id": 28, "tasks": ["16.2", "17.1"] },
    { "id": 29, "tasks": ["17.2", "18.1", "19.1", "19.3", "19.4"] },
    { "id": 30, "tasks": ["17.3", "18.2", "19.2"] },
    { "id": 31, "tasks": ["20"] },
    { "id": 32, "tasks": ["21.1", "21.2", "21.3", "21.4", "21.5", "21.6"] },
    { "id": 33, "tasks": ["22"] }
  ]
}
```
