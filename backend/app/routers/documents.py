"""Document upload, paste, listing, deletion, and sample-data endpoints."""

from fastapi import APIRouter, Depends, File, Form, Request, UploadFile
from fastapi.concurrency import run_in_threadpool
from pydantic import ValidationError

from app.dependencies import get_ingestion_service
from app.exceptions import ValidationAppError
from app.schemas import (
    DeleteDocumentResponse,
    DocumentSummary,
    DocumentsListResponse,
    LoadSampleResponse,
    PasteDocumentRequest,
)
from app.services.ingestion import IngestionService

router = APIRouter(prefix="/api/documents", tags=["documents"])


async def _parse_upload_or_paste(
    request: Request,
    file: UploadFile | None,
    text: str | None,
    title: str | None,
) -> tuple[str | None, bytes | None, str | None, str | None]:
    """Extract either file bytes or pasted text from multipart or JSON requests."""
    if file is not None and file.filename:
        content = await file.read()
        return file.filename, content, None, title

    if text is not None:
        return None, None, text, title

    content_type = request.headers.get("content-type", "").lower()
    if "application/json" in content_type:
        try:
            body = await request.json()
            parsed = PasteDocumentRequest.model_validate(body)
        except ValidationError as exc:
            raise ValidationAppError(f"Invalid document payload: {exc.errors()[0]['msg']}") from exc
        except Exception as exc:
            raise ValidationAppError("Invalid JSON request body.") from exc
        return None, None, parsed.text, parsed.title or title

    raise ValidationAppError("Provide either an uploaded file or non-empty pasted text.")


@router.post("/resume", response_model=DocumentSummary)
async def upload_resume(
    request: Request,
    file: UploadFile | None = File(default=None),
    text: str | None = Form(default=None),
    title: str | None = Form(default=None),
    ingestion: IngestionService = Depends(get_ingestion_service),
) -> DocumentSummary:
    """Ingest a candidate resume via file upload or pasted text, replacing any prior resume."""
    filename, content, pasted_text, resolved_title = await _parse_upload_or_paste(
        request=request,
        file=file,
        text=text,
        title=title,
    )
    if filename is not None and content is not None:
        return await run_in_threadpool(ingestion.ingest_resume_file, filename=filename, content=content)
    return await run_in_threadpool(ingestion.ingest_resume_text, text=pasted_text or "", title=resolved_title)


@router.post("/jobs", response_model=DocumentSummary)
async def upload_job(
    request: Request,
    file: UploadFile | None = File(default=None),
    text: str | None = Form(default=None),
    title: str | None = Form(default=None),
    label: str | None = Form(default=None),
    ingestion: IngestionService = Depends(get_ingestion_service),
) -> DocumentSummary:
    """Ingest a job description via file upload or pasted text."""
    effective_title = title or label
    filename, content, pasted_text, resolved_title = await _parse_upload_or_paste(
        request=request,
        file=file,
        text=text,
        title=effective_title,
    )
    if filename is not None and content is not None:
        return await run_in_threadpool(
            ingestion.ingest_job_file,
            filename=filename,
            content=content,
            title=resolved_title,
        )
    return await run_in_threadpool(
        ingestion.ingest_job_text,
        text=pasted_text or "",
        title=resolved_title,
    )


@router.post("/load-sample", response_model=LoadSampleResponse)
def load_sample_documents(
    ingestion: IngestionService = Depends(get_ingestion_service),
) -> LoadSampleResponse:
    """Load the bundled sample resume and job descriptions."""
    return ingestion.load_sample_data()


@router.get("", response_model=DocumentsListResponse)
def list_documents(
    ingestion: IngestionService = Depends(get_ingestion_service),
) -> DocumentsListResponse:
    """List the active resume and all uploaded job descriptions."""
    return ingestion.list_documents()


@router.delete("/{doc_id}", response_model=DeleteDocumentResponse)
def delete_document(
    doc_id: str,
    ingestion: IngestionService = Depends(get_ingestion_service),
) -> DeleteDocumentResponse:
    """Delete a resume or job description from SQLite and ChromaDB."""
    return ingestion.delete_document(doc_id)

