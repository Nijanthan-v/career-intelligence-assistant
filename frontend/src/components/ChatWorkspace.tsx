import React, { useEffect, useRef, useState } from "react";
import {
  AlertCircle,
  BookOpen,
  Eye,
  Loader2,
  MessageSquare,
  RotateCcw,
  Send,
} from "lucide-react";
import type { ChatMessageRecord, ChatTrace, DocumentSummary } from "../types";
import { RetrievalTraceDrawer } from "./RetrievalTraceDrawer";

interface ChatWorkspaceProps {
  sessionId: string;
  jobs: DocumentSummary[];
  messages: ChatMessageRecord[];
  sending: boolean;
  onSendMessage: (message: string, jobId: string | null) => Promise<void>;
  onResetChat: () => Promise<void>;
}

const STARTER_PROMPTS = [
  "What skills am I missing for Job #2?",
  "Which role is my strongest fit and why?",
  "How does my experience align with Job #1?",
  "Give me 3 tough interview questions based on my gaps",
];

const INLINE_TOKEN_RE = /(\[[^:\[\]]+?:\s*[^\[\]]+?\]|\*\*[^*]+\*\*|`[^`]+`)/g;

function renderInlineFormatted(text: string): React.ReactNode[] {
  const parts = text.split(INLINE_TOKEN_RE);
  return parts.map((part, idx) => {
    if (!part) return null;
    if (part.startsWith("[") && part.endsWith("]") && part.includes(":")) {
      return (
        <span
          key={idx}
          className="mx-0.5 inline-flex items-center rounded-md border border-indigo-200 bg-indigo-50 px-1.5 py-0.5 text-xs font-semibold text-indigo-700"
        >
          {part}
        </span>
      );
    }
    if (part.startsWith("**") && part.endsWith("**")) {
      return (
        <strong key={idx} className="font-semibold text-slate-900">
          {part.slice(2, -2)}
        </strong>
      );
    }
    if (part.startsWith("`") && part.endsWith("`")) {
      return (
        <code key={idx} className="rounded bg-slate-100 px-1 py-0.5 font-mono text-xs text-slate-800">
          {part.slice(1, -1)}
        </code>
      );
    }
    return <React.Fragment key={idx}>{part}</React.Fragment>;
  });
}

function renderMarkdownAnswer(content: string): React.ReactNode {
  const lines = content.split("\n");
  const blocks: React.ReactNode[] = [];
  let listItems: string[] = [];

  const flushList = (keyPrefix: string) => {
    if (listItems.length === 0) return;
    blocks.push(
      <ul key={`${keyPrefix}-list`} className="my-2 flex flex-col gap-1.5 pl-4">
        {listItems.map((item, idx) => (
          <li key={idx} className="list-disc text-sm leading-relaxed text-slate-800">
            {renderInlineFormatted(item)}
          </li>
        ))}
      </ul>
    );
    listItems = [];
  };

  lines.forEach((rawLine, idx) => {
    const trimmed = rawLine.trim();
    if (!trimmed) {
      flushList(`line-${idx}`);
      return;
    }

    const bulletMatch = trimmed.match(/^[-*•]\s+(.+)$/) || trimmed.match(/^\d+\.\s+(.+)$/);
    if (bulletMatch) {
      listItems.push(bulletMatch[1]);
      return;
    }

    flushList(`line-${idx}`);
    if (trimmed.startsWith("### ") || trimmed.startsWith("## ")) {
      const heading = trimmed.replace(/^#{2,3}\s+/, "");
      blocks.push(
        <h4 key={`h-${idx}`} className="mt-2 text-sm font-bold text-slate-900">
          {renderInlineFormatted(heading)}
        </h4>
      );
    } else {
      blocks.push(
        <p key={`p-${idx}`} className="text-sm leading-relaxed text-slate-800">
          {renderInlineFormatted(trimmed)}
        </p>
      );
    }
  });

  flushList("end");
  return <div className="flex flex-col gap-1.5">{blocks}</div>;
}

export const ChatWorkspace: React.FC<ChatWorkspaceProps> = ({
  jobs,
  messages,
  sending,
  onSendMessage,
  onResetChat,
}) => {
  const [selectedJobId, setSelectedJobId] = useState<string>("");
  const [input, setInput] = useState("");
  const [inspectedTrace, setInspectedTrace] = useState<ChatTrace | null>(null);
  const bottomRef = useRef<HTMLDivElement | null>(null);

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages, sending]);

  useEffect(() => {
    if (selectedJobId && !jobs.some((j) => j.doc_id === selectedJobId)) {
      setSelectedJobId("");
    }
  }, [jobs, selectedJobId]);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    const trimmed = input.trim();
    if (!trimmed || sending) return;
    setInput("");
    await onSendMessage(trimmed, selectedJobId || null);
  };

  const handleStarterClick = async (prompt: string) => {
    if (sending) return;
    await onSendMessage(prompt, selectedJobId || null);
  };

  return (
    <div className="flex h-[680px] flex-col rounded-2xl border border-slate-200 bg-white shadow-sm">
      {/* Toolbar */}
      <div className="flex flex-wrap items-center justify-between gap-3 border-b border-slate-200 px-5 py-3.5">
        <div className="flex items-center gap-2">
          <MessageSquare className="h-4 w-4 text-indigo-600" />
          <h2 className="text-sm font-semibold text-slate-900">Cited Career RAG Assistant</h2>
        </div>

        <div className="flex items-center gap-2.5">
          <label className="flex items-center gap-1.5 text-xs font-medium text-slate-600">
            Scope:
            <select
              value={selectedJobId}
              onChange={(e) => setSelectedJobId(e.target.value)}
              className="rounded-lg border border-slate-300 bg-white px-2.5 py-1 text-xs font-medium text-slate-800 focus:border-indigo-500 focus:outline-none"
            >
              <option value="">All Jobs</option>
              {jobs.map((job) => (
                <option key={job.doc_id} value={job.doc_id}>
                  {job.doc_label}: {job.title}
                </option>
              ))}
            </select>
          </label>

          <button
            type="button"
            onClick={() => void onResetChat()}
            disabled={sending || messages.length === 0}
            className="inline-flex items-center gap-1 rounded-lg border border-slate-300 bg-white px-2.5 py-1 text-xs font-medium text-slate-700 hover:bg-slate-50 disabled:opacity-40"
          >
            <RotateCcw className="h-3.5 w-3.5" />
            Reset Chat
          </button>
        </div>
      </div>

      {/* Starter Prompts */}
      <div className="flex flex-wrap gap-1.5 border-b border-slate-100 bg-slate-50/70 px-5 py-2.5">
        {STARTER_PROMPTS.map((prompt) => (
          <button
            key={prompt}
            type="button"
            disabled={sending}
            onClick={() => void handleStarterClick(prompt)}
            className="rounded-full border border-slate-200 bg-white px-3 py-1 text-xs font-medium text-slate-700 transition hover:border-indigo-300 hover:bg-indigo-50 hover:text-indigo-700 disabled:opacity-50"
          >
            {prompt}
          </button>
        ))}
      </div>

      {/* Messages Feed */}
      <div className="flex-1 overflow-y-auto px-5 py-4">
        {messages.length === 0 ? (
          <div className="flex h-full flex-col items-center justify-center text-center">
            <BookOpen className="h-9 w-9 text-slate-300" />
            <p className="mt-2.5 text-sm font-semibold text-slate-700">
              Ask grounded questions across your Resume and Job Descriptions
            </p>
            <p className="mt-1 max-w-md text-xs text-slate-500">
              Every response combines SQLite skill diffs with ChromaDB section retrieval and includes
              verifiable inline citations.
            </p>
          </div>
        ) : (
          <div className="flex flex-col gap-4">
            {messages.map((msg) => (
              <div
                key={msg.id}
                className={`flex ${msg.role === "user" ? "justify-end" : "justify-start"}`}
              >
                {msg.role === "user" ? (
                  <div className="max-w-xl rounded-2xl rounded-br-sm bg-indigo-600 px-4 py-2.5 text-sm text-white shadow-xs">
                    {msg.content}
                  </div>
                ) : (
                  <div className="flex max-w-2xl flex-col gap-2.5 rounded-2xl rounded-bl-sm border border-slate-200 bg-slate-50/70 p-4">
                    {renderMarkdownAnswer(msg.content)}

                    {msg.citations.length > 0 && (
                      <div className="flex flex-wrap items-center gap-1.5 border-t border-slate-200/70 pt-2.5">
                        <span className="text-[11px] font-semibold uppercase tracking-wider text-slate-400">
                          Citations:
                        </span>
                        {msg.citations.map((cit) => (
                          <span
                            key={cit.label}
                            className="rounded-md border border-indigo-200 bg-white px-2 py-0.5 text-[11px] font-semibold text-indigo-700"
                          >
                            {cit.label}
                          </span>
                        ))}
                      </div>
                    )}

                    {msg.trace && (
                      <div className="flex flex-wrap items-center justify-between gap-2 border-t border-slate-200/70 pt-2 text-[11px] text-slate-500">
                        <div className="flex items-center gap-3">
                          <span>{msg.trace.total_ms.toFixed(0)} ms</span>
                          <span>
                            {msg.trace.prompt_tokens + msg.trace.completion_tokens} tok
                          </span>
                          <span>${msg.trace.estimated_cost_usd.toFixed(5)}</span>
                          <span>{msg.trace.retrieved_chunks.length} chunks</span>
                        </div>
                        <button
                          type="button"
                          onClick={() => setInspectedTrace(msg.trace)}
                          className="inline-flex items-center gap-1 rounded-md border border-slate-300 bg-white px-2 py-0.5 font-medium text-slate-700 transition hover:border-indigo-300 hover:text-indigo-700"
                        >
                          <Eye className="h-3 w-3" />
                          Inspect Retrieval Trace
                        </button>
                      </div>
                    )}
                  </div>
                )}
              </div>
            ))}

            {sending && (
              <div className="flex justify-start">
                <div className="flex items-center gap-2 rounded-2xl border border-slate-200 bg-slate-50 px-4 py-3 text-xs font-medium text-slate-600">
                  <Loader2 className="h-4 w-4 animate-spin text-indigo-600" />
                  Retrieving relevant chunks and generating cited answer...
                </div>
              </div>
            )}
            <div ref={bottomRef} />
          </div>
        )}
      </div>

      {/* Composer */}
      <form
        onSubmit={(e) => void handleSubmit(e)}
        className="flex items-center gap-2 border-t border-slate-200 px-4 py-3"
      >
        <input
          type="text"
          value={input}
          onChange={(e) => setInput(e.target.value)}
          placeholder="Ask about skill gaps, role comparisons, or interview prep..."
          className="flex-1 rounded-xl border border-slate-300 px-3.5 py-2 text-sm text-slate-900 focus:border-indigo-500 focus:outline-none"
        />
        <button
          type="submit"
          disabled={sending || !input.trim()}
          className="inline-flex items-center gap-1.5 rounded-xl bg-indigo-600 px-4 py-2 text-sm font-semibold text-white shadow-xs transition hover:bg-indigo-700 disabled:cursor-not-allowed disabled:opacity-50"
        >
          <Send className="h-4 w-4" />
          Send
        </button>
      </form>

      <RetrievalTraceDrawer trace={inspectedTrace} onClose={() => setInspectedTrace(null)} />
    </div>
  );
};

export { AlertCircle };

