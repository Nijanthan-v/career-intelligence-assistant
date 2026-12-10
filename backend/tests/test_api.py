"""API integration tests for FastAPI endpoints using isolated SQLite, ChromaDB, and mocked LLM."""

from pathlib import Path
from fastapi.testclient import TestClient
import pytest

from app.config import Settings, get_settings
from app.db.database import init_db
from app.dependencies import get_chroma_repo, get_llm_client, get_sqlite_repo
from app.main import create_app
from app.repositories.chroma_repo import ChromaRepository
from app.repositories.sqlite_repo import SQLiteRepository
from tests.conftest import FakeLLMClient


@pytest.fixture()
def api_client(tmp_path: Path) -> TestClient:
    sqlite_path = str(tmp_path / "api_test.db")
    chroma_path = str(tmp_path / "api_chroma")
    sample_dir = Path(__file__).resolve().parents[2] / "sample_data"
    init_db(sqlite_path)

    test_settings = Settings(
        sqlite_path=sqlite_path,
        chroma_path=chroma_path,
        sample_data_dir=str(sample_dir),
    )
    sqlite_repo = SQLiteRepository(sqlite_path)
    chroma_repo = ChromaRepository(chroma_path)
    fake_llm = FakeLLMClient()

    app = create_app()
    app.dependency_overrides[get_settings] = lambda: test_settings
    app.dependency_overrides[get_sqlite_repo] = lambda: sqlite_repo
    app.dependency_overrides[get_chroma_repo] = lambda: chroma_repo
    app.dependency_overrides[get_llm_client] = lambda: fake_llm

    with TestClient(app) as client:
        yield client


def test_health_endpoint(api_client: TestClient) -> None:
    resp = api_client.get("/api/health")
    assert resp.status_code == 200
    data = resp.json()
    assert data["status"] == "ok"
    assert data["sqlite"]["status"] == "ok"
    assert data["chromadb"]["status"] == "ok"


def test_document_upload_validation_and_crud(api_client: TestClient) -> None:
    bad_ext = api_client.post(
        "/api/documents/resume",
        files={"file": ("malware.exe", b"binary", "application/octet-stream")},
    )
    assert bad_ext.status_code == 400

    empty_file = api_client.post(
        "/api/documents/resume",
        files={"file": ("empty.txt", b"   ", "text/plain")},
    )
    assert empty_file.status_code == 400

    sample_resp = api_client.post("/api/documents/load-sample")
    assert sample_resp.status_code == 200
    sample_data = sample_resp.json()
    assert sample_data["resume"]["candidate_name"] == "Maya Lin"
    assert len(sample_data["jobs"]) == 2
    assert [j["doc_label"] for j in sample_data["jobs"]] == ["Job #1", "Job #2"]

    list_resp = api_client.get("/api/documents")
    assert list_resp.status_code == 200
    assert list_resp.json()["resume"] is not None
    assert len(list_resp.json()["jobs"]) == 2

    # Replacing resume invalidates prior cached analysis and keeps 1 active resume
    replace_resp = api_client.post(
        "/api/documents/resume",
        json={"text": "Summary\nMaya Lin senior engineer.\n\nSkills\nPython, FastAPI"},
    )
    assert replace_resp.status_code == 200
    new_resume_id = replace_resp.json()["doc_id"]
    assert new_resume_id != sample_data["resume"]["doc_id"]

    job_to_delete = sample_data["jobs"][1]["doc_id"]
    del_resp = api_client.delete(f"/api/documents/{job_to_delete}")
    assert del_resp.status_code == 200
    assert del_resp.json()["deleted_doc_id"] == job_to_delete


def test_analysis_caching_and_chat_trace_flow(api_client: TestClient) -> None:
    load_resp = api_client.post("/api/documents/load-sample")
    assert load_resp.status_code == 200
    jobs = load_resp.json()["jobs"]

    first_analysis = api_client.get("/api/analysis")
    assert first_analysis.status_code == 200
    reports = first_analysis.json()["reports"]
    assert len(reports) == 2
    assert reports[0]["cached"] is False
    assert reports[0]["fit_score"] > reports[1]["fit_score"]
    assert len(reports[1]["skill_gaps"]["missing_required"]) > 0
    assert len(reports[0]["interview_prep_questions"]) == 5

    second_analysis = api_client.get(f"/api/analysis/{jobs[0]['doc_id']}")
    assert second_analysis.status_code == 200
    assert second_analysis.json()["cached"] is True

    refreshed = api_client.get(f"/api/analysis/{jobs[0]['doc_id']}?refresh=true")
    assert refreshed.status_code == 200
    assert refreshed.json()["cached"] is False

    chat_resp = api_client.post(
        "/api/chat",
        json={
            "message": "What skills am I missing for Job #2?",
            "job_id": None,
            "session_id": "test_sess_1",
        },
    )
    assert chat_resp.status_code == 200
    chat_data = chat_resp.json()
    assert len(chat_data["citations"]) >= 1

    trace = chat_data["trace"]
    assert trace["request_id"].startswith("req_")
    assert trace["total_ms"] >= 0
    assert trace["prompt_tokens"] > 0
    assert trace["completion_tokens"] > 0
    assert trace["estimated_cost_usd"] >= 0
    assert isinstance(trace["retrieved_chunks"], list)
    assert len(trace["retrieved_chunks"]) > 0

    history_resp = api_client.get("/api/chat/history/test_sess_1")
    assert history_resp.status_code == 200
    assert len(history_resp.json()["messages"]) == 2

    clear_resp = api_client.delete("/api/chat/history/test_sess_1")
    assert clear_resp.status_code == 200
    assert clear_resp.json()["deleted_count"] == 2

