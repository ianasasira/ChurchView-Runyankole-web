const API_BASE = '';

const BOOK_CATEGORIES = {
  'ot-law': ['GEN', 'EXO', 'LEV', 'NUM', 'DEU'],
  'ot-history': ['JOS', 'JDG', 'RUT', '1SA', '2SA', '1KI', '2KI', '1CH', '2CH', 'EZR', 'NEH', 'EST'],
  'ot-poetry': ['JOB', 'PSA', 'PRO', 'ECC', 'SNG'],
  'ot-prophets': ['ISA', 'JER', 'LAM', 'EZK', 'DAN', 'HOS', 'JOL', 'AMO', 'OBA', 'JON', 'MIC', 'NAM', 'HAB', 'ZEP', 'HAG', 'ZEC', 'MAL'],
  'nt-gospels': ['MAT', 'MRK', 'LUK', 'JHN', 'ACT'],
  'nt-epistles': ['ROM', '1CO', '2CO', 'GAL', 'EPH', 'PHP', 'COL', '1TH', '2TH', '1TI', '2TI', 'TIT', 'PHM', 'HEB', 'JAS', '1PE', '2PE', '1JN', '2JN', '3JN', 'JUD'],
  'nt-revelation': ['REV']
};

let booksData = [];
let booksByUsfm = {};
let currentBook = null;
let currentChapter = null;
let currentVerse = null;
let currentVerseIndex = -1;
let allVerses = [];
let isLive = false;
let fontSize = 32;
let favorites = [];
let recentPassages = [];

async function fetchJSON(url) {
  const resp = await fetch(url);
  if (!resp.ok) throw new Error(`HTTP ${resp.status}`);
  return resp.json();
}

function init() {
  loadTheme();
  loadFontSize();
  loadFavorites();
  loadRecent();
  loadBooks();
  setupEventListeners();
}

async function loadBooks() {
  try {
    booksData = await fetchJSON(`${API_BASE}/api/books`);
    booksData.forEach(b => { booksByUsfm[b.usfm] = b; });
    renderBookCategories();
  } catch (e) {
    console.error('Failed to load books:', e);
  }
}

function renderBookCategories() {
  Object.entries(BOOK_CATEGORIES).forEach(([category, usfms]) => {
    const container = document.getElementById(`books-${category}`);
    if (!container) return;
    container.innerHTML = '';
    usfms.forEach(usfm => {
      const book = booksByUsfm[usfm];
      if (!book) return;
      const el = document.createElement('div');
      el.className = 'book-item';
      el.dataset.usfm = usfm;
      el.textContent = book.runyankole;
      el.title = `${book.english} — ${book.runyankole}`;
      el.onclick = () => selectBook(usfm);
      container.appendChild(el);
    });
  });
}

function selectBook(usfm) {
  currentBook = usfm;
  currentChapter = null;
  currentVerse = null;
  currentVerseIndex = -1;
  allVerses = [];

  document.querySelectorAll('.book-item').forEach(el => {
    el.classList.toggle('active', el.dataset.usfm === usfm);
  });

  const book = booksByUsfm[usfm];
  updateBreadcrumb([book.runyankole]);

  showChapterSelector(book);
  hideVerseList();
  updateLiveDisplay();
}

function showChapterSelector(book) {
  const container = document.getElementById('chapter-selector');
  const bookName = document.getElementById('chapter-book-name');
  const chapterList = document.getElementById('chapter-list');
  
  bookName.textContent = `${book.runyankole} — ${book.english}`;
  chapterList.innerHTML = '';

  for (let i = 1; i <= book.chapters; i++) {
    const el = document.createElement('div');
    el.className = 'chapter-item';
    el.textContent = i;
    el.onclick = () => selectChapter(book.usfm, i);
    chapterList.appendChild(el);
  }

  container.style.display = 'block';
  document.getElementById('welcome-preview').style.display = 'none';
}

function hideVerseList() {
  document.getElementById('verse-list-container').style.display = 'none';
}

async function selectChapter(usfm, chapter) {
  currentBook = usfm;
  currentChapter = chapter;
  currentVerse = null;
  currentVerseIndex = -1;

  document.querySelectorAll('.chapter-item').forEach(el => {
    el.classList.toggle('active', parseInt(el.textContent) === chapter);
  });

  const book = booksByUsfm[usfm];
  updateBreadcrumb([book.runyankole, `Chapter ${chapter}`]);

  try {
    const data = await fetchJSON(`${API_BASE}/api/book/${usfm}/chapter/${chapter}`);
    displayVerses(data);
  } catch (e) {
    console.error('Failed to load chapter:', e);
  }
}

function displayVerses(data) {
  const verses = data.verses;
  const sortedKeys = Object.keys(verses).sort((a, b) => parseInt(a) - parseInt(b));

  allVerses = sortedKeys.map(k => ({
    number: parseInt(k),
    text: verses[k],
    book: data.book,
    english: data.english,
    runyankole: data.runyankole,
    chapter: data.chapter,
  }));

  const container = document.getElementById('verse-list-container');
  const chapterName = document.getElementById('verse-chapter-name');
  const verseList = document.getElementById('verse-list');

  chapterName.textContent = `${data.runyankole} ${data.chapter}`;
  verseList.innerHTML = '';

  allVerses.forEach((v, idx) => {
    const el = document.createElement('div');
    el.className = 'verse-item';
    el.dataset.index = idx;
    el.innerHTML = `
      <span class="verse-item-number">${v.number}</span>
      <span class="verse-item-text">${v.text}</span>
    `;
    el.onclick = () => selectVerse(idx);
    verseList.appendChild(el);
  });

  container.style.display = 'block';
  updateLiveDisplay();
  addToRecent({ book: data.book, chapter: data.chapter, verse: null });
}

function selectVerse(idx) {
  if (idx < 0 || idx >= allVerses.length) return;
  
  currentVerseIndex = idx;
  currentVerse = allVerses[idx].number;

  document.querySelectorAll('.verse-item').forEach((el, i) => {
    el.classList.toggle('active', i === idx);
  });

  const book = booksByUsfm[currentBook];
  updateBreadcrumb([
    book.runyankole,
    `Chapter ${currentChapter}`,
    `Verse ${currentVerse}`
  ]);

  updateLiveDisplay();
  addToRecent({ book: currentBook, chapter: currentChapter, verse: currentVerse });
}

function updateLiveDisplay() {
  const welcomeLive = document.getElementById('welcome-live');
  const verseDisplay = document.getElementById('live-verse-display');
  const verseContent = document.getElementById('live-verse-content');
  const liveRef = document.getElementById('live-reference');
  const liveBadge = document.getElementById('live-badge');

  if (!isLive || currentVerseIndex < 0 || currentVerseIndex >= allVerses.length) {
    welcomeLive.style.display = 'flex';
    verseDisplay.style.display = 'none';
    liveRef.textContent = '';
    liveBadge.style.display = 'none';
    return;
  }

  const v = allVerses[currentVerseIndex];
  welcomeLive.style.display = 'none';
  verseDisplay.style.display = 'block';
  liveBadge.style.display = 'inline';

  verseContent.innerHTML = `<span class="live-verse-number">${v.number}</span>${v.text}`;
  liveRef.textContent = `${v.runyankole} ${v.chapter}:${v.number}`;
}

function toggleLive() {
  isLive = !isLive;
  const btn = document.getElementById('btn-live');
  btn.classList.toggle('active', isLive);
  updateLiveDisplay();
}

function toggleSidebar() {
  const sidebar = document.getElementById('sidebar');
  sidebar.classList.toggle('collapsed');
}

function navigateVerse(direction) {
  if (allVerses.length === 0) return;
  if (currentVerseIndex < 0) {
    selectVerse(0);
  } else {
    const newIdx = currentVerseIndex + direction;
    if (newIdx >= 0 && newIdx < allVerses.length) {
      selectVerse(newIdx);
    }
  }
}

function navigateChapter(direction) {
  if (!currentBook || !currentChapter) return;
  const book = booksByUsfm[currentBook];
  if (!book) return;
  const newChapter = currentChapter + direction;
  if (newChapter >= 1 && newChapter <= book.chapters) {
    selectChapter(currentBook, newChapter);
  } else if (direction > 0) {
    const bookIdx = booksData.findIndex(b => b.usfm === currentBook);
    if (bookIdx < booksData.length - 1) {
      const nextBook = booksData[bookIdx + 1];
      selectBook(nextBook.usfm);
      setTimeout(() => selectChapter(nextBook.usfm, 1), 100);
    }
  } else if (direction < 0) {
    const bookIdx = booksData.findIndex(b => b.usfm === currentBook);
    if (bookIdx > 0) {
      const prevBook = booksData[bookIdx - 1];
      selectBook(prevBook.usfm);
      setTimeout(() => selectChapter(prevBook.usfm, prevBook.chapters), 100);
    }
  }
}

function updateBreadcrumb(items) {
  const breadcrumb = document.getElementById('breadcrumb');
  breadcrumb.innerHTML = items.map((item, i) => 
    `<span class="breadcrumb-item">${item}</span>${i < items.length - 1 ? '<span style="color:var(--text-muted);margin:0 2px;">/</span>' : ''}`
  ).join('');
}

let searchTimeout = null;
const searchInput = document.getElementById('search-input');
const searchResults = document.getElementById('search-results');

searchInput.addEventListener('input', () => {
  clearTimeout(searchTimeout);
  const q = searchInput.value.trim();
  if (!q) {
    searchResults.classList.remove('active');
    return;
  }
  searchTimeout = setTimeout(() => performSearch(q), 300);
});

searchInput.addEventListener('keydown', (e) => {
  if (e.key === 'Enter') {
    clearTimeout(searchTimeout);
    const q = searchInput.value.trim();
    if (q) performSearch(q, true);
  }
  if (e.key === 'Escape') {
    searchResults.classList.remove('active');
    searchInput.blur();
  }
});

document.addEventListener('click', (e) => {
  if (!e.target.closest('.sidebar-search')) {
    searchResults.classList.remove('active');
  }
});

async function performSearch(query, navigate = false) {
  try {
    const data = await fetchJSON(`${API_BASE}/api/search?q=${encodeURIComponent(query)}`);
    const results = data.results;

    if (navigate && results.length > 0) {
      const r = results[0];
      searchResults.classList.remove('active');
      searchInput.value = '';
      selectBook(r.book);
      setTimeout(() => {
        selectChapter(r.book, r.chapter);
        if (r.verse) {
          setTimeout(() => {
            const idx = allVerses.findIndex(v => v.number === r.verse);
            if (idx >= 0) selectVerse(idx);
          }, 100);
        }
      }, 100);
      return;
    }

    searchResults.innerHTML = '';
    if (results.length === 0) {
      searchResults.innerHTML = '<div class="search-result-item"><span class="search-result-text">No results found</span></div>';
    } else {
      results.slice(0, 50).forEach(r => {
        const item = document.createElement('div');
        item.className = 'search-result-item';
        const ref = `${r.runyankole} ${r.chapter}:${r.verse}`;
        const preview = r.text.length > 80 ? r.text.substring(0, 80) + '...' : r.text;
        item.innerHTML = `<div class="search-result-ref">${ref}</div><div class="search-result-text">${preview}</div>`;
        item.onclick = () => {
          searchResults.classList.remove('active');
          searchInput.value = '';
          selectBook(r.book);
          setTimeout(() => {
            selectChapter(r.book, r.chapter);
            if (r.verse) {
              setTimeout(() => {
                const idx = allVerses.findIndex(v => v.number === r.verse);
                if (idx >= 0) selectVerse(idx);
              }, 100);
            }
          }, 100);
        };
        searchResults.appendChild(item);
      });
    }
    searchResults.classList.add('active');
  } catch (e) {
    console.error('Search failed:', e);
  }
}

function loadFavorites() {
  try {
    favorites = JSON.parse(localStorage.getItem('rrbible_favorites') || '[]');
  } catch { favorites = []; }
  renderFavorites();
}

function saveFavorites() {
  localStorage.setItem('rrbible_favorites', JSON.stringify(favorites));
}

function renderFavorites() {
  const container = document.getElementById('favorites-list');
  if (favorites.length === 0) {
    container.innerHTML = '<div class="empty-msg">No favorites yet</div>';
    return;
  }
  container.innerHTML = '';
  favorites.forEach((fav, idx) => {
    const el = document.createElement('div');
    el.className = 'fav-item';
    el.innerHTML = `<span>${fav.label}</span><span class="remove-fav" data-idx="${idx}">&times;</span>`;
    el.querySelector('span:first-child').onclick = () => navigateToFavorite(fav);
    el.querySelector('.remove-fav').onclick = (e) => {
      e.stopPropagation();
      favorites.splice(idx, 1);
      saveFavorites();
      renderFavorites();
    };
    container.appendChild(el);
  });
}

async function navigateToFavorite(fav) {
  selectBook(fav.book);
  setTimeout(() => {
    selectChapter(fav.book, fav.chapter);
    if (fav.verse) {
      setTimeout(() => {
        const idx = allVerses.findIndex(v => v.number === fav.verse);
        if (idx >= 0) selectVerse(idx);
      }, 100);
    }
  }, 100);
}

function toggleFavorite() {
  if (!currentBook || !currentChapter) return;
  const book = booksByUsfm[currentBook];
  if (!book) return;

  const verse = currentVerseIndex >= 0 && currentVerseIndex < allVerses.length
    ? allVerses[currentVerseIndex].number : null;

  const label = verse
    ? `${book.runyankole} ${currentChapter}:${verse}`
    : `${book.runyankole} ${currentChapter}`;

  const exists = favorites.findIndex(f =>
    f.book === currentBook && f.chapter === currentChapter && f.verse === verse
  );

  if (exists >= 0) {
    favorites.splice(exists, 1);
    showToast('Removed from favorites');
  } else {
    favorites.push({
      book: currentBook,
      english: book.english,
      runyankole: book.runyankole,
      chapter: currentChapter,
      verse: verse,
      label: label,
    });
    showToast('Added to favorites');
  }
  saveFavorites();
  renderFavorites();
}

function loadRecent() {
  try {
    recentPassages = JSON.parse(localStorage.getItem('rrbible_recent') || '[]');
  } catch { recentPassages = []; }
  renderRecent();
}

function saveRecent() {
  localStorage.setItem('rrbible_recent', JSON.stringify(recentPassages));
}

function addToRecent(verse) {
  const book = booksByUsfm[verse.book];
  if (!book) return;

  const entry = {
    book: verse.book,
    chapter: verse.chapter,
    verse: verse.verse || null,
    label: verse.verse
      ? `${book.runyankole} ${verse.chapter}:${verse.verse}`
      : `${book.runyankole} ${verse.chapter}`,
    timestamp: Date.now(),
  };

  recentPassages = recentPassages.filter(r =>
    !(r.book === entry.book && r.chapter === entry.chapter && r.verse === entry.verse)
  );
  recentPassages.unshift(entry);
  recentPassages = recentPassages.slice(0, 20);
  saveRecent();
  renderRecent();
}

function renderRecent() {
  const container = document.getElementById('recent-list');
  if (recentPassages.length === 0) {
    container.innerHTML = '<div class="empty-msg">No recent passages</div>';
    return;
  }
  container.innerHTML = '';
  recentPassages.slice(0, 10).forEach(r => {
    const el = document.createElement('div');
    el.className = 'recent-item';
    el.textContent = r.label;
    el.onclick = () => navigateToFavorite(r);
    container.appendChild(el);
  });
}

function copyCurrentPassage() {
  if (currentVerseIndex >= 0 && currentVerseIndex < allVerses.length) {
    const v = allVerses[currentVerseIndex];
    const ref = `${v.runyankole} ${v.chapter}:${v.number}`;
    const text = `${ref}\n${v.number} ${v.text}`;
    navigator.clipboard.writeText(text).then(() => {
      showToast('Copied to clipboard');
    }).catch(() => {
      showToast('Failed to copy');
    });
  }
}

function selectAllVerses() {
  const items = document.querySelectorAll('.verse-item');
  const allSelected = Array.from(items).every(el => el.classList.contains('active'));
  items.forEach(el => {
    if (allSelected) {
      el.classList.remove('active');
    } else {
      el.classList.add('active');
    }
  });
}

function toggleTheme() {
  const html = document.documentElement;
  const current = html.getAttribute('data-theme');
  const next = current === 'dark' ? 'light' : 'dark';
  html.setAttribute('data-theme', next);
  localStorage.setItem('rrbible_theme', next);
  
  document.getElementById('icon-sun').style.display = next === 'dark' ? 'none' : 'block';
  document.getElementById('icon-moon').style.display = next === 'dark' ? 'block' : 'none';
}

function loadTheme() {
  const saved = localStorage.getItem('rrbible_theme') || 'light';
  document.documentElement.setAttribute('data-theme', saved);
  document.getElementById('icon-sun').style.display = saved === 'dark' ? 'none' : 'block';
  document.getElementById('icon-moon').style.display = saved === 'dark' ? 'block' : 'none';
}

function changeFontSize(delta) {
  fontSize = Math.max(18, Math.min(64, fontSize + delta));
  document.querySelector('.live-verse-content').style.fontSize = fontSize + 'px';
  localStorage.setItem('rrbible_fontsize', fontSize);
}

function loadFontSize() {
  const saved = parseInt(localStorage.getItem('rrbible_fontsize')) || 32;
  fontSize = saved;
}

function toggleFullscreen() {
  if (!document.fullscreenElement) {
    document.documentElement.requestFullscreen().catch(() => {});
  } else {
    document.exitFullscreen().catch(() => {});
  }
}

function showToast(message) {
  const toast = document.getElementById('toast');
  toast.textContent = message;
  toast.classList.add('show');
  setTimeout(() => toast.classList.remove('show'), 2000);
}

function setupEventListeners() {
  document.getElementById('sidebar-toggle').onclick = toggleSidebar;
  document.getElementById('sidebar-expand').onclick = toggleSidebar;
  document.getElementById('btn-live').onclick = toggleLive;
  document.getElementById('btn-prev').onclick = () => navigateVerse(-1);
  document.getElementById('btn-next').onclick = () => navigateVerse(1);
  document.getElementById('btn-font-dec').onclick = () => changeFontSize(-2);
  document.getElementById('btn-font-inc').onclick = () => changeFontSize(2);
  document.getElementById('btn-theme').onclick = toggleTheme;
  document.getElementById('btn-fullscreen').onclick = toggleFullscreen;
  document.getElementById('btn-copy').onclick = copyCurrentPassage;
  document.getElementById('btn-fav').onclick = toggleFavorite;
  document.getElementById('btn-select-all').onclick = selectAllVerses;
  document.getElementById('btn-back-chapters').onclick = () => {
    hideVerseList();
    const book = booksByUsfm[currentBook];
    if (book) showChapterSelector(book);
  };

  document.querySelectorAll('.nav-section-header').forEach(btn => {
    btn.onclick = () => {
      btn.closest('.nav-section').classList.toggle('collapsed');
    };
  });

  document.addEventListener('keydown', (e) => {
    if (e.target.tagName === 'INPUT' || e.target.tagName === 'TEXTAREA') return;

    switch (e.key) {
      case 'ArrowRight':
      case 'PageDown':
        e.preventDefault();
        navigateVerse(1);
        break;
      case 'ArrowLeft':
      case 'PageUp':
        e.preventDefault();
        navigateVerse(-1);
        break;
      case 'ArrowUp':
        if (e.altKey) {
          e.preventDefault();
          navigateChapter(-1);
        }
        break;
      case 'ArrowDown':
        if (e.altKey) {
          e.preventDefault();
          navigateChapter(1);
        }
        break;
      case 'f':
      case 'F':
        e.preventDefault();
        toggleFullscreen();
        break;
      case 't':
      case 'T':
        e.preventDefault();
        toggleTheme();
        break;
      case 'l':
      case 'L':
        e.preventDefault();
        toggleLive();
        break;
      case '+':
      case '=':
        e.preventDefault();
        changeFontSize(2);
        break;
      case '-':
      case '_':
        e.preventDefault();
        changeFontSize(-2);
        break;
      case 'c':
      case 'C':
        if (e.ctrlKey || e.metaKey) {
          e.preventDefault();
          copyCurrentPassage();
        }
        break;
      case 's':
      case 'S':
        e.preventDefault();
        searchInput.focus();
        break;
      case 'Escape':
        if (document.fullscreenElement) {
          document.exitFullscreen();
        }
        break;
    }
  });
}

init();
