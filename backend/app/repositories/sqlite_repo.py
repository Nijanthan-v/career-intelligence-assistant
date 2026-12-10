"""SQLite repository for documents, structured extractions, gap analyses, and chat history."""

from datetime import datetime, timezone
import json
import sqlite3
from typing import Literal

from app.db.database import get_connection
from app.schemas import (
    ChatCitation,
    ChatMessageRecord,
    ChatTrace,
    DocumentSummary,
    DocumentsListResponse,
    JobAnalysisReport,
    JobRequirements,
    ResumeProfile,
)


def _utc_now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


class SQLiteRepository:
    """Persistence layer backed by SQLite."""

    def __init__(self, sqlite_path: str) -> None:
        self._sqlite_path = sqlite_path

    def health_check(self) -> tuple[bool, str]:
        """Verify SQLite connectivity and schema presence."""
        try:
            with get_connection(self._sqlite_path) as conn:
                row = conn.execute("SELECT COUNT(*) AS cnt FROM documents").fetchone()
                doc_count = int(row["cnt"]) if row else 0
            return True, f"SQLite ready ({doc_count} documents)"
        except Exception as exc:
            return False, f"SQLite error: {exc}"

    def _row_to_summary(self, row: sqlite3.Row) -> DocumentSummary:
        doc_type: Literal["resume", "job"] = "resume" if row["doc_type"] == "resume" else "job"
        candidate_name: str | None = None
        skill_count: int | None = None
        required_skill_count: int | None = None
        preferred_skill_count: int | None = None

        if doc_type == "resume" and row["profile_json"]:
            profile = ResumeProfile.model_validate_json(row["profile_json"])
            candidate_name = profile.candidate_name
            skill_count = len(profile.skills)
        elif doc_type == "job" and row["requirements_json"]:
            reqs = JobRequirements.model_validate_json(row["requirements_json"])
            required_skill_count = len(reqs.required_skills)
            preferred_skill_count = len(reqs.preferred_skills)

        return DocumentSummary(
            doc_id=str(row["doc_id"]),
            doc_type=doc_type,
            job_index=int(row["job_index"]) if row["job_index"] is not None else None,
            doc_label=str(row["doc_label"]),
            title=str(row["title"]),
            filename=str(row["filename"]) if row["filename"] is not None else None,
            chunk_count=int(row["chunk_count"]),
            created_at=str(row["created_at"]),
            candidate_name=candidate_name,
            skill_count=skill_count,
            required_skill_count=required_skill_count,
            preferred_skill_count=preferred_skill_count,
        )

    def list_documents(self) -> DocumentsListResponse:
        """Return active resume and ordered list of uploaded job descriptions."""
        query = """
            SELECT
                d.doc_id, d.doc_type, d.job_index, d.doc_label, d.title,
                d.filename, d.chunk_count, d.created_at,
                rp.profile_json,
                jr.requirements_json
            FROM documents d
            LEFT JOIN resume_profiles rp ON d.doc_id = rp.doc_id
            LEFT JOIN job_requirements jr ON d.doc_id = jr.doc_id
            ORDER BY d.doc_type ASC, d.job_index ASC, d.created_at ASC
        """
        resume: DocumentSummary | None = None
        jobs: list[DocumentSummary] = []

        with get_connection(self._sqlite_path) as conn:
            rows = conn.execute(query).fetchall()
            for row in rows:
                summary = self._row_to_summary(row)
                if summary.doc_type == "resume":
                    resume = summary
                else:
                    jobs.append(summary)

        return DocumentsListResponse(resume=resume, jobs=jobs)

    def get_document(self, doc_id: str) -> DocumentSummary | None:
        """Fetch a single document summary by ID."""
        query = """
            SELECT
                d.doc_id, d.doc_type, d.job_index, d.doc_label, d.title,
                d.filename, d.chunk_count, d.created_at,
                rp.profile_json,
                jr.requirements_json
            FROM documents d
            LEFT JOIN resume_profiles rp ON d.doc_id = rp.doc_id
            LEFT JOIN job_requirements jr ON d.doc_id = jr.doc_id
            WHERE d.doc_id = ?
        """
        with get_connection(self._sqlite_path) as conn:
            row = conn.execute(query, (doc_id,)).fetchone()
            return self._row_to_summary(row) if row else None

    def get_active_resume(self) -> tuple[DocumentSummary, ResumeProfile] | None:
        """Return the active resume summary and parsed profile."""
        query = """
            SELECT
                d.doc_id, d.doc_type, d.job_index, d.doc_label, d.title,
                d.filename, d.chunk_count, d.created_at,
                rp.profile_json,
                NULL AS requirements_json
            FROM documents d
            INNER JOIN resume_profiles rp ON d.doc_id = rp.doc_id
            WHERE d.doc_type = 'resume'
            LIMIT 1
        """
        with get_connection(self._sqlite_path) as conn:
            row = conn.execute(query).fetchone()
            if not row:
                return None
            summary = self._row_to_summary(row)
            profile = ResumeProfile.model_validate_json(row["profile_json"])
            return summary, profile

    def get_active_resume_id(self) -> str | None:
        """Return the doc_id of the active resume if present."""
        with get_connection(self._sqlite_path) as conn:
            row = conn.execute("SELECT doc_id FROM documents WHERE doc_type = 'resume' LIMIT 1").fetchone()
            return str(row["doc_id"]) if row else None

    def get_job_with_requirements(self, job_id: str) -> tuple[DocumentSummary, JobRequirements] | None:
        """Return a specific job summary and its parsed requirements."""
        query = """
            SELECT
                d.doc_id, d.doc_type, d.job_index, d.doc_label, d.title,
                d.filename, d.chunk_count, d.created_at,
                NULL AS profile_json,
                jr.requirements_json
            FROM documents d
            INNER JOIN job_requirements jr ON d.doc_id = jr.doc_id
            WHERE d.doc_id = ? AND d.doc_type = 'job'
        """
        with get_connection(self._sqlite_path) as conn:
            row = conn.execute(query, (job_id,)).fetchone()
            if not row:
                return None
            summary = self._row_to_summary(row)
            requirements = JobRequirements.model_validate_json(row["requirements_json"])
            return summary, requirements

    def list_jobs_with_requirements(self) -> list[tuple[DocumentSummary, JobRequirements]]:
        """Return all jobs with their parsed requirements ordered by job_index."""
        query = """
            SELECT
                d.doc_id, d.doc_type, d.job_index, d.doc_label, d.title,
                d.filename, d.chunk_count, d.created_at,
                NULL AS profile_json,
                jr.requirements_json
            FROM documents d
            INNER JOIN job_requirements jr ON d.doc_id = jr.doc_id
            WHERE d.doc_type = 'job'
            ORDER BY d.job_index ASC, d.created_at ASC
        """
        results: list[tuple[DocumentSummary, JobRequirements]] = []
        with get_connection(self._sqlite_path) as conn:
            rows = conn.execute(query).fetchall()
            for row in rows:
                summary = self._row_to_summary(row)
                requirements = JobRequirements.model_validate_json(row["requirements_json"])
                results.append((summary, requirements))
        return results

    def get_next_job_index(self) -> int:
        """Compute the next sequential 1-based job index."""
        with get_connection(self._sqlite_path) as conn:
            row = conn.execute(
                "SELECT COALESCE(MAX(job_index), 0) AS max_idx FROM documents WHERE doc_type = 'job'"
            ).fetchone()
            return int(row["max_idx"]) + 1 if row else 1

    def save_resume(
        self,
        doc_id: str,
        doc_label: str,
        title: str,
        filename: str | None,
        raw_text: str,
        chunk_count: int,
        profile: ResumeProfile,
    ) -> DocumentSummary:
        """Replace any existing resume, clear cached analyses, and store the new resume."""
        now = _utc_now_iso()
        with get_connection(self._sqlite_path) as conn:
            conn.execute("DELETE FROM gap_analyses")
            conn.execute("DELETE FROM documents WHERE doc_type = 'resume'")
            conn.execute(
                """
                INSERT INTO documents (
                    doc_id, doc_type, job_index, doc_label, title, filename, raw_text, chunk_count, created_at
                ) VALUES (?, 'resume', NULL, ?, ?, ?, ?, ?, ?)
                """,
                (doc_id, doc_label, title, filename, raw_text, chunk_count, now),
            )
            conn.execute(
                """
                INSERT INTO resume_profiles (doc_id, profile_json, updated_at)
                VALUES (?, ?, ?)
                """,
                (doc_id, profile.model_dump_json(), now),
            )
            conn.commit()

        return DocumentSummary(
            doc_id=doc_id,
            doc_type="resume",
            job_index=None,
            doc_label=doc_label,
            title=title,
            filename=filename,
            chunk_count=chunk_count,
            created_at=now,
            candidate_name=profile.candidate_name,
            skill_count=len(profile.skills),
        )

    def save_job(
        self,
        doc_id: str,
        job_index: int,
        doc_label: str,
        title: str,
        filename: str | None,
        raw_text: str,
        chunk_count: int,
        requirements: JobRequirements,
    ) -> DocumentSummary:
        """Store a new job description and its extracted requirements."""
        now = _utc_now_iso()
        with get_connection(self._sqlite_path) as conn:
            conn.execute(
                """
                INSERT INTO documents (
                    doc_id, doc_type, job_index, doc_label, title, filename, raw_text, chunk_count, created_at
                ) VALUES (?, 'job', ?, ?, ?, ?, ?, ?, ?)
                """,
                (doc_id, job_index, doc_label, title, filename, raw_text, chunk_count, now),
            )
            conn.execute(
                """
                INSERT INTO job_requirements (doc_id, requirements_json, updated_at)
                VALUES (?, ?, ?)
                """,
                (doc_id, requirements.model_dump_json(), now),
            )
            conn.commit()

        return DocumentSummary(
            doc_id=doc_id,
            doc_type="job",
            job_index=job_index,
            doc_label=doc_label,
            title=title,
            filename=filename,
            chunk_count=chunk_count,
            created_at=now,
            required_skill_count=len(requirements.required_skills),
            preferred_skill_count=len(requirements.preferred_skills),
        )

    def delete_document(self, doc_id: str) -> Literal["resume", "job"] | None:
        """Delete a document and cascade-remove its structured extraction and analyses."""
        with get_connection(self._sqlite_path) as conn:
            row = conn.execute("SELECT doc_type FROM documents WHERE doc_id = ?", (doc_id,)).fetchone()
            if not row:
                return None
            doc_type: Literal["resume", "job"] = "resume" if row["doc_type"] == "resume" else "job"
            conn.execute("DELETE FROM gap_analyses WHERE resume_id = ? OR job_id = ?", (doc_id, doc_id))
            conn.execute("DELETE FROM documents WHERE doc_id = ?", (doc_id,))
            conn.commit()
            return doc_type

    def get_gap_analysis(self, resume_id: str, job_id: str) -> JobAnalysisReport | None:
        """Fetch a cached gap analysis report if present."""
        with get_connection(self._sqlite_path) as conn:
            row = conn.execute(
                "SELECT report_json FROM gap_analyses WHERE resume_id = ? AND job_id = ?",
                (resume_id, job_id),
            ).fetchone()
            if not row:
                return None
            report = JobAnalysisReport.model_validate_json(row["report_json"])
            return report.model_copy(update={"cached": True})

    def save_gap_analysis(self, report: JobAnalysisReport) -> None:
        """Insert or update a cached gap analysis report."""
        with get_connection(self._sqlite_path) as conn:
            conn.execute(
                """
                INSERT INTO gap_analyses (resume_id, job_id, report_json, created_at)
                VALUES (?, ?, ?, ?)
                ON CONFLICT(resume_id, job_id) DO UPDATE SET
                    report_json = excluded.report_json,
                    created_at = excluded.created_at
                """,
                (report.resume_id, report.job_id, report.model_dump_json(), report.created_at),
            )
            conn.commit()

    def append_chat_message(
        self,
        session_id: str,
        role: Literal["user", "assistant"],
        content: str,
        citations: list[ChatCitation] | None = None,
        trace: ChatTrace | None = None,
    ) -> int:
        """Persist a chat turn and return its row ID."""
        now = _utc_now_iso()
        citations_json = json.dumps([c.model_dump() for c in (citations or [])])
        trace_json = trace.model_dump_json() if trace is not None else None
        with get_connection(self._sqlite_path) as conn:
            cursor = conn.execute(
                """
                INSERT INTO chat_messages (session_id, role, content, citations_json, trace_json, created_at)
                VALUES (?, ?, ?, ?, ?, ?)
                """,
                (session_id, role, content, citations_json, trace_json, now),
            )
            conn.commit()
            return int(cursor.lastrowid or 0)

    def get_chat_history(self, session_id: str, limit: int | None = None) -> list[ChatMessageRecord]:
        """Retrieve chat messages for a session in chronological order."""
        with get_connection(self._sqlite_path) as conn:
            if limit is not None:
                rows = conn.execute(
                    """
                    SELECT id, session_id, role, content, citations_json, trace_json, created_at
                    FROM (
                        SELECT id, session_id, role, content, citations_json, trace_json, created_at
                        FROM chat_messages
                        WHERE session_id = ?
                        ORDER BY id DESC
                        LIMIT ?
                    ) sub
                    ORDER BY id ASC
                    """,
                    (session_id, limit),
                ).fetchall()
            else:
                rows = conn.execute(
                    """
                    SELECT id, session_id, role, content, citations_json, trace_json, created_at
                    FROM chat_messages
                    WHERE session_id = ?
                    ORDER BY id ASC
                    """,
                    (session_id,),
                ).fetchall()

        records: list[ChatMessageRecord] = []
        for row in rows:
            raw_citations = json.loads(row["citations_json"] or "[]")
            citations = [ChatCitation.model_validate(item) for item in raw_citations]
            trace = ChatTrace.model_validate_json(row["trace_json"]) if row["trace_json"] else None
            role_val: Literal["user", "assistant"] = "user" if row["role"] == "user" else "assistant"
            records.append(
                ChatMessageRecord(
                    id=int(row["id"]),
                    session_id=str(row["session_id"]),
                    role=role_val,
                    content=str(row["content"]),
                    citations=citations,
                    trace=trace,
                    created_at=str(row["created_at"]),
                )
            )
        return records

    def clear_chat_history(self, session_id: str) -> int:
        """Delete all messages for a session and return deleted count."""
        with get_connection(self._sqlite_path) as conn:
            cursor = conn.execute("DELETE FROM chat_messages WHERE session_id = ?", (session_id,))
            conn.commit()
            return int(cursor.rowcount)

