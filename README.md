<p align="center">
  <img src="assets/banner.svg" alt="eval-lite banner" width="100%" />
</p>

<p align="center">
  <a href="https://github.com/wiss02/eval-lite/actions/workflows/ci.yml">
    <img src="https://github.com/wiss02/eval-lite/actions/workflows/ci.yml/badge.svg" alt="CI Status" />
  </a>
  <img src="https://img.shields.io/badge/python-3.10%2B-38BDF8?style=flat" alt="Python 3.10+" />
  <img src="https://img.shields.io/badge/dependencies-0%20(stdlib%20only)-34D399?style=flat" alt="Zero Dependencies" />
  <a href="LICENSE"><img src="https://img.shields.io/badge/license-MIT-blue.svg" alt="MIT License" /></a>
</p>

<p align="center"><b>English</b> | <a href="README.es.md">Español</a></p>

---

**Stop guessing if your prompt change broke your AI app. Run deterministic prompt evaluations against Gemini, Groq, OpenRouter, OpenAI, Ollama, or offline Mock suites in 1 command — zero dependencies.**

## Supported Assertions & Providers

- **Providers (pure Python `urllib`):** `gemini`, `openai-compat` (Groq / OpenRouter / OpenAI / DeepSeek), `ollama` (local), and `mock` (offline CI).
- **Graders:** `contains`, `not_contains`, `exact`, `regex`, `valid_json`, `json_keys`, `max_chars`, plus per-case latency tracking in milliseconds.
- **Reports:** Clean terminal output, `--json` for CI gates, and `--html report.html` offline dark-mode visual dashboard.

## Quick Start

```bash
pip install git+https://github.com/wiss02/eval-lite.git

# 1. Generate a sample evals.json suite
eval-lite init

# 2. Dry-run offline (no API key required)
eval-lite run evals.json --provider mock --html report.html

# 3. Benchmark against Gemini or Groq
GEMINI_API_KEY=... eval-lite run evals.json --provider gemini --model gemini-2.5-flash --html gemini.html
GROQ_API_KEY=...   eval-lite run evals.json --provider openai-compat --model llama-3.3-70b-versatile --html groq.html
```

## License

MIT License — see [LICENSE](LICENSE).

## Evaluation integrity

Empty suites, duplicate case IDs, missing or unsupported assertions and malformed regexes are rejected before calling providers. JSON assertions reject NaN and Infinity. Use only trusted suite files (regex evaluation is not sandboxed). Mock results test the evaluation machinery, not a live model. Review reports before sharing model outputs.

## Maintenance

See [CONTRIBUTING.md](CONTRIBUTING.md), [SECURITY.md](SECURITY.md) and [CHANGELOG.md](CHANGELOG.md).
