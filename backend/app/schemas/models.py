"""Pydantic v2 strict models for API contracts and LLM structured outputs."""

from typing import Literal
from pydantic import BaseModel, ConfigDict, Field


class StrictModel(BaseModel):
    """Base strict model for all API I/O and LLM structured outputs."""

    model_config = ConfigDict(strict=True)


class ExperienceEntry(StrictModel):
    """Work experience item extracted from a resume."""

    role: str
    company: str
    duration: str
    highlights: list[str] = Field(default_factory=list)


class ResumeProfile(StrictModel):
    """Structured profile extracted from an uploaded resume."""

    candidate_name: str
    headline: str
    summary: str
    years_of_experience: float
    skills: list[str] = Field(default_factory=list)
    experience: list[ExperienceEntry] = Field(default_factory=list)
    education: list[str] = Field(default_factory=list)
    projects: list[str] = Field(default_factory=list)


class JobRequirements(StrictModel):
    """Structured requirements extracted from an uploaded job description."""

    title: str
    company: str
    summary: str
    min_years_experience: float | None = None
    required_skills: list[str] = Field(default_factory=list)
    preferred_skills: list[str] = Field(default_factory=list)
    responsibilities: list[str] = Field(default_factory=list)


class DocumentSummary(StrictModel):
    """Metadata summary for an ingested resume or job description."""

    doc_id: str
    doc_type: Literal["resume", "job"]
    job_index: int | None = None
    doc_label: str
    title: str
    filename: str | None = None
    chunk_count: int
    created_at: str
    candidate_name: str | None = None
    skill_count: int | None = None
    required_skill_count: int | None = None
    preferred_skill_count: int | None = None


class DocumentsListResponse(StrictModel):
    """Response listing the active resume and all uploaded job descriptions."""

    resume: DocumentSummary | None = None
    jobs: list[DocumentSummary] = Field(default_factory=list)


class PasteDocumentRequest(StrictModel):
    """JSON payload for pasting raw resume or job description text."""

    text: str = Field(min_length=1)
    title: str | None = None


class LoadSampleResponse(StrictModel):
    """Response returned after loading sample resume and job descriptions."""

    resume: DocumentSummary
    jobs: list[DocumentSummary]


class DeleteDocumentResponse(StrictModel):
    """Response returned when deleting a document."""

    deleted_doc_id: str
    doc_type: Literal["resume", "job"]


class SkillGapBreakdown(StrictModel):
    """Deterministic skill and experience comparison between resume and JD."""

    matched_required: list[str] = Field(default_factory=list)
    missing_required: list[str] = Field(default_factory=list)
    matched_preferred: list[str] = Field(default_factory=list)
    missing_preferred: list[str] = Field(default_factory=list)
    experience_gap_years: float | None = None


class JobAnalysisLLMOutput(StrictModel):
    """Structured LLM synthesis output for gap analysis."""

    fit_score: int = Field(ge=0, le=100)
    score_rationale: str
    experience_alignment: str
    strengths: list[str] = Field(default_factory=list)
    gaps: list[str] = Field(default_factory=list)
    interview_prep_questions: list[str] = Field(default_factory=list)


class JobAnalysisReport(StrictModel):
    """Complete hybrid gap analysis report for a resume-job pair."""

    resume_id: str
    job_id: str
    job_index: int
    doc_label: str
    job_title: str
    company: str
    fit_score: int = Field(ge=0, le=100)
    score_rationale: str
    experience_alignment: str
    skill_gaps: SkillGapBreakdown
    strengths: list[str] = Field(default_factory=list)
    gaps: list[str] = Field(default_factory=list)
    interview_prep_questions: list[str] = Field(default_factory=list)
    cached: bool = False
    created_at: str


class AnalysisListResponse(StrictModel):
    """Comparison analysis reports across all uploaded job descriptions."""

    resume_id: str | None = None
    reports: list[JobAnalysisReport] = Field(default_factory=list)


class ChatRequest(StrictModel):
    """Incoming conversational RAG query."""

    message: str = Field(min_length=1)
    job_id: str | None = None
    session_id: str = Field(min_length=1)


class ChatCitation(StrictModel):
    """Validated inline citation pointing to an indexed document section."""

    label: str
    doc_label: str
    section: str


class RetrievedChunkTrace(StrictModel):
    """Trace record for a retrieved vector chunk."""

    chunk_id: str
    doc_label: str
    section: str
    similarity_score: float
    snippet: str


class ChatTrace(StrictModel):
    """Execution telemetry trace for a single chat turn."""

    request_id: str
    retrieval_ms: float
    llm_ms: float
    total_ms: float
    prompt_tokens: int
    completion_tokens: int
    estimated_cost_usd: float
    retrieved_chunks: list[RetrievedChunkTrace] = Field(default_factory=list)


class ChatLLMOutput(StrictModel):
    """Structured LLM output for cited RAG chat."""

    answer: str
    insufficient_context: bool = False
    missing_information: str | None = None


class ChatResponse(StrictModel):
    """Complete chat response returned to the client."""

    session_id: str
    answer: str
    citations: list[ChatCitation] = Field(default_factory=list)
    trace: ChatTrace
    insufficient_context: bool = False


class ChatMessageRecord(StrictModel):
    """Persisted chat turn returned in session history."""

    id: int
    session_id: str
    role: Literal["user", "assistant"]
    content: str
    citations: list[ChatCitation] = Field(default_factory=list)
    trace: ChatTrace | None = None
    created_at: str


class ChatHistoryResponse(StrictModel):
    """Full persisted chat history for a session."""

    session_id: str
    messages: list[ChatMessageRecord] = Field(default_factory=list)


class ClearChatHistoryResponse(StrictModel):
    """Response returned after deleting a chat session."""

    session_id: str
    deleted_count: int


class HealthComponentStatus(StrictModel):
    """Readiness state for a single backing store."""

    status: Literal["ok", "error"]
    detail: str


class HealthResponse(StrictModel):
    """API health check response."""

    status: Literal["ok", "degraded"]
    sqlite: HealthComponentStatus
    chromadb: HealthComponentStatus

