"""Document parsing and validation for PDF, DOCX, TXT, MD, and pasted text."""

from pathlib import Path
import io
import pymupdf
from docx import Document as DocxDocument

from app.exceptions import ValidationAppError

ALLOWED_EXTENSIONS = frozenset({".pdf", ".docx", ".txt", ".md"})


def validate_pasted_text(text: str, max_bytes: int) -> str:
    """Validate raw pasted text for non-emptiness and size bounds."""
    encoded = text.encode("utf-8")
    if len(encoded) > max_bytes:
        max_mb = max_bytes // (1024 * 1024)
        raise ValidationAppError(
            f"Pasted text exceeds the maximum allowed size of {max_mb} MB.",
            error_code="payload_too_large",
        )
    cleaned = text.strip()
    if not cleaned:
        raise ValidationAppError("Pasted text cannot be empty.", error_code="empty_document")
    return cleaned


def parse_document_bytes(filename: str, content: bytes, max_bytes: int) -> str:
    """Validate file metadata/size and extract normalized UTF-8 text."""
    if not filename:
        raise ValidationAppError("Filename is required.", error_code="missing_filename")

    ext = Path(filename).suffix.lower()
    if ext not in ALLOWED_EXTENSIONS:
        allowed = ", ".join(sorted(ALLOWED_EXTENSIONS))
        raise ValidationAppError(
            f"Unsupported file extension '{ext or 'none'}'. Allowed types: {allowed}.",
            error_code="unsupported_file_type",
        )

    if not content:
        raise ValidationAppError("Uploaded file is empty.", error_code="empty_file")

    if len(content) > max_bytes:
        max_mb = max_bytes // (1024 * 1024)
        raise ValidationAppError(
            f"File '{filename}' exceeds the maximum allowed size of {max_mb} MB.",
            error_code="file_too_large",
        )

    if ext in {".txt", ".md"}:
        extracted = _parse_text(content, filename)
    elif ext == ".pdf":
        extracted = _parse_pdf(content, filename)
    else:
        extracted = _parse_docx(content, filename)

    cleaned = extracted.strip()
    if not cleaned:
        raise ValidationAppError(
            f"No readable text could be extracted from '{filename}'.",
            error_code="empty_extracted_text",
        )
    return cleaned


def _parse_text(content: bytes, filename: str) -> str:
    try:
        return content.decode("utf-8")
    except UnicodeDecodeError as exc:
        raise ValidationAppError(
            f"File '{filename}' must be valid UTF-8 text.",
            error_code="invalid_encoding",
        ) from exc


def _parse_pdf(content: bytes, filename: str) -> str:
    try:
        with pymupdf.open(stream=content, filetype="pdf") as pdf_doc:
            pages = [page.get_text("text") for page in pdf_doc]
        return "\n".join(page for page in pages if page.strip())
    except Exception as exc:
        raise ValidationAppError(
            f"Failed to parse PDF '{filename}': file may be corrupt or encrypted.",
            error_code="corrupt_pdf",
        ) from exc


def _parse_docx(content: bytes, filename: str) -> str:
    try:
        doc = DocxDocument(io.BytesIO(content))
        parts: list[str] = [p.text for p in doc.paragraphs if p.text.strip()]
        for table in doc.tables:
            for row in table.rows:
                row_text = " | ".join(cell.text.strip() for cell in row.cells if cell.text.strip())
                if row_text:
                    parts.append(row_text)
        return "\n".join(parts)
    except Exception as exc:
        raise ValidationAppError(
            f"Failed to parse DOCX '{filename}': file may be corrupt.",
            error_code="corrupt_docx",
        ) from exc
