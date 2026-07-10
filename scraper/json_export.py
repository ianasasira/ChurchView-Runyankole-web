import json
import os

OUTPUT_DIR = os.path.join(os.path.dirname(__file__), "..", "data")


def export_json(bible_data, filename="runyankole_bible.json"):
    os.makedirs(OUTPUT_DIR, exist_ok=True)
    filepath = os.path.join(OUTPUT_DIR, filename)

    output = {
        "translation": {
            "name": "Runyankole Bible (RR64)",
            "language": "Runyankole",
            "code": "RR64",
        },
        "books": bible_data,
    }

    with open(filepath, "w", encoding="utf-8") as f:
        json.dump(output, f, ensure_ascii=False, indent=2)

    print(f"JSON exported to {filepath}")
    return filepath
