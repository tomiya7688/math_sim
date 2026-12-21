"""Tests for the stdin describe command."""

import io
import json
import unittest
from contextlib import redirect_stderr, redirect_stdout
from unittest.mock import patch

from math_sim.describe_cli import main


class DescribeCliTests(unittest.TestCase):
    def test_summary(self):
        output = io.StringIO()
        with (
            patch("sys.stdin", io.StringIO('{"score":[1,3,null]}')),
            redirect_stdout(output),
        ):
            self.assertEqual(main(["class", "score"]), 0)
        result = json.loads(output.getvalue())
        self.assertEqual(result["score"]["metadata"]["dataset_id"], "class")
        self.assertEqual(result["score"]["metadata"]["missing_count"], 1)
        self.assertEqual(result["score"]["summary"]["mean"], 2)

    def test_invalid_input(self):
        for data in ("{", "[]", '{"score":null}', '{"other":[1]}'):
            with (
                self.subTest(data=data),
                patch("sys.stdin", io.StringIO(data)),
                redirect_stderr(io.StringIO()),
            ):
                self.assertEqual(main(["class", "score"]), 1)
