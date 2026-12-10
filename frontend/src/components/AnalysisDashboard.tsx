import React, { useEffect, useState } from "react";
import {
  AlertTriangle,
  CheckCircle2,
  HelpCircle,
  Loader2,
  RefreshCw,
  Target,
  XCircle,
} from "lucide-react";
import type { JobAnalysisReport } from "../types";

interface AnalysisDashboardProps {
  hasResume: boolean;
  hasJobs: boolean;
  reports: JobAnalysisReport[];
  loading: boolean;
  onRefresh: () => Promise<void>;
}

function getScoreBadgeClasses(score: number): string {
  if (score >= 80) return "bg-emerald-100 text-emerald-800 border-emerald-200";
  if (score >= 60) return "bg-amber-100 text-amber-800 border-amber-200";
  return "bg-rose-100 text-rose-800 border-rose-200";
}

function getScoreBarClasses(score: number): string {
  if (score >= 80) return "bg-emerald-500";
  if (score >= 60) return "bg-amber-500";
  return "bg-rose-500";
}

export const AnalysisDashboard: React.FC<AnalysisDashboardProps> = ({
  hasResume,
  hasJobs,
  reports,
  loading,
  onRefresh,
}) => {
  const [selectedJobId, setSelectedJobId] = useState<string | null>(null);

  useEffect(() => {
    if (reports.length === 0) {
      setSelectedJobId(null);
      return;
    }
    if (!selectedJobId || !reports.some((r) => r.job_id === selectedJobId)) {
      setSelectedJobId(reports[0].job_id);
    }
  }, [reports, selectedJobId]);

  if (!hasResume || !hasJobs) {
    return (
      <div className="flex flex-col items-center justify-center rounded-2xl border border-dashed border-slate-300 bg-white p-12 text-center">
        <Target className="h-10 w-10 text-slate-400" />
        <h3 className="mt-3 text-base font-semibold text-slate-900">
          Ready to Analyze Role Fit & Skill Gaps
        </h3>
        <p className="mt-1 max-w-md text-sm text-slate-500">
          Upload a resume and at least one job description in the left sidebar — or click{" "}
          <span className="font-semibold text-indigo-600">Load Sample Data</span> to explore
          immediately.
        </p>
      </div>
    );
  }

  if (loading && reports.length === 0) {
    return (
      <div className="flex flex-col items-center justify-center rounded-2xl border border-slate-200 bg-white p-12 text-center">
        <Loader2 className="h-8 w-8 animate-spin text-indigo-600" />
        <p className="mt-3 text-sm font-medium text-slate-700">
          Computing deterministic skill diffs and fit synthesis...
        </p>
      </div>
    );
  }

  const selected = reports.find((r) => r.job_id === selectedJobId) ?? reports[0] ?? null;

  return (
    <div className="flex flex-col gap-5">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h2 className="text-lg font-semibold text-slate-900">Role Comparison & Gap Matrix</h2>
          <p className="text-xs text-slate-500">
            Deterministic skill matching combined with structured LLM fit scoring and interview prep.
          </p>
        </div>
        <button
          type="button"
          onClick={() => void onRefresh()}
          disabled={loading}
          className="inline-flex items-center gap-1.5 rounded-lg border border-slate-300 bg-white px-3 py-1.5 text-xs font-medium text-slate-700 shadow-sm transition hover:bg-slate-50 disabled:opacity-50"
        >
          <RefreshCw className={`h-3.5 w-3.5 ${loading ? "animate-spin" : ""}`} />
          Re-run Analysis
        </button>
      </div>

      {/* Comparison Cards */}
      <div className="grid gap-3 sm:grid-cols-2 xl:grid-cols-3">
        {reports.map((report) => {
          const isSelected = selected?.job_id === report.job_id;
          return (
            <button
              key={report.job_id}
              type="button"
              onClick={() => setSelectedJobId(report.job_id)}
              className={`flex flex-col justify-between rounded-2xl border p-4 text-left transition ${
                isSelected
                  ? "border-indigo-500 bg-indigo-50/40 ring-2 ring-indigo-500/20"
                  : "border-slate-200 bg-white hover:border-slate-300"
              }`}
            >
              <div>
                <div className="flex items-center justify-between gap-2">
                  <span className="rounded-md bg-slate-900 px-2 py-0.5 text-[11px] font-bold text-white">
                    {report.doc_label}
                  </span>
                  <span
                    className={`rounded-full border px-2.5 py-0.5 text-xs font-bold ${getScoreBadgeClasses(
                      report.fit_score
                    )}`}
                  >
                    {report.fit_score} / 100
                  </span>
                </div>
                <h3 className="mt-2.5 line-clamp-1 text-sm font-semibold text-slate-900">
                  {report.job_title}
                </h3>
                {report.company && (
                  <p className="text-xs text-slate-500">{report.company}</p>
                )}
              </div>

              <div className="mt-4">
                <div className="h-1.5 w-full overflow-hidden rounded-full bg-slate-200">
                  <div
                    className={`h-full rounded-full ${getScoreBarClasses(report.fit_score)}`}
                    style={{ width: `${report.fit_score}%` }}
                  />
                </div>
                <div className="mt-2.5 flex items-center justify-between text-xs font-medium">
                  <span className="text-emerald-700">
                    {report.skill_gaps.matched_required.length} matched req
                  </span>
                  <span className="text-rose-700">
                    {report.skill_gaps.missing_required.length} missing req
                  </span>
                </div>
              </div>
            </button>
          );
        })}
      </div>

      {/* Selected Job Detail */}
      {selected && (
        <div className="flex flex-col gap-5 rounded-2xl border border-slate-200 bg-white p-5 shadow-sm">
          <div className="flex flex-wrap items-start justify-between gap-4 border-b border-slate-100 pb-4">
            <div>
              <div className="flex items-center gap-2">
                <span className="rounded-md bg-indigo-100 px-2 py-0.5 text-xs font-bold text-indigo-800">
                  {selected.doc_label}
                </span>
                {selected.cached && (
                  <span className="rounded-md bg-slate-100 px-2 py-0.5 text-[11px] font-medium text-slate-600">
                    Cached
                  </span>
                )}
              </div>
              <h3 className="mt-1.5 text-xl font-bold text-slate-900">
                {selected.job_title}
                {selected.company ? ` — ${selected.company}` : ""}
              </h3>
              <p className="mt-1 text-sm text-slate-600">{selected.score_rationale}</p>
            </div>
            <div className="flex flex-col items-end">
              <div
                className={`rounded-2xl border px-4 py-2 text-center ${getScoreBadgeClasses(
                  selected.fit_score
                )}`}
              >
                <div className="text-2xl font-extrabold leading-none">{selected.fit_score}</div>
                <div className="mt-0.5 text-[10px] font-semibold uppercase tracking-wider">
                  Fit Score
                </div>
              </div>
            </div>
          </div>

          {/* Experience Alignment */}
          <div className="rounded-xl border border-slate-200 bg-slate-50 p-3.5">
            <div className="flex flex-wrap items-center justify-between gap-2">
              <h4 className="text-xs font-semibold uppercase tracking-wider text-slate-600">
                Experience Alignment
              </h4>
              {selected.skill_gaps.experience_gap_years !== null && (
                <span
                  className={`rounded-full px-2.5 py-0.5 text-xs font-semibold ${
                    selected.skill_gaps.experience_gap_years === 0
                      ? "bg-emerald-100 text-emerald-800"
                      : "bg-amber-100 text-amber-800"
                  }`}
                >
                  {selected.skill_gaps.experience_gap_years === 0
                    ? "Meets minimum years requirement"
                    : `${selected.skill_gaps.experience_gap_years} yr(s) experience gap`}
                </span>
              )}
            </div>
            <p className="mt-1.5 text-sm text-slate-700">{selected.experience_alignment}</p>
          </div>

          {/* Skill Badges Grid */}
          <div className="grid gap-4 md:grid-cols-2">
            <SkillBadgeGroup
              title="Matched Required Skills"
              items={selected.skill_gaps.matched_required}
              tone="emerald"
              emptyText="No required skills matched"
            />
            <SkillBadgeGroup
              title="Missing Required Skills"
              items={selected.skill_gaps.missing_required}
              tone="rose"
              emptyText="No missing required skills"
            />
            <SkillBadgeGroup
              title="Matched Preferred Skills"
              items={selected.skill_gaps.matched_preferred}
              tone="sky"
              emptyText="No preferred skills matched"
            />
            <SkillBadgeGroup
              title="Missing Preferred Skills"
              items={selected.skill_gaps.missing_preferred}
              tone="amber"
              emptyText="No missing preferred skills"
            />
          </div>

          {/* Strengths & Gaps */}
          <div className="grid gap-4 md:grid-cols-2">
            <div className="rounded-xl border border-emerald-100 bg-emerald-50/40 p-4">
              <h4 className="flex items-center gap-1.5 text-sm font-semibold text-emerald-900">
                <CheckCircle2 className="h-4 w-4 text-emerald-600" />
                Key Strengths
              </h4>
              <ul className="mt-2.5 flex flex-col gap-1.5 text-sm text-slate-700">
                {selected.strengths.map((item, idx) => (
                  <li key={idx} className="flex gap-2">
                    <span className="mt-1.5 h-1.5 w-1.5 shrink-0 rounded-full bg-emerald-500" />
                    <span>{item}</span>
                  </li>
                ))}
              </ul>
            </div>

            <div className="rounded-xl border border-rose-100 bg-rose-50/40 p-4">
              <h4 className="flex items-center gap-1.5 text-sm font-semibold text-rose-900">
                <AlertTriangle className="h-4 w-4 text-rose-600" />
                Skill & Experience Gaps
              </h4>
              <ul className="mt-2.5 flex flex-col gap-1.5 text-sm text-slate-700">
                {selected.gaps.length === 0 ? (
                  <li className="text-slate-500">No major gaps identified.</li>
                ) : (
                  selected.gaps.map((item, idx) => (
                    <li key={idx} className="flex gap-2">
                      <span className="mt-1.5 h-1.5 w-1.5 shrink-0 rounded-full bg-rose-500" />
                      <span>{item}</span>
                    </li>
                  ))
                )}
              </ul>
            </div>
          </div>

          {/* Interview Prep Questions */}
          <div className="rounded-xl border border-slate-200 bg-slate-50/60 p-4">
            <h4 className="flex items-center gap-1.5 text-sm font-semibold text-slate-900">
              <HelpCircle className="h-4 w-4 text-indigo-600" />
              Targeted Interview Prep Questions
            </h4>
            <ol className="mt-3 flex flex-col gap-2.5">
              {selected.interview_prep_questions.map((question, idx) => (
                <li
                  key={idx}
                  className="flex gap-3 rounded-lg border border-slate-200 bg-white p-3 text-sm text-slate-800"
                >
                  <span className="flex h-6 w-6 shrink-0 items-center justify-center rounded-full bg-indigo-100 text-xs font-bold text-indigo-700">
                    {idx + 1}
                  </span>
                  <span>{question}</span>
                </li>
              ))}
            </ol>
          </div>
        </div>
      )}
    </div>
  );
};

interface SkillBadgeGroupProps {
  title: string;
  items: string[];
  tone: "emerald" | "rose" | "sky" | "amber";
  emptyText: string;
}

const TONE_MAP: Record<SkillBadgeGroupProps["tone"], { box: string; pill: string; icon: React.ReactNode }> = {
  emerald: {
    box: "border-emerald-200 bg-emerald-50/30",
    pill: "bg-emerald-100 text-emerald-800 border-emerald-200",
    icon: <CheckCircle2 className="h-3.5 w-3.5 text-emerald-600" />,
  },
  rose: {
    box: "border-rose-200 bg-rose-50/30",
    pill: "bg-rose-100 text-rose-800 border-rose-200",
    icon: <XCircle className="h-3.5 w-3.5 text-rose-600" />,
  },
  sky: {
    box: "border-sky-200 bg-sky-50/30",
    pill: "bg-sky-100 text-sky-800 border-sky-200",
    icon: <CheckCircle2 className="h-3.5 w-3.5 text-sky-600" />,
  },
  amber: {
    box: "border-amber-200 bg-amber-50/30",
    pill: "bg-amber-100 text-amber-800 border-amber-200",
    icon: <AlertTriangle className="h-3.5 w-3.5 text-amber-600" />,
  },
};

const SkillBadgeGroup: React.FC<SkillBadgeGroupProps> = ({ title, items, tone, emptyText }) => {
  const styles = TONE_MAP[tone];
  return (
    <div className={`rounded-xl border p-3.5 ${styles.box}`}>
      <h4 className="flex items-center gap-1.5 text-xs font-semibold uppercase tracking-wider text-slate-700">
        {styles.icon}
        {title} ({items.length})
      </h4>
      {items.length === 0 ? (
        <p className="mt-2 text-xs text-slate-500">{emptyText}</p>
      ) : (
        <div className="mt-2.5 flex flex-wrap gap-1.5">
          {items.map((skill) => (
            <span
              key={skill}
              className={`rounded-full border px-2.5 py-0.5 text-xs font-medium ${styles.pill}`}
            >
              {skill}
            </span>
          ))}
        </div>
      )}
    </div>
  );
};

