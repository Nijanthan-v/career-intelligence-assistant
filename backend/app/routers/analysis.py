"""Gap analysis endpoints comparing active resume against job descriptions."""

from fastapi import APIRouter, Depends, Query

from app.dependencies import get_analyzer_service
from app.schemas import AnalysisListResponse, JobAnalysisReport
from app.services.analyzer import AnalyzerService

router = APIRouter(prefix="/api/analysis", tags=["analysis"])


@router.get("", response_model=AnalysisListResponse)
def get_all_analyses(
    refresh: bool = Query(default=False),
    analyzer: AnalyzerService = Depends(get_analyzer_service),
) -> AnalysisListResponse:
    """Run or fetch cached gap analysis reports for all uploaded jobs."""
    return analyzer.analyze_all_jobs(refresh=refresh)


@router.get("/{job_id}", response_model=JobAnalysisReport)
def get_job_analysis(
    job_id: str,
    refresh: bool = Query(default=False),
    analyzer: AnalyzerService = Depends(get_analyzer_service),
) -> JobAnalysisReport:
    """Run or fetch cached gap analysis report for a specific job description."""
    return analyzer.analyze_job(job_id=job_id, refresh=refresh)

