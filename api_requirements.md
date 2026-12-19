# REST API test requirements

## Source and target

- **Source of truth:** Published OpenAPI document at `https://api.qaautomationlabs.com/v1/openapi.json` (OpenAPI 3.0.3, API 1.0.0), checked against the public playground description.
- **Base URL:** `https://api.qaautomationlabs.com/v1`; override with `API_BASE_URL` for another compatible deployment.
- **Protocol:** REST/JSON over HTTPS, with multipart upload and CSV/SVG response checks. The published contract contains no SOAP service or SOAP operations; SOAP tests are therefore not applicable and the suite does not send SOAP payloads to REST routes.
- **Write safety:** The published OpenAPI description says write operations return realistic responses without mutating shared seed data. Tests use low-volume, sequential requests and documented example shapes. They do not perform load testing.

## Functional requirements

| ID | Requirement |
|---|---|
| API-REQ-01 | The OpenAPI document is reachable, valid JSON, versioned, and declares all expected domain routes and methods. |
| API-REQ-02 | Health and platform-stat endpoints return successful JSON response envelopes; health reports `operational`. |
| API-REQ-03 | Each of 15 collection resources supports paginated list and get-by-ID operations with the expected envelope and data types. |
| API-REQ-04 | Collection list endpoints accept search, sort, order, and limit query parameters and honor the requested result limit. |
| API-REQ-05 | Each collection resource supports create, PUT replace, PATCH update, and DELETE, with documented success statuses. |
| API-REQ-06 | Each collection resource supports bulk create and bulk delete with documented statuses. |
| API-REQ-07 | Unknown IDs return a structured 404 error; empty invalid create payloads return structured 422 validation errors. |
| API-REQ-08 | Demo login returns access/refresh JWTs, a valid access token authorizes `/auth/me`, refresh returns a new access token, registration accepts a unique account, and logout succeeds. |
| API-REQ-09 | Invalid login credentials and unauthenticated access to `/auth/me` return structured 401 errors. |
| API-REQ-10 | Failure simulators are correctly handled: requested 500, always-500, bounded delayed response, client timeout, 429/Retry-After, unstable 200/503, malformed JSON, empty body, literal null, header echo, and request echo. |
| API-REQ-11 | Multipart upload accepts a small temporary text file; the download endpoint returns CSV; the avatar endpoint returns SVG. |

## Domain resources

The CRUD/bulk requirements apply to: users, products, orders, customers, employees, payments, accounts, patients, flights, books, inventory, notifications, carts, reports, and webhooks.

## Quality and reporting requirements

- Use Playwright's `APIRequestContext`, pytest, and synchronous, low-volume requests.
- Keep report metadata on every case (`case_id`, requirement ID, and summary).
- Generate a self-contained interactive HTML report and a live-updating `run-command.txt` in a unique `test-runs/<run-id>/` directory for every run; the text file records timestamped session/collection/test-phase events and final status, and `--html-report` selects the report filename within that run directory.
- Report request/assertion failures with the response details available to the test reporter; do not make unsupported SOAP requests.