"""
Interactively explore JSON files and dictionaries from the command line.

Author: Matthew Raburn
"""

from __future__ import annotations

import argparse
import json
import os
import shutil
import sys
from typing import Any, Union

__version__ = "2.1.0"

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
    return json.dumps(value)  # true / false / null / numbers in JSON spelling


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
    """One level (a dict or a list) of a JSON document."""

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

        For dicts an exact key match wins; otherwise a row number selects the
        n-th key. For lists the input must be an index (negative indices allowed).
        """
        obj = self.level_object
        if isinstance(obj, dict):
            if token in obj:
                return token, obj[token]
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
            labels = [str(k) for k, _ in entries]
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
                label = _truncate(str(key), key_w, style.ellipsis).ljust(key_w)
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


def json_explore_json(json_dict: JsonContainer, *, color: bool | None = None) -> None:
    """
    Interactively explore a dict or list.

    :param json_dict: the parsed JSON (a dict or a list).
    :param color: force colour on/off. Defaults to auto-detect.
    """
    style = Style(color=color)

    if not _is_container(json_dict):
        print(style.paint("Top level JSON value is not an object or list:", "yellow"))
        print(_value_text(json_dict))
        return

    print(_help_text(style))
    print()

    stack: list[JsonLevel] = [JsonLevel(json_dict)]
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
            message = json.dumps(level.level_object, indent=2, ensure_ascii=False)
            continue

        # Try the raw input first so keys with surrounding spaces still match.
        found = level.resolve(raw) if raw != token else None
        found = found or level.resolve(token)
        if found is None:
            message = style.paint(f"  No key or index '{token}' here.", "red")
            continue

        key, value = found
        if _is_container(value):
            stack.append(JsonLevel(value, key, level.path + [key]))
        else:
            label = f"[{key}]" if isinstance(key, int) else str(key)
            message = (
                "  " + style.paint(label, "cyan") + " = "
                + style.paint(_value_text(value), *_value_style(value))
                + style.paint(f"  ({_type_name(value)})", "dim")
            )


def json_explore_fp(file_path: str, *, color: bool | None = None) -> None:
    """
    Load a JSON file and explore it interactively.

    :param file_path: path to the JSON file.
    :param color: force colour on/off. Defaults to auto-detect.
    """
    style = Style(color=color)

    if not os.path.isfile(file_path):
        print(style.paint(f"File does not exist: {file_path}", "red"), file=sys.stderr)
        return

    try:
        with open(file_path, "rb") as f:
            data = json.loads(f.read())
    except json.JSONDecodeError as e:
        print(style.paint(f"Invalid JSON in {file_path}: {e}", "red"), file=sys.stderr)
        return
    except UnicodeDecodeError as e:
        print(style.paint(f"Could not decode {file_path}: {e}", "red"), file=sys.stderr)
        return

    json_explore_json(data, color=color)


def json_explore(argv: list[str] | None = None) -> None:
    """Entry point for the `json-explore` command."""
    parser = argparse.ArgumentParser(
        prog="json-explore",
        description="Interactively explore a JSON file.",
    )
    parser.add_argument("file", help="path to a JSON file")
    parser.add_argument("--no-color", action="store_true", help="disable coloured output")
    parser.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    args = parser.parse_args(argv)

    json_explore_fp(args.file, color=False if args.no_color else None)


if __name__ == "__main__":
    json_explore()
