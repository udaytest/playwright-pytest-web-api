# Playwright Test Automation — UI and REST API

Python automation project demonstrating browser-based UI testing and HTTP API testing with **Playwright**, **pytest**, and a custom per-run HTML reporting hook. It targets public practice environments and records traceable outcomes for each test case.

> The UI and API suites call live third-party practice services. Their content, availability, latency, or behavior may change independently of this repository.

## What the project demonstrates

- **Browser automation:** Playwright locators, role-based assertions, page navigation, dialogs, file uploads, drag-and-drop, hover, double-click, keyboard interaction, and pytest fixtures.
- **API automation:** Playwright `APIRequestContext`, REST methods, JSON and error envelopes, query parameters, bearer authentication, multipart requests, non-JSON responses, and timeout/failure handling.
- **Test design:** pytest parametrization, requirement-linked case metadata, positive and negative scenarios, temporary upload files, isolated browser pages, and environment-based target configuration.
- **Reporting:** pytest lifecycle hooks collect each case's result and failure details. Every test run creates a timestamped folder with a self-contained HTML report and a live-updating command/history text file.

## Test suites

| Suite | File | Target | Coverage |
|---|---|---|---|
| UI browser tests | [tests/test_scenarios.py](tests/test_scenarios.py) | [Automation Testing Practice](https://testautomationpractice.blogspot.com/) | 16 scenarios: forms, uploads, tables, pagination, buttons, dialogs, hover menus, copy, drag/drop, slider, dropdown, and links |
| REST API tests | [tests/test_api_scenarios.py](tests/test_api_scenarios.py) | [QA Automation Labs API](https://api.qaautomationlabs.com/) | 188 pytest cases across 15 CRUD domains, authentication, failure simulators, files, health, stats, and OpenAPI contract checks |

Case catalogs and requirement traceability:

- UI requirements: [requirements.md](requirements.md)
- UI test cases: [test_cases.md](test_cases.md)
- API requirements: [api_requirements.md](api_requirements.md)
- API test cases: [api_test_cases.md](api_test_cases.md)

## Architecture

```text
pytest invocation / VS Code Testing view / editor Run Python File
                         |
                 tests/test_*.py
             /                         \\
 Playwright Page fixture          APIRequestContext
 UI practice website             API practice service
             \                         /
              pytest hooks in tests/conftest.py
                            |
        test-runs/<run-id>/
          |-- test-report.html
          `-- run-command.txt
```

- **UI suite:** pytest-playwright supplies a fresh `page` fixture; the autouse fixture navigates to `BASE_URL` before each test.
- **API suite:** Playwright's synchronous request context targets `API_BASE_URL`. A small path adapter keeps endpoint paths under `/v1` when Playwright resolves leading-slash paths.
- **Case metadata:** `@pytest.mark.case(case_id, requirement_id, summary)` feeds the report's traceability fields.
- **Run artifacts:** `tests/conftest.py` creates the unique output folder at pytest startup, appends timestamped test lifecycle events to `run-command.txt`, and writes the HTML report at session end. The history file is flushed on every event so it can be followed while tests run.
- **No SOAP endpoints:** The API site's published OpenAPI contract documents REST and file endpoints, but no SOAP service. No SOAP requests are fabricated or sent to REST routes.

## Repository map

```text
.
├── .vscode/settings.json       # pytest discovery and workspace interpreter
├── tests/
│   ├── conftest.py             # fixtures, case aggregation, live log, HTML report
│   ├── test_scenarios.py       # browser/UI tests
│   ├── test_api_scenarios.py   # REST API tests
│   └── openapi.yaml            # provider-published API contract snapshot
├── api_requirements.md         # API requirement traceability
├── api_test_cases.md           # API scenario catalog
├── requirements.md             # UI requirements
├── test_cases.md               # UI scenario catalog
├── pytest.ini                  # pytest discovery, markers, default options
├── requirements.txt            # Python dependencies
└── README.md
```

The OpenAPI snapshot in `tests/openapi.yaml` is for human reference; the OpenAPI test fetches the provider's current JSON contract at run time. The snapshot is authored/published by QA Automation Labs, not by this project.

## Requirements

- Python 3.10 or later (project dependencies: `pytest`, `pytest-playwright`, `playwright`)
- VS Code Python and Python Environments extensions are useful for editor test discovery and interpreter selection.
- Chromium browser binaries for UI tests. API-only tests do not require a browser binary, but still use Playwright's API request support.

## Setup

1. Open this folder in VS Code or a terminal.
2. Create and activate a virtual environment.
3. Install dependencies: `pip install -r requirements.txt`
4. Install Chromium for browser tests: `playwright install chromium`

## Run tests

```powershell
# All UI and API tests
pytest

# Only UI tests
pytest tests/test_scenarios.py

# Only REST API tests
pytest tests/test_api_scenarios.py

# Select cases by pytest expression
pytest -k "auth or pagination"

# Run UI tests headed
pytest tests/test_scenarios.py --headed
```

The most recent standalone suite runs produced **16 UI passes** and **188 API passes** (204 across the two runs). Because targets are public live services, this is a point-in-time result, not a guarantee of future uptime or identical behavior.

### Run from VS Code

- **Testing view:** pytest discovery is configured for the `tests` folder. Use Run/Play on a whole suite or an individual discovered test. If needed, run **Python: Configure Tests**, choose **pytest**, then refresh discovery.
- **Editor Run Python File:** Open either test module and use the top-right Run Python File action. Each module has a `pytest.main()` entry point so it runs tests rather than merely defining test functions.
- **Interpreter:** Workspace settings point to `.venv/Scripts/python.exe` on Windows.

## Reports and command history

Every pytest session creates a new folder under `test-runs/` named with its timestamp/run ID. It contains:

- `test-report.html` — standalone report with totals, case/requirement IDs, status filters, search, failure details, and screenshots when a browser page is available.
- `run-command.txt` — exact pytest command, working directory, output path, and timestamped session start, collection count, each test start and setup/call/teardown result/duration, and final totals/status.

The command log is appended and flushed during execution. You can open it before the test run completes to follow progress. To change the HTML filename, for example: `pytest --html-report=api-report.html`; the report remains inside that run's unique directory.

## Configuration

| Variable / option | Purpose | Default |
|---|---|---|
| `BASE_URL` | UI practice site URL | `https://testautomationpractice.blogspot.com/` |
| `API_BASE_URL` | Versioned API base URL | `https://api.qaautomationlabs.com/v1` |
| `--html-report=NAME.html` | Report filename within that run's output folder | `test-report.html` |

## Scope and responsible use

- Tests target the public practice services named above. Set `BASE_URL` or `API_BASE_URL` only to a system you own or are authorized to test.
- The API practice site describes its writes as returning realistic responses without mutating its shared seed data. Tests are sequential and do not load-test the service.
- The UI suite checks observable browser behavior; it does not claim backend persistence or test the website's internal implementation.
- Dynamic third-party content can make tests brittle. Failures should first be checked against the live target and its current documentation.

## Repository hygiene

Generated run folders, reports, Python caches, and the local virtual environment are excluded by [.gitignore](.gitignore). Do not commit credentials, local environment files, or generated run artifacts unless they have been reviewed and intentionally sanitized.

## License and third-party material

The MIT license in [LICENSE](LICENSE) applies to original project code and documentation authored for this repository. It does not relicense third-party websites, their API/data, or the provider-published OpenAPI snapshot in `tests/openapi.yaml`; consult their respective terms before reusing that material.
