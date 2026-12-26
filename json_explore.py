"""
Interactively explore JSON, JSON Lines, YAML and TOML files (or any Python
dict / list) from the command line.

Author: Matthew Raburn
"""

from __future__ import annotations

import argparse
import json
import os
import shutil
import sys
from typing import Any, Union

__version__ = "3.1.0"

JsonContainer = Union[dict, list]


# --------------------------------------------------------------------------- #
# Styling
# --------------------------------------------------------------------------- #

def _supports_color(stream=None) -> bool:
    """Colour only when writing to a real terminal and NO_COLOR is not set."""
    stream = stream or sys.stdout
    if os.environ.get("NO_COLOR"):
        return False
    if os.environ.get("FORCE_COLOR"):
        return True
    return hasattr(stream, "isatty") and stream.isatty() and os.environ.get("TERM") != "dumb"


def _supports_unicode(stream=None) -> bool:
    encoding = getattr(stream or sys.stdout, "encoding", None)
    if encoding is None:  # in-memory streams (e.g. StringIO) hold any text
        return True
    try:
        "›━❯…".encode(encoding)
        return True
    except (UnicodeEncodeError, LookupError):
        return False


class Style:
    """Tiny ANSI helper. Every method returns the text unchanged when colour is off."""

    CODES = {
        "bold": "1",
        "dim": "2",
        "red": "31",
        "green": "32",
        "yellow": "33",
        "blue": "34",
        "magenta": "35",
        "cyan": "36",
    }

    def __init__(self, color: bool | None = None, unicode: bool | None = None):
        self.color = _supports_color() if color is None else color
        self.unicode = _supports_unicode() if unicode is None else unicode
        self.sep = " › " if self.unicode else " > "
        self.rule = "━" if self.unicode else "="
        self.prompt_char = "❯" if self.unicode else ">"
        self.ellipsis = "…" if self.unicode else "..."
        self.arrow = "›" if self.unicode else ">"

    def paint(self, text: str, *styles: str) -> str:
        if not self.color or not styles:
            return text
        codes = ";".join(self.CODES[s] for s in styles)
        return f"\033[{codes}m{text}\033[0m"


# --------------------------------------------------------------------------- #
# Value helpers
# --------------------------------------------------------------------------- #

def _is_container(value: Any) -> bool:
    return isinstance(value, (dict, list))


def _type_name(value: Any) -> str:
    if value is None:
        return "null"
    if isinstance(value, bool):
        return "bool"
    if isinstance(value, dict):
        return "object"
    if isinstance(value, list):
        return "list"
    return type(value).__name__


def _plural(n: int, word: str) -> str:
    return f"{n} {word}" if n == 1 else f"{n} {word}s"


def _summary(value: Any) -> str:
    """Short description of a container, e.g. '{ 3 keys }' or '[ 5 items ]'."""
    if isinstance(value, dict):
        return "{ " + _plural(len(value), "key") + " }"
    return "[ " + _plural(len(value), "item") + " ]"


def _value_text(value: Any) -> str:
    if _is_container(value):
        return _summary(value)
    if isinstance(value, str):
        return json.dumps(value, ensure_ascii=False)
    if value is None or isinstance(value, (bool, int, float)):
        return json.dumps(value)  # true / false / null / numbers in JSON spelling
    if hasattr(value, "isoformat"):  # dates and times from YAML / TOML
        return value.isoformat()
    if isinstance(value, bytes):  # YAML !!binary
        return repr(value)
    return str(value)


def _key_text(key: Any) -> str:
    """How a dict key is shown and typed: strings as-is, others like 'true' / '1'."""
    return key if isinstance(key, str) else _value_text(key)


def _json_default(value: Any) -> Any:
    """Let json.dumps print values YAML / TOML produce that JSON has no type for."""
    if hasattr(value, "isoformat"):
        return value.isoformat()
    if isinstance(value, bytes):
        return value.decode("utf-8", "replace")
    return str(value)


def _value_style(value: Any) -> tuple[str, ...]:
    if _is_container(value):
        return ("blue", "bold")
    if value is None:
        return ("dim",)
    if isinstance(value, bool):
        return ("magenta",)
    if isinstance(value, (int, float)):
        return ("yellow",)
    if isinstance(value, str):
        return ("green",)
    return ()


def _truncate(text: str, width: int, ellipsis: str) -> str:
    if width <= 0:
        return ""
    if len(text) <= width:
        return text
    if width <= len(ellipsis):
        return text[:width]
    return text[: width - len(ellipsis)] + ellipsis


# --------------------------------------------------------------------------- #
# JsonLevel
# --------------------------------------------------------------------------- #

class JsonLevel:
    """One level (a dict or a list) of a parsed document."""

    def __init__(self, level_object: JsonContainer, name: str | int = "", path: list | None = None):
        """
        :param level_object: Dictionary or list object.
        :param name: Name of the level. An empty name means the top level.
        :param path: Keys/indices leading to this level, used for the breadcrumb.
        """
        self.level_object = level_object
        self.name = name
        self.path = list(path) if path is not None else ([] if name == "" else [name])

    # -- navigation --------------------------------------------------------- #

    def entries(self) -> list[tuple[str | int, Any]]:
        """(key, value) pairs for a dict, (index, value) pairs for a list."""
        if isinstance(self.level_object, dict):
            return list(self.level_object.items())
        return list(enumerate(self.level_object))

    def resolve(self, token: str) -> tuple[str | int, Any] | None:
        """
        Turn user input into (key, value).

        For dicts an exact key match wins (non-string keys, which YAML allows,
        match their displayed text such as 'true' or '1'); otherwise a row number
        selects the n-th key. For lists the input must be an index (negative
        indices allowed).
        """
        obj = self.level_object
        if isinstance(obj, dict):
            if token in obj:
                return token, obj[token]
            for key in obj:
                if not isinstance(key, str) and _key_text(key) == token:
                    return key, obj[key]
            try:
                index = int(token)
            except ValueError:
                return None
            keys = list(obj)
            if 0 <= index < len(keys):
                return keys[index], obj[keys[index]]
            return None

        try:
            index = int(token)
        except ValueError:
            return None
        if -len(obj) <= index < len(obj):
            index %= len(obj)
            return index, obj[index]
        return None

    def __getitem__(self, item):
        """Dict key lookup, or list index lookup. Returns None when missing."""
        try:
            return self.level_object[item]
        except (KeyError, IndexError, TypeError):
            return None

    # -- rendering ---------------------------------------------------------- #

    def breadcrumb(self, style: Style) -> str:
        parts = ["Top"] + [f"[{p}]" if isinstance(p, int) else str(p) for p in self.path]
        return style.sep.join(parts)

    def render(self, style: Style | None = None, width: int | None = None) -> str:
        style = style or Style(color=False)
        width = width or shutil.get_terminal_size((80, 24)).columns
        entries = self.entries()

        kind = "object" if isinstance(self.level_object, dict) else "list"
        count = _plural(len(entries), "key" if kind == "object" else "item")

        # Header:  ━━ Top › menu › popup ━━━━━━━━━━━━━━━━━ object · 1 key
        crumb = self.breadcrumb(style)
        meta = f"{kind} · {count}" if style.unicode else f"{kind}, {count}"
        lead = style.rule * 2 + " "
        crumb = _truncate(crumb, max(10, width - len(lead) - len(meta) - 4), style.ellipsis)
        fill = max(2, width - len(lead) - len(crumb) - len(meta) - 3)
        header = (
            style.paint(lead, "dim")
            + style.paint(crumb, "bold", "cyan")
            + " "
            + style.paint(style.rule * fill, "dim")
            + " "
            + style.paint(meta, "dim")
        )

        lines = [header]
        if not entries:
            lines.append("   " + style.paint("(empty)", "dim"))
            return "\n".join(lines)

        # Column widths, measured on plain text so ANSI codes don't skew them.
        num_w = len(str(len(entries) - 1))
        if kind == "object":
            labels = [_key_text(k) for k, _ in entries]
        else:
            labels = []
        key_w = min(max((len(label) for label in labels), default=0), max(12, width // 3))
        type_w = max(len(_type_name(v)) for _, v in entries)

        used = 2 + num_w + 2 + (key_w + 2 if kind == "object" else 0)
        tail = 2 + type_w + 2  # gap + type column + arrow
        available = max(8, width - used - tail - 1)
        value_w = min(max(len(_value_text(v)) for _, v in entries), available)

        for row, (key, value) in enumerate(entries):
            parts = ["  ", style.paint(str(row).rjust(num_w), "dim"), "  "]

            if kind == "object":
                label = _truncate(_key_text(key), key_w, style.ellipsis).ljust(key_w)
                parts += [style.paint(label, "cyan"), "  "]

            vtext = _truncate(_value_text(value), value_w, style.ellipsis)
            parts.append(style.paint(vtext, *_value_style(value)))
            parts.append(" " * (value_w - len(vtext) + 2))
            tname = _type_name(value)
            parts.append(style.paint(tname, "dim"))
            if _is_container(value):
                parts.append(" " * (type_w - len(tname) + 1))
                parts.append(style.paint(style.arrow, "blue", "bold"))

            lines.append("".join(parts).rstrip())

        return "\n".join(lines)

    def __repr__(self) -> str:
        return self.render(Style(color=False))

    __str__ = __repr__


# --------------------------------------------------------------------------- #
# Interactive loop
# --------------------------------------------------------------------------- #

def _help_text(style: Style) -> str:
    k = lambda s: style.paint(s, "bold")  # noqa: E731
    return (
        f"  {k('<key>')} or {k('<#>')}  open a level      "
        f"{k('^')} / {k('..')}  go up      "
        f"{k('/')}  back to top\n"
        f"  {k('p')}  print this level as JSON    "
        f"{k('?')}  help      "
        f"{k('q')}  quit"
    )


def explore(data: Any, *, color: bool | None = None) -> None:
    """
    Interactively explore a dict or list, for example parsed JSON, YAML or TOML.

    :param data: the parsed document (a dict or a list).
    :param color: force colour on/off. Defaults to auto-detect.
    """
    style = Style(color=color)

    if not _is_container(data):
        print(style.paint("Top-level value is not an object or list:", "yellow"))
        print(_value_text(data))
        return

    print(_help_text(style))
    print()

    stack: list[JsonLevel] = [JsonLevel(data)]
    message = ""

    while True:
        level = stack[-1]
        print(level.render(style))
        if message:
            print(message)
            message = ""

        try:
            raw = input(style.paint(f"{style.prompt_char} ", "bold", "magenta"))
        except (EOFError, KeyboardInterrupt):
            print()
            break

        token = raw.strip()
        print()

        if token in ("q", "Q", "quit", "exit"):
            break
        if token == "":
            continue
        if token in ("^", ".."):
            if len(stack) > 1:
                stack.pop()
            else:
                message = style.paint("  Already at the top.", "dim")
            continue
        if token == "/":
            del stack[1:]
            continue
        if token in ("?", "h", "help"):
            message = _help_text(style)
            continue
        if token == "p":
            try:
                message = json.dumps(
                    level.level_object, indent=2, ensure_ascii=False, default=_json_default
                )
            except (TypeError, ValueError) as e:  # e.g. date keys, or YAML self-references
                message = style.paint(f"  Can't show this level as JSON: {e}", "red")
            continue

        # Try the raw input first so keys with surrounding spaces still match.
        found = level.resolve(raw) if raw != token else None
        found = found or level.resolve(token)
        if found is None:
            message = style.paint(f"  No key or index '{token}' here.", "red")
            continue

        key, value = found
        # List indices stay ints (shown as [0]); dict keys are shown as text.
        step = key if isinstance(level.level_object, list) else _key_text(key)
        if _is_container(value):
            stack.append(JsonLevel(value, step, level.path + [step]))
        else:
            label = f"[{step}]" if isinstance(level.level_object, list) else step
            message = (
                "  " + style.paint(label, "cyan") + " = "
                + style.paint(_value_text(value), *_value_style(value))
                + style.paint(f"  ({_type_name(value)})", "dim")
            )


# Kept so code written against the 1.x / 2.x / 3.0 API keeps working.
json_explore_json = explore


# --------------------------------------------------------------------------- #
# Loading files
# --------------------------------------------------------------------------- #

class LoadError(Exception):
    """A file could not be read or parsed."""


class MissingDependency(LoadError):
    """The optional package needed for a format is not installed."""


FORMAT_NAMES = {"json": "JSON", "jsonl": "JSON Lines", "yaml": "YAML", "toml": "TOML"}

EXTENSIONS = {
    ".json": "json",
    ".geojson": "json",
    ".jsonl": "jsonl",
    ".ndjson": "jsonl",
    ".yaml": "yaml",
    ".yml": "yaml",
    ".toml": "toml",
}


def _decode(raw: bytes) -> str:
    try:
        return raw.decode("utf-8-sig")
    except UnicodeDecodeError as e:
        raise LoadError(f"not valid UTF-8 text ({e})") from None


def _load_json(raw: bytes) -> Any:
    try:
        return json.loads(raw)  # bytes: json detects UTF-8/16/32 and a BOM itself
    except (json.JSONDecodeError, UnicodeDecodeError) as e:
        raise LoadError(str(e)) from None


def _load_jsonl(raw: bytes) -> list:
    records = []
    for number, line in enumerate(_decode(raw).splitlines(), 1):
        if line.strip():
            try:
                records.append(json.loads(line))
            except json.JSONDecodeError as e:
                raise LoadError(f"line {number}: {e}") from None
    return records


def _import_yaml():
    try:
        import yaml
    except ImportError:
        raise MissingDependency(
            "Reading YAML needs PyYAML. Install it with:  pip install PyYAML"
        ) from None
    return yaml


def _load_yaml(raw: bytes) -> Any:
    yaml = _import_yaml()
    loader = getattr(yaml, "CSafeLoader", yaml.SafeLoader)  # C version is much faster
    try:
        docs = list(yaml.load_all(_decode(raw), Loader=loader))
    except yaml.YAMLError as e:
        raise LoadError(str(e)) from None
    if not docs:
        return None
    return docs[0] if len(docs) == 1 else docs  # several "---" documents become a list


def _import_toml():
    if sys.version_info >= (3, 11):
        import tomllib
        return tomllib
    try:
        import tomli
    except ImportError:
        raise MissingDependency(
            "Reading TOML on Python 3.10 or older needs tomli. "
            "Install it with:  pip install tomli"
        ) from None
    return tomli


def _load_toml(raw: bytes) -> dict:
    toml = _import_toml()
    try:
        return toml.loads(_decode(raw))
    except toml.TOMLDecodeError as e:
        raise LoadError(str(e)) from None


_LOADERS = {"json": _load_json, "jsonl": _load_jsonl, "yaml": _load_yaml, "toml": _load_toml}


def detect_format(file_path: str) -> str | None:
    """The format name for a file extension, or None if it isn't recognised."""
    return EXTENSIONS.get(os.path.splitext(file_path)[1].lower())


def load_file(file_path: str, format: str | None = None) -> Any:
    """
    Read and parse a JSON, JSON Lines, YAML or TOML file.

    :param file_path: path to the file.
    :param format: "json", "jsonl", "yaml" or "toml". Defaults to the file
        extension, and for unknown extensions each format is tried in turn.
    :raises LoadError: if the file is missing, empty or can't be parsed.
    """
    if format is not None and format not in _LOADERS:
        raise LoadError(f"Unknown format '{format}'. Choose from: {', '.join(_LOADERS)}")
    if not os.path.isfile(file_path):
        raise LoadError(f"File does not exist: {file_path}")

    with open(file_path, "rb") as f:
        raw = f.read()
    if not raw.strip():
        raise LoadError(f"File is empty: {file_path}")

    fmt = format or detect_format(file_path)
    if fmt is not None:
        try:
            return _LOADERS[fmt](raw)
        except MissingDependency:
            raise
        except LoadError as e:
            raise LoadError(f"Invalid {FORMAT_NAMES[fmt]} in {file_path}: {e}") from None

    # Unknown extension: try each format. YAML accepts almost any text as a
    # plain string, so only take its answer if it is an object or list.
    yaml_missing = False
    for fmt in ("json", "jsonl", "toml", "yaml"):
        try:
            data = _LOADERS[fmt](raw)
        except MissingDependency:
            yaml_missing = yaml_missing or fmt == "yaml"
            continue
        except LoadError:
            continue
        if fmt != "yaml" or _is_container(data):
            return data

    hint = " If it is YAML, install PyYAML:  pip install PyYAML" if yaml_missing else ""
    raise LoadError(
        f"Could not tell what format {file_path} is. "
        f"Pass --format ({'/'.join(_LOADERS)}).{hint}"
    )


def explore_file(file_path: str, format: str | None = None, *, color: bool | None = None) -> bool:
    """
    Load a JSON, JSON Lines, YAML or TOML file and explore it interactively.

    :param file_path: path to the file.
    :param format: force a format instead of using the file extension.
    :param color: force colour on/off. Defaults to auto-detect.
    :return: False if the file could not be loaded (the error is printed).
    """
    try:
        data = load_file(file_path, format)
    except LoadError as e:
        print(Style(color=color).paint(str(e), "red"), file=sys.stderr)
        return False
    explore(data, color=color)
    return True


def json_explore_fp(file_path: str, *, color: bool | None = None) -> None:
    """Older name for explore_file(), kept so existing code keeps working."""
    explore_file(file_path, color=color)


def json_explore(argv: list[str] | None = None) -> None:
    """Entry point for the `json-explore` command."""
    parser = argparse.ArgumentParser(
        prog="json-explore",
        description="Interactively explore a JSON, JSON Lines, YAML or TOML file.",
    )
    parser.add_argument("file", help="path to the file")
    parser.add_argument(
        "-f", "--format",
        choices=sorted(_LOADERS),
        help="file format (default: from the file extension)",
    )
    parser.add_argument("--no-color", action="store_true", help="disable coloured output")
    parser.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    args = parser.parse_args(argv)

    if not explore_file(args.file, args.format, color=False if args.no_color else None):
        raise SystemExit(1)


if __name__ == "__main__":
    json_explore()
