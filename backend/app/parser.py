import re
from dataclasses import dataclass
from pathlib import Path
from typing import Any

try:
    import pymupdf  # type: ignore  # PyMuPDF
except ImportError:
    pymupdf = None  # type: ignore
from docx import Document as DocxDocument
from pptx import Presentation


@dataclass
class ExtractedPage:
    page_number: int
    heading: str
    text: str


@dataclass
class TextChunk:
    chunk_index: int
    page_number: int
    heading: str
    content: str


def clean_text(text: str) -> str:
    text = text.replace("\x00", " ").replace("\r\n", "\n").replace("\r", "\n")
    text = re.sub(r"[ \t]+", " ", text)
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text.strip()


def _detect_heading(text: str, fallback: str = "") -> str:
    for raw_line in text.split("\n"):
        line = raw_line.strip(" \t•-*#")
        if 3 <= len(line) <= 95 and not line.endswith("."):
            return line
    return fallback


def extract_pdf(file_path: Path, user_settings: Any = None) -> list[ExtractedPage]:
    from app.ocr import ocr_pdf_pages

    pages_by_num: dict[int, ExtractedPage] = {}
    scanned_page_nums: list[int] = []

    if pymupdf is not None:
        with pymupdf.open(str(file_path)) as doc:
            for idx, page in enumerate(doc, start=1):
                raw = page.get_text("text") or ""
                cleaned = clean_text(raw)
                if len(cleaned) >= 25:
                    heading = _detect_heading(cleaned, fallback=f"Page {idx}")
                    pages_by_num[idx] = ExtractedPage(page_number=idx, heading=heading, text=cleaned)
                elif len(page.get_images()) > 0:
                    scanned_page_nums.append(idx)
                elif cleaned:
                    heading = _detect_heading(cleaned, fallback=f"Page {idx}")
                    pages_by_num[idx] = ExtractedPage(page_number=idx, heading=heading, text=cleaned)
    else:
        from pypdf import PdfReader
        reader = PdfReader(str(file_path))
        for idx, page in enumerate(reader.pages, start=1):
            raw = page.extract_text() or ""
            cleaned = clean_text(raw)
            if cleaned:
                heading = _detect_heading(cleaned, fallback=f"Page {idx}")
                pages_by_num[idx] = ExtractedPage(page_number=idx, heading=heading, text=cleaned)

    # Automatically run Vision OCR (if configured) or local printed-text OCR on scanned pages
    if scanned_page_nums:
        try:
            ocr_texts = ocr_pdf_pages(file_path, scanned_page_nums[:40], user_settings=user_settings, dpi=180)
            for pnum, ocr_raw in ocr_texts.items():
                cleaned = clean_text(ocr_raw)
                if len(cleaned) >= 15:
                    heading = _detect_heading(cleaned, fallback=f"Page {pnum}")
                    pages_by_num[pnum] = ExtractedPage(page_number=pnum, heading=heading, text=cleaned)
        except ValueError:
            if not pages_by_num:
                raise
        except Exception as exc:
            if not pages_by_num:
                raise ValueError(
                    f"This PDF appears to be scanned/image-only and automatic OCR failed: {exc}"
                )

    pages = [pages_by_num[k] for k in sorted(pages_by_num.keys())]
    if not pages:
        raise ValueError(
            "No readable text could be extracted from this PDF. "
            "Upload a typed PDF, DOCX, or PPTX — or configure GEMINI_API_KEY / OPENAI_API_KEY in backend/.env for handwritten scans."
        )
    return pages


def extract_docx(file_path: Path) -> list[ExtractedPage]:
    doc = DocxDocument(str(file_path))
    pages: list[ExtractedPage] = []
    current_lines: list[str] = []
    current_heading = "Overview"
    current_len = 0
    page_num = 1
    chars_per_page = 1800

    for para in doc.paragraphs:
        text = clean_text(para.text)
        if not text:
            continue
        style_name = (para.style.name or "").lower() if para.style else ""
        is_heading = "heading" in style_name or "title" in style_name

        if is_heading and current_len > 300:
            pages.append(
                ExtractedPage(
                    page_number=page_num,
                    heading=current_heading,
                    text="\n".join(current_lines).strip(),
                )
            )
            page_num += 1
            current_lines = [text]
            current_heading = text[:95]
            current_len = len(text)
            continue

        if is_heading and current_len == 0:
            current_heading = text[:95]

        current_lines.append(text)
        current_len += len(text)

        if current_len >= chars_per_page:
            pages.append(
                ExtractedPage(
                    page_number=page_num,
                    heading=current_heading,
                    text="\n".join(current_lines).strip(),
                )
            )
            page_num += 1
            current_lines = []
            current_len = 0

    # Also capture table content
    table_lines: list[str] = []
    for table in doc.tables:
        for row in table.rows:
            cells = [clean_text(c.text) for c in row.cells if clean_text(c.text)]
            if cells:
                table_lines.append(" | ".join(cells))
    if table_lines:
        current_lines.extend(table_lines)

    if current_lines:
        pages.append(
            ExtractedPage(
                page_number=page_num,
                heading=current_heading if current_heading else f"Section {page_num}",
                text="\n".join(current_lines).strip(),
            )
        )

    if not pages:
        pages.append(
            ExtractedPage(page_number=1, heading="Empty Document", text="No readable text found in this DOCX file.")
        )
    return pages


def extract_pptx(file_path: Path) -> list[ExtractedPage]:
    prs = Presentation(str(file_path))
    pages: list[ExtractedPage] = []
    for idx, slide in enumerate(prs.slides, start=1):
        lines: list[str] = []
        title_text = ""
        for shape in slide.shapes:
            if shape.has_text_frame:
                for para in shape.text_frame.paragraphs:
                    txt = clean_text(para.text)
                    if txt:
                        lines.append(txt)
                        if not title_text and shape == slide.shapes.title:
                            title_text = txt[:95]
            elif shape.has_table:
                for row in shape.table.rows:
                    cells = [clean_text(c.text) for c in row.cells if clean_text(c.text)]
                    if cells:
                        lines.append(" | ".join(cells))
        if slide.has_notes_slide and slide.notes_slide.notes_text_frame:
            notes = clean_text(slide.notes_slide.notes_text_frame.text)
            if notes:
                lines.append(f"Speaker Notes: {notes}")

        combined = clean_text("\n".join(lines))
        if combined:
            heading = title_text or _detect_heading(combined, fallback=f"Slide {idx}")
            pages.append(ExtractedPage(page_number=idx, heading=heading, text=combined))

    if not pages:
        pages.append(
            ExtractedPage(page_number=1, heading="Empty Presentation", text="No readable text found in this PPTX file.")
        )
    return pages


def extract_ppt_legacy(file_path: Path) -> list[ExtractedPage]:
    # Best-effort ASCII/UTF-16 string recovery for legacy .ppt binary format
    data = file_path.read_bytes()
    ascii_runs = re.findall(rb"[A-Za-z0-9 ,.;:()\-/'\"\n]{25,}", data)
    cleaned_runs = []
    for run in ascii_runs:
        try:
            decoded = clean_text(run.decode("latin-1"))
            if len(decoded.split()) >= 5 and not decoded.startswith("Root Entry"):
                cleaned_runs.append(decoded)
        except Exception:
            continue
    text = "\n\n".join(cleaned_runs[:120])
    if not text.strip():
        text = (
            "This legacy .ppt binary file contained limited extractable text. "
            "For best RAG accuracy and slide-level citations, consider converting it to .pptx or .pdf."
        )
    return [ExtractedPage(page_number=1, heading="Legacy PPT Content", text=text)]


def extract_txt(file_path: Path) -> list[ExtractedPage]:
    raw = file_path.read_text(encoding="utf-8", errors="replace").strip()
    if not raw:
        return [ExtractedPage(page_number=1, heading="Empty Text File", text="No readable text found in this TXT file.")]

    # Split long text files into logical ~2500-char pages on paragraph boundaries
    paragraphs = [p.strip() for p in re.split(r"\n\s*\n", raw) if p.strip()]
    pages: list[ExtractedPage] = []
    buf: list[str] = []
    buf_len = 0
    for para in paragraphs:
        if buf and buf_len + len(para) > 2500:
            page_text = "\n\n".join(buf)
            first_line = buf[0].splitlines()[0][:80].strip()
            heading = first_line if 3 <= len(first_line) <= 80 else f"Section {len(pages) + 1}"
            pages.append(ExtractedPage(page_number=len(pages) + 1, heading=heading, text=page_text))
            buf = [para]
            buf_len = len(para)
        else:
            buf.append(para)
            buf_len += len(para) + 2

    if buf:
        page_text = "\n\n".join(buf)
        first_line = buf[0].splitlines()[0][:80].strip()
        heading = first_line if 3 <= len(first_line) <= 80 else f"Section {len(pages) + 1}"
        pages.append(ExtractedPage(page_number=len(pages) + 1, heading=heading, text=page_text))

    return pages


def parse_document(file_path: Path, file_type: str, user_settings: Any = None) -> list[ExtractedPage]:
    ft = file_type.lower().lstrip(".")
    if ft == "pdf":
        return extract_pdf(file_path, user_settings=user_settings)
    if ft == "docx":
        return extract_docx(file_path)
    if ft == "pptx":
        return extract_pptx(file_path)
    if ft == "ppt":
        return extract_ppt_legacy(file_path)
    if ft == "txt":
        return extract_txt(file_path)
    raise ValueError(f"Unsupported file type: {file_type}")


def chunk_pages(
    pages: list[ExtractedPage], chunk_size: int = 750, overlap: int = 140
) -> list[TextChunk]:
    chunks: list[TextChunk] = []
    idx = 0
    for page in pages:
        paragraphs = [p.strip() for p in re.split(r"\n\s*\n", page.text) if p.strip()]
        if not paragraphs:
            continue

        buffer = ""
        for para in paragraphs:
            if len(buffer) + len(para) + 1 <= chunk_size:
                buffer = f"{buffer}\n{para}".strip() if buffer else para
            else:
                if buffer:
                    chunks.append(
                        TextChunk(
                            chunk_index=idx,
                            page_number=page.page_number,
                            heading=page.heading,
                            content=buffer,
                        )
                    )
                    idx += 1
                    tail = buffer[-overlap:].strip() if overlap > 0 else ""
                    buffer = f"{tail} {para}".strip() if tail else para
                else:
                    # Split overly long single paragraph
                    start = 0
                    while start < len(para):
                        end = min(start + chunk_size, len(para))
                        piece = para[start:end].strip()
                        if piece:
                            chunks.append(
                                TextChunk(
                                    chunk_index=idx,
                                    page_number=page.page_number,
                                    heading=page.heading,
                                    content=piece,
                                )
                            )
                            idx += 1
                        if end >= len(para):
                            break
                        start = max(end - overlap, start + 1)
                    buffer = ""

        if buffer:
            chunks.append(
                TextChunk(
                    chunk_index=idx,
                    page_number=page.page_number,
                    heading=page.heading,
                    content=buffer,
                )
            )
            idx += 1
    return chunks
