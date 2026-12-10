import React, { useEffect } from "react";
import { Activity, Clock, Coins, Database, X } from "lucide-react";
import type { ChatTrace } from "../types";

interface RetrievalTraceDrawerProps {
  trace: ChatTrace | null;
  onClose: () => void;
}

export const RetrievalTraceDrawer: React.FC<RetrievalTraceDrawerProps> = ({ trace, onClose }) => {
  useEffect(() => {
    if (!trace) return;
    const handleKey = (e: KeyboardEvent) => {
      if (e.key === "Escape") onClose();
    };
    window.addEventListener("keydown", handleKey);
    return () => window.removeEventListener("keydown", handleKey);
  }, [trace, onClose]);

  if (!trace) return null;

  return (
    <div className="fixed inset-0 z-50 flex justify-end bg-slate-900/40 backdrop-blur-xs">
      <div className="flex h-full w-full max-w-lg flex-col bg-white shadow-2xl">
        <div className="flex items-center justify-between border-b border-slate-200 px-5 py-4">
          <div className="flex items-center gap-2">
            <Activity className="h-5 w-5 text-indigo-600" />
            <div>
              <h3 className="text-base font-semibold text-slate-900">Retrieval & LLM Trace</h3>
              <p className="font-mono text-xs text-slate-500">request_id: {trace.request_id}</p>
            </div>
          </div>
          <button
            type="button"
            onClick={onClose}
            className="rounded-lg p-1.5 text-slate-400 transition hover:bg-slate-100 hover:text-slate-700"
            aria-label="Close trace drawer"
          >
            <X className="h-5 w-5" />
          </button>
        </div>

        <div className="flex-1 overflow-y-auto p-5">
          {/* Metrics grid */}
          <div className="grid grid-cols-3 gap-2.5">
            <MetricCard
              icon={<Clock className="h-3.5 w-3.5 text-sky-600" />}
              label="Retrieval"
              value={`${trace.retrieval_ms.toFixed(1)} ms`}
            />
            <MetricCard
              icon={<Clock className="h-3.5 w-3.5 text-indigo-600" />}
              label="LLM"
              value={`${trace.llm_ms.toFixed(1)} ms`}
            />
            <MetricCard
              icon={<Clock className="h-3.5 w-3.5 text-slate-700" />}
              label="Total"
              value={`${trace.total_ms.toFixed(1)} ms`}
            />
            <MetricCard
              icon={<Database className="h-3.5 w-3.5 text-emerald-600" />}
              label="Prompt Tok"
              value={String(trace.prompt_tokens)}
            />
            <MetricCard
              icon={<Database className="h-3.5 w-3.5 text-violet-600" />}
              label="Completion"
              value={String(trace.completion_tokens)}
            />
            <MetricCard
              icon={<Coins className="h-3.5 w-3.5 text-amber-600" />}
              label="Est. Cost"
              value={`$${trace.estimated_cost_usd.toFixed(5)}`}
            />
          </div>

          {/* Retrieved Chunks */}
          <div className="mt-6">
            <h4 className="text-xs font-semibold uppercase tracking-wider text-slate-500">
              Retrieved Chunks ({trace.retrieved_chunks.length})
            </h4>

            {trace.retrieved_chunks.length === 0 ? (
              <p className="mt-3 rounded-xl border border-dashed border-slate-300 p-4 text-center text-xs text-slate-500">
                No vector chunks exceeded the similarity threshold for this turn.
              </p>
            ) : (
              <div className="mt-3 flex flex-col gap-3">
                {trace.retrieved_chunks.map((chunk) => (
                  <div
                    key={chunk.chunk_id}
                    className="rounded-xl border border-slate-200 bg-slate-50 p-3.5"
                  >
                    <div className="flex flex-wrap items-center justify-between gap-2">
                      <div className="flex items-center gap-1.5">
                        <span className="rounded bg-indigo-100 px-2 py-0.5 text-xs font-semibold text-indigo-800">
                          {chunk.doc_label}: {chunk.section}
                        </span>
                      </div>
                      <span className="rounded-full bg-emerald-100 px-2 py-0.5 text-xs font-semibold text-emerald-800">
                        sim {chunk.similarity_score.toFixed(3)}
                      </span>
                    </div>
                    <p className="mt-1.5 font-mono text-[11px] text-slate-400">{chunk.chunk_id}</p>
                    <p className="mt-2 whitespace-pre-wrap text-xs leading-relaxed text-slate-700">
                      {chunk.snippet}
                    </p>
                  </div>
                ))}
              </div>
            )}
          </div>
        </div>
      </div>
    </div>
  );
};

interface MetricCardProps {
  icon: React.ReactNode;
  label: string;
  value: string;
}

const MetricCard: React.FC<MetricCardProps> = ({ icon, label, value }) => (
  <div className="rounded-xl border border-slate-200 bg-slate-50 p-2.5">
    <div className="flex items-center gap-1 text-[11px] font-medium text-slate-500">
      {icon}
      {label}
    </div>
    <div className="mt-1 text-sm font-bold text-slate-900">{value}</div>
  </div>
);

