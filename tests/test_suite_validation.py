import sys
from pathlib import Path as _Path
sys.path.insert(0, str(_Path(__file__).resolve().parent.parent / "src"))

import unittest
from eval_lite.grader import run_suite, grade_output
from eval_lite.providers import MockProvider


class SuiteValidationTests(unittest.TestCase):
    def test_invalid_suites_rejected(self):
        for cases in ([], [{"prompt": "a"}], [{"prompt": "a", "expect": {"typo": True}}],
                      [{"prompt": "a", "expect": {"regex": "["}}],
                      [{"prompt": "a", "expect": {"contains": "a"}}]):
            with self.subTest(cases=cases), self.assertRaises(ValueError):
                run_suite({"cases": cases}, MockProvider())

    def test_json_constants_rejected(self):
        self.assertTrue(grade_output('{"value": NaN}', {"valid_json": True}))
        self.assertFalse(grade_output('{"value": null}', {"valid_json": True}))
