from setuptools import setup

with open("README.md", "r", encoding="utf-8") as fh:
    long_description = fh.read()

# Relase Notes
release_notes = """
# Relase Notes

## 3.1.0 (Current)
- explore YAML (`.yaml`, `.yml`), TOML (`.toml`) and JSON Lines (`.jsonl`, `.ndjson`) files
- `--format` / `-f` flag to choose the format; unknown extensions are detected automatically
- YAML dates, non-string keys and multi-document files are supported
- now installs PyYAML (and tomli on Python 3.10 and older) so every format works out of the box
- new Python API: `explore()`, `explore_file()` and `load_file()`; the old names still work
- the command exits with status 1 when a file can't be loaded

## 3.0.0
- colourised, aligned output with breadcrumbs and row numbers
- open dict keys by row number, negative list indices, `..` / `/` / `p` / `?` commands
- shows scalar values when selected instead of ignoring the input
- clear errors for missing files and invalid JSON; Ctrl-C / Ctrl-D exit cleanly
- `--no-color` and `--version` CLI flags; respects NO_COLOR
- requires Python 3.8+

## 2.0.0
- now works in the command line
- improved setup.py for pypi discriptions
- added more detailed README
"""

# Combine README and release notes
full_description = long_description + "\n\n" + release_notes

setup(
    name="json-explore",
    version="3.1.0",
    author="Matthew Raburn",
    description="Interactively explore JSON, YAML, TOML and JSON Lines files in your terminal.",
    long_description=full_description,
    long_description_content_type="text/markdown",
    url="https://github.com/mlraburn/json-explore",
    project_urls={
        "Source Code": "https://github.com/mlraburn/json-explore",
        "Bug Tracker": "https://github.com/mlraburn/json-explore/issues",
    },
    py_modules=["json_explore"],  # The name of the Python file without .py
    install_requires=[
        "PyYAML>=5.1",
        'tomli>=1.1; python_version < "3.11"',  # Python 3.11+ has tomllib built in
    ],
    keywords="json yaml toml jsonl cli explorer viewer terminal",
    entry_points={
        "console_scripts": [
            "json-explore=json_explore:json_explore",  # CLI command
        ],
    },
    classifiers=[
        "Programming Language :: Python :: 3",
        "Programming Language :: Python :: 3 :: Only",
        "Environment :: Console",
        "License :: OSI Approved :: MIT License",
        "Operating System :: OS Independent",
        "Development Status :: 5 - Production/Stable",
        "Intended Audience :: Developers",
        "Topic :: Software Development :: Libraries :: Python Modules",
    ],
    python_requires='>=3.8',
)