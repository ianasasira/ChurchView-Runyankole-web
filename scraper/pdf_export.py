import os
import re
from fpdf import FPDF

OUTPUT_DIR = os.path.join(os.path.dirname(__file__), "..", "output")


def sanitize_text(text):
    text = text.replace('\u2013', '-')
    text = text.replace('\u2014', '-')
    text = text.replace('\u2018', "'")
    text = text.replace('\u2019', "'")
    text = text.replace('\u201c', '"')
    text = text.replace('\u201d', '"')
    text = text.replace('\u2026', '...')
    text = text.replace('\u00a0', ' ')
    text = text.replace('\u2022', '*')
    text = re.sub(r'[^\x00-\x7F]+', '', text)
    return text


class BiblePDF(FPDF):
    def header(self):
        if self.page_no() > 1:
            self.set_font("Helvetica", "I", 8)
            self.cell(0, 10, sanitize_text("Ebaibbele ry'Runyankole - RR64"), align="C")
            self.ln(5)

    def footer(self):
        self.set_y(-15)
        self.set_font("Helvetica", "I", 8)
        self.cell(0, 10, f"Page {self.page_no()}/{{nb}}", align="C")


def export_pdf(bible_data, filename="Runyankole_Bible.pdf"):
    os.makedirs(OUTPUT_DIR, exist_ok=True)
    filepath = os.path.join(OUTPUT_DIR, filename)

    pdf = BiblePDF()
    pdf.alias_nb_pages()
    pdf.set_auto_page_break(auto=True, margin=15)

    pdf.add_page()
    pdf.set_font("Helvetica", "B", 24)
    pdf.ln(60)
    pdf.cell(0, 15, sanitize_text("Ebaibbele ry'Runyankole"), align="C", new_x="LMARGIN", new_y="NEXT")
    pdf.set_font("Helvetica", "", 14)
    pdf.ln(5)
    pdf.cell(0, 10, "RR64 Bible Translation", align="C", new_x="LMARGIN", new_y="NEXT")

    for usfm, book_data in bible_data.items():
        runyankole_name = book_data.get("runyankole", book_data.get("english", usfm))
        english_name = book_data.get("english", usfm)

        pdf.add_page()
        pdf.set_font("Helvetica", "B", 20)
        pdf.cell(0, 12, sanitize_text(runyankole_name), new_x="LMARGIN", new_y="NEXT")
        pdf.set_font("Helvetica", "I", 10)
        pdf.cell(0, 8, sanitize_text(f"({english_name})"), new_x="LMARGIN", new_y="NEXT")
        pdf.ln(5)

        chapters = book_data.get("chapters", {})
        sorted_chapters = sorted(chapters.keys(), key=lambda x: int(x))

        for ch_num in sorted_chapters:
            verses = chapters[ch_num]

            if pdf.get_y() > 250:
                pdf.add_page()

            pdf.set_font("Helvetica", "B", 14)
            pdf.cell(0, 10, sanitize_text(f"Ekitundu {ch_num}"), new_x="LMARGIN", new_y="NEXT")
            pdf.ln(2)

            sorted_verses = sorted(verses.keys(), key=lambda x: int(x))
            verse_text_parts = []
            for v_num in sorted_verses:
                verse_text_parts.append(f"{v_num} {verses[v_num]}")

            full_text = " ".join(verse_text_parts)

            pdf.set_font("Helvetica", "", 11)
            pdf.multi_cell(0, 6, sanitize_text(full_text))
            pdf.ln(3)

    pdf.output(filepath)
    print(f"PDF exported to {filepath}")
    return filepath
