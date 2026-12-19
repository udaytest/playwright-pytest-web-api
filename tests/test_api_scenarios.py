from __future__ import annotations

import os
import time
import uuid
from collections.abc import Iterator
from typing import Any

import pytest
from playwright.sync_api import APIRequestContext, APIResponse, Playwright

API_BASE_URL = os.getenv("API_BASE_URL", "https://api.qaautomationlabs.com/v1").rstrip("/") + "/"

# The playground documents that write requests return realistic responses without
# mutating its shared seed data. Keep requests sequential and use only these documented
# fixture values; do not generate load or perform destructive data changes.
RESOURCE_PAYLOADS: dict[str, dict[str, Any]] = {
    "users": {"firstName": "API", "lastName": "Tester", "email": "api.tester@example.com"},
    "products": {"name": "API test product", "price": 19.95},
    "orders": {"customerId": 1, "items": [{"productId": 1, "quantity": 1}]},
    "customers": {"name": "API Test Customer", "email": "api.customer@example.com"},
    "employees": {"firstName": "API", "lastName": "Tester", "department": "QA"},
    "payments": {"orderId": "api-test-order", "amount": 19.95, "method": "card"},
    "accounts": {"holder": "API Test User", "type": "checking"},
    "patients": {"name": "API Test Patient", "dateOfBirth": "1990-01-02"},
    "flights": {"origin": "SFO", "destination": "JFK", "departure": "2027-01-15T10:00:00Z"},
    "books": {"title": "API Test Book", "author": "API Tester"},
    "inventory": {"sku": "API-TEST-001", "warehouse": "QA", "quantity": 5},
    "notifications": {"userId": 1, "channel": "email", "message": "API test notification"},
    "carts": {"customerId": 1, "items": [{"productId": 1, "quantity": 1}]},
    "reports": {"name": "API Test Report", "type": "summary"},
    "webhooks": {"url": "https://example.com/api-test-webhook", "event": "order.created"},
}


def _case_params(operation: str, requirement: str, summary: str) -> list[Any]:
    return [
        pytest.param(
            resource,
            payload,
            id=f"{resource}-{operation}",
            marks=pytest.mark.case(
                f"API-{resource.upper()}-{operation.upper()}",
                requirement,
                f"{summary}: {resource}",
            ),
        )
        for resource, payload in RESOURCE_PAYLOADS.items()
    ]


class _VersionedRequestContext:
    """Keep leading-slash endpoint paths relative to the configured API version."""

    def __init__(self, context: APIRequestContext) -> None:
        self._context = context

    def __getattr__(self, name: str) -> Any:
        request = getattr(self._context, name)
        if name not in {"get", "post", "put", "patch", "delete"}:
            return request

        def request_in_versioned_base(path: str, *args: Any, **kwargs: Any) -> Any:
            return request(path.lstrip("/"), *args, **kwargs)

        return request_in_versioned_base


@pytest.fixture(scope="session")
def api_request(playwright: Playwright) -> Iterator[_VersionedRequestContext]:
    context = playwright.request.new_context(
        base_url=API_BASE_URL,
        timeout=15_000,
        extra_http_headers={"Accept": "application/json"},
    )
    yield _VersionedRequestContext(context)
    context.dispose()


def _json(response: APIResponse) -> Any:
    assert "application/json" in response.headers.get("content-type", "").lower(), (
        f"Expected JSON content type, got {response.headers.get('content-type')!r}; "
        f"body={response.text()[:500]!r}"
    )
    return response.json()


def _assert_success_envelope(response: APIResponse, expected_status: int) -> dict[str, Any]:
    assert response.status == expected_status, (
        f"Expected HTTP {expected_status}, got {response.status}: {response.text()[:800]}"
    )
    body = _json(response)
    assert isinstance(body, dict), f"Expected JSON object, got {type(body).__name__}"
    meta = body.get("meta")
    assert isinstance(meta, dict), f"Expected response meta object, got {body!r}"
    assert str(meta.get("requestId", "")).startswith("req_"), f"Missing request ID: {body!r}"
    return body


def _assert_error_envelope(response: APIResponse, expected_status: int) -> dict[str, Any]:
    assert response.status == expected_status, (
        f"Expected HTTP {expected_status}, got {response.status}: {response.text()[:800]}"
    )
    body = _json(response)
    assert isinstance(body, dict) and isinstance(body.get("error"), dict), (
        f"Expected structured error envelope, got {body!r}"
    )
    assert isinstance(body.get("meta"), dict), f"Expected error metadata: {body!r}"
    return body


@pytest.mark.case("API-OPENAPI-01", "API-REQ-01", "Published OpenAPI contract is available and versioned")
def test_openapi_contract_is_available(api_request: APIRequestContext) -> None:
    response = api_request.get("/openapi.json")
    assert response.status == 200
    spec = response.json()
    assert spec["openapi"].startswith("3.")
    assert spec["info"]["version"] == "1.0.0"
    paths = spec["paths"]
    expected_paths = {
        "/users", "/products", "/orders", "/customers", "/employees", "/payments",
        "/accounts", "/patients", "/flights", "/books", "/inventory", "/notifications",
        "/carts", "/reports", "/webhooks", "/auth/login", "/simulate/status/{code}",
        "/files/upload", "/files/download/{id}", "/status", "/stats",
    }
    assert expected_paths <= paths.keys()
    for path in ("/users", "/products", "/orders", "/customers", "/employees", "/payments",
                 "/accounts", "/patients", "/flights", "/books", "/inventory", "/notifications",
                 "/carts", "/reports", "/webhooks"):
        assert {"get", "post"} <= paths[path].keys()
        assert {"get", "put", "patch", "delete"} <= paths[f"{path}/{{id}}"].keys()
        assert {"post", "delete"} <= paths[f"{path}/bulk"].keys()


@pytest.mark.case("API-STATUS-01", "API-REQ-02", "Health endpoint reports operational status")
def test_health_status(api_request: APIRequestContext) -> None:
    body = _assert_success_envelope(api_request.get("/status"), 200)
    assert body["data"]["status"] == "operational"


@pytest.mark.case("API-STATS-01", "API-REQ-02", "Platform stats endpoint returns a data object")
def test_platform_stats(api_request: APIRequestContext) -> None:
    body = _assert_success_envelope(api_request.get("/stats"), 200)
    assert isinstance(body.get("data"), dict)


@pytest.mark.parametrize("resource,payload", _case_params("LIST", "API-REQ-03", "List paginated records"))
def test_list_records(api_request: APIRequestContext, resource: str, payload: dict[str, Any]) -> None:
    del payload
    body = _assert_success_envelope(api_request.get(f"/{resource}", params={"page": 1, "limit": 3}), 200)
    assert isinstance(body.get("data"), list), f"Expected data array: {body!r}"
    assert len(body["data"]) <= 3


@pytest.mark.parametrize("resource,payload", _case_params("SEARCH", "API-REQ-04", "Filter, sort, and paginate records"))
def test_search_sort_and_pagination(api_request: APIRequestContext, resource: str, payload: dict[str, Any]) -> None:
    del payload
    body = _assert_success_envelope(
        api_request.get(f"/{resource}", params={"q": "a", "sort": "id", "order": "desc", "limit": 5}), 200
    )
    assert isinstance(body.get("data"), list)
    assert len(body["data"]) <= 5


@pytest.mark.parametrize("resource,payload", _case_params("GET", "API-REQ-03", "Retrieve a record by ID"))
def test_get_record_by_id(api_request: APIRequestContext, resource: str, payload: dict[str, Any]) -> None:
    del payload
    body = _assert_success_envelope(api_request.get(f"/{resource}/1"), 200)
    assert isinstance(body.get("data"), dict)
    assert body["data"].get("id") == 1


@pytest.mark.parametrize("resource,payload", _case_params("CREATE", "API-REQ-05", "Create a record"))
def test_create_record(api_request: APIRequestContext, resource: str, payload: dict[str, Any]) -> None:
    response = api_request.post(f"/{resource}", data=payload)
    body = _assert_success_envelope(response, 201)
    assert isinstance(body.get("data"), dict)


@pytest.mark.parametrize("resource,payload", _case_params("PUT", "API-REQ-05", "Replace a record with PUT"))
def test_replace_record(api_request: APIRequestContext, resource: str, payload: dict[str, Any]) -> None:
    body = _assert_success_envelope(api_request.put(f"/{resource}/1", data=payload), 200)
    assert isinstance(body.get("data"), dict)


@pytest.mark.parametrize("resource,payload", _case_params("PATCH", "API-REQ-05", "Partially update a record with PATCH"))
def test_patch_record(api_request: APIRequestContext, resource: str, payload: dict[str, Any]) -> None:
    body = _assert_success_envelope(api_request.patch(f"/{resource}/1", data={"id": 1}), 200)
    assert isinstance(body.get("data"), dict)


@pytest.mark.parametrize("resource,payload", _case_params("DELETE", "API-REQ-05", "Delete a record"))
def test_delete_record(api_request: APIRequestContext, resource: str, payload: dict[str, Any]) -> None:
    del payload
    response = api_request.delete(f"/{resource}/1")
    assert response.status == 204, f"Expected HTTP 204, got {response.status}: {response.text()[:500]}"


@pytest.mark.parametrize("resource,payload", _case_params("BULK-POST", "API-REQ-06", "Bulk-create records"))
def test_bulk_create_records(api_request: APIRequestContext, resource: str, payload: dict[str, Any]) -> None:
    body = _assert_success_envelope(api_request.post(f"/{resource}/bulk", data={"items": [payload, payload]}), 201)
    assert isinstance(body.get("data"), (list, dict))


@pytest.mark.parametrize("resource,payload", _case_params("BULK-DELETE", "API-REQ-06", "Bulk-delete records"))
def test_bulk_delete_records(api_request: APIRequestContext, resource: str, payload: dict[str, Any]) -> None:
    del payload
    body = _assert_success_envelope(api_request.delete(f"/{resource}/bulk"), 200)
    assert "data" in body


@pytest.mark.parametrize("resource,payload", _case_params("NOT-FOUND", "API-REQ-07", "Unknown record ID returns 404"))
def test_unknown_record_returns_404(api_request: APIRequestContext, resource: str, payload: dict[str, Any]) -> None:
    del payload
    body = _assert_error_envelope(api_request.get(f"/{resource}/999999"), 404)
    assert body["error"].get("status") == 404


@pytest.mark.parametrize("resource,payload", _case_params("VALIDATION", "API-REQ-07", "Invalid create payload returns 422"))
def test_invalid_create_payload_returns_422(api_request: APIRequestContext, resource: str, payload: dict[str, Any]) -> None:
    del payload
    body = _assert_error_envelope(api_request.post(f"/{resource}", data={}), 422)
    assert body["error"].get("status") == 422


@pytest.mark.case("API-AUTH-LOGIN-01", "API-REQ-08", "Demo credentials return access and refresh tokens")
def test_login_returns_tokens(api_request: APIRequestContext) -> None:
    response = api_request.post("/auth/login", data={"email": "qa@demo.io", "password": "Password123"})
    body = _assert_success_envelope(response, 200)
    assert isinstance(body["data"].get("accessToken"), str) and body["data"]["accessToken"]
    assert isinstance(body["data"].get("refreshToken"), str) and body["data"]["refreshToken"]


@pytest.mark.case("API-AUTH-LOGIN-02", "API-REQ-09", "Invalid credentials return 401")
def test_invalid_login_returns_401(api_request: APIRequestContext) -> None:
    body = _assert_error_envelope(
        api_request.post("/auth/login", data={"email": "qa@demo.io", "password": "wrong-password"}), 401
    )
    assert body["error"].get("status") == 401


@pytest.mark.case("API-AUTH-ME-01", "API-REQ-08", "Current-user endpoint rejects missing bearer token")
def test_current_user_requires_bearer_token(api_request: APIRequestContext) -> None:
    body = _assert_error_envelope(api_request.get("/auth/me"), 401)
    assert body["error"].get("status") == 401


@pytest.mark.case("API-AUTH-FLOW-01", "API-REQ-08", "Login token authorizes current-user request and refresh")
def test_authenticated_user_and_token_refresh(api_request: APIRequestContext) -> None:
    login = _assert_success_envelope(
        api_request.post("/auth/login", data={"email": "qa@demo.io", "password": "Password123"}), 200
    )
    access_token = login["data"]["accessToken"]
    refresh_token = login["data"]["refreshToken"]
    me = _assert_success_envelope(api_request.get("/auth/me", headers={"Authorization": f"Bearer {access_token}"}), 200)
    assert isinstance(me.get("data"), dict)
    refreshed = _assert_success_envelope(api_request.post("/auth/refresh", data={"refreshToken": refresh_token}), 200)
    assert isinstance(refreshed["data"].get("accessToken"), str)


@pytest.mark.case("API-AUTH-REGISTER-01", "API-REQ-08", "Register accepts a unique valid user")
def test_register_user(api_request: APIRequestContext) -> None:
    email = f"playwright-{uuid.uuid4().hex[:12]}@example.com"
    body = _assert_success_envelope(
        api_request.post("/auth/register", data={"name": "Playwright API Tester", "email": email, "password": "Password123"}),
        201,
    )
    assert isinstance(body.get("data"), dict)


@pytest.mark.case("API-AUTH-LOGOUT-01", "API-REQ-08", "Logout endpoint returns success")
def test_logout(api_request: APIRequestContext) -> None:
    body = _assert_success_envelope(api_request.post("/auth/logout", data={}), 200)
    assert "data" in body


@pytest.mark.case("API-SIM-STATUS-01", "API-REQ-10", "Status simulator returns the requested server error")
def test_status_simulator_returns_500(api_request: APIRequestContext) -> None:
    response = api_request.get("/simulate/status/500")
    assert response.status == 500
    body = _json(response)
    assert body.get("requested") == 500
    assert body.get("message") == "Internal Server Error"
    assert isinstance(body.get("meta"), dict)
    assert str(body["meta"].get("requestId", "")).startswith("req_")


@pytest.mark.case("API-SIM-ERROR-01", "API-REQ-10", "Always-error simulator returns 500")
def test_error_simulator_returns_500(api_request: APIRequestContext) -> None:
    body = _assert_error_envelope(api_request.get("/simulate/error"), 500)
    assert body["error"].get("status") == 500


@pytest.mark.case("API-SIM-RATE-01", "API-REQ-10", "Rate-limit simulator returns 429 and Retry-After")
def test_rate_limit_has_retry_after(api_request: APIRequestContext) -> None:
    response = api_request.get("/simulate/rate-limit")
    body = _assert_error_envelope(response, 429)
    assert int(response.headers.get("retry-after", "0")) > 0
    assert body["error"].get("code") == "RATE_LIMITED"


@pytest.mark.case("API-SIM-UNSTABLE-01", "API-REQ-10", "Unstable simulator returns either success or service unavailable")
def test_unstable_simulator_status_is_documented(api_request: APIRequestContext) -> None:
    response = api_request.get("/simulate/unstable")
    assert response.status in {200, 503}, f"Unexpected status {response.status}: {response.text()[:500]}"
    if response.status == 200:
        _assert_success_envelope(response, 200)
    else:
        _assert_error_envelope(response, 503)


@pytest.mark.case("API-SIM-DELAY-01", "API-REQ-10", "Delay simulator honors a bounded delay")
def test_delay_simulator(api_request: APIRequestContext) -> None:
    started = time.monotonic()
    response = api_request.get("/simulate/delay/2", timeout=8_000)
    elapsed = time.monotonic() - started
    _assert_success_envelope(response, 200)
    assert elapsed >= 1.5, f"Expected about a two-second delay, observed {elapsed:.2f}s"
    assert elapsed < 8


@pytest.mark.case("API-SIM-TIMEOUT-01", "API-REQ-10", "Timeout simulator is bounded by the client timeout")
def test_timeout_simulator_is_caught_by_client_timeout(api_request: APIRequestContext) -> None:
    from playwright.sync_api import TimeoutError as PlaywrightTimeoutError

    started = time.monotonic()
    with pytest.raises(PlaywrightTimeoutError):
        api_request.get("/simulate/timeout", timeout=1_000)
    assert time.monotonic() - started < 5


@pytest.mark.case("API-SIM-INVALID-JSON-01", "API-REQ-10", "Malformed JSON response is detected")
def test_invalid_json_simulator(api_request: APIRequestContext) -> None:
    response = api_request.get("/simulate/invalid-json")
    assert response.status == 200
    assert "application/json" in response.headers.get("content-type", "").lower()
    with pytest.raises(ValueError):
        response.json()


@pytest.mark.case("API-SIM-EMPTY-01", "API-REQ-10", "Empty response body is handled")
def test_empty_body_simulator(api_request: APIRequestContext) -> None:
    response = api_request.get("/simulate/empty")
    assert response.status == 200
    assert response.body() == b""


@pytest.mark.case("API-SIM-NULL-01", "API-REQ-10", "Literal JSON null response is handled")
def test_null_body_simulator(api_request: APIRequestContext) -> None:
    response = api_request.get("/simulate/null")
    assert response.status == 200
    assert response.json() is None


@pytest.mark.case("API-SIM-HEADERS-01", "API-REQ-10", "Header echo returns request headers")
def test_header_echo(api_request: APIRequestContext) -> None:
    response = api_request.get("/simulate/headers", headers={"X-Test-Run": "playwright-api"})
    body = _assert_success_envelope(response, 200)
    returned_headers = {key.lower(): value for key, value in body["data"]["yourHeaders"].items()}
    assert returned_headers.get("x-test-run") == "playwright-api"


@pytest.mark.case("API-SIM-ECHO-01", "API-REQ-10", "Echo endpoint reflects request method, query, and JSON body")
def test_request_echo(api_request: APIRequestContext) -> None:
    response = api_request.post("/simulate/echo?source=pytest", data={"message": "hello", "count": 2})
    body = _assert_success_envelope(response, 200)
    assert body["data"].get("method") == "POST"
    assert body["data"].get("query", {}).get("source") == "pytest"
    assert body["data"].get("body") == {"message": "hello", "count": 2}


@pytest.mark.case("API-FILE-UPLOAD-01", "API-REQ-11", "Multipart upload accepts a small text fixture")
def test_file_upload(api_request: APIRequestContext, tmp_path: Any) -> None:
    upload = tmp_path / "api-playwright-upload.txt"
    upload.write_text("safe API automation fixture", encoding="utf-8")
    response = api_request.post(
        "/files/upload",
        multipart={"file": {"name": upload.name, "mimeType": "text/plain", "buffer": upload.read_bytes()}},
    )
    body = _assert_success_envelope(response, 201)
    assert isinstance(body.get("data"), dict)


@pytest.mark.case("API-FILE-DOWNLOAD-01", "API-REQ-11", "CSV download returns a non-empty CSV file")
def test_csv_download(api_request: APIRequestContext) -> None:
    response = api_request.get("/files/download/users")
    assert response.status == 200
    assert "text/csv" in response.headers.get("content-type", "").lower()
    assert response.body()
    assert b"," in response.body()


@pytest.mark.case("API-AVATAR-01", "API-REQ-11", "Sample SVG avatar returns an image")
def test_svg_avatar(api_request: APIRequestContext) -> None:
    response = api_request.get("/avatars/u1.svg")
    assert response.status == 200
    assert "image/svg+xml" in response.headers.get("content-type", "").lower()
    assert b"<svg" in response.body()[:500]


if __name__ == "__main__":
    raise SystemExit(pytest.main([__file__, "-q"]))
