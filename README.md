# json-explore

Browse JSON files interactively in your terminal, one level at a time.

Large JSON files are hard to read with `cat` or a text editor. `json-explore` shows one
level at a time with types, sizes and colour, and lets you move into any object or
list by typing its key or row number.

```text
━━ Top › menu ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━ object · 3 keys
  0  id     29         int
  1  value  "File"     str
  2  popup  { 1 key }  object ›
❯
```

- Works on any JSON file or any Python `dict` / `list`
- Colour-coded types, aligned columns and a breadcrumb showing where you are
- No third-party dependencies
- Requires Python 3.8 or newer

## Installation

```bash
pip install json-explore
```

To upgrade an existing install:

```bash
pip install --upgrade json-explore
```

## Quick start

From the command line, point it at a JSON file:

```bash
json-explore path/to/file.json
```

Then type a key name or a row number and press Enter to open it. Type `^` to go back up
and `q` to quit.

### Command-line options

```text
json-explore FILE          explore FILE
json-explore --no-color FILE   plain output with no colours
json-explore --version     print the installed version
json-explore --help        show help
```

Colour is turned off automatically when output isn't a terminal, or when the
`NO_COLOR` environment variable is set.

## Commands while exploring

| Type                 | What it does                                                        |
|----------------------|---------------------------------------------------------------------|
| a key name           | open that key, or show its value if it is a plain value             |
| a row number         | open that row (works in objects and lists; `-1` is the last item)   |
| `^` or `..`          | go up one level                                                     |
| `/`                  | jump back to the top                                                |
| `p`                  | print the current level as formatted JSON                           |
| `?`                  | show help                                                           |
| `q`, Ctrl-D, Ctrl-C  | quit                                                                |

Rows marked with `›` are objects or lists that you can open. The header line shows your
path from the top, for example `Top › menu › popup › menuitem › [1]`.

If a key is itself a number (for example `"3"`), typing `3` opens that key, not row 3.

## Using it from Python

```python
import json_explore

# Explore a dict or list you already have in memory
data = {
    "menu": {
        "id": 29,
        "value": "File",
        "popup": {
            "menuitem": [
                {"value": "New", "onclick": "CreateNewDoc()"},
                {"value": "Open", "onclick": "OpenDoc()"},
                {"value": "Close", "onclick": "CloseDoc()"},
            ]
        },
    }
}
json_explore.json_explore_json(data)

# Or explore a file
json_explore.json_explore_fp("path/to/file.json")
```

Both functions accept `color=True` or `color=False` to force colour on or off.

## Example session

```text
━━ Top ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━ object · 1 key
  0  menu  { 3 keys }  object ›
❯ menu

━━ Top › menu ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━ object · 3 keys
  0  id     29         int
  1  value  "File"     str
  2  popup  { 1 key }  object ›
❯ popup

━━ Top › menu › popup ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━ object · 1 key
  0  menuitem  [ 3 items ]  list ›
❯ 0

━━ Top › menu › popup › menuitem ━━━━━━━━━━━━━━━━━━━━ list · 3 items
  0  { 2 keys }  object ›
  1  { 2 keys }  object ›
  2  { 2 keys }  object ›
❯ 1

━━ Top › menu › popup › menuitem › [1] ━━━━━━━━━━━━━━ object · 2 keys
  0  value    "Open"       str
  1  onclick  "OpenDoc()"  str
❯ onclick

━━ Top › menu › popup › menuitem › [1] ━━━━━━━━━━━━━━ object · 2 keys
  0  value    "Open"       str
  1  onclick  "OpenDoc()"  str
  onclick = "OpenDoc()"  (str)
❯ q
```

## Contributing

Bug reports and pull requests are welcome at
https://github.com/mlraburn/json-explore.

To work on the code:

```bash
git clone https://github.com/mlraburn/json-explore.git
cd json-explore
python3 -m unittest -v               # run the tests
python3 json_explore.py sample.json  # try it on a file with every JSON type
python3 usage.py                     # run the Python usage example
```
