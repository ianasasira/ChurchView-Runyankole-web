#!/usr/bin/env python3
"""
Runyankole Bible Church Presentation Server
"""

import json
import os
import re
import sys

from flask import Flask, jsonify, request, send_from_directory
from flask_cors import CORS

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from scraper.book_names import (
    BIBLE_BOOKS,
    lookup_book,
    ALL_NAMES_TO_USFM,
    USFM_TO_BOOK,
)

app = Flask(__name__, static_folder="static", template_folder="templates")
CORS(app)

BIBLE_DATA = None
DATA_PATH = os.path.join(os.path.dirname(__file__), "..", "data", "runyankole_bible.json")


def load_bible_data():
    global BIBLE_DATA
    if BIBLE_DATA is not None:
        return BIBLE_DATA
    if os.path.exists(DATA_PATH):
        with open(DATA_PATH, "r", encoding="utf-8") as f:
            BIBLE_DATA = json.load(f)
    else:
        BIBLE_DATA = {"books": {}}
    return BIBLE_DATA


load_bible_data()


@app.route("/")
def index():
    return send_from_directory("templates", "index.html")


@app.route("/static/<path:filename>")
def static_files(filename):
    return send_from_directory("static", filename)


@app.route("/api/books")
def api_books():
    data = load_bible_data()
    books = data.get("books", {})
    result = []
    for book_info in BIBLE_BOOKS:
        usfm = book_info["usfm"]
        if usfm in books:
            chapters = books[usfm].get("chapters", {})
            result.append(
                {
                    "usfm": usfm,
                    "english": book_info["english"],
                    "runyankole": book_info["runyankole"],
                    "abbrevs": book_info["english_abbrevs"],
                    "chapters": len(chapters),
                    "chapter_list": sorted(chapters.keys(), key=int),
                }
            )
    return jsonify(result)


@app.route("/api/book/<usfm>")
def api_book(usfm):
    data = load_bible_data()
    books = data.get("books", {})
    usfm_upper = usfm.upper()
    if usfm_upper not in books:
        return jsonify({"error": "Book not found"}), 404
    book = books[usfm_upper]
    return jsonify(book)


@app.route("/api/book/<usfm>/chapter/<int:chapter>")
def api_chapter(usfm, chapter):
    data = load_bible_data()
    books = data.get("books", {})
    usfm_upper = usfm.upper()
    if usfm_upper not in books:
        return jsonify({"error": "Book not found"}), 404
    chapters = books[usfm_upper].get("chapters", {})
    ch_key = str(chapter)
    if ch_key not in chapters:
        return jsonify({"error": "Chapter not found"}), 404
    verses = chapters[ch_key]
    book_info = USFM_TO_BOOK.get(usfm_upper, {})
    return jsonify(
        {
            "book": usfm_upper,
            "english": book_info.get("english", usfm_upper),
            "runyankole": book_info.get("runyankole", usfm_upper),
            "chapter": chapter,
            "verses": verses,
        }
    )


@app.route("/api/verse/<usfm>/<int:chapter>/<int:verse>")
def api_verse(usfm, chapter, verse):
    data = load_bible_data()
    books = data.get("books", {})
    usfm_upper = usfm.upper()
    if usfm_upper not in books:
        return jsonify({"error": "Book not found"}), 404
    chapters = books[usfm_upper].get("chapters", {})
    ch_key = str(chapter)
    if ch_key not in chapters:
        return jsonify({"error": "Chapter not found"}), 404
    verses = chapters[ch_key]
    v_key = str(verse)
    if v_key not in verses:
        return jsonify({"error": "Verse not found"}), 404
    book_info = USFM_TO_BOOK.get(usfm_upper, {})
    return jsonify(
        {
            "book": usfm_upper,
            "english": book_info.get("english", usfm_upper),
            "runyankole": book_info.get("runyankole", usfm_upper),
            "chapter": chapter,
            "verse": verse,
            "text": verses[v_key],
        }
    )


@app.route("/api/search")
def api_search():
    query = request.args.get("q", "").strip()
    if not query:
        return jsonify({"results": []})

    data = load_bible_data()
    books = data.get("books", {})
    results = []

    ref_match = re.match(
        r"^(.+?)\s+(\d+)(?::(\d+)(?:-(\d+))?)?$", query, re.IGNORECASE
    )
    if ref_match:
        book_query = ref_match.group(1).strip()
        chapter_num = int(ref_match.group(2))
        verse_num = ref_match.group(3)
        verse_end = ref_match.group(4)

        book = lookup_book(book_query)
        if book:
            usfm = book["usfm"]
            if usfm in books:
                chapters = books[usfm].get("chapters", {})
                ch_key = str(chapter_num)
                if ch_key in chapters:
                    verses = chapters[ch_key]
                    if verse_num:
                        v_key = str(int(verse_num))
                        if v_key in verses:
                            results.append(
                                {
                                    "book": usfm,
                                    "english": book["english"],
                                    "runyankole": book["runyankole"],
                                    "chapter": chapter_num,
                                    "verse": int(verse_num),
                                    "text": verses[v_key],
                                    "type": "verse",
                                }
                            )
                    else:
                        sorted_verses = sorted(verses.keys(), key=int)
                        for v in sorted_verses:
                            results.append(
                                {
                                    "book": usfm,
                                    "english": book["english"],
                                    "runyankole": book["runyankole"],
                                    "chapter": chapter_num,
                                    "verse": int(v),
                                    "text": verses[v],
                                    "type": "verse",
                                }
                            )
                    return jsonify({"results": results[:200]})

    keyword = query.lower()
    for usfm, book_data in books.items():
        book_info = USFM_TO_BOOK.get(usfm, {})
        chapters = book_data.get("chapters", {})
        for ch_num_str, verses in chapters.items():
            for v_num_str, text in verses.items():
                if keyword in text.lower():
                    results.append(
                        {
                            "book": usfm,
                            "english": book_info.get("english", usfm),
                            "runyankole": book_info.get("runyankole", usfm),
                            "chapter": int(ch_num_str),
                            "verse": int(v_num_str),
                            "text": text,
                            "type": "keyword",
                        }
                    )
                    if len(results) >= 100:
                        return jsonify({"results": results})

    return jsonify({"results": results[:100]})


@app.route("/api/lookup")
def api_lookup():
    query = request.args.get("q", "").strip()
    if not query:
        return jsonify({"matches": []})

    matches = []
    q_lower = query.lower()
    for name, usfm in ALL_NAMES_TO_USFM.items():
        if name.startswith(q_lower):
            book = USFM_TO_BOOK.get(usfm)
            if book:
                match_entry = {
                    "usfm": usfm,
                    "name": name,
                    "english": book["english"],
                    "runyankole": book["runyankole"],
                }
                if match_entry not in matches:
                    matches.append(match_entry)

    return jsonify({"matches": matches[:20]})


if __name__ == "__main__":
    load_bible_data()
    port = int(os.environ.get("PORT", 5000))
    debug = os.environ.get("DEBUG", "false").lower() == "true"
    app.run(host="0.0.0.0", port=port, debug=debug)
