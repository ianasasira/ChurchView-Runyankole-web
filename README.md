# Runyankole Bible (Ebaibbele ry'Runyankole)

A complete Runyankole Bible database and church presentation website.

## Project Overview

This project provides:
1. **Python scraper** - Extracts the complete Runyankole Bible (RR64 translation) from bible.com
2. **Complete Bible data** - JSON, Word document (.docx), and PDF formats
3. **Church presentation website** - Modern web app for projecting Bible verses during services

## Features

### Phase 1: Bible Extraction
- Scrapes all 66 books, 1,189 chapters, and every verse
- Saves progress automatically (resume if interrupted)
- Exports to JSON, DOCX, and PDF
- English ↔ Runyankole book name mapping

### Phase 2: Church Presentation Website
- **Preview/Live system** - Select verses in preview, toggle live to show audience
- **Search** by English or Runyankole book names (e.g., "John 3:16" or "Yohana 3:16")
- **Large text display** optimized for projectors
- **Dark and light themes**
- **Fullscreen mode** for projection
- **Keyboard shortcuts** for navigation
- **Favorites** and **recent passages**
- **Copy verses** to clipboard
- **Multiple verse selection**
- **Offline operation** after initial load
- **Organized book categories** (Law, History, Poetry, Prophets, Gospels, Epistles, Revelation)

## Installation

### Prerequisites
- Python 3.8+
- Node.js (optional, for development)

### Setup

1. **Clone or download this project**

2. **Install Python dependencies**
   ```bash
   pip install -r requirements.txt
   ```

3. **Run the scraper** (Phase 1)

   **Option A: Standard scraper** (may be blocked by bot protection)
   ```bash
   python -m scraper.main
   ```

   **Option B: Batch scraper with Playwright** (recommended, bypasses bot protection)
   ```bash
   python scrape_playwright.py 50    # Scrape 50 chapters at a time
   ```
   Run this multiple times until all 1,189 chapters are scraped.

   **Option C: Robust scraper** (automatic retry with backoff)
   ```bash
   python scrape_robust.py 30        # Scrape 30 chapters with smart retries
   ```

   After scraping, export to all formats:
   ```bash
   python -m scraper.main --no-export   # Skip scraping, just export existing data
   ```
   Or manually export:
   ```bash
   python -c "
   from scraper.book_names import BIBLE_BOOKS
   from scraper.progress import load_progress
   from scraper.json_export import export_json
   from scraper.docx_export import export_docx
   from scraper.pdf_export import export_pdf
   progress = load_progress()
   bible_data = {}
   for book in BIBLE_BOOKS:
       usfm = book['usfm']
       bible_data[usfm] = {'usfm': usfm, 'english': book['english'], 'runyankole': book['runyankole'], 'chapters': {}}
       for ch in range(1, book['chapters']+1):
           key = f'{usfm}.{ch}'
           if key in progress['completed_chapters']:
               bible_data[usfm]['chapters'][str(ch)] = progress['completed_chapters'][key]
   export_json(bible_data)
   export_docx(bible_data)
   export_pdf(bible_data)
   "
   ```

   This will:
   - Scrape the complete Runyankole Bible
   - Save progress automatically (can resume if interrupted)
   - Generate `data/runyankole_bible.json`
   - Generate `output/Runyankole_Bible.docx`
   - Generate `output/Runyankole_Bible.pdf`

   **Note:** The scraper takes approximately 30-60 minutes to complete depending on the method. It saves progress automatically, so you can interrupt and resume later.

4. **Start the web server** (Phase 2)
   ```bash
   cd web
   pip install -r requirements.txt
   python server.py
   ```
   Open your browser to `http://localhost:5000`

## Deploy to Render

This project is ready to deploy on [Render](https://render.com).

### Steps:

1. **Push this repository to GitHub**
   ```bash
   git init
   git add .
   git commit -m "Initial commit"
   git branch -M main
   git remote add origin https://github.com/YOUR_USERNAME/rrbible.git
   git push -u origin main
   ```

2. **Go to [render.com](https://render.com) and sign up/login**

3. **Click "New +" → "Web Service"**

4. **Connect your GitHub repository**

5. **Configure the service:**
   - **Name:** rrbible (or your choice)
   - **Environment:** Python 3
   - **Build Command:** `pip install -r requirements.txt`
   - **Start Command:** `cd web && gunicorn --bind 0.0.0.0:$PORT --workers 2 --timeout 120 server:app`

6. **Add environment variable:**
   - **Key:** `PYTHON_VERSION`
   - **Value:** `3.11.0`

7. **Click "Create Web Service"**

Render will automatically detect the `render.yaml` configuration and deploy your app. You'll get a URL like `rrbible.onrender.com`.

**Note:** The free tier spins down after 15 minutes of inactivity. The first request after spin-down takes ~30 seconds to start.

### Alternative: Deploy with Docker

If you prefer Docker deployment:

```bash
docker build -t rrbible .
docker run -p 5000:5000 rrbible
```

This works on any Docker-compatible platform (Railway, Fly.io, DigitalOcean, etc.).

## Usage

### Scraper Options

```bash
python -m scraper.main [OPTIONS]

Options:
  --json-only    Only export JSON (skip DOCX and PDF)
  --no-export    Only scrape, don't export any files
```

### Web Application

#### Navigation
- **Left panel**: Browse books, chapters, and verses
- **Search bar**: Type references like "John 3:16", "Genesis 1", or keywords
- **Book names**: Works with both English ("Genesis") and Runyankole ("Okutandika")

#### Keyboard Shortcuts
| Key | Action |
|-----|--------|
| `←` / `→` | Previous/Next verse |
| `Alt+↑` / `Alt+↓` | Previous/Next chapter |
| `L` | Toggle live projection |
| `F` | Toggle fullscreen |
| `T` | Toggle theme (dark/light) |
| `+` / `-` | Increase/Decrease font size |
| `S` | Focus search bar |
| `Ctrl+C` | Copy current verse/passage |
| `Esc` | Exit fullscreen |

#### Features
- **Click verses** to select them
- **Ctrl+Click** to select multiple verses
- **Select All** button to select entire chapter
- **Star** button to add to favorites
- **Copy** button to copy text to clipboard

## Project Structure

```
rrbible/
├── scraper/
│   ├── __init__.py
│   ├── main.py              # Main scraper entry point
│   ├── bible_scraper.py     # Core scraping logic
│   ├── book_names.py        # English ↔ Runyankole mapping
│   ├── json_export.py       # JSON export
│   ├── docx_export.py       # Word document export
│   ├── pdf_export.py        # PDF export
│   └── progress.py          # Progress tracking
├── scrape_playwright.py     # Batch scraper using Playwright (recommended)
├── scrape_robust.py         # Robust scraper with retry logic
├── data/
│   ├── runyankole_bible.json    # Complete Bible data
│   └── progress.json            # Scraper progress
├── output/
│   ├── Runyankole_Bible.docx    # Word document
│   └── Runyankole_Bible.pdf     # PDF document
├── web/
│   ├── server.py            # Flask web server
│   ├── requirements.txt     # Web dependencies
│   ├── templates/
│   │   └── index.html       # Main HTML page
│   └── static/
│       ├── css/
│       │   └── style.css    # Styles with themes
│       ├── js/
│       │   └── app.js       # Frontend application
│       └── data/
│           └── runyankole_bible.json  # Bible data for offline use
├── Procfile                 # Render/Heroku deployment config
├── render.yaml              # Render Infrastructure as Code
├── Dockerfile               # Docker deployment config
├── requirements.txt         # Python dependencies
└── README.md                # This file
```

## Bible Book Names (English ↔ Runyankole)

| English | Runyankole |
|---------|------------|
| Genesis | Okutandika |
| Exodus | Okuhyeruka |
| Psalms | Zaburi |
| Matthew | Mathayo |
| John | Yohana |
| Revelation | Kushoborora |

... and all 66 books. See `scraper/book_names.py` for the complete mapping.

## Data Format

The JSON file (`data/runyankole_bible.json`) has this structure:

```json
{
  "translation": {
    "name": "Runyankole Bible (RR64)",
    "language": "Runyankole",
    "code": "RR64"
  },
  "books": {
    "GEN": {
      "usfm": "GEN",
      "english": "Genesis",
      "runyankole": "Okutandika",
      "chapters": {
        "1": {
          "1": "Omu kutandika Ruhanga akahanga eiguru n'ensi.",
          "2": "Ensi ekaba etari mu buteeka...",
          ...
        },
        ...
      }
    },
    ...
  }
}
```

## Adding New Translations

To add a new Bible translation:
1. Create a new JSON file following the same structure
2. Place it in the `data/` directory
3. Update the web server to load the new translation

## Troubleshooting

### Scraper Issues
- **Connection errors**: The scraper automatically retries failed requests
- **Slow scraping**: Normal - the scraper waits between requests to be respectful
- **Resume**: Just run the scraper again - it picks up where it left off

### Web Server Issues
- **Port in use**: Set `PORT` environment variable: `PORT=8080 python server.py`
- **No data**: Make sure you ran the scraper first
- **Slow search**: Keyword search scans all verses - this is normal for large datasets

## License

This project is for educational and church use. The Bible text (RR64 translation) is sourced from bible.com (YouVersion).

## Credits

- Bible text: RR64 Runyankole translation from [bible.com](https://www.bible.com/bible/1434/GEN.1.RR64)
- Built with Python, Flask, and vanilla JavaScript
