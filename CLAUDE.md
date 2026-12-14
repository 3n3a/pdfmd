# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

pdfmd is a Python CLI tool that converts PDF files to Markdown using `pymupdf4llm` (>= 2.2). Packaged with `hatchling`, managed with `uv`. Published to PyPI as `pdfmd`.

## Development

```bash
uv sync                     # install dependencies
uv run pdfmd --help         # run the CLI
uv run python -m pdfmd      # alternative invocation
uv build                    # build distributable
```

Publishing: push a `v*` tag; `.github/workflows/publish.yml` builds and publishes to PyPI via trusted publishing. Bump the version in both `pyproject.toml` and `src/pdfmd/__init__.py`.

Python: `.python-version` pins 3.14. Python 3.15 does not work yet: `onnxruntime` (pulled in by `pymupdf-layout`) has no cp315 wheels. `requires-python >= 3.11` because pymupdf4llm 2.x needs it. `uv.lock` is gitignored.

## Architecture

src layout package (`src/pdfmd/`):
- `cli.py`: argparse CLI. `parse_pages()` converts 1-indexed page specs to 0-indexed lists. `build_kwargs()` maps CLI args to `pymupdf4llm.to_markdown()` kwargs. `main()` runs the conversion.
- `__main__.py`: enables `python -m pdfmd`
- `__init__.py`: version string

Console script entry point: `pdfmd = "pdfmd.cli:main"` (in `pyproject.toml`). `pdfmd.spec` is a PyInstaller spec.

## pymupdf4llm 2.x notes

- `to_markdown()` is `(*args, **kwargs)` and dispatches to one of two engines. The default is the layout engine (`pymupdf4llm._layout_to_markdown`, a GNN layout model plus OCR). `use_layout(False)` switches to the legacy engine (`helpers.pymupdf_rag.to_markdown`). Check both signatures with `inspect.signature` when adding options.
- Unknown kwargs are silently swallowed by `**kwargs`. For example, `table_strategy` only affects the legacy engine, and OCR/`header`/`footer` options only affect the layout engine.
- The library writes progress and "Document parser messages" to stdout (plain `print` and `pymupdf.message`). `main()` redirects stdout and `pymupdf.set_messages` to stderr (or devnull with `-q`) during conversion so that `-o -` stays clean. Keep that if you refactor.
