#!/usr/bin/env python3
"""
Batch scraper using Playwright to bypass bot protection.
Keeps browser open and scrapes multiple chapters per session.
"""

import re
import time
import json
import os
from bs4 import BeautifulSoup
from playwright.sync_api import sync_playwright
from scraper.book_names import BIBLE_BOOKS
from scraper.progress import (
    load_progress,
    save_progress,
    mark_chapter_done,
    is_chapter_done,
)

BASE_URL = "https://www.bible.com/bible/1434/{usfm}.{chapter}.RR64"
VERSE_CLASS_RE = re.compile(r"verse")
CONTENT_CLASS_RE = re.compile(r"content")
NOTE_CLASS_RE = re.compile(r"note")


def parse_chapter(html, usfm, chapter):
    soup = BeautifulSoup(html, "lxml")
    chapter_div = soup.find("div", attrs={"data-usfm": f"{usfm}.{chapter}"})
    if not chapter_div:
        return {}, None

    book_name = None
    h1 = soup.find("h1")
    if h1:
        book_name = h1.get_text(strip=True)

    verses = {}
    for v_span in chapter_div.find_all("span", class_=VERSE_CLASS_RE):
        data_usfm = v_span.get("data-usfm", "")
        parts = data_usfm.split(".")
        if len(parts) != 3:
            continue
        verse_num = parts[2]

        for note in v_span.find_all("span", class_=NOTE_CLASS_RE):
            note.decompose()

        text_parts = []
        for content_span in v_span.find_all("span", class_=CONTENT_CLASS_RE):
            t = content_span.get_text()
            text_parts.append(t)

        verse_text = "".join(text_parts).strip()
        if not verse_text:
            continue

        if verse_num not in verses:
            verses[verse_num] = verse_text
        else:
            if len(verse_text) > len(verses[verse_num]):
                verses[verse_num] = verse_text

    return verses, book_name


def scrape_with_playwright(batch_size=20):
    progress = load_progress()

    missing = []
    for book in BIBLE_BOOKS:
        usfm = book["usfm"]
        for ch_num in range(1, book["chapters"] + 1):
            if not is_chapter_done(progress, usfm, ch_num):
                missing.append((usfm, ch_num, book))

    total_done = len(progress["completed_chapters"])
    total_all = sum(b["chapters"] for b in BIBLE_BOOKS)
    print(f"Status: {total_done}/{total_all} done, {len(missing)} missing")

    if not missing:
        print("All done!")
        return

    batch = missing[:batch_size]
    print(f"Scraping {len(batch)} chapters with Playwright...")

    pw = sync_playwright().start()
    browser = pw.chromium.launch(headless=True)
    context = browser.new_context(
        user_agent="Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
    )

    success = 0
    fail = 0

    try:
        for idx, (usfm, ch_num, book) in enumerate(batch):
            url = BASE_URL.format(usfm=usfm, chapter=ch_num)
            print(f"[{idx+1}/{len(batch)}] {book['english']} {ch_num}...")

            page = context.new_page()
            try:
                page.goto(url, wait_until="domcontentloaded", timeout=30000)
                page.wait_for_timeout(2000)

                html = page.content()
                if "data-usfm" not in html:
                    print(f"  No data, waiting longer...")
                    page.wait_for_timeout(5000)
                    html = page.content()

                if "data-usfm" in html:
                    verses, name = parse_chapter(html, usfm, ch_num)
                    if verses:
                        mark_chapter_done(progress, usfm, ch_num, verses)
                        if name and usfm not in progress["book_names_discovered"]:
                            progress["book_names_discovered"][usfm] = name
                        save_progress(progress)
                        success += 1
                        print(f"  OK ({len(verses)} verses)")
                    else:
                        print(f"  No verses parsed")
                        fail += 1
                else:
                    print(f"  Challenge page")
                    fail += 1

            except Exception as e:
                print(f"  Error: {e}")
                fail += 1
            finally:
                page.close()

            time.sleep(1)

    finally:
        browser.close()
        pw.stop()

    total_done = len(progress["completed_chapters"])
    print(f"\nBatch done: {success} ok, {fail} failed")
    print(f"Total: {total_done}/{total_all}")


if __name__ == "__main__":
    import sys
    batch = int(sys.argv[1]) if len(sys.argv) > 1 else 20
    scrape_with_playwright(batch)
