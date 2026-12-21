import React, { useEffect, useState } from "react";
import { useSearchParams } from "react-router-dom";
import {
  FileQuestion,
  Sparkles,
  CheckCircle2,
  XCircle,
  Award,
  RotateCcw,
  Clock,
} from "lucide-react";
import { useToast } from "../context/ToastContext";
import { useAuth } from "../context/AuthContext";
import { courseService } from "../services/courseService";
import { quizService } from "../services/quizService";
import { getErrorMessage } from "../services/api";

export default function AIQuiz() {
  const toast = useToast();
  const { refreshUser } = useAuth();
  const [searchParams] = useSearchParams();

  const [courses, setCourses] = useState([]);
  const [attempts, setAttempts] = useState([]);

  // Generator form
  const [courseId, setCourseId] = useState(searchParams.get("course") || "");
  const [topic, setTopic] = useState("");
  const [difficulty, setDifficulty] = useState("intermediate");
  const [numQuestions, setNumQuestions] = useState(5);
  const [generating, setGenerating] = useState(false);

  // Active quiz state
  const [activeQuiz, setActiveQuiz] = useState(null);
  const [selectedAnswers, setSelectedAnswers] = useState({});
  const [startedAt, setStartedAt] = useState(null);
  const [submitting, setSubmitting] = useState(false);
  const [result, setResult] = useState(null);

  useEffect(() => {
    courseService.list().then(setCourses).catch(() => {});
    quizService.listAttempts().then(setAttempts).catch(() => {});
  }, []);

  const handleGenerate = async (e) => {
    e.preventDefault();
    setGenerating(true);
    setResult(null);
    setSelectedAnswers({});
    try {
      const quiz = await quizService.generate({
        course_id: courseId || undefined,
        topic: topic.trim() || undefined,
        difficulty,
        num_questions: Number(numQuestions),
      });
      setActiveQuiz(quiz);
      setStartedAt(Date.now());
      toast.success(
        quiz.used_openai
          ? `Generated "${quiz.title}" via OpenAI!`
          : `Generated "${quiz.title}" (demo mode — set OPENAI_API_KEY for custom GPT quizzes).`
      );
    } catch (err) {
      toast.error(getErrorMessage(err, "Failed to generate quiz."));
    } finally {
      setGenerating(false);
    }
  };

  const handleSelectOption = (questionId, index) => {
    if (result) return;
    setSelectedAnswers((prev) => ({ ...prev, [questionId]: index }));
  };

  const handleSubmitQuiz = async () => {
    if (!activeQuiz) return;
    const answers = activeQuiz.questions.map((q) => ({
      question_id: q.id,
      selected_index: selectedAnswers[q.id] ?? 0,
    }));
    const unanswered = activeQuiz.questions.filter((q) => selectedAnswers[q.id] === undefined).length;
    if (unanswered > 0) {
      toast.error(`Please answer all remaining ${unanswered} question(s).`);
      return;
    }

    setSubmitting(true);
    const durationSeconds = startedAt ? Math.round((Date.now() - startedAt) / 1000) : 0;
    try {
      const attempt = await quizService.submit(activeQuiz.id, answers, durationSeconds);
      setResult(attempt);
      toast.success(`Quiz graded: ${attempt.score_percent}% (+${attempt.xp_earned} XP)!`);
      const updatedAttempts = await quizService.listAttempts();
      setAttempts(updatedAttempts);
      await refreshUser();
    } catch (err) {
      toast.error(getErrorMessage(err, "Failed to submit quiz."));
    } finally {
      setSubmitting(false);
    }
  };

  const resetQuiz = () => {
    setActiveQuiz(null);
    setResult(null);
    setSelectedAnswers({});
  };

  return (
    <div className="grid gap-6 lg:grid-cols-3">
      {/* Main Column */}
      <div className="space-y-6 lg:col-span-2">
        {!activeQuiz ? (
          <form onSubmit={handleGenerate} className="card p-6 space-y-5">
            <div className="flex items-center gap-3">
              <div className="flex h-11 w-11 items-center justify-center rounded-2xl bg-gradient-to-br from-indigo-500 to-violet-600 text-white">
                <FileQuestion className="h-5 w-5" />
              </div>
              <div>
                <h2 className="text-lg font-bold text-slate-900">Generate an Adaptive AI Quiz</h2>
                <p className="text-xs text-slate-500">
                  Ground questions in an uploaded course PDF or enter any custom topic.
                </p>
              </div>
            </div>

            <div className="grid gap-4 sm:grid-cols-2">
              <div>
                <label className="mb-1.5 block text-xs font-semibold text-slate-700">
                  Course / RAG Source (optional)
                </label>
                <select
                  value={courseId}
                  onChange={(e) => setCourseId(e.target.value)}
                  className="input-field"
                >
                  <option value="">Any Topic (no course PDF)</option>
                  {courses.map((c) => (
                    <option key={c.id} value={c.id}>
                      {c.title} ({c.document_count || 0} PDFs)
                    </option>
                  ))}
                </select>
              </div>
              <div>
                <label className="mb-1.5 block text-xs font-semibold text-slate-700">
                  Topic Focus
                </label>
                <input
                  value={topic}
                  onChange={(e) => setTopic(e.target.value)}
                  placeholder="e.g. Gradient Descent & Backpropagation"
                  className="input-field"
                />
              </div>
            </div>

            <div className="grid gap-4 sm:grid-cols-2">
              <div>
                <label className="mb-1.5 block text-xs font-semibold text-slate-700">
                  Difficulty
                </label>
                <div className="grid grid-cols-3 gap-2">
                  {["beginner", "intermediate", "advanced"].map((lvl) => (
                    <button
                      key={lvl}
                      type="button"
                      onClick={() => setDifficulty(lvl)}
                      className={`rounded-xl border py-2 text-xs font-semibold capitalize transition ${
                        difficulty === lvl
                          ? "border-indigo-600 bg-indigo-50 text-indigo-700"
                          : "border-slate-200 text-slate-600 hover:bg-slate-50"
                      }`}
                    >
                      {lvl}
                    </button>
                  ))}
                </div>
              </div>
              <div>
                <label className="mb-1.5 block text-xs font-semibold text-slate-700">
                  Number of Questions: {numQuestions}
                </label>
                <input
                  type="range"
                  min={3}
                  max={10}
                  value={numQuestions}
                  onChange={(e) => setNumQuestions(e.target.value)}
                  className="mt-2 w-full accent-indigo-600"
                />
              </div>
            </div>

            <button type="submit" disabled={generating} className="btn-primary w-full py-3">
              <Sparkles className="h-4 w-4" />
              {generating ? "Generating Quiz..." : "Generate AI Quiz"}
            </button>
          </form>
        ) : (
          <div className="space-y-4">
            {/* Quiz Header */}
            <div className="card p-5 flex flex-wrap items-center justify-between gap-3">
              <div>
                <h2 className="text-lg font-bold text-slate-900">{activeQuiz.title}</h2>
                <p className="text-xs text-slate-500 capitalize">
                  {activeQuiz.difficulty} • {activeQuiz.questions.length} questions • Source:{" "}
                  {activeQuiz.source_mode.toUpperCase()}
                </p>
              </div>
              <button onClick={resetQuiz} className="btn-secondary py-2 text-xs">
                <RotateCcw className="h-3.5 w-3.5" />
                New Quiz
              </button>
            </div>

            {/* Result Summary Banner */}
            {result && (
              <div className="rounded-2xl bg-gradient-to-r from-indigo-600 to-violet-600 p-5 text-white flex flex-wrap items-center justify-between gap-4">
                <div className="flex items-center gap-3">
                  <Award className="h-10 w-10 text-amber-300" />
                  <div>
                    <p className="text-xs uppercase tracking-wide text-indigo-100">Quiz Completed</p>
                    <p className="text-2xl font-extrabold">
                      {result.score_percent}% ({result.score_count}/{result.total_questions})
                    </p>
                  </div>
                </div>
                <div className="flex items-center gap-4 text-sm font-semibold">
                  <span className="rounded-xl bg-white/15 px-3 py-1.5">+{result.xp_earned} XP</span>
                  <span className="inline-flex items-center gap-1 rounded-xl bg-white/15 px-3 py-1.5">
                    <Clock className="h-4 w-4" />
                    {result.duration_seconds}s
                  </span>
                </div>
              </div>
            )}

            {/* Questions */}
            {(result ? result.review : activeQuiz.questions).map((q, idx) => (
              <div key={q.id} className="card p-5 space-y-3">
                <div className="flex items-start justify-between gap-3">
                  <p className="text-sm font-bold text-slate-900">
                    {idx + 1}. {q.question}
                  </p>
                  <span className="shrink-0 rounded-full bg-slate-100 px-2.5 py-0.5 text-[10px] font-semibold text-slate-600">
                    {q.topic_tag}
                  </span>
                </div>

                <div className="space-y-2">
                  {q.options.map((opt, optIdx) => {
                    const isPicked = result
                      ? q.selected_index === optIdx
                      : selectedAnswers[q.id] === optIdx;
                    const isCorrect = result && q.correct_index === optIdx;
                    const isWrongPick = result && isPicked && !q.is_correct;

                    let style = "border-slate-200 bg-white text-slate-700 hover:bg-slate-50";
                    if (isCorrect) {
                      style = "border-emerald-500 bg-emerald-50 text-emerald-900 font-semibold";
                    } else if (isWrongPick) {
                      style = "border-rose-500 bg-rose-50 text-rose-900 font-semibold";
                    } else if (isPicked) {
                      style = "border-indigo-600 bg-indigo-50 text-indigo-900 font-semibold";
                    }

                    return (
                      <button
                        key={optIdx}
                        type="button"
                        onClick={() => handleSelectOption(q.id, optIdx)}
                        className={`flex w-full items-center justify-between rounded-xl border px-4 py-2.5 text-left text-xs transition ${style}`}
                      >
                        <span>{opt}</span>
                        {isCorrect && <CheckCircle2 className="h-4 w-4 text-emerald-600 shrink-0" />}
                        {isWrongPick && <XCircle className="h-4 w-4 text-rose-600 shrink-0" />}
                      </button>
                    );
                  })}
                </div>

                {result && (
                  <p className="rounded-xl bg-slate-50 px-3.5 py-2.5 text-xs text-slate-600">
                    <span className="font-bold text-slate-800">Explanation:</span> {q.explanation}
                  </p>
                )}
              </div>
            ))}

            {!result && (
              <button
                onClick={handleSubmitQuiz}
                disabled={submitting}
                className="btn-primary w-full py-3"
              >
                {submitting ? "Grading Quiz..." : "Submit & Grade Quiz"}
              </button>
            )}
          </div>
        )}
      </div>

      {/* Attempt History Sidebar */}
      <aside className="card p-5 h-fit space-y-4">
        <div>
          <h3 className="text-sm font-bold text-slate-900">Past Quiz Attempts</h3>
          <p className="text-xs text-slate-500">Feeds your Topic Mastery analytics</p>
        </div>

        {attempts.length === 0 ? (
          <p className="rounded-xl bg-slate-50 p-4 text-center text-xs text-slate-500">
            No attempts recorded yet.
          </p>
        ) : (
          <div className="space-y-2.5">
            {attempts.slice(0, 8).map((att) => (
              <div key={att.id} className="rounded-xl border border-slate-100 p-3">
                <div className="flex items-center justify-between gap-2">
                  <p className="truncate text-xs font-bold text-slate-900">{att.quiz_title}</p>
                  <span
                    className={`shrink-0 rounded-full px-2 py-0.5 text-[11px] font-bold ${
                      att.score_percent >= 80
                        ? "bg-emerald-50 text-emerald-700"
                        : att.score_percent >= 60
                        ? "bg-amber-50 text-amber-700"
                        : "bg-rose-50 text-rose-700"
                    }`}
                  >
                    {att.score_percent}%
                  </span>
                </div>
                <p className="mt-1 text-[11px] text-slate-500 capitalize">
                  {att.difficulty} • {att.score_count}/{att.total_questions} correct • +{att.xp_earned} XP
                </p>
              </div>
            ))}
          </div>
        )}
      </aside>
    </div>
  );
}
