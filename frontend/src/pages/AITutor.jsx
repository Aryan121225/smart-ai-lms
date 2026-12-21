import React, { useCallback, useEffect, useRef, useState } from "react";
import { useSearchParams } from "react-router-dom";
import {
  Bot,
  Send,
  Plus,
  Trash2,
  FileText,
  Sparkles,
  User,
  MessageSquare,
} from "lucide-react";
import { useToast } from "../context/ToastContext";
import { useAuth } from "../context/AuthContext";
import { aiService } from "../services/aiService";
import { courseService } from "../services/courseService";
import { getErrorMessage } from "../services/api";

const MODES = [
  { id: "tutor", label: "Tutor" },
  { id: "summarize", label: "Summarize" },
  { id: "eli5", label: "ELI5" },
  { id: "exam_prep", label: "Exam Prep" },
];

const STARTER_PROMPTS = [
  "Explain overfitting vs underfitting with a real-world analogy.",
  "Summarize the key concepts from my uploaded course PDFs.",
  "How does cosine similarity retrieve relevant PDF chunks in RAG?",
  "Quiz me on JWT authentication and bcrypt password hashing.",
];

export default function AITutor() {
  const toast = useToast();
  const { refreshUser } = useAuth();
  const [searchParams] = useSearchParams();
  const bottomRef = useRef(null);

  const [courses, setCourses] = useState([]);
  const [sessions, setSessions] = useState([]);
  const [activeSession, setActiveSession] = useState(null);
  const [selectedCourseId, setSelectedCourseId] = useState(searchParams.get("course") || "");
  const [mode, setMode] = useState("tutor");
  const [useRag, setUseRag] = useState(true);
  const [input, setInput] = useState("");
  const [sending, setSending] = useState(false);

  const loadSessions = useCallback(async () => {
    try {
      const list = await aiService.listSessions();
      setSessions(list);
    } catch {
      // Quietly ignore initial session list error
    }
  }, []);

  useEffect(() => {
    courseService.list().then(setCourses).catch(() => {});
    loadSessions();
  }, [loadSessions]);

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [activeSession?.messages?.length, sending]);

  const openSession = async (sessionId) => {
    try {
      const s = await aiService.getSession(sessionId);
      setActiveSession(s);
      if (s.course_id) setSelectedCourseId(s.course_id);
      if (s.mode) setMode(s.mode);
    } catch (err) {
      toast.error(getErrorMessage(err, "Could not load chat session."));
    }
  };

  const handleNewChat = () => {
    setActiveSession(null);
    setInput("");
  };

  const handleDeleteSession = async (e, sessionId) => {
    e.stopPropagation();
    try {
      await aiService.deleteSession(sessionId);
      setSessions((prev) => prev.filter((s) => s.id !== sessionId));
      if (activeSession?.id === sessionId) {
        setActiveSession(null);
      }
      toast.success("Chat deleted.");
    } catch (err) {
      toast.error(getErrorMessage(err, "Failed to delete chat."));
    }
  };

  const sendMessage = async (textOverride = null) => {
    const text = (textOverride ?? input).trim();
    if (!text || sending) return;

    setInput("");
    setSending(true);
    try {
      const res = await aiService.chat({
        message: text,
        session_id: activeSession?.id || undefined,
        course_id: selectedCourseId || undefined,
        mode,
        use_rag: useRag,
      });
      setActiveSession(res.session);
      await loadSessions();
      await refreshUser();
    } catch (err) {
      toast.error(getErrorMessage(err, "AI Tutor could not respond."));
      setInput(text);
    } finally {
      setSending(false);
    }
  };

  const handleSubmit = (e) => {
    e.preventDefault();
    sendMessage();
  };

  const messages = activeSession?.messages || [];

  return (
    <div className="grid h-[calc(100vh-8rem)] gap-4 lg:grid-cols-[260px_1fr]">
      {/* Sessions Sidebar */}
      <aside className="card hidden lg:flex flex-col overflow-hidden">
        <div className="border-b border-slate-100 p-3.5">
          <button onClick={handleNewChat} className="btn-primary w-full py-2 text-xs">
            <Plus className="h-4 w-4" />
            New Study Chat
          </button>
        </div>
        <div className="flex-1 overflow-y-auto p-2 space-y-1">
          {sessions.length === 0 ? (
            <p className="px-3 py-6 text-center text-xs text-slate-400">
              Your conversation history will appear here.
            </p>
          ) : (
            sessions.map((s) => (
              <div
                key={s.id}
                onClick={() => openSession(s.id)}
                className={`group flex cursor-pointer items-center justify-between gap-2 rounded-xl px-3 py-2.5 text-xs transition ${
                  activeSession?.id === s.id
                    ? "bg-indigo-50 font-semibold text-indigo-700"
                    : "text-slate-600 hover:bg-slate-50"
                }`}
              >
                <div className="flex min-w-0 items-center gap-2">
                  <MessageSquare className="h-3.5 w-3.5 shrink-0 opacity-70" />
                  <span className="truncate">{s.title}</span>
                </div>
                <button
                  onClick={(e) => handleDeleteSession(e, s.id)}
                  className="hidden rounded p-1 text-slate-400 hover:bg-rose-50 hover:text-rose-600 group-hover:block"
                  title="Delete chat"
                >
                  <Trash2 className="h-3.5 w-3.5" />
                </button>
              </div>
            ))
          )}
        </div>
      </aside>

      {/* Main Chat Panel */}
      <section className="card flex flex-col overflow-hidden">
        {/* Toolbar */}
        <div className="flex flex-wrap items-center justify-between gap-3 border-b border-slate-100 px-4 py-3">
          <div className="flex flex-wrap items-center gap-2">
            <select
              value={selectedCourseId}
              onChange={(e) => setSelectedCourseId(e.target.value)}
              className="input-field py-1.5 text-xs w-auto max-w-[220px]"
            >
              <option value="">All Courses / General</option>
              {courses.map((c) => (
                <option key={c.id} value={c.id}>
                  {c.title}
                </option>
              ))}
            </select>

            <label className="inline-flex cursor-pointer items-center gap-1.5 rounded-xl border border-slate-200 bg-slate-50 px-2.5 py-1.5 text-xs font-medium text-slate-700">
              <input
                type="checkbox"
                checked={useRag}
                onChange={(e) => setUseRag(e.target.checked)}
                className="h-3.5 w-3.5 rounded text-indigo-600"
              />
              RAG PDFs
            </label>
          </div>

          <div className="flex flex-wrap items-center gap-1.5">
            {MODES.map((m) => (
              <button
                key={m.id}
                onClick={() => setMode(m.id)}
                className={`rounded-lg px-2.5 py-1 text-xs font-semibold transition ${
                  mode === m.id
                    ? "bg-indigo-600 text-white"
                    : "bg-slate-100 text-slate-600 hover:bg-slate-200"
                }`}
              >
                {m.label}
              </button>
            ))}
          </div>
        </div>

        {/* Messages Area */}
        <div className="flex-1 overflow-y-auto p-5 space-y-5">
          {messages.length === 0 ? (
            <div className="mx-auto flex h-full max-w-2xl flex-col items-center justify-center text-center">
              <div className="mb-4 flex h-14 w-14 items-center justify-center rounded-2xl bg-gradient-to-br from-indigo-500 to-violet-600 text-white shadow-lg">
                <Bot className="h-7 w-7" />
              </div>
              <h2 className="text-xl font-extrabold text-slate-900">
                Ask your Smart AI Tutor anything
              </h2>
              <p className="mt-1.5 max-w-md text-sm text-slate-500">
                Select a course to ground answers in uploaded PDF lecture notes with automatic
                page citations.
              </p>
              <div className="mt-6 grid w-full gap-2.5 sm:grid-cols-2">
                {STARTER_PROMPTS.map((prompt) => (
                  <button
                    key={prompt}
                    onClick={() => sendMessage(prompt)}
                    className="rounded-xl border border-slate-200 bg-slate-50/70 p-3 text-left text-xs font-medium text-slate-700 transition hover:border-indigo-300 hover:bg-indigo-50 hover:text-indigo-800"
                  >
                    <Sparkles className="mb-1 h-3.5 w-3.5 text-indigo-500" />
                    {prompt}
                  </button>
                ))}
              </div>
            </div>
          ) : (
            messages.map((msg, idx) => {
              const isUser = msg.role === "user";
              return (
                <div
                  key={`${msg.role}_${idx}`}
                  className={`flex gap-3 ${isUser ? "justify-end" : "justify-start"}`}
                >
                  {!isUser && (
                    <div className="flex h-8 w-8 shrink-0 items-center justify-center rounded-xl bg-indigo-100 text-indigo-700">
                      <Bot className="h-4 w-4" />
                    </div>
                  )}
                  <div className={`max-w-[82%] space-y-2 ${isUser ? "items-end" : "items-start"}`}>
                    <div
                      className={`rounded-2xl px-4 py-3 text-sm leading-relaxed whitespace-pre-wrap ${
                        isUser
                          ? "bg-indigo-600 text-white"
                          : "border border-slate-200 bg-slate-50 text-slate-800"
                      }`}
                    >
                      {msg.content}
                    </div>

                    {!isUser && msg.sources && msg.sources.length > 0 && (
                      <div className="space-y-1.5">
                        <p className="text-[11px] font-semibold uppercase tracking-wide text-slate-400">
                          RAG PDF Citations
                        </p>
                        <div className="flex flex-wrap gap-2">
                          {msg.sources.map((src, sIdx) => (
                            <div
                              key={`${src.filename}_${sIdx}`}
                              title={src.snippet}
                              className="inline-flex max-w-xs items-center gap-1.5 rounded-lg border border-indigo-200 bg-indigo-50 px-2.5 py-1 text-[11px] font-medium text-indigo-800"
                            >
                              <FileText className="h-3 w-3 shrink-0" />
                              <span className="truncate">{src.filename}</span>
                              <span className="shrink-0 opacity-70">p.{src.page_number}</span>
                            </div>
                          ))}
                        </div>
                      </div>
                    )}
                  </div>
                  {isUser && (
                    <div className="flex h-8 w-8 shrink-0 items-center justify-center rounded-xl bg-slate-800 text-white">
                      <User className="h-4 w-4" />
                    </div>
                  )}
                </div>
              );
            })
          )}

          {sending && (
            <div className="flex gap-3">
              <div className="flex h-8 w-8 shrink-0 items-center justify-center rounded-xl bg-indigo-100 text-indigo-700">
                <Bot className="h-4 w-4" />
              </div>
              <div className="rounded-2xl border border-slate-200 bg-slate-50 px-4 py-3 text-sm text-slate-500">
                Searching PDFs and thinking...
              </div>
            </div>
          )}
          <div ref={bottomRef} />
        </div>

        {/* Input Composer */}
        <form onSubmit={handleSubmit} className="border-t border-slate-100 p-4">
          <div className="flex items-center gap-2.5">
            <input
              value={input}
              onChange={(e) => setInput(e.target.value)}
              placeholder="Ask a question about your course or paste a concept to explain..."
              disabled={sending}
              className="input-field flex-1"
            />
            <button type="submit" disabled={sending || !input.trim()} className="btn-primary px-4">
              <Send className="h-4 w-4" />
              <span className="hidden sm:inline">Send</span>
            </button>
          </div>
        </form>
      </section>
    </div>
  );
}
