## Purpose

Define the baseline API contract requirements shared by repository-owned HTTP endpoints.

## Requirements

### Requirement: HTTP APIs must use explicit versioned routes
Repository-owned HTTP APIs MUST expose versioned routes so that breaking changes can be managed safely.

#### Scenario: Registering a new HTTP endpoint
- **WHEN** a new backend API endpoint is introduced
- **THEN** its route MUST live under a versioned prefix such as `/api/v1/`
- **AND** breaking changes MUST be introduced through a new version rather than silently changing the existing contract

### Requirement: JSON responses must use the shared envelope
Backend API responses MUST follow one unified response structure (`internal/interfaces/http/response.Envelope`).

#### Scenario: Returning a successful response
- **WHEN** an endpoint returns success data
- **THEN** the JSON body MUST include `code`, `message`, and `data`
- **AND** `code` MUST be `0`
- **AND** `message` MUST use the shared success value `success`

#### Scenario: Returning a paginated response
- **WHEN** an endpoint returns paginated data
- **THEN** the response MUST include the standard envelope fields
- **AND** the response MUST include a `page` object with `page`, `pageSize`, `total`, and `pages`

#### Scenario: Returning an error response
- **WHEN** an endpoint returns an error
- **THEN** the JSON body MUST include a business `code` and a localized, user-facing `message` that describes the known cause and an appropriate next action
- **AND** the response MUST include `detail` when the endpoint contract defines additional safe, structured context, such as a public field name

### Requirement: Pagination inputs must be normalized
Paginated endpoints MUST apply shared pagination semantics.

#### Scenario: Accepting pagination query parameters
- **WHEN** an endpoint supports pagination
- **THEN** `page` MUST be one-based with a default of `1`
- **AND** `pageSize` MUST default to `20`
- **AND** `pageSize` MUST NOT exceed `100` unless the spec for that capability states otherwise

### Requirement: Business error codes must follow shared repository ranges
Repository-owned HTTP APIs MUST allocate business error codes from the shared numbering scheme so clients can interpret errors consistently across modules.

#### Scenario: Introducing a new business error code
- **WHEN** a backend module defines or returns a new business error code
- **THEN** the code MUST follow the `XXYYYY` format
- **AND** `XX` MUST be `10` for common errors or an allocated business domain from `20` to `99`; `11`–`19` are reserved
- **AND** `YYYY` MUST identify a module-local sequence between `0001` and `9999`
- **AND** shared common errors MUST remain in the `10XXXX` range (for example `100001` invalid parameter, `100002` unauthorized, `100003` forbidden, `100004` not found, `100005` internal error)

#### Scenario: Allocating a domain or adding an error
- **WHEN** introducing a failure that requires a different user action
- **THEN** reuse a common code if its meaning and recovery action fit; otherwise allocate a sequence in the owning business domain
- **AND** allocate by business capability, independent of endpoint, database, service dependency, or HTTP status
- **AND** register the prefix once in `backend/internal/interfaces/http/response/catalog.go` (`domainPrefixes`: `10=common`, `20=sample` initially)
- **AND** register a named code and a catalog entry with its domain-prefixed key, HTTP status, English and Simplified Chinese messages in the same change
- **AND** a published code MUST retain its meaning and ownership; retired codes MUST remain reserved

#### Scenario: Mapping a failure at the HTTP boundary
- **WHEN** a domain or application operation returns a known business failure
- **THEN** the handler MUST identify its error type (including wrapped errors) and select a registered code
- **AND** domain and application code MUST remain independent of HTTP, locale and user-facing translations
- **AND** an unclassified internal failure MUST map to HTTP 500 / `100005`; log its cause server-side and omit internal diagnostics from both `message` and `detail`

### Requirement: Backend error messages must follow the requested language
The backend MUST use one error catalog and the shared response helpers for all repository-owned JSON error responses.

#### Scenario: Returning a localized error
- **WHEN** a request fails, negotiate `Accept-Language` with support for `zh-CN` and `en`; missing or unsupported preferences default to English
- **THEN** the same failure MUST keep its business code and HTTP status in every language
- **AND** set `Content-Language` to the selected translation and include `Accept-Language` in `Vary`
- **AND** unknown codes passed to the helper MUST yield the safe internal error and omit details
- **AND** add handler contract tests for new failure mappings; the catalog test MUST check domain ownership, valid error status, unique keys and complete supported translations

#### Scenario: Displaying an API failure in a client
- **WHEN** a response contains a valid nonzero business code and user message, including on non-2xx responses
- **THEN** the shared API client MUST preserve the code and display the server message in the UI
- **AND** frontend flows that branch on a failure MUST use its code, independently of wording or locale
- **AND** clients MUST send their selected language and use local fallback text for timeouts, network failures and invalid gateway responses
- **AND** a client MUST NOT recommend blindly resubmitting a write whose outcome is unknown

### Requirement: Shared API response helpers must preserve canonical field names
Repository-owned HTTP APIs MUST keep shared response helpers and DTOs aligned with the canonical response envelope.

#### Scenario: Adding or updating shared response helpers
- **WHEN** shared response wrapper types or helper functions are introduced or changed
- **THEN** success helpers MUST emit `code`, `message`, and `data`
- **AND** paginated helpers (when introduced) MUST emit the canonical `page` shape with `page`, `pageSize`, `total`, and `pages`
- **AND** error helpers MUST preserve `code`, `message`, and optional `detail`

### Requirement: OpenAPI / Swagger generation is an optional extension
The starter template does not bundle `swaggo/swag` by default; OpenAPI / Swagger generation is opt-in per project.

#### Scenario: Adopting Swagger documentation in a derived project
- **WHEN** a project explicitly opts into `swaggo/swag`
- **THEN** API metadata annotations MUST live in `backend/cmd/main.go` with `@BasePath` matching the active versioned prefix
- **AND** generated artifacts MUST be written under `backend/docs/` and treated as generated output rather than hand-edited source
- **AND** handler annotations MUST stay in sync with the implemented routes and responses
