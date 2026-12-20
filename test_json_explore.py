"""Tests for json_explore. Run with:  python3 -m unittest -v"""

import builtins
import io
import json
import os
import unittest
from contextlib import redirect_stdout, redirect_stderr
from unittest import mock

import json_explore
from json_explore import JsonLevel, Style

HERE = os.path.dirname(os.path.abspath(__file__))
PLAIN = Style(color=False, unicode=True)


def run_session(data, inputs):
    """Drive json_explore_json with scripted input; return everything printed."""
    out = io.StringIO()
    with mock.patch.object(builtins, "input", side_effect=list(inputs)), redirect_stdout(out):
        json_explore.json_explore_json(data, color=False)
    return out.getvalue()


class TestResolve(unittest.TestCase):
    def setUp(self):
        self.d = JsonLevel({"a": 1, "b": {"c": 2}, "3": "three"})
        self.l = JsonLevel([10, [20], {"x": 1}])

    def test_dict_key(self):
        self.assertEqual(self.d.resolve("b"), ("b", {"c": 2}))

    def test_dict_row_number(self):
        self.assertEqual(self.d.resolve("0"), ("a", 1))

    def test_dict_exact_key_beats_row_number(self):
        self.assertEqual(self.d.resolve("3"), ("3", "three"))

    def test_list_index_and_negative(self):
        self.assertEqual(self.l.resolve("1"), (1, [20]))
        self.assertEqual(self.l.resolve("-1"), (2, {"x": 1}))

    def test_missing(self):
        self.assertIsNone(self.d.resolve("nope"))
        self.assertIsNone(self.l.resolve("9"))
        self.assertIsNone(self.l.resolve("x"))

    def test_getitem(self):
        self.assertEqual(self.l[0], 10)
        self.assertEqual(self.d["a"], 1)
        self.assertIsNone(self.l[99])
        self.assertIsNone(self.d["zzz"])


class TestRender(unittest.TestCase):
    def test_header_and_rows(self):
        text = JsonLevel({"id": 29, "popup": {"m": []}}).render(PLAIN, width=80)
        self.assertIn("Top", text.splitlines()[0])
        self.assertIn("object · 2 keys", text.splitlines()[0])
        self.assertIn("29", text)
        self.assertIn("{ 1 key }", text)

    def test_breadcrumb(self):
        lvl = JsonLevel([1], 0, ["menu", "items", 0])
        self.assertIn("Top › menu › items › [0]", lvl.render(PLAIN, width=80))

    def test_json_spelling_of_scalars(self):
        text = JsonLevel([True, None, "s"]).render(PLAIN, width=80)
        self.assertIn("true", text)
        self.assertIn("null", text)
        self.assertIn('"s"', text)

    def test_long_values_truncated(self):
        text = JsonLevel({"k": "x" * 500}).render(PLAIN, width=60)
        self.assertTrue(all(len(line) <= 60 for line in text.splitlines()))

    def test_empty(self):
        self.assertIn("(empty)", JsonLevel({}).render(PLAIN, width=80))

    def test_no_ansi_when_color_off(self):
        self.assertNotIn("\033[", JsonLevel({"a": 1}).render(PLAIN, width=80))

    def test_ansi_when_color_on(self):
        self.assertIn("\033[", JsonLevel({"a": 1}).render(Style(color=True), width=80))


class TestSession(unittest.TestCase):
    def setUp(self):
        with open(os.path.join(HERE, "test.json")) as f:
            self.data = json.load(f)

    def test_navigate_down_and_up(self):
        out = run_session(self.data, ["menu", "popup", "menuitem", "1", "^", "/", "q"])
        self.assertIn("Top › menu › popup › menuitem › [1]", out)
        self.assertIn('"OpenDoc()"', out)

    def test_scalar_shows_value(self):
        out = run_session(self.data, ["menu", "id", "q"])
        self.assertIn("id = 29  (int)", out)

    def test_bad_input_message(self):
        out = run_session(self.data, ["nope", "q"])
        self.assertIn("No key or index 'nope' here.", out)

    def test_up_at_top(self):
        out = run_session(self.data, ["^", "q"])
        self.assertIn("Already at the top.", out)

    def test_eof_exits_cleanly(self):
        run_session(self.data, [EOFError()])

    def test_top_level_list(self):
        out = run_session([1, [2, 3]], ["1", "q"])
        self.assertIn("Top › [1]", out)


class TestFileAndCli(unittest.TestCase):
    def test_missing_file(self):
        err = io.StringIO()
        with redirect_stderr(err):
            json_explore.json_explore_fp("definitely-not-here.json", color=False)
        self.assertIn("File does not exist", err.getvalue())

    def test_invalid_json(self):
        path = os.path.join(HERE, "_invalid_test.json")
        with open(path, "w") as f:
            f.write("{not json")
        try:
            err = io.StringIO()
            with redirect_stderr(err):
                json_explore.json_explore_fp(path, color=False)
            self.assertIn("Invalid JSON", err.getvalue())
        finally:
            os.remove(path)

    def test_cli_runs_sample(self):
        out = io.StringIO()
        with mock.patch.object(builtins, "input", side_effect=["releases", "2", "changes", "q"]), \
                redirect_stdout(out):
            json_explore.json_explore([os.path.join(HERE, "sample.json"), "--no-color"])
        self.assertIn("Top › releases › [2] › changes", out.getvalue())


if __name__ == "__main__":
    unittest.main()
