import type {
  AnalysisListResponse,
  ChatHistoryResponse,
  ChatRequest,
  ChatResponse,
  ClearChatHistoryResponse,
  DeleteDocumentResponse,
  DocumentSummary,
  DocumentsListResponse,
  HealthResponse,
  JobAnalysisReport,
  LoadSampleResponse,
} from "../types";

const RAW_BASE = (import.meta.env.VITE_API_BASE_URL ?? "http://localhost:8000").replace(/\/+$/, "");
const API_PREFIX = RAW_BASE.endsWith("/api") ? RAW_BASE : `${RAW_BASE}/api`;

export class ApiError extends Error {
  readonly status: number;
  readonly errorCode: string;

  constructor(message: string, status: number, errorCode = "api_error") {
    super(message);
    this.name = "ApiError";
    this.status = status;
    this.errorCode = errorCode;
  }
}

async function requestJson<T>(path: string, init?: RequestInit): Promise<T> {
  const response = await fetch(`${API_PREFIX}${path}`, init);
  if (!response.ok) {
    let detail = `Request failed with status ${response.status}`;
    let errorCode = "api_error";
    try {
      const payload = (await response.json()) as { detail?: string; error_code?: string };
      if (payload.detail) {
        detail = payload.detail;
      }
      if (payload.error_code) {
        errorCode = payload.error_code;
      }
    } catch {
      // Preserve fallback status error when body is non-JSON.
    }
    throw new ApiError(detail, response.status, errorCode);
  }
  return (await response.json()) as T;
}

export const apiClient = {
  getHealth(): Promise<HealthResponse> {
    return requestJson<HealthResponse>("/health");
  },

  listDocuments(): Promise<DocumentsListResponse> {
    return requestJson<DocumentsListResponse>("/documents");
  },

  loadSampleData(): Promise<LoadSampleResponse> {
    return requestJson<LoadSampleResponse>("/documents/load-sample", {
      method: "POST",
    });
  },

  uploadResumeFile(file: File): Promise<DocumentSummary> {
    const formData = new FormData();
    formData.append("file", file);
    return requestJson<DocumentSummary>("/documents/resume", {
      method: "POST",
      body: formData,
    });
  },

  pasteResumeText(text: string, title?: string): Promise<DocumentSummary> {
    return requestJson<DocumentSummary>("/documents/resume", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ text, title: title || null }),
    });
  },

  uploadJobFile(file: File, title?: string): Promise<DocumentSummary> {
    const formData = new FormData();
    formData.append("file", file);
    if (title && title.trim()) {
      formData.append("title", title.trim());
    }
    return requestJson<DocumentSummary>("/documents/jobs", {
      method: "POST",
      body: formData,
    });
  },

  pasteJobText(text: string, title?: string): Promise<DocumentSummary> {
    return requestJson<DocumentSummary>("/documents/jobs", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ text, title: title?.trim() || null }),
    });
  },

  deleteDocument(docId: string): Promise<DeleteDocumentResponse> {
    return requestJson<DeleteDocumentResponse>(`/documents/${encodeURIComponent(docId)}`, {
      method: "DELETE",
    });
  },

  getAllAnalyses(refresh = false): Promise<AnalysisListResponse> {
    const suffix = refresh ? "?refresh=true" : "";
    return requestJson<AnalysisListResponse>(`/analysis${suffix}`);
  },

  getJobAnalysis(jobId: string, refresh = false): Promise<JobAnalysisReport> {
    const suffix = refresh ? "?refresh=true" : "";
    return requestJson<JobAnalysisReport>(`/analysis/${encodeURIComponent(jobId)}${suffix}`);
  },

  sendChatMessage(payload: ChatRequest): Promise<ChatResponse> {
    return requestJson<ChatResponse>("/chat", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    });
  },

  getChatHistory(sessionId: string): Promise<ChatHistoryResponse> {
    return requestJson<ChatHistoryResponse>(`/chat/history/${encodeURIComponent(sessionId)}`);
  },

  clearChatHistory(sessionId: string): Promise<ClearChatHistoryResponse> {
    return requestJson<ClearChatHistoryResponse>(`/chat/history/${encodeURIComponent(sessionId)}`, {
      method: "DELETE",
    });
  },
};

