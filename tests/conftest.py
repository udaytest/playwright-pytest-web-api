from __future__ import annotations

import base64
import json
import shlex
import sys
from datetime import datetime
from html import escape
from pathlib import Path
from typing import Any

import pytest


def pytest_addoption(parser: pytest.Parser) -> None:
    parser.addoption(
        "--html-report",
        action="store",
        default=None,
        help="report filename (saved in a unique test-runs/<run-id> folder)",
    )


def pytest_configure(config: pytest.Config) -> None:
    config._case_report_records = {}  # type: ignore[attr-defined]
    run_started = datetime.now().astimezone()
    config._run_started_at = run_started  # type: ignore[attr-defined]
    run_id = run_started.strftime("%Y%m%d-%H%M%S-%f")
    run_dir = Path(config.rootpath) / "test-runs" / run_id
    run_dir.mkdir(parents=True, exist_ok=False)

    report_name = config.getoption("--html-report") or "test-report.html"
    report_path = Path(report_name).expanduser()
    if report_path.is_absolute():
        report_path = run_dir / report_path.name
    else:
        report_path = run_dir / report_path

    config._run_report_path = report_path  # type: ignore[attr-defined]
    config._run_command_path = run_dir / "run-command.txt"  # type: ignore[attr-defined]
    pytest_args = [str(argument) for argument in config.invocation_params.args]
    command = shlex.join([sys.executable, "-m", "pytest", *pytest_args])
    command_details = (
        f"Run ID: {run_id}\n"
        f"Working directory: {Path.cwd()}\n"
        f"Command: {command}\n"
        f"HTML report: {report_path}\n"
    )
    config._run_command_path.write_text(command_details, encoding="utf-8")  # type: ignore[attr-defined]


def _append_run_history(config: pytest.Config, message: str) -> None:
    history_path: Path = config._run_command_path  # type: ignore[attr-defined]
    timestamp = datetime.now().astimezone().strftime("%Y-%m-%d %H:%M:%S.%f %Z")
    with history_path.open("a", encoding="utf-8") as history:
        history.write(f"[{timestamp}] {message}\n")
        history.flush()


def pytest_sessionstart(session: pytest.Session) -> None:
    _append_run_history(session.config, "Pytest session started.")


def pytest_collection_finish(session: pytest.Session) -> None:
    _append_run_history(
        session.config,
        f"Collection finished: {len(session.items)} test cases selected.",
    )


def pytest_runtest_setup(item: pytest.Item) -> None:
    _append_run_history(item.config, f"START {item.nodeid}")


@pytest.hookimpl(hookwrapper=True)
def pytest_runtest_makereport(item: pytest.Item, call: pytest.CallInfo[Any]):
    outcome = yield
    report = outcome.get_result()
    records: dict[str, dict[str, Any]] = item.config._case_report_records  # type: ignore[attr-defined]
    marker = item.get_closest_marker("case")
    case_id, requirement_id, summary = marker.args if marker else (
        item.nodeid,
        "Unmapped",
        item.name,
    )
    record = records.setdefault(
        item.nodeid,
        {
            "case_id": str(case_id),
            "requirement_id": str(requirement_id),
            "summary": str(summary),
            "nodeid": item.nodeid,
            "outcomes": {},
            "error": "",
            "screenshot": "",
        },
    )
    record["outcomes"][report.when] = report.outcome
    _append_run_history(
        item.config,
        f"{item.nodeid} [{report.when}] {report.outcome.upper()} ({report.duration:.3f}s)",
    )

    if report.failed:
        record["error"] = str(report.longrepr)

    if report.when == "call" and "page" in getattr(item, "funcargs", {}):
        page = item.funcargs["page"]
        try:
            image = page.screenshot(full_page=True, animations="disabled")
            record["screenshot"] = "data:image/png;base64," + base64.b64encode(image).decode("ascii")
        except Exception as screenshot_error:  # noqa: BLE001 - report screenshot issues without masking test outcome
            detail = f"Screenshot capture failed: {screenshot_error}"
            record["error"] = f"{record['error']}\n{detail}".strip()


def pytest_sessionfinish(session: pytest.Session, exitstatus: int) -> None:
    config = session.config
    report_path: Path = config._run_report_path  # type: ignore[attr-defined]
    report_path.parent.mkdir(parents=True, exist_ok=True)

    records = list(config._case_report_records.values())  # type: ignore[attr-defined]
    for record in records:
        outcomes = record["outcomes"].values()
        if "failed" in outcomes:
            record["result"] = "FAILED"
        elif "skipped" in outcomes:
            record["result"] = "SKIPPED"
        else:
            record["result"] = "PASSED"
        record["error"] = record["error"] or ("No errors." if record["result"] == "PASSED" else "Test was skipped.")
        del record["outcomes"]

    payload = json.dumps(records, ensure_ascii=False).replace("<", "\\u003c")
    generated_at = datetime.now().astimezone().strftime("%Y-%m-%d %H:%M:%S %Z")
    report_path.write_text(_REPORT_HTML.replace("__REPORT_DATA__", payload).replace("__GENERATED_AT__", escape(generated_at)), encoding="utf-8")
    passed = sum(record["result"] == "PASSED" for record in records)
    failed = sum(record["result"] == "FAILED" for record in records)
    skipped = sum(record["result"] == "SKIPPED" for record in records)
    duration = (datetime.now().astimezone() - config._run_started_at).total_seconds()  # type: ignore[attr-defined]
    _append_run_history(
        config,
        f"Pytest session finished: exit status {exitstatus}; total={len(records)}, "
        f"passed={passed}, failed={failed}, skipped={skipped}, duration={duration:.2f}s; "
        f"report={report_path}",
    )
    terminal_reporter = config.pluginmanager.get_plugin("terminalreporter")
    if terminal_reporter:
        terminal_reporter.write_sep("=", f"Interactive HTML report: {report_path}")


_REPORT_HTML = r"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Playwright Test Results</title>
<style>
:root{color-scheme:light;--ink:#172033;--muted:#667085;--line:#e4e9f0;--blue:#3157d5;--green:#138a5b;--red:#c43d4d;--amber:#a5650a;--surface:#fff;--bg:#f4f6fb;--shadow:0 12px 32px #1c2a4410;--hero:linear-gradient(120deg,#3157d5 0%,#7045c5 55%,#a63db1 100%);--focus:#3157d555}
body[data-theme="sunset"]{--blue:#cf3f75;--hero:linear-gradient(120deg,#e85d45 0%,#cf3f75 52%,#7546c8 100%);--focus:#cf3f7555}
*{box-sizing:border-box}body{margin:0;background:radial-gradient(ellipse at 12% 0%,#e9eaff 0,transparent 30%),var(--bg);color:var(--ink);font:14px/1.5 "Segoe UI",system-ui,sans-serif;transition:background .25s ease}.shell{max-width:1440px;margin:auto;padding:32px clamp(16px,4vw,48px) 56px}.top{display:flex;justify-content:space-between;align-items:flex-start;gap:20px;margin-bottom:24px;padding:26px 30px;border-radius:18px;background:var(--hero);color:#fff;box-shadow:0 16px 36px #352e782e}.eyebrow{text-transform:uppercase;letter-spacing:.13em;color:#ffffffc9;font-size:11px;font-weight:800}.top h1{font-size:clamp(26px,4vw,38px);line-height:1.15;margin:7px 0}.sub,.generated{color:#ffffffd9}.generated{white-space:nowrap;margin-top:8px}.hero-actions{display:flex;align-items:center;gap:14px}.theme-toggle{border:1px solid #ffffff80;border-radius:999px;background:#ffffff20;color:#fff;padding:9px 14px;font:600 12px "Segoe UI",system-ui,sans-serif;white-space:nowrap;cursor:pointer;transition:background .2s,transform .2s}.theme-toggle:hover{background:#ffffff35;transform:translateY(-2px)}.cards{display:grid;grid-template-columns:repeat(4,minmax(120px,1fr));gap:14px;margin:24px 0}.card{background:var(--surface);border:1px solid var(--line);border-radius:14px;padding:17px 19px;box-shadow:var(--shadow);cursor:pointer;text-align:left;color:inherit;transition:transform .18s,box-shadow .18s,border-color .18s}.card:nth-child(1){border-top:4px solid #6478ec;background:linear-gradient(145deg,#fff,#f0f2ff)}.card:nth-child(2){border-top:4px solid #20a879;background:linear-gradient(145deg,#fff,#eafaf3)}.card:nth-child(3){border-top:4px solid #e25868;background:linear-gradient(145deg,#fff,#fff0f2)}.card:nth-child(4){border-top:4px solid #e5a331;background:linear-gradient(145deg,#fff,#fff8e9)}.card:hover,.card.active{outline:2px solid var(--focus);border-color:var(--blue);transform:translateY(-3px);box-shadow:0 16px 32px #26375a1c}.card span{display:block;color:var(--muted);font-size:12px;font-weight:600}.card strong{display:block;font-size:27px;margin-top:4px;color:var(--blue)}.toolbar{display:flex;gap:12px;flex-wrap:wrap;margin-bottom:14px}.toolbar input,.toolbar select{height:42px;border:1px solid var(--line);border-radius:9px;background:white;padding:0 12px;color:var(--ink);font:inherit;transition:border-color .2s,box-shadow .2s}.toolbar input:focus,.toolbar select:focus{outline:none;border-color:var(--blue);box-shadow:0 0 0 3px var(--focus)}.toolbar input{flex:1;min-width:220px}.toolbar select{min-width:145px}.tablewrap{overflow:auto;background:var(--surface);border:1px solid var(--line);border-radius:14px;box-shadow:var(--shadow)}table{width:100%;border-collapse:collapse;min-width:900px}th,td{text-align:left;padding:14px 15px;border-bottom:1px solid var(--line);vertical-align:top}th{font-size:11px;letter-spacing:.08em;text-transform:uppercase;color:#fff;background:var(--hero);position:sticky;top:0;z-index:1}tbody tr:last-child td{border-bottom:0}tbody tr:hover{background:#f1f3ff}.caseid{font-weight:750;color:#2d467f;white-space:nowrap}.req{color:#58657a;white-space:nowrap}.summary{min-width:220px}.badge{display:inline-flex;align-items:center;gap:6px;border-radius:20px;padding:4px 9px;font-size:11px;font-weight:800;letter-spacing:.04em}.badge:before{content:"";width:6px;height:6px;border-radius:50%;background:currentColor}.passed{color:var(--green);background:#e8f7f0}.failed{color:var(--red);background:#fff0f1}.skipped{color:var(--amber);background:#fff6e6}.details{max-width:380px;color:var(--muted);font-size:12px}.details summary{cursor:pointer;color:var(--blue);font-weight:650}.details pre{white-space:pre-wrap;overflow-wrap:anywhere;max-height:240px;overflow:auto;background:#fff0f1;border-radius:8px;padding:10px;color:#7b2933}.thumb{display:block;width:120px;height:74px;object-fit:cover;border:2px solid #d9ddfa;border-radius:7px;cursor:zoom-in;transition:transform .18s,box-shadow .18s}.thumb:hover{transform:scale(1.05);box-shadow:0 7px 18px #2839692e}.no-shot{color:#a0a9b8;font-size:12px}.empty{text-align:center;color:var(--muted);padding:40px}.footer{margin-top:14px;color:var(--muted);font-size:12px}.modal{position:fixed;inset:0;background:#0d1421dd;display:none;place-items:center;padding:24px;z-index:5}.modal.open{display:grid}.modal img{max-width:min(95vw,1500px);max-height:88vh;object-fit:contain;background:white;border-radius:10px}.close{position:fixed;right:24px;top:18px;border:0;border-radius:50%;width:42px;height:42px;font-size:25px;cursor:pointer}@media(max-width:720px){.top{display:block}.hero-actions{justify-content:space-between;margin-top:16px}.generated{margin-top:8px}.cards{grid-template-columns:repeat(2,1fr)}.shell{padding-top:22px}}
</style>
</head>
<body><main class="shell">
<header class="top"><div><div class="eyebrow">Automation test report</div><h1>Playwright Test Results</h1><div class="sub">Requirements coverage, execution results, failure details, and captured screenshots</div></div><div class="hero-actions"><button class="theme-toggle" id="themeToggle" type="button" aria-pressed="false">🎨 Switch colors</button><div class="generated">Generated __GENERATED_AT__</div></div></header>
<section class="cards" aria-label="Test totals"><button class="card" data-filter="ALL"><span>Total cases</span><strong id="total">0</strong></button><button class="card" data-filter="PASSED"><span>Passed</span><strong id="passed">0</strong></button><button class="card" data-filter="FAILED"><span>Failed</span><strong id="failed">0</strong></button><button class="card" data-filter="SKIPPED"><span>Skipped</span><strong id="skipped">0</strong></button></section>
<section class="toolbar" aria-label="Report filters"><input id="search" type="search" placeholder="Search case, requirement, summary, or error…" aria-label="Search test results"><select id="status"><option value="ALL">All results</option><option value="PASSED">Passed</option><option value="FAILED">Failed</option><option value="SKIPPED">Skipped</option></select><select id="requirement"><option value="ALL">All requirements</option></select></section>
<div class="tablewrap"><table><thead><tr><th>Test case ID</th><th>Requirement ID</th><th>Summary</th><th>Result</th><th>Error comments</th><th>Screenshot</th></tr></thead><tbody id="results"></tbody></table><div id="empty" class="empty" hidden>No matching test cases.</div></div>
<div class="footer">Screenshots are embedded in this HTML file. Use the filters or click a summary card to explore results.</div>
</main><div class="modal" id="modal" role="dialog" aria-modal="true" aria-label="Test screenshot"><button class="close" aria-label="Close screenshot">×</button><img alt="Expanded test screenshot"></div>
<script>
const cases=__REPORT_DATA__;
const $=s=>document.querySelector(s), esc=s=>String(s??"").replace(/[&<>"']/g,c=>({"&":"&amp;","<":"&lt;",">":"&gt;","\"":"&quot;","'":"&#39;"}[c]));
const counts={ALL:cases.length,PASSED:cases.filter(x=>x.result==="PASSED").length,FAILED:cases.filter(x=>x.result==="FAILED").length,SKIPPED:cases.filter(x=>x.result==="SKIPPED").length};
Object.entries(counts).forEach(([k,v])=>{const el=$(k==="ALL"?"#total":"#"+k.toLowerCase());if(el)el.textContent=v});
const reqs=[...new Set(cases.map(x=>x.requirement_id))].sort();reqs.forEach(r=>{const o=document.createElement("option");o.value=r;o.textContent=r;$("#requirement").append(o)});
function render(){const q=$("#search").value.trim().toLowerCase(), status=$("#status").value, req=$("#requirement").value;const filtered=cases.filter(x=>(status==="ALL"||x.result===status)&&(req==="ALL"||x.requirement_id===req)&&(!q||[x.case_id,x.requirement_id,x.summary,x.error,x.nodeid].join(" ").toLowerCase().includes(q)));$("#results").innerHTML=filtered.map((x,i)=>`<tr><td class="caseid">${esc(x.case_id)}</td><td class="req">${esc(x.requirement_id)}</td><td class="summary">${esc(x.summary)}<details class="details"><summary>Test name</summary>${esc(x.nodeid)}</details></td><td><span class="badge ${x.result.toLowerCase()}">${esc(x.result)}</span></td><td>${x.result==="FAILED"?`<details class="details" open><summary>View failure details</summary><pre>${esc(x.error)}</pre></details>`:`<span class="details">${esc(x.error)}</span>`}</td><td>${x.screenshot?`<img class="thumb" src="${x.screenshot}" alt="Screenshot for ${esc(x.case_id)}" data-index="${cases.indexOf(x)}">`:`<span class="no-shot">Not available</span>`}</td></tr>`).join("");$("#empty").hidden=filtered.length>0}
$("#search").addEventListener("input",render);$("#status").addEventListener("change",render);$("#requirement").addEventListener("change",render);document.querySelectorAll(".card").forEach(c=>c.addEventListener("click",()=>{$("#status").value=c.dataset.filter;document.querySelectorAll(".card").forEach(x=>x.classList.toggle("active",x===c));render()}));
const themeToggle=$("#themeToggle");themeToggle.addEventListener("click",()=>{const sunset=document.body.dataset.theme!=="sunset";document.body.dataset.theme=sunset?"sunset":"ocean";themeToggle.setAttribute("aria-pressed",String(sunset));themeToggle.textContent=sunset?"🎨 Switch to ocean colors":"🎨 Switch to sunset colors"});
const modal=$("#modal");document.addEventListener("click",e=>{if(e.target.matches(".thumb")){$(".modal img").src=e.target.src;modal.classList.add("open")}if(e.target===modal||e.target.matches(".close"))modal.classList.remove("open")});document.addEventListener("keydown",e=>{if(e.key==="Escape")modal.classList.remove("open")});render();
</script></body></html>"""