#!/usr/bin/env python3
"""
Runyankole Bible Scraper
========================
Scrapes the complete Runyankole Bible (RR64) from bible.com.

Usage:
    python -m scraper.main [--json-only] [--no-export] [--resume]

Options:
    --json-only    Only export JSON (skip DOCX and PDF)
    --no-export    Only scrape, don't export
    --resume       Resume from last saved progress (default: auto-resume)
"""

import argparse
import json
import os
import sys

from .bible_scraper import scrape_all
from .json_export import export_json
from .docx_export import export_docx
from .pdf_export import export_pdf


def main():
    parser = argparse.ArgumentParser(description="Scrape the Runyankole Bible (RR64)")
    parser.add_argument("--json-only", action="store_true", help="Only export JSON")
    parser.add_argument("--no-export", action="store_true", help="Only scrape, no export")
    parser.add_argument("--scrape-only", action="store_true", help=argparse.SUPPRESS)
    args = parser.parse_args()

    print("=" * 60)
    print("  Runyankole Bible Scraper (RR64)")
    print("=" * 60)
    print()

    bible_data = scrape_all()

    print()
    print(f"Scraping complete! Got data for {len(bible_data)} books.")
    print()

    if args.no_export or args.scrape_only:
        print("Skipping export (--no-export flag).")
        return

    json_path = export_json(bible_data)
    print(f"  JSON: {json_path}")

    if not args.json_only:
        try:
            docx_path = export_docx(bible_data)
            print(f"  DOCX: {docx_path}")
        except Exception as e:
            print(f"  DOCX export failed: {e}")

        try:
            pdf_path = export_pdf(bible_data)
            print(f"  PDF:  {pdf_path}")
        except Exception as e:
            print(f"  PDF export failed: {e}")

    print()
    print("Done!")


if __name__ == "__main__":
    main()
