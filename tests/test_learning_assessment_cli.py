"""Exercise the learner assessment CLI through its standard streams."""

import io
import json
import unittest
from contextlib import redirect_stderr, redirect_stdout
from unittest.mock import patch

from math_sim.learning_assessment_cli import main


class LearningAssessmentCliTests(unittest.TestCase):
    def invoke(self, payload):
        source = payload if isinstance(payload, str) else json.dumps(payload)
        stdout, stderr = io.StringIO(), io.StringIO()
        with (
            patch("sys.stdin", io.StringIO(source)),
            redirect_stdout(stdout),
            redirect_stderr(stderr),
        ):
            code = main([])
        return code, stdout.getvalue(), stderr.getvalue()

    def test_addition_reports_unverified_replay(self):
        code, output, error = self.invoke(
            {
                "exercise": "addition",
                "rules": [{"rule_id": "arithmetic.add_constants", "path": []}],
            }
        )
        self.assertEqual(code, 0)
        self.assertEqual(error, "")
        result = json.loads(output)
        self.assertEqual(set(result), {"status", "conditions", "message"})
        self.assertEqual(result["status"], "unverified")
        self.assertEqual(result["conditions"], [])
        self.assertTrue(result["message"])

    def test_power_zero_preserves_conditions(self):
        code, output, error = self.invoke(
            {
                "exercise": "power_zero",
                "rules": [{"rule_id": "arithmetic.remove_power_zero", "path": []}],
            }
        )
        self.assertEqual(code, 0)
        self.assertEqual(error, "")
        result = json.loads(output)
        self.assertEqual(result["status"], "conditional")
        self.assertTrue(result["conditions"])

    def test_omitted_rules_use_the_exercise_defaults(self):
        code, output, error = self.invoke({"exercise": "like_terms"})
        self.assertEqual(code, 0)
        self.assertEqual(error, "")
        self.assertEqual(json.loads(output)["status"], "unverified")
        explicit = self.invoke(
            {
                "exercise": "factor",
                "rules": [{"rule_id": "arithmetic.factor_common_constant", "path": []}],
            }
        )
        default = self.invoke({"exercise": "factor"})
        self.assertEqual(default, explicit)

    def test_invalid_input_is_reported_on_stderr(self):
        for payload in (
            "{",
            [],
            {},
            {"exercise": "unknown"},
            {"exercise": "unknown", "rules": []},
            {"exercise": "addition", "rules": None},
            {"exercise": "addition", "rules": []},
            {"exercise": "addition", "rules": [{"rule_id": "unknown", "path": []}]},
            {
                "exercise": "addition",
                "rules": [{"rule_id": "arithmetic.add_constants", "path": [-1]}],
            },
            {
                "exercise": "addition",
                "rules": [{"rule_id": "arithmetic.add_constants", "path": [True]}],
            },
        ):
            with self.subTest(payload=payload):
                code, output, error = self.invoke(payload)
                self.assertNotEqual(code, 0)
                self.assertEqual(output, "")
                self.assertTrue(error.strip())


if __name__ == "__main__":
    unittest.main()
