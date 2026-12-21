"""Tests for the stdin describe command."""

import io
import json
import unittest
from contextlib import redirect_stderr, redirect_stdout
from unittest.mock import patch

from math_sim.describe_cli import main


class DescribeCliTests(unittest.TestCase):
    def test_grouped_summary(self):
        output = io.StringIO()
        with (
            patch("sys.stdin", io.StringIO('{"score":[1,3,5],"class":["a","a",null]}')),
            redirect_stdout(output),
        ):
            self.assertEqual(main(["dataset", "score", "--groupby", "class"]), 0)
        result = json.loads(output.getvalue())["score"]
        self.assertEqual(result["groupby"], "class")
        self.assertEqual(result["groups"][0]["group"], "a")
        self.assertEqual(result["groups"][0]["summary"]["mean"], 2)

    def test_invalid_groups(self):
        for data in (
            '{"score":[1]}',
            '{"score":[1],"class":[]}',
            '{"score":[1],"class":[2]}',
        ):
            with (
                self.subTest(data=data),
                patch("sys.stdin", io.StringIO(data)),
                redirect_stderr(io.StringIO()),
            ):
                self.assertEqual(main(["dataset", "score", "--groupby", "class"]), 1)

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
