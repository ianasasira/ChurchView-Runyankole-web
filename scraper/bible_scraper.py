import re
import time
import requests
from bs4 import BeautifulSoup
from .book_names import BIBLE_BOOKS
from .progress import (
    load_progress,
    save_progress,
    mark_chapter_done,
    is_chapter_done,
)

BASE_URL = "https://www.bible.com/bible/1434/{usfm}.{chapter}.RR64"
VERSE_CLASS_RE = re.compile(r"verse")
CONTENT_CLASS_RE = re.compile(r"content")
NOTE_CLASS_RE = re.compile(r"note")


def get_session():
    session = requests.Session()
    session.headers.update({
        'User-Agent': 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
        'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,image/apng,*/*;q=0.8',
        'Accept-Language': 'en-US,en;q=0.9',
        'Accept-Encoding': 'gzip, deflate, br',
        'DNT': '1',
        'Connection': 'keep-alive',
        'Upgrade-Insecure-Requests': '1',
    })
    return session


def fetch_chapter(session, usfm, chapter, retries=3):
    url = BASE_URL.format(usfm=usfm, chapter=chapter)
    for attempt in range(retries):
        try:
            resp = session.get(url, timeout=30)
            if resp.status_code == 200 and "data-usfm" in resp.text:
                return resp.text
            if "Client challenge" in resp.text:
                if attempt < retries - 1:
                    wait = 5 * (attempt + 1)
                    print(f"  Challenge detected, waiting {wait}s...")
                    time.sleep(wait)
                    continue
                return None
            return None
        except Exception as e:
            if attempt < retries - 1:
                time.sleep(2)
            else:
                print(f"  Error: {e}")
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


def scrape_chapter(session, usfm, chapter):
    html = fetch_chapter(session, usfm, chapter)
    if html is None:
        return None, None
    return parse_chapter(html, usfm, chapter)


def scrape_all(output_callback=None):
    progress = load_progress()
    bible_data = {}
    session = get_session()

    total_chapters = sum(b["chapters"] for b in BIBLE_BOOKS)
    done_count = sum(1 for k in progress["completed_chapters"])
    print(f"Resuming: {done_count}/{total_chapters} chapters already done")

    for book in BIBLE_BOOKS:
        usfm = book["usfm"]
        english = book["english"]
        runyankole = book["runyankole"]
        num_chapters = book["chapters"]

        if usfm not in bible_data:
            bible_data[usfm] = {
                "usfm": usfm,
                "english": english,
                "runyankole": runyankole,
                "chapters": {},
            }

        for ch_num in range(1, num_chapters + 1):
            ch_key = str(ch_num)

            if is_chapter_done(progress, usfm, ch_num):
                from .progress import get_chapter_data
                bible_data[usfm]["chapters"][ch_key] = get_chapter_data(progress, usfm, ch_num)
                continue

            done_count = sum(1 for k in progress["completed_chapters"])
            print(f"[{done_count}/{total_chapters}] Scraping {english} {ch_num}...")
            verses, discovered_name = scrape_chapter(session, usfm, ch_num)

            if verses is None:
                print(f"  WARNING: Could not scrape {usfm}.{ch_num}")
                time.sleep(3)
                continue

            if discovered_name and usfm not in progress["book_names_discovered"]:
                progress["book_names_discovered"][usfm] = discovered_name

            bible_data[usfm]["chapters"][ch_key] = verses
            mark_chapter_done(progress, usfm, ch_num, verses)
            save_progress(progress)

            if output_callback:
                output_callback(usfm, ch_num, verses)

            time.sleep(0.3)

    save_progress(progress)
    return bible_data
