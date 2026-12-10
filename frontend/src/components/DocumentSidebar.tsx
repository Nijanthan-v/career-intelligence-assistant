import React, { useRef, useState } from "react";
import {
  Briefcase,
  FileText,
  Loader2,
  Plus,
  Sparkles,
  Trash2,
  Upload,
} from "lucide-react";
import type { DocumentSummary } from "../types";

interface DocumentSidebarProps {
  resume: DocumentSummary | null;
  jobs: DocumentSummary[];
  busyAction: string | null;
  onLoadSample: () => Promise<void>;
  onUploadResumeFile: (file: File) => Promise<void>;
  onPasteResumeText: (text: string, title?: string) => Promise<void>;
  onUploadJobFile: (file: File, title?: string) => Promise<void>;
  onPasteJobText: (text: string, title?: string) => Promise<void>;
  onDeleteDocument: (docId: string) => Promise<void>;
}

export const DocumentSidebar: React.FC<DocumentSidebarProps> = ({
  resume,
  jobs,
  busyAction,
  onLoadSample,
  onUploadResumeFile,
  onPasteResumeText,
  onUploadJobFile,
  onPasteJobText,
  onDeleteDocument,
}) => {
  const resumeInputRef = useRef<HTMLInputElement | null>(null);
  const jobInputRef = useRef<HTMLInputElement | null>(null);

  const [showResumePaste, setShowResumePaste] = useState(false);
  const [resumePasteText, setResumePasteText] = useState("");

  const [showAddJob, setShowAddJob] = useState(false);
  const [jobMode, setJobMode] = useState<"file" | "paste">("file");
  const [jobTitle, setJobTitle] = useState("");
  const [jobPasteText, setJobPasteText] = useState("");

  const isBusy = busyAction !== null;

  const handleResumeFileChange = async (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    e.target.value = "";
    if (!file) return;
    await onUploadResumeFile(file);
  };

  const handleResumePasteSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!resumePasteText.trim()) return;
    await onPasteResumeText(resumePasteText);
    setResumePasteText("");
    setShowResumePaste(false);
  };

  const handleJobFileChange = async (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    e.target.value = "";
    if (!file) return;
    await onUploadJobFile(file, jobTitle);
    setJobTitle("");
    setShowAddJob(false);
  };

  const handleJobPasteSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!jobPasteText.trim()) return;
    await onPasteJobText(jobPasteText, jobTitle);
    setJobTitle("");
    setJobPasteText("");
    setShowAddJob(false);
  };

  return (
    <aside className="flex w-full flex-col gap-5 rounded-2xl border border-slate-200 bg-white p-4 shadow-sm lg:w-80 lg:shrink-0">
      <button
        type="button"
        onClick={() => void onLoadSample()}
        disabled={isBusy}
        className="flex w-full items-center justify-center gap-2 rounded-xl bg-indigo-600 px-4 py-2.5 text-sm font-semibold text-white shadow-sm transition hover:bg-indigo-700 disabled:cursor-not-allowed disabled:opacity-60"
      >
        {busyAction === "sample" ? (
          <>
            <Loader2 className="h-4 w-4 animate-spin" />
            Loading Sample Workspace...
          </>
        ) : (
          <>
            <Sparkles className="h-4 w-4" />
            Load Sample Data
          </>
        )}
      </button>

      {/* Active Resume Section */}
      <section className="flex flex-col gap-2.5">
        <div className="flex items-center justify-between">
          <h2 className="text-xs font-semibold uppercase tracking-wider text-slate-500">
            Active Resume
          </h2>
          <div className="flex items-center gap-2">
            <button
              type="button"
              disabled={isBusy}
              onClick={() => setShowResumePaste((prev) => !prev)}
              className="text-xs font-medium text-indigo-600 hover:text-indigo-700 disabled:opacity-50"
            >
              {showResumePaste ? "Close" : "Paste text"}
            </button>
          </div>
        </div>

        {resume ? (
          <div className="rounded-xl border border-slate-200 bg-slate-50 p-3">
            <div className="flex items-start justify-between gap-2">
              <div className="flex items-start gap-2.5 min-w-0">
                <div className="mt-0.5 rounded-lg bg-indigo-100 p-1.5 text-indigo-700">
                  <FileText className="h-4 w-4" />
                </div>
                <div className="min-w-0">
                  <p className="truncate text-sm font-semibold text-slate-900">
                    {resume.candidate_name || resume.title}
                  </p>
                  <p className="truncate text-xs text-slate-500">
                    {resume.filename ?? "Pasted resume"}
                  </p>
                </div>
              </div>
              <button
                type="button"
                disabled={isBusy}
                onClick={() => void onDeleteDocument(resume.doc_id)}
                title="Delete resume"
                className="rounded-lg p-1 text-slate-400 transition hover:bg-rose-50 hover:text-rose-600 disabled:opacity-40"
              >
                <Trash2 className="h-4 w-4" />
              </button>
            </div>
            <div className="mt-2.5 flex flex-wrap gap-1.5 text-[11px] font-medium">
              <span className="rounded-md bg-emerald-100 px-2 py-0.5 text-emerald-800">
                {resume.skill_count ?? 0} skills parsed
              </span>
              <span className="rounded-md bg-slate-200 px-2 py-0.5 text-slate-700">
                {resume.chunk_count} chunks
              </span>
            </div>
          </div>
        ) : (
          <div className="rounded-xl border border-dashed border-slate-300 bg-slate-50/70 p-3 text-center text-xs text-slate-500">
            No resume uploaded yet.
          </div>
        )}

        <input
          ref={resumeInputRef}
          type="file"
          accept=".pdf,.docx,.txt,.md"
          onChange={(e) => void handleResumeFileChange(e)}
          className="hidden"
        />
        <button
          type="button"
          disabled={isBusy}
          onClick={() => resumeInputRef.current?.click()}
          className="flex w-full items-center justify-center gap-1.5 rounded-lg border border-slate-300 bg-white px-3 py-2 text-xs font-medium text-slate-700 transition hover:bg-slate-50 disabled:opacity-50"
        >
          {busyAction === "resume" ? (
            <>
              <Loader2 className="h-3.5 w-3.5 animate-spin" />
              Parsing & Indexing Resume...
            </>
          ) : (
            <>
              <Upload className="h-3.5 w-3.5" />
              {resume ? "Replace Resume (PDF/DOCX/TXT)" : "Upload Resume (PDF/DOCX/TXT)"}
            </>
          )}
        </button>

        {showResumePaste && (
          <form onSubmit={(e) => void handleResumePasteSubmit(e)} className="flex flex-col gap-2">
            <textarea
              rows={5}
              value={resumePasteText}
              onChange={(e) => setResumePasteText(e.target.value)}
              placeholder="Paste resume text here..."
              className="w-full rounded-lg border border-slate-300 p-2 text-xs text-slate-800 focus:border-indigo-500 focus:outline-none"
            />
            <button
              type="submit"
              disabled={isBusy || !resumePasteText.trim()}
              className="rounded-lg bg-slate-900 px-3 py-1.5 text-xs font-medium text-white hover:bg-slate-800 disabled:opacity-50"
            >
              Save Pasted Resume
            </button>
          </form>
        )}
      </section>

      <hr className="border-slate-200" />

      {/* Job Descriptions Section */}
      <section className="flex flex-col gap-2.5">
        <div className="flex items-center justify-between">
          <h2 className="text-xs font-semibold uppercase tracking-wider text-slate-500">
            Job Descriptions ({jobs.length})
          </h2>
          <button
            type="button"
            disabled={isBusy}
            onClick={() => setShowAddJob((prev) => !prev)}
            className="inline-flex items-center gap-1 text-xs font-medium text-indigo-600 hover:text-indigo-700 disabled:opacity-50"
          >
            <Plus className="h-3.5 w-3.5" />
            {showAddJob ? "Cancel" : "Add Job"}
          </button>
        </div>

        {showAddJob && (
          <div className="flex flex-col gap-2.5 rounded-xl border border-indigo-100 bg-indigo-50/50 p-3">
            <div className="flex gap-1 rounded-lg bg-white p-0.5 text-xs font-medium border border-slate-200">
              <button
                type="button"
                onClick={() => setJobMode("file")}
                className={`flex-1 rounded-md py-1 transition ${
                  jobMode === "file" ? "bg-indigo-600 text-white" : "text-slate-600 hover:text-slate-900"
                }`}
              >
                Upload File
              </button>
              <button
                type="button"
                onClick={() => setJobMode("paste")}
                className={`flex-1 rounded-md py-1 transition ${
                  jobMode === "paste" ? "bg-indigo-600 text-white" : "text-slate-600 hover:text-slate-900"
                }`}
              >
                Paste JD
              </button>
            </div>

            <input
              type="text"
              value={jobTitle}
              onChange={(e) => setJobTitle(e.target.value)}
              placeholder="Optional role / label (e.g., Backend AI Engineer)"
              className="w-full rounded-lg border border-slate-300 bg-white px-2.5 py-1.5 text-xs text-slate-800 focus:border-indigo-500 focus:outline-none"
            />

            {jobMode === "file" ? (
              <>
                <input
                  ref={jobInputRef}
                  type="file"
                  accept=".pdf,.docx,.txt,.md"
                  onChange={(e) => void handleJobFileChange(e)}
                  className="hidden"
                />
                <button
                  type="button"
                  disabled={isBusy}
                  onClick={() => jobInputRef.current?.click()}
                  className="flex w-full items-center justify-center gap-1.5 rounded-lg bg-indigo-600 px-3 py-2 text-xs font-medium text-white hover:bg-indigo-700 disabled:opacity-50"
                >
                  {busyAction === "job" ? (
                    <>
                      <Loader2 className="h-3.5 w-3.5 animate-spin" />
                      Indexing JD...
                    </>
                  ) : (
                    <>
                      <Upload className="h-3.5 w-3.5" />
                      Choose JD File
                    </>
                  )}
                </button>
              </>
            ) : (
              <form onSubmit={(e) => void handleJobPasteSubmit(e)} className="flex flex-col gap-2">
                <textarea
                  rows={5}
                  value={jobPasteText}
                  onChange={(e) => setJobPasteText(e.target.value)}
                  placeholder="Paste job description text..."
                  className="w-full rounded-lg border border-slate-300 bg-white p-2 text-xs text-slate-800 focus:border-indigo-500 focus:outline-none"
                />
                <button
                  type="submit"
                  disabled={isBusy || !jobPasteText.trim()}
                  className="rounded-lg bg-indigo-600 px-3 py-1.5 text-xs font-medium text-white hover:bg-indigo-700 disabled:opacity-50"
                >
                  {busyAction === "job" ? "Indexing JD..." : "Add Job Description"}
                </button>
              </form>
            )}
          </div>
        )}

        {jobs.length === 0 ? (
          <div className="rounded-xl border border-dashed border-slate-300 bg-slate-50/70 p-3 text-center text-xs text-slate-500">
            No job descriptions added yet.
          </div>
        ) : (
          <div className="flex flex-col gap-2">
            {jobs.map((job) => (
              <div
                key={job.doc_id}
                className="rounded-xl border border-slate-200 bg-slate-50 p-3 transition hover:border-slate-300"
              >
                <div className="flex items-start justify-between gap-2">
                  <div className="flex items-start gap-2.5 min-w-0">
                    <div className="mt-0.5 rounded-lg bg-sky-100 p-1.5 text-sky-700">
                      <Briefcase className="h-4 w-4" />
                    </div>
                    <div className="min-w-0">
                      <span className="inline-block rounded bg-slate-200 px-1.5 py-0.5 text-[10px] font-bold uppercase text-slate-700">
                        {job.doc_label}
                      </span>
                      <p className="mt-1 line-clamp-2 text-xs font-semibold text-slate-900">
                        {job.title}
                      </p>
                    </div>
                  </div>
                  <button
                    type="button"
                    disabled={isBusy}
                    onClick={() => void onDeleteDocument(job.doc_id)}
                    title={`Delete ${job.doc_label}`}
                    className="rounded-lg p-1 text-slate-400 transition hover:bg-rose-50 hover:text-rose-600 disabled:opacity-40"
                  >
                    <Trash2 className="h-4 w-4" />
                  </button>
                </div>
                <div className="mt-2 flex flex-wrap gap-1.5 text-[11px] font-medium">
                  <span className="rounded-md bg-white border border-slate-200 px-2 py-0.5 text-slate-700">
                    {job.required_skill_count ?? 0} req
                  </span>
                  <span className="rounded-md bg-white border border-slate-200 px-2 py-0.5 text-slate-600">
                    {job.preferred_skill_count ?? 0} pref
                  </span>
                  <span className="rounded-md bg-slate-200 px-2 py-0.5 text-slate-700">
                    {job.chunk_count} chunks
                  </span>
                </div>
              </div>
            ))}
          </div>
        )}
      </section>
    </aside>
  );
};

