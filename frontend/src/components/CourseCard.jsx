import React from "react";
import { BookOpen, Clock, FileText, CheckCircle2, ArrowRight } from "lucide-react";

const DIFFICULTY_STYLES = {
  beginner: "bg-emerald-50 text-emerald-700 border-emerald-200",
  intermediate: "bg-amber-50 text-amber-700 border-amber-200",
  advanced: "bg-rose-50 text-rose-700 border-rose-200",
};

// Static lookup keeps Tailwind JIT from purging dynamic gradient classes from the API
const GRADIENT_MAP = {
  "from-indigo-500 to-violet-600": "from-indigo-500 to-violet-600",
  "from-emerald-500 to-teal-600": "from-emerald-500 to-teal-600",
  "from-fuchsia-500 to-purple-600": "from-fuchsia-500 to-purple-600",
  "from-sky-500 to-blue-600": "from-sky-500 to-blue-600",
  "from-amber-500 to-orange-600": "from-amber-500 to-orange-600",
  "from-rose-500 to-pink-600": "from-rose-500 to-pink-600",
};

export default function CourseCard({ course, onOpen, onEnroll, enrolling }) {
  const gradient = GRADIENT_MAP[course.thumbnail_gradient] || "from-indigo-500 to-violet-600";
  const diffStyle = DIFFICULTY_STYLES[course.difficulty] || DIFFICULTY_STYLES.beginner;

  return (
    <article className="card flex flex-col overflow-hidden transition hover:-translate-y-0.5 hover:border-indigo-200 hover:shadow-md">
      <div className={`relative h-28 bg-gradient-to-br ${gradient} p-4 flex flex-col justify-between`}>
        <div className="flex items-center justify-between">
          <span className="rounded-full bg-white/20 px-2.5 py-0.5 text-[11px] font-semibold text-white backdrop-blur-sm">
            {course.category}
          </span>
          <span className={`rounded-full border px-2 py-0.5 text-[10px] font-bold uppercase ${diffStyle}`}>
            {course.difficulty}
          </span>
        </div>
        <h3 className="line-clamp-1 text-base font-bold text-white drop-shadow-sm">
          {course.title}
        </h3>
      </div>

      <div className="flex flex-1 flex-col p-5">
        <p className="line-clamp-2 text-sm leading-relaxed text-slate-600">
          {course.description}
        </p>

        <div className="mt-4 flex flex-wrap items-center gap-3 text-xs text-slate-500">
          <span className="flex items-center gap-1">
            <BookOpen className="h-3.5 w-3.5" />
            {course.total_lessons || 0} lessons
          </span>
          <span className="flex items-center gap-1">
            <Clock className="h-3.5 w-3.5" />
            {course.estimated_hours || 4}h
          </span>
          <span className="flex items-center gap-1">
            <FileText className="h-3.5 w-3.5" />
            {course.document_count || 0} PDFs
          </span>
        </div>

        {course.is_enrolled && (
          <div className="mt-4">
            <div className="mb-1 flex items-center justify-between text-xs font-medium">
              <span className="text-slate-600">Progress</span>
              <span className="text-indigo-600">{course.progress_percent || 0}%</span>
            </div>
            <div className="h-2 w-full overflow-hidden rounded-full bg-slate-100">
              <div
                className="h-full rounded-full bg-indigo-600 transition-all"
                style={{ width: `${course.progress_percent || 0}%` }}
              />
            </div>
          </div>
        )}

        <div className="mt-5 flex items-center justify-between gap-2 pt-3 border-t border-slate-100">
          <span className="truncate text-xs text-slate-500">
            by {course.instructor_name || "Instructor"}
          </span>
          {course.is_enrolled ? (
            <button onClick={() => onOpen(course)} className="btn-primary py-1.5 px-3 text-xs">
              {course.progress_percent >= 100 ? (
                <>
                  <CheckCircle2 className="h-3.5 w-3.5" />
                  Review
                </>
              ) : (
                <>
                  Continue
                  <ArrowRight className="h-3.5 w-3.5" />
                </>
              )}
            </button>
          ) : (
            <div className="flex items-center gap-2">
              <button onClick={() => onOpen(course)} className="btn-secondary py-1.5 px-2.5 text-xs">
                Preview
              </button>
              <button
                onClick={() => onEnroll(course.id)}
                disabled={enrolling}
                className="btn-primary py-1.5 px-3 text-xs"
              >
                Enroll
              </button>
            </div>
          )}
        </div>
      </div>
    </article>
  );
}
