"""pdfmd - Convert PDF files to Markdown using pymupdf4llm."""

import argparse
import contextlib
import os
import sys
from pathlib import Path

import pymupdf
import pymupdf4llm

from pdfmd import __version__


def parse_pages(spec: str) -> list[int]:
    """Parse a page spec like '1,3,5-8' into a 0-indexed list."""
    pages = set()
    for part in spec.split(","):
        part = part.strip()
        if "-" in part:
            start, end = part.split("-", 1)
            start, end = int(start), int(end)
            if start < 1 or end < start:
                raise ValueError(part)
            pages.update(range(start - 1, end))
        else:
            page = int(part)
            if page < 1:
                raise ValueError(part)
            pages.add(page - 1)
    return sorted(pages)


def build_parser() -> argparse.ArgumentParser:
    ap = argparse.ArgumentParser(
        prog="pdfmd",
        description="Convert a PDF to Markdown.",
        formatter_class=argparse.ArgumentDefaultsHelpFormatter,
    )
    ap.add_argument("input", type=Path, help="input PDF file")
    ap.add_argument(
        "-o", "--output", type=Path,
        help="output .md file (default: input with .md extension, '-' for stdout)",
    )
    ap.add_argument(
        "-p", "--pages", type=str,
        help="pages to extract, e.g. '1,3,5-8' (1-indexed). default: all",
    )

    img = ap.add_argument_group("images")
    img.add_argument(
        "--images", action="store_true",
        help="extract embedded images alongside the markdown",
    )
    img.add_argument(
        "--embed-images", action="store_true",
        help="embed images in the markdown as base64 data URIs",
    )
    img.add_argument(
        "--image-dir", type=Path, default=Path("images"),
        help="directory for extracted images",
    )
    img.add_argument(
        "--image-format", default="png", choices=["png", "jpg"],
        help="image format",
    )
    img.add_argument(
        "--dpi", type=int, default=150,
        help="DPI for rendered/extracted images",
    )

    layout = ap.add_argument_group("layout")
    layout.add_argument(
        "--tables", default="markdown", choices=["markdown", "html"],
        help="output format for tables",
    )
    layout.add_argument(
        "--no-headers-footers", action="store_true",
        help="drop page headers and footers",
    )
    layout.add_argument(
        "--page-separators", action="store_true",
        help="insert a separator line between pages",
    )

    ocr = ap.add_argument_group("OCR")
    ocr.add_argument(
        "--no-ocr", action="store_true",
        help="disable OCR of pages without a text layer",
    )
    ocr.add_argument(
        "--force-ocr", action="store_true",
        help="OCR every page, even those with a text layer",
    )
    ocr.add_argument(
        "--ocr-lang", default="eng",
        help="Tesseract language(s) for OCR, e.g. 'eng+deu'",
    )
    ocr.add_argument(
        "--ocr-dpi", type=int, default=150,
        help="DPI used when rendering pages for OCR",
    )

    legacy = ap.add_argument_group("legacy engine")
    legacy.add_argument(
        "--legacy", action="store_true",
        help="use the pre-2.0 text-heuristic engine instead of the layout model",
    )
    legacy.add_argument(
        "--table-strategy", default="lines_strict", choices=["lines", "lines_strict"],
        help="table detection strategy (legacy engine only)",
    )

    ap.add_argument(
        "-q", "--quiet", action="store_true",
        help="suppress progress and parser messages",
    )
    ap.add_argument("-V", "--version", action="version", version=f"%(prog)s {__version__}")
    return ap


def build_kwargs(args: argparse.Namespace) -> dict:
    kwargs: dict = {
        "dpi": args.dpi,
        "show_progress": not args.quiet,
        "page_separators": args.page_separators,
        "table_output": args.tables,
    }
    if args.pages:
        kwargs["pages"] = parse_pages(args.pages)
    if args.images:
        kwargs["write_images"] = True
        kwargs["image_path"] = str(args.image_dir)
        kwargs["image_format"] = args.image_format
    elif args.embed_images:
        kwargs["embed_images"] = True
        kwargs["image_format"] = args.image_format

    if args.legacy:
        kwargs["table_strategy"] = args.table_strategy
    else:
        kwargs["use_ocr"] = not args.no_ocr
        kwargs["force_ocr"] = args.force_ocr
        kwargs["ocr_language"] = args.ocr_lang
        kwargs["ocr_dpi"] = args.ocr_dpi
        kwargs["header"] = kwargs["footer"] = not args.no_headers_footers
    return kwargs


def main() -> int:
    ap = build_parser()
    args = ap.parse_args()

    if not args.input.is_file():
        sys.exit(f"error: {args.input} not found")
    if args.images and args.embed_images:
        ap.error("--images and --embed-images are mutually exclusive")
    if args.no_ocr and args.force_ocr:
        ap.error("--no-ocr and --force-ocr are mutually exclusive")

    try:
        kwargs = build_kwargs(args)
    except ValueError:
        sys.exit(f"error: invalid page spec: {args.pages!r}")

    if args.images:
        args.image_dir.mkdir(parents=True, exist_ok=True)
    if args.legacy:
        pymupdf4llm.use_layout(False)

    # pymupdf4llm prints progress and parser messages to stdout, which would
    # corrupt `-o -` output. Send them to stderr, or drop them with --quiet.
    sink = open(os.devnull, "w") if args.quiet else sys.stderr
    pymupdf.set_messages(stream=sink)
    try:
        with contextlib.redirect_stdout(sink):
            md = pymupdf4llm.to_markdown(str(args.input), **kwargs)
    except Exception as e:
        sys.exit(f"error: conversion failed: {e}")
    finally:
        if sink is not sys.stderr:
            sink.close()

    if args.output and str(args.output) == "-":
        sys.stdout.write(md)
    else:
        out = args.output or args.input.with_suffix(".md")
        out.write_text(md, encoding="utf-8")
        if not args.quiet:
            print(f"wrote {out} ({len(md):,} chars)", file=sys.stderr)

    return 0


if __name__ == "__main__":
    sys.exit(main())
