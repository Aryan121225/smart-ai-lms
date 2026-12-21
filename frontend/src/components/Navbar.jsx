import React from "react";
import { Menu, Search, Sparkles } from "lucide-react";
import { useLocation, useNavigate } from "react-router-dom";
import { useAuth } from "../context/AuthContext";

const PAGE_TITLES = {
  "/dashboard": { title: "Dashboard", subtitle: "Your learning progress and AI insights" },
  "/courses": { title: "Courses", subtitle: "Explore courses, lessons, and PDF RAG materials" },
  "/ai-tutor": { title: "AI Tutor", subtitle: "RAG-powered tutoring grounded in your course PDFs" },
  "/ai-quiz": { title: "AI Quiz Lab", subtitle: "Generate adaptive quizzes and get instant grading" },
  "/analytics": { title: "Learning Analytics", subtitle: "Mastery breakdown, trends, and recommendations" },
};

export default function Navbar({ onMenuClick, openaiConfigured }) {
  const { user } = useAuth();
  const location = useLocation();
  const navigate = useNavigate();

  const meta = PAGE_TITLES[location.pathname] || PAGE_TITLES["/dashboard"];
  const initials = (user?.full_name || "U")
    .split(" ")
    .map((p) => p[0])
    .join("")
    .slice(0, 2)
    .toUpperCase();

  return (
    <header className="sticky top-0 z-20 flex h-16 items-center justify-between border-b border-slate-200/80 bg-white/90 px-4 backdrop-blur-md sm:px-6">
      <div className="flex items-center gap-3 min-w-0">
        <button
          onClick={onMenuClick}
          className="rounded-xl p-2 text-slate-600 hover:bg-slate-100 lg:hidden"
          aria-label="Open menu"
        >
          <Menu className="h-5 w-5" />
        </button>
        <div className="min-w-0">
          <h1 className="truncate text-lg font-bold text-slate-900">{meta.title}</h1>
          <p className="hidden truncate text-xs text-slate-500 sm:block">{meta.subtitle}</p>
        </div>
      </div>

      <div className="flex items-center gap-3">
        {openaiConfigured === false && (
          <span
            title="Set OPENAI_API_KEY in .env for live GPT answers and OpenAI embeddings"
            className="hidden items-center gap-1.5 rounded-full border border-amber-200 bg-amber-50 px-3 py-1 text-xs font-medium text-amber-800 md:inline-flex"
          >
            <Sparkles className="h-3.5 w-3.5" />
            Demo AI Mode
          </span>
        )}
        <button
          onClick={() => navigate("/ai-tutor")}
          className="hidden items-center gap-2 rounded-xl border border-slate-200 bg-slate-50 px-3 py-1.5 text-xs font-medium text-slate-600 transition hover:border-indigo-300 hover:bg-indigo-50 hover:text-indigo-700 sm:inline-flex"
        >
          <Search className="h-3.5 w-3.5" />
          Ask AI Tutor...
        </button>
        <div className="flex h-9 w-9 items-center justify-center rounded-xl bg-indigo-100 text-xs font-bold text-indigo-700">
          {initials}
        </div>
      </div>
    </header>
  );
}
