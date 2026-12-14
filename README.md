# pdfmd

Convert PDF files to Markdown using [pymupdf4llm](https://github.com/pymupdf/RAG).

## Installation

```bash
# Install from PyPI
pip install pdfmd

# Or as a uv tool
uv tool install pdfmd
```

> **Python 3.15:** not supported yet. pymupdf4llm's dependency `onnxruntime`
> has no 3.15 wheels, so the install fails or ends up without `pymupdf4llm`.
> If 3.15 is your default Python, install with 3.14:
>
> ```bash
> uv tool install --reinstall --python 3.14 pdfmd
> uvx --python 3.14 pdfmd input.pdf
> ```

For development:

```bash
git clone https://github.com/3n3a/pdfmd.git
cd pdfmd
uv sync
```

## Usage

```bash
pdfmd input.pdf                          # writes input.md
pdfmd input.pdf -o output.md             # explicit output path
pdfmd input.pdf -o -                     # stdout
pdfmd input.pdf -p "1,3,5-8"            # specific pages (1-indexed)
pdfmd input.pdf --images --dpi 200       # extract images to ./images
pdfmd input.pdf --tables html            # render tables as HTML
pdfmd input.pdf --no-headers-footers     # drop page headers/footers
pdfmd input.pdf --force-ocr --ocr-lang eng+deu   # OCR every page
pdfmd input.pdf --legacy                 # pre-2.0 heuristic engine
```

Requires Python 3.11+. OCR uses RapidOCR (installed as a dependency) for text
detection, plus Tesseract if it is installed. Parser messages go to stderr
(`-q` silences them).

Run `pdfmd --help` for all options.

## Build & Publish

```bash
uv build      # creates dist/*.whl and dist/*.tar.gz
uv publish    # publish to PyPI
```
