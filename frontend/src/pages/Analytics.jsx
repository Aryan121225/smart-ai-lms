import React, { useEffect, useState } from "react";
import {
  ResponsiveContainer,
  LineChart,
  Line,
  BarChart,
  Bar,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  Cell,
} from "recharts";
import { Award, Clock, FileText, MessageSquare } from "lucide-react";
import { analyticsService } from "../services/analyticsService";
import { useToast } from "../context/ToastContext";
import { getErrorMessage } from "../services/api";
import StatCard from "../components/StatCard";
import ActivityChart from "../dashboard/ActivityChart";
import StudyRecommendations from "../dashboard/StudyRecommendations";

export default function Analytics() {
  const toast = useToast();
  const [days, setDays] = useState(7);
  const [data, setData] = useState(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    let active = true;
    setLoading(true);
    analyticsService
      .overview(days)
      .then((res) => {
        if (active) setData(res);
      })
      .catch((err) => {
        toast.error(getErrorMessage(err, "Failed to load analytics."));
      })
      .finally(() => {
        if (active) setLoading(false);
      });
    return () => {
      active = false;
    };
  }, [days, toast]);

  if (loading && !data) {
    return <div className="h-96 animate-pulse rounded-2xl bg-slate-200" />;
  }

  const kpis = data?.kpis || {};
  const mastery = data?.topic_mastery || [];
  const quizTrend = data?.quiz_trend || [];

  return (
    <div className="space-y-6">
      {/* Range Toggle */}
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h2 className="text-lg font-bold text-slate-900">Performance & Mastery Breakdown</h2>
          <p className="text-xs text-slate-500">Aggregated live from MongoDB learning telemetry</p>
        </div>
        <div className="inline-flex rounded-xl border border-slate-200 bg-white p-1">
          {[7, 30].map((val) => (
            <button
              key={val}
              onClick={() => setDays(val)}
              className={`rounded-lg px-3 py-1.5 text-xs font-semibold transition ${
                days === val ? "bg-indigo-600 text-white" : "text-slate-600 hover:bg-slate-100"
              }`}
            >
              Last {val} days
            </button>
          ))}
        </div>
      </div>

      {/* KPI Cards */}
      <section className="grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
        <StatCard
          title="Avg Quiz Score"
          value={`${kpis.avg_quiz_score_percent || 0}%`}
          subtitle={`${kpis.quizzes_completed || 0} completed`}
          icon={Award}
          tone="emerald"
        />
        <StatCard
          title={`Study (${days}d)`}
          value={`${kpis.window_study_minutes || 0}m`}
          subtitle={`${kpis.total_study_minutes || 0}m lifetime`}
          icon={Clock}
          tone="indigo"
        />
        <StatCard
          title="AI Tutor Chats"
          value={kpis.ai_sessions || 0}
          subtitle="Saved RAG sessions"
          icon={MessageSquare}
          tone="violet"
        />
        <StatCard
          title="Indexed PDFs"
          value={kpis.documents_indexed || 0}
          subtitle="Available for citations"
          icon={FileText}
          tone="sky"
        />
      </section>

      {/* Study Activity */}
      <ActivityChart data={data?.activity_series || []} rangeLabel={`Last ${days} days`} />

      {/* Mastery & Trend Charts */}
      <section className="grid gap-6 lg:grid-cols-2">
        {/* Quiz Score Trend */}
        <div className="card p-5">
          <h3 className="text-sm font-bold text-slate-900">Quiz Score Trend</h3>
          <p className="mb-4 text-xs text-slate-500">Percentage across your latest attempts</p>
          {quizTrend.length === 0 ? (
            <div className="flex h-60 items-center justify-center rounded-xl bg-slate-50 text-xs text-slate-500">
              Submit quizzes to see your score progression.
            </div>
          ) : (
            <div className="h-60 w-full">
              <ResponsiveContainer width="100%" height="100%">
                <LineChart data={quizTrend} margin={{ top: 8, right: 12, left: -18, bottom: 0 }}>
                  <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" vertical={false} />
                  <XAxis dataKey="submitted_at" tick={{ fontSize: 12, fill: "#64748b" }} axisLine={false} tickLine={false} />
                  <YAxis domain={[0, 100]} tick={{ fontSize: 12, fill: "#64748b" }} axisLine={false} tickLine={false} />
                  <Tooltip
                    contentStyle={{ borderRadius: "12px", border: "1px solid #e2e8f0", fontSize: "12px" }}
                    formatter={(val) => [`${val}%`, "Score"]}
                  />
                  <Line
                    type="monotone"
                    dataKey="score_percent"
                    stroke="#10b981"
                    strokeWidth={3}
                    dot={{ r: 4, fill: "#10b981" }}
                    isAnimationActive={false}
                  />
                </LineChart>
              </ResponsiveContainer>
            </div>
          )}
        </div>

        {/* Topic Mastery Bar Chart */}
        <div className="card p-5">
          <h3 className="text-sm font-bold text-slate-900">Topic Mastery</h3>
          <p className="mb-4 text-xs text-slate-500">Weakest areas highlighted in rose/amber</p>
          {mastery.length === 0 ? (
            <div className="flex h-60 items-center justify-center rounded-xl bg-slate-50 text-xs text-slate-500">
              Complete a quiz to map your strong and weak topics.
            </div>
          ) : (
            <div className="h-60 w-full">
              <ResponsiveContainer width="100%" height="100%">
                <BarChart data={mastery} layout="vertical" margin={{ top: 4, right: 16, left: 20, bottom: 0 }}>
                  <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" horizontal={false} />
                  <XAxis type="number" domain={[0, 100]} tick={{ fontSize: 12, fill: "#64748b" }} axisLine={false} tickLine={false} />
                  <YAxis type="category" dataKey="topic" width={115} tick={{ fontSize: 11, fill: "#475569" }} axisLine={false} tickLine={false} />
                  <Tooltip
                    contentStyle={{ borderRadius: "12px", border: "1px solid #e2e8f0", fontSize: "12px" }}
                    formatter={(val) => [`${val}%`, "Mastery"]}
                  />
                  <Bar dataKey="mastery_percent" radius={[0, 8, 8, 0]} barSize={20} isAnimationActive={false}>
                    {mastery.map((entry, idx) => (
                      <Cell
                        key={`cell_${idx}`}
                        fill={
                          entry.mastery_percent >= 80
                            ? "#10b981"
                            : entry.mastery_percent >= 60
                            ? "#f59e0b"
                            : "#f43f5e"
                        }
                      />
                    ))}
                  </Bar>
                </BarChart>
              </ResponsiveContainer>
            </div>
          )}
        </div>
      </section>

      <StudyRecommendations recommendations={data?.recommendations || []} />
    </div>
  );
}
