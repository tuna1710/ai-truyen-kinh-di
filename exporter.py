import html
import os
import re
from datetime import datetime
from typing import List, Tuple

from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.shared import Pt
from ebooklib import epub

from knowledge_base import ensure_data_dirs


def _extract_title_and_body(story_text: str) -> Tuple[str, List[str]]:
    lines = story_text.strip().splitlines()
    title = "Truyện Ngắn Kinh Dị"
    body_lines = lines

    if lines and lines[0].strip().startswith("#"):
        title = lines[0].strip().lstrip("#").strip() or title
        body_lines = lines[1:]

    # Gom thành các đoạn văn
    paragraphs = []
    current = []
    for line in body_lines:
        stripped = line.strip()
        if not stripped:
            if current:
                paragraphs.append(" ".join(current))
                current = []
        else:
            current.append(stripped)
    if current:
        paragraphs.append(" ".join(current))

    return title, paragraphs


def _sanitize_filename(title: str) -> str:
    cleaned = re.sub(r"[^\w\s-]", "", title, flags=re.UNICODE)
    cleaned = re.sub(r"[\s]+", "_", cleaned).strip("_")
    return (cleaned[:60] if cleaned else "Truyen_Kinh_Di")


def export_story(story_text: str, author: str = "Xưởng Truyện Kinh Dị AI") -> List[str]:
    """Xuất truyện hoàn chỉnh ra 3 định dạng .md, .docx, .epub vào ./data/outputs/."""
    dirs = ensure_data_dirs()
    outputs_dir = dirs["outputs"]

    title, paragraphs = _extract_title_and_body(story_text)
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    base_name = f"{timestamp}_{_sanitize_filename(title)}"

    md_path = os.path.join(outputs_dir, f"{base_name}.md")
    docx_path = os.path.join(outputs_dir, f"{base_name}.docx")
    epub_path = os.path.join(outputs_dir, f"{base_name}.epub")

    # 1. Xuất Markdown (.md)
    with open(md_path, "w", encoding="utf-8") as f:
        f.write(story_text.strip() + "\n")

    # 2. Xuất Word (.docx)
    doc = Document()
    normal_style = doc.styles["Normal"]
    normal_style.font.name = "Times New Roman"
    normal_style.font.size = Pt(13)

    heading = doc.add_heading(title, level=1)
    heading.alignment = WD_ALIGN_PARAGRAPH.CENTER
    for run in heading.runs:
        run.font.name = "Times New Roman"
        run.font.size = Pt(20)
        run.bold = True

    for para_text in paragraphs:
        p = doc.add_paragraph(para_text)
        p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
        p.paragraph_format.line_spacing = 1.4
        p.paragraph_format.space_after = Pt(8)
        for run in p.runs:
            run.font.name = "Times New Roman"
            run.font.size = Pt(13)

    doc.save(docx_path)

    # 3. Xuất Ebook (.epub)
    book = epub.EpubBook()
    book.set_identifier(base_name)
    book.set_title(title)
    book.set_language("vi")
    book.add_author(author)

    style_css = epub.EpubItem(
        uid="style_nav",
        file_name="style/nav.css",
        media_type="text/css",
        content=(
            "body { font-family: serif; line-height: 1.65; margin: 1.2em; }\n"
            "h1 { font-family: serif; text-align: center; margin-bottom: 1.2em; }\n"
            "p { text-indent: 1.2em; margin: 0.6em 0; }\n"
        ),
    )
    book.add_item(style_css)

    html_paragraphs = "\n".join(
        f"<p>{html.escape(p)}</p>" for p in paragraphs
    )
    chapter = epub.EpubHtml(
        title=title,
        file_name="chap_01.xhtml",
        lang="vi",
    )
    chapter.add_item(style_css)
    chapter.content = (
        f"<?xml version='1.0' encoding='utf-8'?>\n"
        f"<!DOCTYPE html>"
        f"<html xmlns='http://www.w3.org/1999/xhtml' xml:lang='vi'>"
        f"<head><meta charset='utf-8'/>"
        f"<title>{html.escape(title)}</title>"
        f"<link rel='stylesheet' type='text/css' href='style/nav.css'/>"
        f"</head>"
        f"<body><h1>{html.escape(title)}</h1>{html_paragraphs}</body>"
        f"</html>"
    )
    book.add_item(chapter)

    book.toc = (epub.Link("chap_01.xhtml", title, "chap_01"),)
    book.add_item(epub.EpubNcx())
    book.add_item(epub.EpubNav())
    book.spine = ["nav", chapter]

    epub.write_epub(epub_path, book, {})

    return [md_path, docx_path, epub_path]
