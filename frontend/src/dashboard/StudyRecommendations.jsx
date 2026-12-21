import React from "react";
import { Sparkles, ArrowRight } from "lucide-react";
import { useNavigate } from "react-router-dom";

const PRIORITY_STYLE = {
  high: "bg-rose-50 text-rose-700 border-rose-200",
  medium: "bg-amber-50 text-amber-700 border-amber-200",
  low: "bg-sky-50 text-sky-700 border-sky-200",
};

export default function StudyRecommendations({ recommendations = [] }) {
  const navigate = useNavigate();

  return (
    <div className="card p-5">
      <div className="mb-4 flex items-center gap-2">
        <div className="flex h-7 w-7 items-center justify-center rounded-lg bg-indigo-50 text-indigo-600">
          <Sparkles className="h-4 w-4" />
        </div>
        <div>
          <h3 className="text-sm font-bold text-slate-900">AI Study Recommendations</h3>
          <p className="text-xs text-slate-500">Personalized next steps</p>
        </div>
      </div>

      {recommendations.length === 0 ? (
        <p className="rounded-xl bg-slate-50 p-4 text-xs text-slate-500">
          Complete a lesson or quiz to unlock tailored study recommendations.
        </p>
      ) : (
        <div className="space-y-3">
          {recommendations.map((rec, idx) => (
            <div
              key={`${rec.title}_${idx}`}
              className="rounded-xl border border-slate-100 bg-slate-50/70 p-3.5 transition hover:border-indigo-200"
            >
              <div className="flex items-start justify-between gap-2">
                <p className="text-xs font-bold text-slate-900">{rec.title}</p>
                <span
                  className={`shrink-0 rounded-full border px-2 py-0.5 text-[10px] font-bold uppercase ${
                    PRIORITY_STYLE[rec.priority] || PRIORITY_STYLE.medium
                  }`}
                >
                  {rec.priority}
                </span>
              </div>
              <p className="mt-1 text-xs text-slate-600">{rec.reason}</p>
              <button
                onClick={() => navigate(rec.action_path || "/ai-tutor")}
                className="mt-2.5 inline-flex items-center gap-1 text-xs font-semibold text-indigo-600 hover:text-indigo-700"
              >
                {rec.action_label}
                <ArrowRight className="h-3.5 w-3.5" />
              </button>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}
