import React from "react";
import { ArrowRight, BookOpen } from "lucide-react";
import { useNavigate } from "react-router-dom";

export default function CourseProgressList({ courses = [] }) {
  const navigate = useNavigate();

  return (
    <div className="card p-5">
      <div className="mb-4 flex items-center justify-between">
        <div>
          <h3 className="text-sm font-bold text-slate-900">Enrolled Courses</h3>
          <p className="text-xs text-slate-500">Keep your momentum going</p>
        </div>
        <button
          onClick={() => navigate("/courses")}
          className="inline-flex items-center gap-1 text-xs font-semibold text-indigo-600 hover:text-indigo-700"
        >
          View all
          <ArrowRight className="h-3.5 w-3.5" />
        </button>
      </div>

      {courses.length === 0 ? (
        <div className="rounded-xl bg-slate-50 p-6 text-center">
          <BookOpen className="mx-auto mb-2 h-6 w-6 text-slate-400" />
          <p className="text-xs text-slate-500">Enroll in a course to track progress here.</p>
        </div>
      ) : (
        <div className="space-y-4">
          {courses.slice(0, 4).map((course) => (
            <div key={course.course_id} className="space-y-1.5">
              <div className="flex items-center justify-between gap-2 text-sm">
                <div className="min-w-0">
                  <p className="truncate font-semibold text-slate-800">{course.title}</p>
                  <p className="text-xs text-slate-500">
                    {course.completed_lessons}/{course.total_lessons} lessons completed
                  </p>
                </div>
                <span className="shrink-0 text-xs font-bold text-indigo-600">
                  {course.progress_percent}%
                </span>
              </div>
              <div className="h-2 w-full overflow-hidden rounded-full bg-slate-100">
                <div
                  className="h-full rounded-full bg-gradient-to-r from-indigo-500 to-violet-500 transition-all"
                  style={{ width: `${course.progress_percent}%` }}
                />
              </div>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}
