"""Section-aware document chunker with bounded token sizing and metadata."""

import re
from typing import Literal

from app.repositories.chroma_repo import DocumentChunk

_KNOWN_HEADING_KEYWORDS = (
    "summary",
    "professional summary",
    "profile",
    "objective",
    "skills",
    "technical skills",
    "core competencies",
    "experience",
    "work experience",
    "professional experience",
    "employment history",
    "projects",
    "key projects",
    "education",
    "certifications",
    "publications",
    "awards",
    "requirements",
    "required qualifications",
    "minimum qualifications",
    "basic qualifications",
    "qualifications",
    "preferred qualifications",
    "nice to have",
    "bonus qualifications",
    "responsibilities",
    "key responsibilities",
    "what you'll do",
    "what you will do",
    "about the role",
    "about us",
    "overview",
    "benefits",
)

_MARKDOWN_HEADING_RE = re.compile(r"^#{1,4}\s+(.+?)\s*$")
_COLON_HEADING_RE = re.compile(r"^([A-Za-z][A-Za-z0-9 &/\-]{1,45}):\s*$")


def estimate_tokens(text: str) -> int:
    """Estimate token count deterministically without network-dependent tokenizers."""
    words = text.split()
    if not words:
        return 0
    # Approximate BPE expansion (~1.3 tokens per whitespace word, at least word count)
    return max(len(words), int(round(len(words) * 1.3)))


def _normalize_heading(raw: str) -> str:
    cleaned = raw.strip().strip("#").rstrip(":").strip()
    return " ".join(cleaned.split())


def detect_section_heading(line: str) -> str | None:
    """Return canonical section heading if line looks like a resume/JD section header."""
    stripped = line.strip()
    if not stripped or len(stripped) > 65:
        return None
    if stripped.startswith(("-", "*", "•", "—")):
        return None

    md_match = _MARKDOWN_HEADING_RE.match(stripped)
    if md_match:
        return _normalize_heading(md_match.group(1))

    colon_match = _COLON_HEADING_RE.match(stripped)
    if colon_match:
        candidate = _normalize_heading(colon_match.group(1))
        if candidate.lower() in _KNOWN_HEADING_KEYWORDS or len(candidate.split()) <= 4:
            return candidate

    lowered = _normalize_heading(stripped).lower()
    if lowered in _KNOWN_HEADING_KEYWORDS:
        normalized = _normalize_heading(stripped)
        return normalized.title() if stripped.isupper() else normalized

    if (
        stripped.isupper()
        and any(ch.isalpha() for ch in stripped)
        and len(stripped.split()) <= 5
        and "," not in stripped
        and "|" not in stripped
    ):
        return _normalize_heading(stripped).title()

    return None


def split_into_sections(text: str) -> list[tuple[str, str]]:
    """Group document lines into ordered (section_title, section_body) tuples."""
    sections: list[tuple[str, str]] = []
    current_section = "Overview"
    current_lines: list[str] = []

    for raw_line in text.splitlines():
        heading = detect_section_heading(raw_line)
        if heading is not None:
            body = "\n".join(current_lines).strip()
            if body:
                sections.append((current_section, body))
            current_section = heading
            current_lines = []
        else:
            current_lines.append(raw_line)

    trailing = "\n".join(current_lines).strip()
    if trailing:
        sections.append((current_section, trailing))

    if not sections and text.strip():
        sections.append(("Overview", text.strip()))

    return sections


def _split_text_with_overlap(text: str, max_tokens: int, overlap_tokens: int) -> list[str]:
    """Split text into word-bounded windows respecting max_tokens and overlap_tokens."""
    if estimate_tokens(text) <= max_tokens:
        return [text.strip()]

    # Convert token budgets back to conservative word budgets using the 1.3 factor.
    max_words = max(20, int(max_tokens / 1.3))
    overlap_words = min(max_words // 2, max(0, int(overlap_tokens / 1.3)))
    step_words = max(1, max_words - overlap_words)

    lines = [ln.strip() for ln in text.splitlines() if ln.strip()]
    words: list[str] = []
    for ln in lines:
        words.extend(ln.split())

    if len(words) <= max_words:
        return [" ".join(words)]

    chunks: list[str] = []
    start = 0
    while start < len(words):
        end = min(len(words), start + max_words)
        piece = " ".join(words[start:end]).strip()
        if piece:
            chunks.append(piece)
        if end >= len(words):
            break
        start += step_words
    return chunks


def chunk_document(
    *,
    doc_id: str,
    doc_type: Literal["resume", "job"],
    job_index: int | None,
    doc_label: str,
    raw_text: str,
    max_tokens: int = 450,
    overlap_tokens: int = 60,
) -> list[DocumentChunk]:
    """Split raw document text into section-aware bounded chunks with metadata."""
    sections = split_into_sections(raw_text)
    chunks: list[DocumentChunk] = []
    chunk_counter = 0

    for section_title, section_body in sections:
        header_prefix = f"[{doc_label}: {section_title}]\n"
        header_tokens = estimate_tokens(header_prefix)
        body_budget = max(50, max_tokens - header_tokens)

        pieces = _split_text_with_overlap(
            section_body,
            max_tokens=body_budget,
            overlap_tokens=overlap_tokens,
        )
        for piece in pieces:
            chunk_counter += 1
            chunk_id = f"{doc_id}::chunk_{chunk_counter:03d}"
            chunks.append(
                DocumentChunk(
                    chunk_id=chunk_id,
                    doc_id=doc_id,
                    doc_type=doc_type,
                    job_index=job_index,
                    doc_label=doc_label,
                    section=section_title,
                    text=f"{header_prefix}{piece}",
                )
            )

    return chunks
