"""Assertion grading engine and offline HTML report renderer."""

from __future__ import annotations

import html
import json
import re
import time
from dataclasses import dataclass, field
from typing import Any, Dict, List

from .providers import BaseProvider


@dataclass
class CaseResult:
    case_id: str
    passed: bool
    latency_ms: float
    output: str
    failures: List[str] = field(default_factory=list)


@dataclass
class SuiteResult:
    suite_name: str
    provider: str
    total: int
    passed: int
    pass_rate: float
    avg_latency_ms: float
    cases: List[CaseResult]


def grade_output(output: str, expect: Dict[str, Any]) -> List[str]:
    failures: List[str] = []

    for needle in expect.get("contains", []):
        if str(needle).lower() not in output.lower():
            failures.append(f"Missing expected substring: {needle!r}")

    for banned in expect.get("not_contains", []):
        if str(banned).lower() in output.lower():
            failures.append(f"Found forbidden substring: {banned!r}")

    if "exact" in expect and output.strip() != str(expect["exact"]).strip():
        failures.append(f"Expected exact output {expect['exact']!r}")

    if "regex" in expect and not re.search(str(expect["regex"]), output):
        failures.append(f"Output did not match regex {expect['regex']!r}")

    if "max_chars" in expect and len(output) > int(expect["max_chars"]):
        failures.append(f"Output length {len(output)} exceeded max_chars={expect['max_chars']}")

    if expect.get("valid_json") or expect.get("json_keys"):
        try:
            def reject_constant(value: str):
                raise ValueError(f"Non-standard JSON constant: {value}")
            parsed = json.loads(output, parse_constant=reject_constant)
            if "json_keys" in expect:
                if not isinstance(parsed, dict):
                    failures.append("Expected JSON object for json_keys assertion")
                else:
                    for key in expect["json_keys"]:
                        if key not in parsed:
                            failures.append(f"Missing required JSON key: {key!r}")
        except ValueError as exc:
            failures.append(f"Invalid JSON output: {exc}")

    return failures


def run_suite(suite_data: Dict[str, Any], provider: BaseProvider) -> SuiteResult:
    if not isinstance(suite_data, dict):
        raise ValueError("Evaluation suite must be an object")
    suite_name = str(suite_data.get("name", "unnamed-suite"))
    system_prompt = str(suite_data.get("system", ""))
    cases_raw = suite_data.get("cases", [])

    if not isinstance(cases_raw, list) or not cases_raw:
        raise ValueError("Evaluation suite must contain at least one case")
    supported = {"contains", "not_contains", "exact", "regex", "max_chars", "valid_json", "json_keys"}
    ids = set()
    for i, case in enumerate(cases_raw, 1):
        if not isinstance(case, dict) or not isinstance(case.get("prompt"), str):
            raise ValueError(f"Case {i}: prompt must be a string")
        case_id = str(case.get("id", f"case-{i}"))
        if case_id in ids:
            raise ValueError(f"Case {i}: duplicate ID")
        ids.add(case_id)
        expect = case.get("expect")
        if not isinstance(expect, dict) or not expect or set(expect) - supported:
            raise ValueError(f"Case {i}: provide supported assertions")
        for key in ("contains", "not_contains", "json_keys"):
            if key in expect and (not isinstance(expect[key], list) or not expect[key] or not all(isinstance(v, str) and v for v in expect[key])):
                raise ValueError(f"Case {i}: {key} must be a non-empty list of strings")
        if "valid_json" in expect and expect["valid_json"] is not True:
            raise ValueError(f"Case {i}: valid_json must be true")
        if "max_chars" in expect and (type(expect["max_chars"]) is not int or expect["max_chars"] < 0):
            raise ValueError(f"Case {i}: max_chars must be a nonnegative integer")
        if "regex" in expect:
            if not isinstance(expect["regex"], str) or not expect["regex"]:
                raise ValueError(f"Case {i}: regex must be non-empty")
            try:
                re.compile(expect["regex"])
            except re.error as exc:
                raise ValueError(f"Case {i}: invalid regex") from exc
    results: List[CaseResult] = []
    for idx, c in enumerate(cases_raw, start=1):
        case_id = str(c.get("id", f"case-{idx}"))
        prompt = str(c["prompt"])
        expect = c.get("expect") or {}
        mock_resp = c.get("mock_response")

        t0 = time.perf_counter()
        try:
            output = provider.complete(prompt=prompt, system=system_prompt, mock_response=mock_resp)
            failures = grade_output(output, expect)
        except Exception as exc:
            output = ""
            failures = [f"Provider error: {exc}"]
        dt_ms = round((time.perf_counter() - t0) * 1000, 2)

        results.append(
            CaseResult(
                case_id=case_id,
                passed=len(failures) == 0,
                latency_ms=dt_ms,
                output=output,
                failures=failures,
            )
        )

    total = len(results)
    passed = sum(1 for r in results if r.passed)
    pass_rate = round((passed / total) * 100, 1) if total else 0.0
    avg_ms = round(sum(r.latency_ms for r in results) / total, 2) if total else 0.0

    return SuiteResult(
        suite_name=suite_name,
        provider=provider.name,
        total=total,
        passed=passed,
        pass_rate=pass_rate,
        avg_latency_ms=avg_ms,
        cases=results,
    )


def render_html_report(result: SuiteResult) -> str:
    esc = html.escape
    rows = []
    for c in result.cases:
        badge = '<span class="ok">PASS</span>' if c.passed else '<span class="fail">FAIL</span>'
        reason = "<br>".join(esc(f) for f in c.failures) if c.failures else "—"
        rows.append(
            f"<tr><td><code>{esc(c.case_id)}</code></td><td>{badge}</td>"
            f"<td>{c.latency_ms:.1f} ms</td><td><code>{esc(c.output[:140])}</code></td><td>{reason}</td></tr>"
        )

    return f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1" />
  <title>eval-lite &mdash; {esc(result.suite_name)}</title>
  <style>
    body {{ font-family: system-ui, sans-serif; background: #0b1220; color: #e2e8f0; padding: 24px; margin: 0; }}
    .wrap {{ max-width: 1020px; margin: 0 auto; }}
    .kpis {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(180px, 1fr)); gap: 12px; margin: 18px 0; }}
    .card {{ background: #111c30; border: 1px solid #1e2f4d; border-radius: 12px; padding: 16px; }}
    .val {{ font-size: 26px; font-weight: 800; color: #38bdf8; }}
    .lbl {{ font-size: 13px; color: #94a3b8; }}
    table {{ width: 100%; border-collapse: collapse; font-size: 13px; background: #111c30; border-radius: 12px; overflow: hidden; }}
    th, td {{ padding: 10px; border-bottom: 1px solid #1e2f4d; text-align: left; vertical-align: top; }}
    th {{ color: #94a3b8; }}
    .ok {{ color: #34d399; font-weight: 700; }}
    .fail {{ color: #f87171; font-weight: 700; }}
    code {{ background: #0f172a; padding: 2px 5px; border-radius: 5px; }}
  </style>
</head>
<body>
  <div class="wrap">
    <h1>eval-lite &middot; {esc(result.suite_name)}</h1>
    <div class="lbl">Provider: {esc(result.provider)}</div>
    <div class="kpis">
      <div class="card"><div class="val">{result.pass_rate}%</div><div class="lbl">Pass Rate</div></div>
      <div class="card"><div class="val">{result.passed}/{result.total}</div><div class="lbl">Cases Passed</div></div>
      <div class="card"><div class="val">{result.avg_latency_ms} ms</div><div class="lbl">Avg Latency</div></div>
    </div>
    <table>
      <thead><tr><th>Case</th><th>Status</th><th>Latency</th><th>Output Preview</th><th>Notes</th></tr></thead>
      <tbody>{''.join(rows)}</tbody>
    </table>
  </div>
</body>
</html>
"""
