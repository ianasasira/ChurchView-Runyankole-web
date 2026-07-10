import os
from docx import Document
from docx.shared import Pt, Inches
from docx.enum.text import WD_ALIGN_PARAGRAPH

OUTPUT_DIR = os.path.join(os.path.dirname(__file__), "..", "output")


def export_docx(bible_data, filename="Runyankole_Bible.docx"):
    os.makedirs(OUTPUT_DIR, exist_ok=True)
    filepath = os.path.join(OUTPUT_DIR, filename)

    doc = Document()

    style = doc.styles["Normal"]
    font = style.font
    font.name = "Times New Roman"
    font.size = Pt(12)

    title = doc.add_heading("Ebaibbele ry'Runyankole", level=0)
    title.alignment = WD_ALIGN_PARAGRAPH.CENTER
    subtitle = doc.add_paragraph("RR64 Bible Translation")
    subtitle.alignment = WD_ALIGN_PARAGRAPH.CENTER

    doc.add_page_break()

    for usfm, book_data in bible_data.items():
        runyankole_name = book_data.get("runyankole", book_data.get("english", usfm))
        english_name = book_data.get("english", usfm)

        book_heading = doc.add_heading(f"{runyankole_name}", level=1)
        book_heading.alignment = WD_ALIGN_PARAGRAPH.LEFT

        en_para = doc.add_paragraph(f"({english_name})")
        en_para.runs[0].italic = True
        en_para.runs[0].font.size = Pt(10)

        chapters = book_data.get("chapters", {})
        sorted_chapters = sorted(chapters.keys(), key=lambda x: int(x))

        for ch_num in sorted_chapters:
            verses = chapters[ch_num]
            chapter_heading = doc.add_heading(f"Ekitundu {ch_num}", level=2)

            sorted_verses = sorted(verses.keys(), key=lambda x: int(x))
            verse_text_parts = []
            for v_num in sorted_verses:
                verse_text_parts.append(f"{v_num} {verses[v_num]}")

            full_text = " ".join(verse_text_parts)
            para = doc.add_paragraph(full_text)
            para.paragraph_format.space_after = Pt(6)
            para.paragraph_format.line_spacing = 1.15

        doc.add_page_break()

    doc.save(filepath)
    print(f"DOCX exported to {filepath}")
    return filepath
