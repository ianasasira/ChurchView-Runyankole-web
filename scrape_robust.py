#!/usr/bin/env python3
"""
Robust Runyankole Bible scraper with retry logic and challenge handling.
Can be run multiple times to gradually collect all chapters.
"""

import re
import time
import random
import requests
from bs4 import BeautifulSoup
from scraper.book_names import BIBLE_BOOKS
from scraper.progress import (
    load_progress,
    save_progress,
    mark_chapter_done,
    is_chapter_done,
    get_chapter_data,
)

BASE_URL = "https://www.bible.com/bible/1434/{usfm}.{chapter}.RR64"
VERSE_CLASS_RE = re.compile(r"verse")
CONTENT_CLASS_RE = re.compile(r"content")
NOTE_CLASS_RE = re.compile(r"note")

USER_AGENTS = [
    'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
    'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
    'Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
    'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.0 Safari/605.1.15',
    'Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:121.0) Gecko/20100101 Firefox/121.0',
]


def get_session():
    session = requests.Session()
    ua = random.choice(USER_AGENTS)
    session.headers.update({
        'User-Agent': ua,
        'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,image/apng,*/*;q=0.8',
        'Accept-Language': 'en-US,en;q=0.9',
        'Accept-Encoding': 'gzip, deflate, br',
        'DNT': '1',
        'Connection': 'keep-alive',
        'Upgrade-Insecure-Requests': '1',
        'Sec-Fetch-Dest': 'document',
        'Sec-Fetch-Mode': 'navigate',
        'Sec-Fetch-Site': 'none',
        'Sec-Fetch-User': '?1',
        'Cache-Control': 'max-age=0',
    })
    return session


def fetch_chapter(session, usfm, chapter, max_retries=5):
    url = BASE_URL.format(usfm=usfm, chapter=chapter)
    for attempt in range(max_retries):
        try:
            resp = session.get(url, timeout=30)
            if resp.status_code == 200 and "data-usfm" in resp.text:
                return resp.text
            if "Client challenge" in resp.text or "data-usfm" not in resp.text:
                wait = min(30, 5 * (2 ** attempt)) + random.uniform(0, 3)
                print(f"  Challenge/blocked, waiting {wait:.1f}s (attempt {attempt+1}/{max_retries})...")
                time.sleep(wait)
                session = get_session()
                continue
            return None
        except Exception as e:
            if attempt < max_retries - 1:
                wait = 2 ** attempt + random.uniform(0, 1)
                print(f"  Error: {e}, retrying in {wait:.1f}s...")
                time.sleep(wait)
            else:
                print(f"  Failed after {max_retries} attempts: {e}")
                return None
    return None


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


def scrape_missing_chapters(batch_size=50, delay_range=(1.0, 3.0)):
    progress = load_progress()
    bible_data = {}

    missing = []
    for book in BIBLE_BOOKS:
        usfm = book["usfm"]
        for ch_num in range(1, book["chapters"] + 1):
            if not is_chapter_done(progress, usfm, ch_num):
                missing.append((usfm, ch_num, book))

    total_missing = len(missing)
    total_done = sum(1 for k in progress["completed_chapters"])
    total_all = sum(b["chapters"] for b in BIBLE_BOOKS)

    print(f"Status: {total_done}/{total_all} chapters done, {total_missing} missing")

    if total_missing == 0:
        print("All chapters already scraped!")
        return

    batch = missing[:batch_size]
    print(f"Processing batch of {len(batch)} chapters...")

    session = get_session()
    success_count = 0
    fail_count = 0

    for idx, (usfm, ch_num, book) in enumerate(batch):
        english = book["english"]
        print(f"[{idx+1}/{len(batch)}] {english} {ch_num} ({usfm}.{ch_num})...")

        html = fetch_chapter(session, usfm, ch_num)
        if html is None:
            print(f"  FAILED")
            fail_count += 1
            time.sleep(5)
            session = get_session()
            continue

        verses, discovered_name = parse_chapter(html, usfm, ch_num)
        if not verses:
            print(f"  No verses found")
            fail_count += 1
            continue

        if usfm not in bible_data:
            bible_data[usfm] = {
                "usfm": usfm,
                "english": english,
                "runyankole": book["runyankole"],
                "chapters": {},
            }

        bible_data[usfm]["chapters"][str(ch_num)] = verses
        mark_chapter_done(progress, usfm, ch_num, verses)

        if discovered_name and usfm not in progress["book_names_discovered"]:
            progress["book_names_discovered"][usfm] = discovered_name

        save_progress(progress)
        success_count += 1
        print(f"  OK ({len(verses)} verses)")

        delay = random.uniform(*delay_range)
        time.sleep(delay)

    print(f"\nBatch complete: {success_count} success, {fail_count} failed")
    print(f"Overall: {total_done + success_count}/{total_all} chapters done")


if __name__ == "__main__":
    import sys
    batch_size = int(sys.argv[1]) if len(sys.argv) > 1 else 50
    scrape_missing_chapters(batch_size=batch_size)
