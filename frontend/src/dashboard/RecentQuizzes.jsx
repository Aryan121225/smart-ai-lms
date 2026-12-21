import React from "react";
import { Award, ArrowRight } from "lucide-react";
import { useNavigate } from "react-router-dom";

export default function RecentQuizzes({ attempts = [] }) {
  const navigate = useNavigate();

  return (
    <div className="card p-5">
      <div className="mb-4 flex items-center justify-between">
        <div>
          <h3 className="text-sm font-bold text-slate-900">Recent Quiz Results</h3>
          <p className="text-xs text-slate-500">Latest graded checkpoints</p>
        </div>
        <button
          onClick={() => navigate("/ai-quiz")}
          className="inline-flex items-center gap-1 text-xs font-semibold text-indigo-600 hover:text-indigo-700"
        >
          New Quiz
          <ArrowRight className="h-3.5 w-3.5" />
        </button>
      </div>

      {attempts.length === 0 ? (
        <div className="rounded-xl bg-slate-50 p-6 text-center">
          <Award className="mx-auto mb-2 h-6 w-6 text-slate-400" />
          <p className="text-xs text-slate-500">No quizzes submitted yet. Generate one in AI Quiz Lab!</p>
        </div>
      ) : (
        <div className="space-y-2.5">
          {attempts.map((att) => {
            const score = Number(att.score_percent || 0);
            const badge =
              score >= 80
                ? "bg-emerald-50 text-emerald-700"
                : score >= 60
                ? "bg-amber-50 text-amber-700"
                : "bg-rose-50 text-rose-700";
            return (
              <div
                key={att.id}
                className="flex items-center justify-between gap-3 rounded-xl border border-slate-100 px-3.5 py-2.5"
              >
                <div className="min-w-0">
                  <p className="truncate text-xs font-bold text-slate-900">{att.quiz_title}</p>
                  <p className="text-[11px] text-slate-500">
                    {att.score_count}/{att.total_questions} correct • +{att.xp_earned} XP
                  </p>
                </div>
                <span className={`shrink-0 rounded-full px-2.5 py-1 text-xs font-bold ${badge}`}>
                  {score}%
                </span>
              </div>
            );
          })}
        </div>
      )}
    </div>
  );
}
