import json
import os

PROGRESS_FILE = os.path.join(os.path.dirname(__file__), "..", "data", "progress.json")


def load_progress():
    if os.path.exists(PROGRESS_FILE):
        with open(PROGRESS_FILE, "r", encoding="utf-8") as f:
            return json.load(f)
    return {"completed_chapters": {}, "book_names_discovered": {}}


def save_progress(progress):
    os.makedirs(os.path.dirname(PROGRESS_FILE), exist_ok=True)
    with open(PROGRESS_FILE, "w", encoding="utf-8") as f:
        json.dump(progress, f, ensure_ascii=False, indent=2)


def mark_chapter_done(progress, usfm, chapter, verses):
    key = f"{usfm}.{chapter}"
    progress["completed_chapters"][key] = verses


def is_chapter_done(progress, usfm, chapter):
    key = f"{usfm}.{chapter}"
    return key in progress["completed_chapters"]


def get_chapter_data(progress, usfm, chapter):
    key = f"{usfm}.{chapter}"
    return progress["completed_chapters"].get(key, {})
