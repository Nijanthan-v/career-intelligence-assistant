"""SQLite connection management and schema initialization."""

from contextlib import contextmanager
from pathlib import Path
import sqlite3
from typing import Iterator

SCHEMA_SQL = """
CREATE TABLE IF NOT EXISTS documents (
    doc_id TEXT PRIMARY KEY,
    doc_type TEXT NOT NULL CHECK(doc_type IN ('resume', 'job')),
    job_index INTEGER,
    doc_label TEXT NOT NULL,
    title TEXT NOT NULL,
    filename TEXT,
    raw_text TEXT NOT NULL,
    chunk_count INTEGER NOT NULL DEFAULT 0,
    created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS resume_profiles (
    doc_id TEXT PRIMARY KEY REFERENCES documents(doc_id) ON DELETE CASCADE,
    profile_json TEXT NOT NULL,
    updated_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS job_requirements (
    doc_id TEXT PRIMARY KEY REFERENCES documents(doc_id) ON DELETE CASCADE,
    requirements_json TEXT NOT NULL,
    updated_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS gap_analyses (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    resume_id TEXT NOT NULL REFERENCES documents(doc_id) ON DELETE CASCADE,
    job_id TEXT NOT NULL REFERENCES documents(doc_id) ON DELETE CASCADE,
    report_json TEXT NOT NULL,
    created_at TEXT NOT NULL,
    UNIQUE(resume_id, job_id)
);

CREATE TABLE IF NOT EXISTS chat_messages (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    session_id TEXT NOT NULL,
    role TEXT NOT NULL CHECK(role IN ('user', 'assistant')),
    content TEXT NOT NULL,
    citations_json TEXT NOT NULL DEFAULT '[]',
    trace_json TEXT,
    created_at TEXT NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_chat_session_id ON chat_messages(session_id, id);
CREATE INDEX IF NOT EXISTS idx_documents_type_index ON documents(doc_type, job_index);
"""


def init_db(sqlite_path: str) -> None:
    """Create parent directory and initialize SQLite tables."""
    db_file = Path(sqlite_path)
    db_file.parent.mkdir(parents=True, exist_ok=True)
    with get_connection(sqlite_path) as conn:
        conn.executescript(SCHEMA_SQL)
        conn.commit()


@contextmanager
def get_connection(sqlite_path: str) -> Iterator[sqlite3.Connection]:
    """Yield a configured SQLite connection with foreign keys enabled."""
    db_file = Path(sqlite_path)
    db_file.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(db_file), check_same_thread=False)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON;")
    conn.execute("PRAGMA journal_mode = WAL;")
    try:
        yield conn
    finally:
        conn.close()

