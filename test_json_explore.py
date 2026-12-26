"""Tests for json_explore. Run with:  python3 -m unittest -v"""

import builtins
import datetime
import io
import json
import os
import shutil
import sys
import tempfile
import unittest
from contextlib import redirect_stdout, redirect_stderr
from unittest import mock

import json_explore
from json_explore import JsonLevel, LoadError, MissingDependency, Style, load_file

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


try:
    import yaml  # noqa: F401
    HAVE_YAML = True
except ImportError:
    HAVE_YAML = False

try:
    json_explore._import_toml()
    HAVE_TOML = True
except MissingDependency:
    HAVE_TOML = False


class TestLoadFormats(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.mkdtemp()

    def tearDown(self):
        shutil.rmtree(self.dir)

    def write(self, name, text):
        path = os.path.join(self.dir, name)
        with open(path, "w", encoding="utf-8") as f:
            f.write(text)
        return path

    def test_json(self):
        self.assertEqual(load_file(os.path.join(HERE, "test.json"))["menu"]["id"], 29)

    def test_json_with_bom(self):
        path = os.path.join(self.dir, "bom.json")
        with open(path, "wb") as f:
            f.write(b"\xef\xbb\xbf" + b'{"a": 1}')
        self.assertEqual(load_file(path), {"a": 1})

    def test_jsonl(self):
        data = load_file(os.path.join(HERE, "sample.jsonl"))
        self.assertEqual(len(data), 3)
        self.assertEqual(data[2]["event"], "error")

    def test_jsonl_skips_blank_lines_and_reports_bad_line(self):
        self.assertEqual(load_file(self.write("a.ndjson", '{"a":1}\n\n{"a":2}\n')), [{"a": 1}, {"a": 2}])
        with self.assertRaisesRegex(LoadError, "line 2"):
            load_file(self.write("b.jsonl", '{"a":1}\n{oops\n'))

    @unittest.skipUnless(HAVE_YAML, "PyYAML not installed")
    def test_yaml_sample(self):
        data = load_file(os.path.join(HERE, "sample.yaml"))
        self.assertEqual(data["released"], datetime.date(2026, 12, 25))
        self.assertEqual(data["profiles"]["terminal"], {"colour": "auto", "width": 120})
        self.assertEqual(data["http_codes"][404], "Not Found")

    @unittest.skipUnless(HAVE_YAML, "PyYAML not installed")
    def test_yaml_multiple_documents_become_a_list(self):
        self.assertEqual(load_file(self.write("m.yml", "a: 1\n---\nb: 2\n")), [{"a": 1}, {"b": 2}])

    @unittest.skipUnless(HAVE_YAML, "PyYAML not installed")
    def test_yaml_invalid(self):
        with self.assertRaisesRegex(LoadError, "Invalid YAML"):
            load_file(self.write("bad.yaml", "a: [1, 2\n"))

    @unittest.skipUnless(HAVE_TOML, "tomli not installed (needed before Python 3.11)")
    def test_toml_sample(self):
        data = load_file(os.path.join(HERE, "sample.toml"))
        self.assertEqual(data["owner"]["languages"], ["python", "toml"])
        self.assertEqual(data["plugins"][1]["name"], "toml")
        self.assertIsInstance(data["released"], datetime.datetime)

    @unittest.skipUnless(HAVE_TOML, "tomli not installed (needed before Python 3.11)")
    def test_toml_invalid(self):
        with self.assertRaisesRegex(LoadError, "Invalid TOML"):
            load_file(self.write("bad.toml", "a = \n"))

    def test_missing_yaml_dependency_explains_install(self):
        path = self.write("x.yaml", "a: 1\n")
        with mock.patch.dict(sys.modules, {"yaml": None}):
            with self.assertRaisesRegex(MissingDependency, "pip install PyYAML"):
                load_file(path)

    def test_format_override(self):
        self.assertEqual(load_file(self.write("data.txt", '{"a":1}\n{"a":2}\n'), "jsonl"), [{"a": 1}, {"a": 2}])

    def test_unknown_extension_is_sniffed(self):
        self.assertEqual(load_file(self.write("data.txt", '{"a": 1}')), {"a": 1})
        self.assertEqual(load_file(self.write("data.log", '{"a":1}\n{"a":2}\n')), [{"a": 1}, {"a": 2}])

    def test_unknown_extension_unparseable(self):
        with self.assertRaisesRegex(LoadError, "Could not tell what format"):
            load_file(self.write("notes.txt", "just some words, nothing structured"))

    def test_empty_file(self):
        with self.assertRaisesRegex(LoadError, "empty"):
            load_file(self.write("empty.yaml", "  \n"))

    def test_unknown_format_name(self):
        with self.assertRaisesRegex(LoadError, "Unknown format"):
            load_file(os.path.join(HERE, "test.json"), "xml")


class TestSampleFiles(unittest.TestCase):
    """Every supported file extension has a sample file in the repo, and it loads."""

    def test_every_extension_has_a_loadable_sample(self):
        for ext, fmt in json_explore.EXTENSIONS.items():
            with self.subTest(ext=ext):
                path = os.path.join(HERE, "sample" + ext)
                self.assertTrue(os.path.isfile(path), f"missing sample{ext}")
                if (fmt == "yaml" and not HAVE_YAML) or (fmt == "toml" and not HAVE_TOML):
                    continue
                self.assertTrue(json_explore._is_container(load_file(path)))

    @unittest.skipUnless(HAVE_YAML, "PyYAML not installed")
    def test_multi_document_yml_sample(self):
        docs = load_file(os.path.join(HERE, "sample.yml"))
        self.assertEqual([d["kind"] for d in docs], ["Service", "Deployment", "ConfigMap"])

    def test_geojson_and_ndjson_samples(self):
        geo = load_file(os.path.join(HERE, "sample.geojson"))
        self.assertEqual(geo["type"], "FeatureCollection")
        logs = load_file(os.path.join(HERE, "sample.ndjson"))
        self.assertEqual(logs[2]["http"]["ms"], 2140)


class TestNonJsonValues(unittest.TestCase):
    """YAML and TOML can produce values and keys plain JSON can't."""

    def test_dates_and_non_string_keys_render(self):
        text = JsonLevel({True: 1, 404: "x", None: datetime.date(2026, 1, 2)}).render(PLAIN, width=80)
        self.assertIn("true", text)
        self.assertIn("404", text)
        self.assertIn("2026-01-02", text)
        self.assertIn("date", text)

    def test_non_string_keys_can_be_typed(self):
        lvl = JsonLevel({404: "x", True: "y"})
        self.assertEqual(lvl.resolve("404"), (404, "x"))
        self.assertEqual(lvl.resolve("true"), (True, "y"))

    def test_navigating_int_key_shows_as_key_not_index(self):
        out = run_session({200: {"a": 1}}, ["200", "q"])
        self.assertIn("Top › 200", out)

    def test_print_level_with_dates(self):
        out = run_session({"d": datetime.date(2026, 1, 2)}, ["p", "q"])
        self.assertIn('"2026-01-02"', out)

    def test_print_self_referencing_level_does_not_crash(self):
        loop = []
        loop.append(loop)
        out = run_session({"loop": loop}, ["p", "q"])
        self.assertIn("Can't show this level as JSON", out)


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

    def test_cli_error_exits_nonzero(self):
        with redirect_stderr(io.StringIO()), self.assertRaises(SystemExit) as cm:
            json_explore.json_explore(["definitely-not-here.json"])
        self.assertEqual(cm.exception.code, 1)

    def test_cli_format_flag(self):
        out = io.StringIO()
        with mock.patch.object(builtins, "input", side_effect=["2", "q"]), redirect_stdout(out):
            json_explore.json_explore([os.path.join(HERE, "sample.jsonl"), "--format", "jsonl", "--no-color"])
        self.assertIn('"file not found"', out.getvalue())


if __name__ == "__main__":
    unittest.main()
