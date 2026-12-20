from setuptools import setup

with open("README.md", "r", encoding="utf-8") as fh:
    long_description = fh.read()

# Relase Notes
release_notes = """
# Relase Notes

## 3.0.0 (Current)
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
    version="3.0.0",
    author="Matthew Raburn",
    description="A lightweight CLI tool for interactively exploring JSON files and dictionaries.",
    long_description=full_description,
    long_description_content_type="text/markdown",
    url="https://github.com/mlraburn/json-explore",
    project_urls={
        "Source Code": "https://github.com/mlraburn/json-explore",
        "Bug Tracker": "https://github.com/mlraburn/json-explore/issues",
    },
    py_modules=["json_explore"],  # The name of the Python file without .py
    install_requires=[],  # Add dependencies here if needed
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