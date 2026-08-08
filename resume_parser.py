"""
resume_parser.py
Extracts raw text from uploaded PDF, DOCX, or TXT resumes.
Processing is in-memory only — no file is ever written permanently to disk.
"""

import io


class ResumeParsingError(Exception):
    """Raised when a resume file cannot be parsed."""


def extract_text_from_pdf(file_bytes: bytes) -> str:
    try:
        from pypdf import PdfReader
    except ImportError as exc:
        raise ResumeParsingError(
            "pypdf is not installed. Run: pip install pypdf"
        ) from exc

    try:
        reader = PdfReader(io.BytesIO(file_bytes))
        if len(reader.pages) == 0:
            raise ResumeParsingError("The PDF appears to have no pages.")

        pages_text = []
        for page in reader.pages:
            try:
                pages_text.append(page.extract_text() or "")
            except Exception:
                # Skip a single unreadable page rather than failing entirely
                continue

        text = "\n".join(pages_text).strip()
        if not text:
            raise ResumeParsingError(
                "No extractable text found. This PDF may be a scanned image "
                "without a text layer."
            )
        return text
    except ResumeParsingError:
        raise
    except Exception as exc:
        raise ResumeParsingError(f"Could not read this PDF file ({exc}).") from exc


def extract_text_from_docx(file_bytes: bytes) -> str:
    try:
        import docx
    except ImportError as exc:
        raise ResumeParsingError(
            "python-docx is not installed. Run: pip install python-docx"
        ) from exc

    try:
        document = docx.Document(io.BytesIO(file_bytes))
        paragraphs = [p.text for p in document.paragraphs if p.text and p.text.strip()]

        # Also capture text inside tables (common in resumes with table layouts)
        for table in document.tables:
            for row in table.rows:
                for cell in row.cells:
                    if cell.text and cell.text.strip():
                        paragraphs.append(cell.text)

        text = "\n".join(paragraphs).strip()
        if not text:
            raise ResumeParsingError("No extractable text found in this DOCX file.")
        return text
    except ResumeParsingError:
        raise
    except Exception as exc:
        raise ResumeParsingError(f"Could not read this DOCX file ({exc}).") from exc


def extract_text_from_txt(file_bytes: bytes) -> str:
    try:
        text = file_bytes.decode("utf-8", errors="ignore").strip()
    except Exception as exc:
        raise ResumeParsingError(f"Could not read this TXT file ({exc}).") from exc

    if not text:
        raise ResumeParsingError("This TXT file appears to be empty.")
    return text


def parse_resume(filename: str, file_bytes: bytes) -> str:
    """
    Dispatches to the correct extractor based on file extension.
    Returns raw extracted text, or raises ResumeParsingError.
    """
    if not file_bytes:
        raise ResumeParsingError("The uploaded file is empty.")

    name = (filename or "").lower()

    if name.endswith(".pdf"):
        return extract_text_from_pdf(file_bytes)
    elif name.endswith(".docx"):
        return extract_text_from_docx(file_bytes)
    elif name.endswith(".txt"):
        return extract_text_from_txt(file_bytes)
    else:
        raise ResumeParsingError(
            "Unsupported file type. Please upload a PDF, DOCX, or TXT resume."
        )
