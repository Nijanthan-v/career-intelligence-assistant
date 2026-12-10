"""Unit tests for section-aware document chunker."""

from app.services.chunker import chunk_document, detect_section_heading, estimate_tokens


def test_detect_section_headings() -> None:
    assert detect_section_heading("Summary") == "Summary"
    assert detect_section_heading("## Technical Skills") == "Technical Skills"
    assert detect_section_heading("Preferred Qualifications:") == "Preferred Qualifications"
    assert detect_section_heading("EXPERIENCE") == "Experience"
    assert detect_section_heading("- Built FastAPI service with Python") is None


def test_chunk_metadata_and_section_attachment() -> None:
    sample = (
        "Summary\n"
        "Backend engineer building RAG systems.\n\n"
        "Skills\n"
        "Python, FastAPI, ChromaDB, Docker\n\n"
        "Experience\n"
        "Senior Engineer at PulseAI Labs building production APIs."
    )
    chunks = chunk_document(
        doc_id="job_abc123",
        doc_type="job",
        job_index=2,
        doc_label="Job #2",
        raw_text=sample,
        max_tokens=450,
        overlap_tokens=60,
    )

    assert len(chunks) == 3
    assert [c.section for c in chunks] == ["Summary", "Skills", "Experience"]
    for idx, chunk in enumerate(chunks, start=1):
        assert chunk.doc_id == "job_abc123"
        assert chunk.doc_type == "job"
        assert chunk.job_index == 2
        assert chunk.doc_label == "Job #2"
        assert chunk.chunk_id == f"job_abc123::chunk_{idx:03d}"
        meta = chunk.to_metadata()
        assert meta["doc_label"] == "Job #2"
        assert meta["job_index"] == 2
        assert meta["section"] == chunk.section


def test_long_section_splits_within_token_bounds_and_overlaps() -> None:
    words = [f"token{i}" for i in range(420)]
    long_text = "Experience\n" + " ".join(words)

    chunks = chunk_document(
        doc_id="res_1",
        doc_type="resume",
        job_index=None,
        doc_label="Resume",
        raw_text=long_text,
        max_tokens=200,
        overlap_tokens=40,
    )

    assert len(chunks) >= 3
    for chunk in chunks:
        assert chunk.section == "Experience"
        assert estimate_tokens(chunk.text) <= 215
        assert "job_index" not in chunk.to_metadata()

    first_tail = chunks[0].text.split()[-10:]
    assert any(tok in chunks[1].text for tok in first_tail)

