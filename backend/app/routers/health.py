"""Health check endpoint verifying SQLite and ChromaDB readiness."""

from fastapi import APIRouter, Depends, Response, status

from app.dependencies import get_chroma_repo, get_sqlite_repo
from app.repositories.chroma_repo import ChromaRepository
from app.repositories.sqlite_repo import SQLiteRepository
from app.schemas import HealthComponentStatus, HealthResponse

router = APIRouter(prefix="/api", tags=["health"])


@router.get("/health", response_model=HealthResponse)
def health_check(
    response: Response,
    sqlite_repo: SQLiteRepository = Depends(get_sqlite_repo),
    chroma_repo: ChromaRepository = Depends(get_chroma_repo),
) -> HealthResponse:
    """Check readiness of SQLite and ChromaDB backing stores."""
    sql_ok, sql_detail = sqlite_repo.health_check()
    chroma_ok, chroma_detail = chroma_repo.health_check()

    overall_ok = sql_ok and chroma_ok
    if not overall_ok:
        response.status_code = status.HTTP_503_SERVICE_UNAVAILABLE

    return HealthResponse(
        status="ok" if overall_ok else "degraded",
        sqlite=HealthComponentStatus(status="ok" if sql_ok else "error", detail=sql_detail),
        chromadb=HealthComponentStatus(status="ok" if chroma_ok else "error", detail=chroma_detail),
    )

