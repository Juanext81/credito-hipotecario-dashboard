# Requirements Document

## Introduction

The Crédito Hipotecario Dashboard is a full-stack web application for managing mortgage credit answers and responses across multiple construction companies (constructoras). The system provides a centralized control panel where banking staff can view, administer, and analyze mortgage credit information per constructora. An embedded AI agent supports analysis and cross-constructora insight generation. All data is treated as private banking information and protected accordingly.

## Glossary

- **Dashboard**: The web-based front-end application providing the management interface.
- **Crédito_Hipotecario**: A mortgage credit product managed within the system.
- **Constructora**: A real estate developer or construction company whose mortgage credit records are tracked in the system.
- **Credit_Answer**: A formal response (approval, rejection, pending, or conditional) issued for a mortgage credit application.
- **AI_Agent**: The embedded artificial-intelligence component that analyzes credit data and surfaces insights across constructoras.
- **API_Gateway**: The back-end service layer that exposes endpoints to external systems and internal front-end clients.
- **User**: An authenticated banking staff member accessing the Dashboard.
- **Admin**: A privileged User with rights to manage constructora configurations and user accounts.
- **Audit_Log**: An immutable record of every state-changing action performed by a User or the AI_Agent.
- **PII**: Personally Identifiable Information belonging to mortgage applicants.
- **Token**: A short-lived credential (JWT) issued upon successful authentication.

---

## Requirements

### Requirement 1: User Authentication and Authorization

**User Story:** As a banking staff member, I want to log in securely, so that only authorized personnel can access mortgage credit data.

#### Acceptance Criteria

1. WHEN a User submits valid credentials, THE Dashboard SHALL issue a Token with a maximum lifetime of 8 hours.
2. WHEN a Token expires or is revoked, THE Dashboard SHALL redirect the User to the login page and discard all locally cached data.
3. IF a User submits invalid credentials three consecutive times, THEN THE Dashboard SHALL lock that account for 30 minutes and notify the Admin.
4. THE Dashboard SHALL enforce role-based access control with at minimum two roles: User and Admin.
5. WHEN an unauthenticated request reaches the API_Gateway, THE API_Gateway SHALL return HTTP 401 without exposing internal service details.

---

### Requirement 2: Constructora Management

**User Story:** As an Admin, I want to register and configure constructoras, so that credit data can be organized and filtered per real estate developer.

#### Acceptance Criteria

1. THE Dashboard SHALL allow an Admin to create, update, and deactivate a Constructora record.
2. WHEN a Constructora is deactivated, THE Dashboard SHALL retain all historical Credit_Answer records associated with that Constructora in read-only mode.
3. THE Dashboard SHALL display a searchable, paginated list of all active Constructoras with at least the following attributes: name, RUT (tax ID), status, and date of last activity.
4. IF a Constructora with a duplicate RUT is submitted, THEN THE API_Gateway SHALL return a descriptive validation error without creating a duplicate record.
5. WHEN an Admin updates a Constructora record, THE Dashboard SHALL write an entry to the Audit_Log containing the Admin's identity, timestamp, and the fields changed.

---

### Requirement 3: Credit Answer Management

**User Story:** As a User, I want to view and manage mortgage credit answers per constructora, so that I can track the status of each application efficiently.

#### Acceptance Criteria

1. THE Dashboard SHALL display Credit_Answer records filterable by Constructora, status (approved, rejected, pending, conditional), and date range.
2. WHEN a User changes the status of a Credit_Answer, THE Dashboard SHALL record the previous status, the new status, the User's identity, and a UTC timestamp in the Audit_Log.
3. THE Dashboard SHALL present each Credit_Answer with at minimum: application ID, applicant name (masked to first name and last initial), requested amount, status, and assigned Constructora.
4. WHEN a User exports a filtered list of Credit_Answer records, THE Dashboard SHALL generate a CSV file containing only the columns visible in the current view.
5. IF a Credit_Answer record cannot be loaded due to a backend error, THEN THE Dashboard SHALL display a descriptive error message and log the failure without exposing stack traces or internal service URLs to the User.
6. WHERE pagination is enabled, THE Dashboard SHALL load Credit_Answer records in pages of 25 by default, with a User-selectable page size of 25, 50, or 100.

---

### Requirement 4: AI Agent Analysis

**User Story:** As a User, I want an AI agent to analyze credit data across constructoras, so that I can quickly identify trends, anomalies, and actionable insights.

#### Acceptance Criteria

1. THE AI_Agent SHALL analyze Credit_Answer data across all active Constructoras and produce a summary report on demand.
2. WHEN a User requests an AI_Agent analysis, THE Dashboard SHALL display a progress indicator and return results within 60 seconds for datasets of up to 10,000 Credit_Answer records.
3. THE AI_Agent SHALL identify and surface the top five Constructoras by approval rate, rejection rate, and pending volume in each summary report.
4. WHEN the AI_Agent detects an anomaly (a Constructora whose approval rate deviates more than two standard deviations from the mean across all Constructoras), THE Dashboard SHALL highlight that Constructora with a visual indicator and a plain-language explanation.
5. THE AI_Agent SHALL accept natural-language queries from the User and return structured answers referencing specific Credit_Answer records or Constructora aggregates.
6. IF the AI_Agent cannot process a query due to insufficient data or a service error, THEN THE Dashboard SHALL display a descriptive message and offer the User the option to retry or contact support.
7. THE AI_Agent SHALL operate only on anonymized or aggregated data; THE AI_Agent SHALL NOT process or store raw PII.

---

### Requirement 5: API Interconnections

**User Story:** As an integration engineer, I want documented API endpoints that expose credit data, so that external systems can extract and synchronize information securely.

#### Acceptance Criteria

1. THE API_Gateway SHALL expose RESTful endpoints for creating, reading, updating, and deactivating Credit_Answer records and Constructora records.
2. WHEN an external system calls an API_Gateway endpoint without a valid Token, THE API_Gateway SHALL return HTTP 401 without exposing internal service details.
3. THE API_Gateway SHALL enforce a rate limit of 1,000 requests per minute per authenticated client; IF a client exceeds this limit, THEN THE API_Gateway SHALL return HTTP 429 with a Retry-After header.
4. THE API_Gateway SHALL version its endpoints using a URL path prefix (e.g., `/v1/`); WHEN a deprecated version is called, THE API_Gateway SHALL return a deprecation warning header alongside the response.
5. THE API_Gateway SHALL produce an OpenAPI 3.0 specification document accessible at `/docs` to authenticated clients.
6. WHEN an external system submits a batch import of Credit_Answer records, THE API_Gateway SHALL validate each record and return a structured response listing accepted records and rejected records with per-record error messages.

---

### Requirement 6: Security and Data Privacy

**User Story:** As a compliance officer, I want all private banking data to be handled securely, so that the system meets regulatory obligations and protects applicant PII.

#### Acceptance Criteria

1. THE Dashboard SHALL transmit all data over HTTPS (TLS 1.2 or higher); THE Dashboard SHALL NOT transmit sensitive data over unencrypted connections.
2. THE API_Gateway SHALL store all PII fields at rest using AES-256 encryption.
3. WHEN a User accesses a Credit_Answer record, THE Dashboard SHALL mask the applicant's full name to first name and last initial, and mask the national ID (RUT) to the last four digits.
4. THE Audit_Log SHALL be append-only; no User, including an Admin, SHALL be able to delete or modify Audit_Log entries through the Dashboard.
5. WHEN a User session is idle for more than 15 consecutive minutes, THE Dashboard SHALL automatically terminate the session and require re-authentication.
6. THE API_Gateway SHALL sanitize all input received from external clients to prevent injection attacks before processing or persisting the data.
7. WHERE a third-party AI service is used to power the AI_Agent, THE Dashboard SHALL transmit only anonymized or aggregated data to that service and SHALL NOT transmit raw PII.

---

### Requirement 7: Dashboard Usability and Observability

**User Story:** As a banking staff member, I want a responsive and observable web interface, so that I can work efficiently and the operations team can monitor system health.

#### Acceptance Criteria

1. THE Dashboard SHALL render correctly on screen widths from 1024 px to 2560 px without horizontal scrolling.
2. WHEN a data operation (load, save, export) takes longer than 500 ms, THE Dashboard SHALL display a loading indicator until the operation completes or fails.
3. THE Dashboard SHALL display a summary panel on the main screen showing: total active Constructoras, total Credit_Answer records by status (approved, rejected, pending, conditional), and the last-updated timestamp.
4. THE API_Gateway SHALL expose a health-check endpoint at `/health` that returns HTTP 200 with service status when all dependent services are reachable, and HTTP 503 when any critical dependency is unavailable.
5. WHEN an unhandled error occurs in the front-end application, THE Dashboard SHALL log the error to a centralized error-tracking service without sending PII in the error payload.
