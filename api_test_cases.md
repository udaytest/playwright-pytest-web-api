# REST API test cases

The executable scenarios live in `tests/test_api_scenarios.py`. Parameterized scenarios apply to every named resource. Successful CRUD and bulk operations are non-mutating according to the playground's published OpenAPI description.

| Case group | Coverage | Expected result |
|---|---|---|
| API-OPENAPI-01 | Contract version and expected route/method inventory | OpenAPI 3.x, API 1.0.0, required paths and verbs present |
| API-STATUS-01, API-STATS-01 | Health and platform stats | HTTP 200; valid JSON envelope; status is operational |
| API-*-LIST | Paginated GET for each of the 15 resources | HTTP 200; data array, result count within limit, request metadata |
| API-*-SEARCH | Search + sort + order + limit query for each resource | HTTP 200; data array and at most five records |
| API-*-GET | GET resource by ID 1 | HTTP 200; object data with `id` 1 |
| API-*-CREATE | POST valid sample payload for each resource | HTTP 201; JSON data object and `req_` request ID |
| API-*-PUT / API-*-PATCH | PUT and PATCH resource ID 1 | HTTP 200; JSON data object and metadata |
| API-*-DELETE | DELETE resource ID 1 | HTTP 204 |
| API-*-BULK-POST / API-*-BULK-DELETE | Bulk create and bulk delete each resource | HTTP 201 / HTTP 200 with response metadata |
| API-*-NOT-FOUND | GET nonexistent ID 999999 for each resource | HTTP 404; structured error envelope |
| API-*-VALIDATION | POST empty object to each resource | HTTP 422; structured validation error |
| API-AUTH-LOGIN-01 | Login with published demo account | HTTP 200; non-empty access and refresh tokens |
| API-AUTH-LOGIN-02 | Wrong password | HTTP 401; structured error |
| API-AUTH-ME-01 | Current user with no bearer token | HTTP 401; structured error |
| API-AUTH-FLOW-01 | Login, bearer-protected current user, refresh | 200 for each valid flow step |
| API-AUTH-REGISTER-01 | Register with generated unique email | HTTP 201 |
| API-AUTH-LOGOUT-01 | Logout request | HTTP 200 |
| API-SIM-STATUS-01 / API-SIM-ERROR-01 | Requested status and always-500 simulators | HTTP 500; requested-status body and/or structured error envelope with request metadata |
| API-SIM-RATE-01 | Rate-limit simulator | HTTP 429; positive `Retry-After`; `RATE_LIMITED` error code |
| API-SIM-UNSTABLE-01 | Random response simulator | Either HTTP 200 or HTTP 503 |
| API-SIM-DELAY-01 / API-SIM-TIMEOUT-01 | Delayed response and short client timeout | Delayed request completes; 10-second simulator is caught by 1-second client timeout |
| API-SIM-INVALID-JSON-01 | Malformed JSON | HTTP 200, but JSON decoding raises `ValueError` |
| API-SIM-EMPTY-01 / API-SIM-NULL-01 | Empty and JSON-null bodies | Empty bytes / parsed `None` respectively |
| API-SIM-HEADERS-01 / API-SIM-ECHO-01 | Header echo and POST request echo | Custom header, method, query, and JSON payload are reflected |
| API-FILE-UPLOAD-01 | Upload temporary text fixture | HTTP 201 with JSON data object |
| API-FILE-DOWNLOAD-01 | Download sample users CSV | HTTP 200, CSV content type, non-empty comma-delimited body |
| API-AVATAR-01 | Download sample SVG | HTTP 200, SVG content type and SVG body |

## Scope note

The API has 15 CRUD domains plus auth, simulation, files, and utility operations. Tests exercise those routes without high concurrency. The schema declares mutation success and validation response codes but does not publish per-domain field-level JSON schemas; payloads therefore follow the playground's request examples rather than claiming stricter contract validation. SOAP is absent from the source contract.