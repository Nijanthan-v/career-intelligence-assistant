import React, { useCallback, useEffect, useState } from "react";
import { AlertCircle, BarChart3, MessageSquareText, ShieldCheck, X } from "lucide-react";
import { ApiError, apiClient } from "./api/client";
import { AnalysisDashboard } from "./components/AnalysisDashboard";
import { ChatWorkspace } from "./components/ChatWorkspace";
import { DocumentSidebar } from "./components/DocumentSidebar";
import type {
  ChatMessageRecord,
  DocumentSummary,
  HealthResponse,
  JobAnalysisReport,
} from "./types";

const SESSION_STORAGE_KEY = "career_intel_session_id";

function getOrCreateSessionId(): string {
  const existing = window.localStorage.getItem(SESSION_STORAGE_KEY);
  if (existing) return existing;
  const created = `sess_${Math.random().toString(36).slice(2, 12)}`;
  window.localStorage.setItem(SESSION_STORAGE_KEY, created);
  return created;
}

export const App: React.FC = () => {
  const [sessionId] = useState<string>(() => getOrCreateSessionId());
  const [activeTab, setActiveTab] = useState<"analysis" | "chat">("analysis");

  const [health, setHealth] = useState<HealthResponse | null>(null);
  const [resume, setResume] = useState<DocumentSummary | null>(null);
  const [jobs, setJobs] = useState<DocumentSummary[]>([]);
  const [reports, setReports] = useState<JobAnalysisReport[]>([]);
  const [messages, setMessages] = useState<ChatMessageRecord[]>([]);

  const [busyAction, setBusyAction] = useState<string | null>(null);
  const [analysisLoading, setAnalysisLoading] = useState(false);
  const [chatSending, setChatSending] = useState(false);
  const [errorBanner, setErrorBanner] = useState<string | null>(null);

  const reportError = (err: unknown) => {
    if (err instanceof ApiError) {
      setErrorBanner(err.message);
    } else if (err instanceof Error) {
      setErrorBanner(err.message);
    } else {
      setErrorBanner("An unexpected error occurred.");
    }
  };

  const refreshAnalysis = useCallback(async (forceRefresh = false) => {
    setAnalysisLoading(true);
    try {
      const res = await apiClient.getAllAnalyses(forceRefresh);
      setReports(res.reports);
    } catch (err) {
      reportError(err);
    } finally {
      setAnalysisLoading(false);
    }
  }, []);

  const refreshWorkspace = useCallback(
    async (runAnalysis = true) => {
      try {
        const [docsRes, healthRes, historyRes] = await Promise.all([
          apiClient.listDocuments(),
          apiClient.getHealth().catch(() => null),
          apiClient.getChatHistory(sessionId),
        ]);
        setResume(docsRes.resume);
        setJobs(docsRes.jobs);
        setHealth(healthRes);
        setMessages(historyRes.messages);

        if (runAnalysis && docsRes.resume && docsRes.jobs.length > 0) {
          await refreshAnalysis(false);
        } else if (!docsRes.resume || docsRes.jobs.length === 0) {
          setReports([]);
        }
      } catch (err) {
        reportError(err);
      }
    },
    [refreshAnalysis, sessionId]
  );

  useEffect(() => {
    void refreshWorkspace(true);
  }, [refreshWorkspace]);

  const handleLoadSample = async () => {
    setErrorBanner(null);
    setBusyAction("sample");
    try {
      await apiClient.loadSampleData();
      await refreshWorkspace(true);
    } catch (err) {
      reportError(err);
    } finally {
      setBusyAction(null);
    }
  };

  const handleUploadResumeFile = async (file: File) => {
    setErrorBanner(null);
    setBusyAction("resume");
    try {
      await apiClient.uploadResumeFile(file);
      await refreshWorkspace(true);
    } catch (err) {
      reportError(err);
    } finally {
      setBusyAction(null);
    }
  };

  const handlePasteResumeText = async (text: string, title?: string) => {
    setErrorBanner(null);
    setBusyAction("resume");
    try {
      await apiClient.pasteResumeText(text, title);
      await refreshWorkspace(true);
    } catch (err) {
      reportError(err);
    } finally {
      setBusyAction(null);
    }
  };

  const handleUploadJobFile = async (file: File, title?: string) => {
    setErrorBanner(null);
    setBusyAction("job");
    try {
      await apiClient.uploadJobFile(file, title);
      await refreshWorkspace(true);
    } catch (err) {
      reportError(err);
    } finally {
      setBusyAction(null);
    }
  };

  const handlePasteJobText = async (text: string, title?: string) => {
    setErrorBanner(null);
    setBusyAction("job");
    try {
      await apiClient.pasteJobText(text, title);
      await refreshWorkspace(true);
    } catch (err) {
      reportError(err);
    } finally {
      setBusyAction(null);
    }
  };

  const handleDeleteDocument = async (docId: string) => {
    setErrorBanner(null);
    setBusyAction("delete");
    try {
      await apiClient.deleteDocument(docId);
      await refreshWorkspace(true);
    } catch (err) {
      reportError(err);
    } finally {
      setBusyAction(null);
    }
  };

  const handleSendChat = async (message: string, jobId: string | null) => {
    setErrorBanner(null);
    setChatSending(true);
    const optimisticUser: ChatMessageRecord = {
      id: Date.now(),
      session_id: sessionId,
      role: "user",
      content: message,
      citations: [],
      trace: null,
      created_at: new Date().toISOString(),
    };
    setMessages((prev) => [...prev, optimisticUser]);

    try {
      await apiClient.sendChatMessage({
        message,
        job_id: jobId,
        session_id: sessionId,
      });
      const history = await apiClient.getChatHistory(sessionId);
      setMessages(history.messages);
    } catch (err) {
      reportError(err);
      const history = await apiClient.getChatHistory(sessionId).catch(() => null);
      if (history) setMessages(history.messages);
    } finally {
      setChatSending(false);
    }
  };

  const handleResetChat = async () => {
    setErrorBanner(null);
    try {
      await apiClient.clearChatHistory(sessionId);
      setMessages([]);
    } catch (err) {
      reportError(err);
    }
  };

  return (
    <div className="min-h-screen bg-slate-50">
      {/* Header */}
      <header className="border-b border-slate-200 bg-white">
        <div className="mx-auto flex max-w-7xl flex-wrap items-center justify-between gap-4 px-4 py-3.5 sm:px-6">
          <div>
            <h1 className="text-lg font-bold tracking-tight text-slate-900">
              Career Intelligence Assistant
            </h1>
            <p className="text-xs text-slate-500">
              Hybrid deterministic gap analysis & cited conversational RAG across multiple roles
            </p>
          </div>

          <div className="flex items-center gap-3">
            {health && (
              <div
                className={`inline-flex items-center gap-1.5 rounded-full border px-2.5 py-1 text-xs font-medium ${
                  health.status === "ok"
                    ? "border-emerald-200 bg-emerald-50 text-emerald-700"
                    : "border-amber-200 bg-amber-50 text-amber-700"
                }`}
              >
                <ShieldCheck className="h-3.5 w-3.5" />
                {health.status === "ok" ? "SQLite + ChromaDB Ready" : "Store Degraded"}
              </div>
            )}

            <nav className="flex rounded-xl border border-slate-200 bg-slate-100 p-1">
              <button
                type="button"
                onClick={() => setActiveTab("analysis")}
                className={`inline-flex items-center gap-1.5 rounded-lg px-3 py-1.5 text-xs font-semibold transition ${
                  activeTab === "analysis"
                    ? "bg-white text-slate-900 shadow-xs"
                    : "text-slate-600 hover:text-slate-900"
                }`}
              >
                <BarChart3 className="h-3.5 w-3.5" />
                Fit & Skill Gaps
              </button>
              <button
                type="button"
                onClick={() => setActiveTab("chat")}
                className={`inline-flex items-center gap-1.5 rounded-lg px-3 py-1.5 text-xs font-semibold transition ${
                  activeTab === "chat"
                    ? "bg-white text-slate-900 shadow-xs"
                    : "text-slate-600 hover:text-slate-900"
                }`}
              >
                <MessageSquareText className="h-3.5 w-3.5" />
                Career Chat
              </button>
            </nav>
          </div>
        </div>
      </header>

      {/* Main Content */}
      <main className="mx-auto max-w-7xl px-4 py-6 sm:px-6">
        {errorBanner && (
          <div className="mb-4 flex items-center justify-between gap-3 rounded-xl border border-rose-200 bg-rose-50 px-4 py-3 text-sm text-rose-800">
            <div className="flex items-center gap-2">
              <AlertCircle className="h-4 w-4 shrink-0 text-rose-600" />
              <span>{errorBanner}</span>
            </div>
            <button
              type="button"
              onClick={() => setErrorBanner(null)}
              className="rounded p-1 text-rose-500 hover:bg-rose-100"
            >
              <X className="h-4 w-4" />
            </button>
          </div>
        )}

        <div className="flex flex-col gap-6 lg:flex-row lg:items-start">
          <DocumentSidebar
            resume={resume}
            jobs={jobs}
            busyAction={busyAction}
            onLoadSample={handleLoadSample}
            onUploadResumeFile={handleUploadResumeFile}
            onPasteResumeText={handlePasteResumeText}
            onUploadJobFile={handleUploadJobFile}
            onPasteJobText={handlePasteJobText}
            onDeleteDocument={handleDeleteDocument}
          />

          <div className="min-w-0 flex-1">
            {activeTab === "analysis" ? (
              <AnalysisDashboard
                hasResume={Boolean(resume)}
                hasJobs={jobs.length > 0}
                reports={reports}
                loading={analysisLoading}
                onRefresh={() => refreshAnalysis(true)}
              />
            ) : (
              <ChatWorkspace
                sessionId={sessionId}
                jobs={jobs}
                messages={messages}
                sending={chatSending}
                onSendMessage={handleSendChat}
                onResetChat={handleResetChat}
              />
            )}
          </div>
        </div>
      </main>
    </div>
  );
};

export default App;

