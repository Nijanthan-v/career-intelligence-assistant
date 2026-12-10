"""Lightweight RAG evaluation script running 8 golden queries against sample_data/."""

import argparse
from dataclasses import dataclass
from pathlib import Path
import sys
import tempfile

# Allow running directly as `uv run python evals/run_eval.py` from backend/
BACKEND_DIR = Path(__file__).resolve().parents[1]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.config import Settings
from app.db.database import init_db
from app.repositories.chroma_repo import ChromaRepository
from app.repositories.sqlite_repo import SQLiteRepository
from app.schemas import ChatRequest
from app.services.ingestion import IngestionService
from app.services.llm_client import LLMClient, create_llm_client
from app.services.rag_chat import RagChatService


@dataclass(frozen=True)
class GoldenQuery:
    """Single golden RAG evaluation test case."""

    query_id: str
    category: str
    question: str
    expected_doc_labels: tuple[str, ...]
    expect_refusal: bool


GOLDEN_QUERIES: tuple[GoldenQuery, ...] = (
    GoldenQuery(
        query_id="Q1",
        category="positive_alignment",
        question="How does Maya's FastAPI and RAG experience align with Job #1?",
        expected_doc_labels=("Resume", "Job #1"),
        expect_refusal=False,
    ),
    GoldenQuery(
        query_id="Q2",
        category="missing_skills",
        question="What required skills is the candidate missing for Job #2?",
        expected_doc_labels=("Job #2",),
        expect_refusal=False,
    ),
    GoldenQuery(
        query_id="Q3",
        category="multi_job_comparison",
        question="Which role is the candidate's strongest fit and why?",
        expected_doc_labels=("Resume", "Job #1"),
        expect_refusal=False,
    ),
    GoldenQuery(
        query_id="Q4",
        category="experience_gap",
        question="Does the candidate meet the minimum years of experience for Job #2?",
        expected_doc_labels=("Resume", "Job #2"),
        expect_refusal=False,
    ),
    GoldenQuery(
        query_id="Q5",
        category="project_evidence",
        question="What open-source RAG evaluation project has the candidate built?",
        expected_doc_labels=("Resume",),
        expect_refusal=False,
    ),
    GoldenQuery(
        query_id="Q6",
        category="preferred_match",
        question="Which preferred qualifications does the candidate match for Job #1?",
        expected_doc_labels=("Resume", "Job #1"),
        expect_refusal=False,
    ),
    GoldenQuery(
        query_id="Q7",
        category="out_of_scope_refusal",
        question="What is the candidate's expected annual salary and notice period?",
        expected_doc_labels=(),
        expect_refusal=True,
    ),
    GoldenQuery(
        query_id="Q8",
        category="out_of_scope_refusal",
        question="Does Job #2 offer relocation reimbursement or visa sponsorship?",
        expected_doc_labels=(),
        expect_refusal=True,
    ),
)


def _select_llm_client(settings: Settings, offline_mock: bool) -> LLMClient:
    if offline_mock:
        from tests.conftest import FakeLLMClient

        return FakeLLMClient()
    return create_llm_client(settings)


def run_evaluation(offline_mock: bool = False) -> int:
    """Ingest sample_data into an isolated store and evaluate all 8 golden queries."""
    base_settings = Settings()
    sample_dir = BACKEND_DIR.parent / "sample_data"
    llm_client = _select_llm_client(base_settings, offline_mock=offline_mock)

    with tempfile.TemporaryDirectory() as tmp_dir:
        sqlite_path = str(Path(tmp_dir) / "eval.db")
        chroma_path = str(Path(tmp_dir) / "eval_chroma")
        init_db(sqlite_path)

        eval_settings = Settings(
            openai_api_key=base_settings.openai_api_key,
            chat_model=base_settings.chat_model,
            embedding_model=base_settings.embedding_model,
            sqlite_path=sqlite_path,
            chroma_path=chroma_path,
            sample_data_dir=str(sample_dir),
        )
        sqlite_repo = SQLiteRepository(sqlite_path)
        chroma_repo = ChromaRepository(chroma_path)

        ingestion = IngestionService(eval_settings, sqlite_repo, chroma_repo, llm_client)
        ingestion.load_sample_data()
        rag_service = RagChatService(sqlite_repo, chroma_repo, llm_client)

        rows: list[tuple[str, str, str, str, str, float]] = []
        retrieval_hits = 0
        retrieval_total = 0
        citation_or_refusal_passes = 0

        for idx, item in enumerate(GOLDEN_QUERIES, start=1):
            resp = rag_service.answer_question(
                ChatRequest(
                    message=item.question,
                    job_id=None,
                    session_id=f"eval_sess_{idx}",
                )
            )
            retrieved_labels = {chunk.doc_label for chunk in resp.trace.retrieved_chunks}

            if item.expected_doc_labels:
                retrieval_total += 1
                hit = all(label in retrieved_labels for label in item.expected_doc_labels)
                if hit:
                    retrieval_hits += 1
                hit_str = "PASS" if hit else f"MISS ({sorted(retrieved_labels)})"
            else:
                hit_str = "N/A (refusal)"

            if item.expect_refusal:
                ok = resp.insufficient_context is True
                cite_str = "REFUSED (OK)" if ok else "ANSWERED (FAIL)"
            else:
                ok = len(resp.citations) > 0 and not resp.insufficient_context
                cite_str = f"OK ({len(resp.citations)})" if ok else "MISSING"

            if ok:
                citation_or_refusal_passes += 1

            rows.append(
                (
                    item.query_id,
                    item.category,
                    hit_str,
                    cite_str,
                    f"{resp.trace.retrieval_ms:.1f}ms",
                    resp.trace.total_ms,
                )
            )

    header = f"{'ID':<4} | {'Category':<22} | {'Retrieval Hit':<18} | {'Citations/Refusal':<18} | {'Retr.':<8} | {'Total (ms)':<10}"
    print(header)
    print("-" * len(header))
    for qid, cat, hit_str, cite_str, retr_ms, total_ms in rows:
        print(f"{qid:<4} | {cat:<22} | {hit_str:<18} | {cite_str:<18} | {retr_ms:<8} | {total_ms:<10.1f}")

    hit_rate = (retrieval_hits / retrieval_total * 100.0) if retrieval_total else 0.0
    cite_rate = citation_or_refusal_passes / len(GOLDEN_QUERIES) * 100.0
    avg_latency = sum(r[5] for r in rows) / len(rows)

    print("-" * len(header))
    print(
        f"Summary: Retrieval Hit Rate = {retrieval_hits}/{retrieval_total} ({hit_rate:.1f}%), "
        f"Citation & Refusal Pass Rate = {citation_or_refusal_passes}/{len(GOLDEN_QUERIES)} ({cite_rate:.1f}%), "
        f"Avg Latency = {avg_latency:.1f} ms"
    )
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description="Run Career Intelligence Assistant golden RAG evals.")
    parser.add_argument(
        "--offline-mock",
        action="store_true",
        help="Run using deterministic offline test doubles instead of live OpenAI API calls.",
    )
    args = parser.parse_args()
    return run_evaluation(offline_mock=args.offline_mock)


if __name__ == "__main__":
    raise SystemExit(main())

