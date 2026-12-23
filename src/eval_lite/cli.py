"""CLI for eval-lite."""

from __future__ import annotations

import argparse
import json
import sys
from dataclasses import asdict
from pathlib import Path
from typing import List, Optional

from . import __version__
from .grader import render_html_report, run_suite
from .providers import BaseProvider, GeminiProvider, MockProvider, OllamaProvider, OpenAiCompatProvider

SAMPLE_EVALS = {
    "name": "marketplace-bot-eval",
    "system": "Reply concisely in Spanish as a helpful seller.",
    "cases": [
        {
            "id": "availability-check",
            "prompt": "Hola, ¿sigue disponible el producto?",
            "mock_response": "¡Hola! Sí, sigue disponible. El precio es $25.",
            "expect": {"contains": ["disponible"], "max_chars": 180},
        },
        {
            "id": "structured-json-reply",
            "prompt": "Return JSON with keys intent and available.",
            "mock_response": "{\"intent\": \"availability\", \"available\": true}",
            "expect": {"valid_json": True, "json_keys": ["intent", "available"]},
        },
    ],
}


def cmd_init(args: argparse.Namespace) -> int:
    out = Path(args.output)
    out.write_text(json.dumps(SAMPLE_EVALS, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"Created sample evaluation suite at {out.resolve()}")
    return 0


def _make_provider(args: argparse.Namespace) -> BaseProvider:
    if args.provider == "mock":
        return MockProvider()
    if args.provider == "gemini":
        return GeminiProvider(model=args.model or "gemini-2.5-flash", api_key=args.api_key)
    if args.provider == "openai-compat":
        return OpenAiCompatProvider(
            model=args.model or "llama-3.3-70b-versatile",
            base_url=args.base_url or "https://api.groq.com/openai/v1/chat/completions",
            api_key=args.api_key,
        )
    if args.provider == "ollama":
        return OllamaProvider(model=args.model or "llama3.2", host=args.base_url or "http://localhost:11434")
    raise ValueError(f"Unsupported provider: {args.provider}")


def cmd_run(args: argparse.Namespace) -> int:
    suite_path = Path(args.suite)
    if not suite_path.is_file():
        print(f"Error: suite file not found: {suite_path}", file=sys.stderr)
        return 1

    try:
        suite_data = json.loads(suite_path.read_text(encoding="utf-8"))
        provider = _make_provider(args)
        result = run_suite(suite_data, provider)
    except (OSError, ValueError) as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 2

    if args.html:
        Path(args.html).write_text(render_html_report(result), encoding="utf-8")

    if args.json:
        print(json.dumps(asdict(result), indent=2, ensure_ascii=False))
    else:
        print(f"eval-lite: {result.suite_name} [{result.provider}]")
        print(f"  Score: {result.passed}/{result.total} ({result.pass_rate}%) | Avg latency: {result.avg_latency_ms} ms")
        for c in result.cases:
            tag = "PASS" if c.passed else "FAIL"
            print(f"  - [{tag}] {c.case_id} ({c.latency_ms} ms)")
            for fail in c.failures:
                print(f"      * {fail}")
        if args.html:
            print(f"\nHTML report written to {Path(args.html).resolve()}")

    return 0 if result.passed == result.total else 1


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="eval-lite",
        description="Zero-dependency local LLM prompt evaluation & A/B benchmark CLI.",
    )
    parser.add_argument("--version", action="version", version=f"eval-lite {__version__}")
    sub = parser.add_subparsers(dest="command", required=True)

    p_init = sub.add_parser("init", help="Create a sample evals.json file")
    p_init.add_argument("-o", "--output", default="evals.json", help="Output JSON path")
    p_init.set_defaults(func=cmd_init)

    p_run = sub.add_parser("run", help="Run an evaluation suite against a provider")
    p_run.add_argument("suite", help="Path to evals.json")
    p_run.add_argument("--provider", choices=["mock", "gemini", "openai-compat", "ollama"], default="mock")
    p_run.add_argument("--model", help="Model name override")
    p_run.add_argument("--base-url", help="Base URL for openai-compat or Ollama")
    p_run.add_argument("--api-key", help="API key (or use env vars)")
    p_run.add_argument("--html", help="Optional path to save offline HTML report")
    p_run.add_argument("--json", action="store_true", help="Output results as JSON")
    p_run.set_defaults(func=cmd_run)

    return parser


def main(argv: Optional[List[str]] = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    return args.func(args)


if __name__ == "__main__":
    raise SystemExit(main())
