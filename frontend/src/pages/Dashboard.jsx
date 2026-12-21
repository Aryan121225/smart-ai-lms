import React, { useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";
import {
  BookOpen,
  Award,
  Flame,
  Clock,
  Bot,
  FileQuestion,
  Upload,
} from "lucide-react";
import { useAuth } from "../context/AuthContext";
import { useToast } from "../context/ToastContext";
import { analyticsService } from "../services/analyticsService";
import { getErrorMessage } from "../services/api";
import StatCard from "../components/StatCard";
import ActivityChart from "../dashboard/ActivityChart";
import CourseProgressList from "../dashboard/CourseProgressList";
import StudyRecommendations from "../dashboard/StudyRecommendations";
import RecentQuizzes from "../dashboard/RecentQuizzes";

export default function Dashboard() {
  const { user } = useAuth();
  const toast = useToast();
  const navigate = useNavigate();

  const [data, setData] = useState(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    let active = true;
    analyticsService
      .overview(7)
      .then((res) => {
        if (active) setData(res);
      })
      .catch((err) => {
        toast.error(getErrorMessage(err, "Could not load dashboard metrics."));
      })
      .finally(() => {
        if (active) setLoading(false);
      });
    return () => {
      active = false;
    };
  }, [toast]);

  if (loading) {
    return (
      <div className="space-y-6">
        <div className="h-28 animate-pulse rounded-2xl bg-slate-200" />
        <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
          {[1, 2, 3, 4].map((n) => (
            <div key={n} className="h-28 animate-pulse rounded-2xl bg-slate-200" />
          ))}
        </div>
      </div>
    );
  }

  const kpis = data?.kpis || {};
  const firstName = (user?.full_name || "Learner").split(" ")[0];

  return (
    <div className="space-y-6">
      {/* Welcome Banner */}
      <section className="relative overflow-hidden rounded-2xl bg-gradient-to-r from-indigo-600 via-violet-600 to-purple-600 p-6 text-white shadow-lg shadow-indigo-600/15">
        <div className="absolute -right-12 -top-12 h-48 w-48 rounded-full bg-white/10 blur-2xl" />
        <div className="relative flex flex-col gap-4 md:flex-row md:items-center md:justify-between">
          <div>
            <p className="text-xs font-semibold uppercase tracking-wider text-indigo-100">
              Level {kpis.level || user?.level || 1} • {kpis.xp || user?.xp || 0} XP
            </p>
            <h2 className="mt-1 text-2xl font-extrabold tracking-tight">
              Welcome back, {firstName}!
            </h2>
            <p className="mt-1 max-w-xl text-sm text-indigo-100">
              {user?.learning_goal
                ? `Goal: ${user.learning_goal}`
                : "Upload course PDFs, chat with your AI Tutor, and test yourself with adaptive quizzes."}
            </p>
          </div>
          <div className="flex flex-wrap gap-2.5">
            <button
              onClick={() => navigate("/ai-tutor")}
              className="inline-flex items-center gap-2 rounded-xl bg-white px-4 py-2.5 text-xs font-bold text-indigo-700 shadow-sm transition hover:bg-indigo-50"
            >
              <Bot className="h-4 w-4" />
              Open AI Tutor
            </button>
            <button
              onClick={() => navigate("/ai-quiz")}
              className="inline-flex items-center gap-2 rounded-xl border border-white/30 bg-white/10 px-4 py-2.5 text-xs font-bold text-white backdrop-blur-sm transition hover:bg-white/20"
            >
              <FileQuestion className="h-4 w-4" />
              Generate Quiz
            </button>
            <button
              onClick={() => navigate("/courses")}
              className="inline-flex items-center gap-2 rounded-xl border border-white/30 bg-white/10 px-4 py-2.5 text-xs font-bold text-white backdrop-blur-sm transition hover:bg-white/20"
            >
              <Upload className="h-4 w-4" />
              Upload PDF
            </button>
          </div>
        </div>
      </section>

      {/* KPI Row */}
      <section className="grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
        <StatCard
          title="Enrolled Courses"
          value={kpis.enrolled_courses || 0}
          subtitle={`Avg progress: ${kpis.avg_progress_percent || 0}%`}
          icon={BookOpen}
          tone="indigo"
        />
        <StatCard
          title="Quiz Average"
          value={`${kpis.avg_quiz_score_percent || 0}%`}
          subtitle={`${kpis.quizzes_completed || 0} quizzes completed`}
          icon={Award}
          tone="emerald"
        />
        <StatCard
          title="Study Time"
          value={`${kpis.total_study_minutes || 0}m`}
          subtitle={`${kpis.window_study_minutes || 0}m in last 7 days`}
          icon={Clock}
          tone="sky"
        />
        <StatCard
          title="Active Streak"
          value={`${kpis.streak_days || 0} days`}
          subtitle={`${kpis.documents_indexed || 0} ${kpis.documents_indexed === 1 ? "PDF" : "PDFs"} indexed for RAG`}
          icon={Flame}
          tone="amber"
        />
      </section>

      {/* Charts & Progress */}
      <section className="grid gap-6 lg:grid-cols-3">
        <div className="lg:col-span-2">
          <ActivityChart data={data?.activity_series || []} rangeLabel="Last 7 days" />
        </div>
        <StudyRecommendations recommendations={data?.recommendations || []} />
      </section>

      {/* Courses & Quizzes */}
      <section className="grid gap-6 lg:grid-cols-2">
        <CourseProgressList courses={data?.course_progress || []} />
        <RecentQuizzes attempts={data?.recent_quizzes || []} />
      </section>
    </div>
  );
}
