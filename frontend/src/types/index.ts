export type DocumentType = "resume" | "job";

export interface DocumentSummary {
  doc_id: string;
  doc_type: DocumentType;
  job_index: number | null;
  doc_label: string;
  title: string;
  filename: string | null;
  chunk_count: number;
  created_at: string;
  candidate_name: string | null;
  skill_count: number | null;
  required_skill_count: number | null;
  preferred_skill_count: number | null;
}

export interface DocumentsListResponse {
  resume: DocumentSummary | null;
  jobs: DocumentSummary[];
}

export interface LoadSampleResponse {
  resume: DocumentSummary;
  jobs: DocumentSummary[];
}

export interface DeleteDocumentResponse {
  deleted_doc_id: string;
  doc_type: DocumentType;
}

export interface SkillGapBreakdown {
  matched_required: string[];
  missing_required: string[];
  matched_preferred: string[];
  missing_preferred: string[];
  experience_gap_years: number | null;
}

export interface JobAnalysisReport {
  resume_id: string;
  job_id: string;
  job_index: number;
  doc_label: string;
  job_title: string;
  company: string;
  fit_score: number;
  score_rationale: string;
  experience_alignment: string;
  skill_gaps: SkillGapBreakdown;
  strengths: string[];
  gaps: string[];
  interview_prep_questions: string[];
  cached: boolean;
  created_at: string;
}

export interface AnalysisListResponse {
  resume_id: string | null;
  reports: JobAnalysisReport[];
}

export interface ChatCitation {
  label: string;
  doc_label: string;
  section: string;
}

export interface RetrievedChunkTrace {
  chunk_id: string;
  doc_label: string;
  section: string;
  similarity_score: number;
  snippet: string;
}

export interface ChatTrace {
  request_id: string;
  retrieval_ms: number;
  llm_ms: number;
  total_ms: number;
  prompt_tokens: number;
  completion_tokens: number;
  estimated_cost_usd: number;
  retrieved_chunks: RetrievedChunkTrace[];
}

export interface ChatRequest {
  message: string;
  job_id: string | null;
  session_id: string;
}

export interface ChatResponse {
  session_id: string;
  answer: string;
  citations: ChatCitation[];
  trace: ChatTrace;
  insufficient_context: boolean;
}

export interface ChatMessageRecord {
  id: number;
  session_id: string;
  role: "user" | "assistant";
  content: string;
  citations: ChatCitation[];
  trace: ChatTrace | null;
  created_at: string;
}

export interface ChatHistoryResponse {
  session_id: string;
  messages: ChatMessageRecord[];
}

export interface ClearChatHistoryResponse {
  session_id: string;
  deleted_count: number;
}

export interface HealthComponentStatus {
  status: "ok" | "error";
  detail: string;
}

export interface HealthResponse {
  status: "ok" | "degraded";
  sqlite: HealthComponentStatus;
  chromadb: HealthComponentStatus;
}

