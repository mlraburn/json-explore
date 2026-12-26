# json-explore

Browse JSON, YAML, TOML and JSON Lines files interactively in your terminal, one level
at a time.

Large data files are hard to read with `cat` or a text editor. `json-explore` shows one
level at a time with types, sizes and colour, and lets you move into any object or
list by typing its key or row number.

```text
━━ Top › menu ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━ object · 3 keys
  0  id     29         int
  1  value  "File"     str
  2  popup  { 1 key }  object ›
❯
```

- Works on JSON, YAML, TOML and JSON Lines files, or any Python `dict` / `list`
- Colour-coded types, aligned columns and a breadcrumb showing where you are
- Everything needed for every format is installed with it
- Requires Python 3.8 or newer

## Installation

```bash
pip install json-explore
```

This also installs [PyYAML](https://pypi.org/project/PyYAML/) for YAML files, and
[tomli](https://pypi.org/project/tomli/) for TOML files on Python 3.10 and older (newer
versions of Python read TOML on their own).

To upgrade an existing install:

```bash
pip install --upgrade json-explore
```

## Quick start

From the command line, point it at a file:

```bash
json-explore path/to/file.json
json-explore config.yaml
json-explore pyproject.toml
json-explore events.jsonl
```

Then type a key name or a row number and press Enter to open it. Type `^` to go back up
and `q` to quit.

### Command-line options

```text
json-explore FILE                  explore FILE
json-explore --format yaml FILE    read FILE as yaml, json, jsonl or toml (short: -f)
json-explore --no-color FILE       plain output with no colours
json-explore --version             print the installed version
json-explore --help                show help
```

Colour is turned off automatically when output isn't a terminal, or when the
`NO_COLOR` environment variable is set.

## Supported formats

| Format     | File extensions     | Sample files in the repo           |
|------------|---------------------|------------------------------------|
| JSON       | `.json`, `.geojson` | `sample.json`, `sample.geojson`    |
| JSON Lines | `.jsonl`, `.ndjson` | `sample.jsonl`, `sample.ndjson`    |
| YAML       | `.yaml`, `.yml`     | `sample.yaml`, `sample.yml`        |
| TOML       | `.toml`             | `sample.toml`                      |

- Files with any other extension are detected automatically, or you can pass `--format`.
- **JSON Lines:** each line becomes one item in a list.
- **YAML:** dates, anchors and merges (`<<: *defaults`) and non-string keys such as
  `404:` all work. A file with several `---` documents becomes a list of documents.
- **TOML:** dates and times are shown as date values.

## Commands while exploring

| Type                 | What it does                                                        |
|----------------------|---------------------------------------------------------------------|
| a key name           | open that key, or show its value if it is a plain value             |
| a row number         | open that row (works in objects and lists; `-1` is the last item)   |
| `^` or `..`          | go up one level                                                     |
| `/`                  | jump back to the top                                                |
| `p`                  | print the current level as formatted JSON (works for any format)    |
| `?`                  | show help                                                           |
| `q`, Ctrl-D, Ctrl-C  | quit                                                                |

Rows marked with `›` are objects or lists that you can open. The header line shows your
path from the top, for example `Top › menu › popup › menuitem › [1]`.

If a key is itself a number (for example `"3"`), typing `3` opens that key, not row 3.

## Using it from Python

```python
import json_explore

# Explore a file (format comes from the extension, or pass format="yaml" etc.)
json_explore.explore_file("config.yaml")

# Or load it yourself and explore the result
data = json_explore.load_file("pyproject.toml")
json_explore.explore(data)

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
json_explore.explore(data)
```

`explore()` and `explore_file()` accept `color=True` or `color=False` to force colour on
or off. `load_file()` raises `json_explore.LoadError` if the file is missing or can't be
parsed. The older names `json_explore_json()` and `json_explore_fp()` still work.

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
pip install -e .                     # installs PyYAML (and tomli on Python < 3.11)
python3 -m unittest -v               # run the tests
python3 json_explore.py sample.json  # try it on a file with every JSON type
python3 json_explore.py sample.yaml  # or any other sample.* file
python3 usage.py                     # run the Python usage example
```
