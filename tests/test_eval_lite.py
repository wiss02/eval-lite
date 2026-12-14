import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

from eval_lite.cli import SAMPLE_EVALS, main  # noqa: E402
from eval_lite.grader import grade_output, render_html_report, run_suite  # noqa: E402
from eval_lite.providers import MockProvider  # noqa: E402


class TestEvalLite(unittest.TestCase):
    def test_grade_output_assertions(self) -> None:
        self.assertEqual(
            grade_output('{"ok": true, "msg": "hello"}', {"valid_json": True, "json_keys": ["ok", "msg"], "contains": ["hello"]}),
            [],
        )
        fails = grade_output("not json", {"valid_json": True, "contains": ["expected"], "max_chars": 4})
        self.assertEqual(len(fails), 3)

    def test_run_suite_and_html_report(self) -> None:
        res = run_suite(SAMPLE_EVALS, MockProvider())
        self.assertEqual(res.total, 2)
        self.assertEqual(res.passed, 2)
        self.assertEqual(res.pass_rate, 100.0)
        html_doc = render_html_report(res)
        self.assertIn("<!DOCTYPE html>", html_doc)
        self.assertIn("100.0%", html_doc)

    def test_cli_init_and_run(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            suite_file = Path(tmp) / "evals.json"
            html_file = Path(tmp) / "report.html"
            self.assertEqual(main(["init", "-o", str(suite_file)]), 0)
            self.assertEqual(main(["run", str(suite_file), "--provider", "mock", "--html", str(html_file)]), 0)
            self.assertTrue(html_file.is_file())
            loaded = json.loads(suite_file.read_text(encoding="utf-8"))
            self.assertEqual(loaded["name"], "marketplace-bot-eval")


if __name__ == "__main__":
    unittest.main()
