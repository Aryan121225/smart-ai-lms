import React, { useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { GraduationCap, Mail, Lock, ArrowRight, Sparkles } from "lucide-react";
import { useAuth } from "../context/AuthContext";
import { useToast } from "../context/ToastContext";
import { getErrorMessage } from "../services/api";

export default function Login() {
  const { login } = useAuth();
  const toast = useToast();
  const navigate = useNavigate();

  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [submitting, setSubmitting] = useState(false);

  const handleSubmit = async (e) => {
    e.preventDefault();
    setSubmitting(true);
    try {
      await login(email, password);
      toast.success("Welcome back!");
      navigate("/dashboard");
    } catch (err) {
      toast.error(getErrorMessage(err, "Login failed. Check your credentials."));
    } finally {
      setSubmitting(false);
    }
  };

  const fillDemo = (demoEmail, demoPassword) => {
    setEmail(demoEmail);
    setPassword(demoPassword);
  };

  return (
    <div className="flex min-h-screen bg-slate-50">
      {/* Left Hero Panel */}
      <div className="hidden lg:flex lg:w-1/2 flex-col justify-between bg-slate-950 p-12 text-white relative overflow-hidden">
        <div className="absolute -right-24 -top-24 h-80 w-80 rounded-full bg-indigo-600/30 blur-3xl" />
        <div className="absolute -bottom-24 -left-24 h-80 w-80 rounded-full bg-violet-600/25 blur-3xl" />

        <div className="relative flex items-center gap-3">
          <div className="flex h-11 w-11 items-center justify-center rounded-2xl bg-gradient-to-br from-indigo-500 to-violet-600 shadow-lg">
            <GraduationCap className="h-6 w-6" />
          </div>
          <div>
            <p className="text-lg font-extrabold tracking-tight">Smart AI LMS</p>
            <p className="text-xs text-indigo-300">Adaptive Learning Platform</p>
          </div>
        </div>

        <div className="relative max-w-md space-y-5">
          <div className="inline-flex items-center gap-2 rounded-full border border-indigo-400/30 bg-indigo-500/10 px-3 py-1 text-xs font-medium text-indigo-200">
            <Sparkles className="h-3.5 w-3.5" />
            FastAPI • MongoDB • OpenAI RAG
          </div>
          <h2 className="text-4xl font-extrabold leading-tight tracking-tight">
            Learn faster with a tutor grounded in your course PDFs.
          </h2>
          <p className="text-sm leading-relaxed text-slate-300">
            Upload lecture notes, ask context-aware questions with page citations, generate
            adaptive quizzes, and track mastery across every topic in real time.
          </p>
        </div>

        <div className="relative grid grid-cols-3 gap-4 border-t border-slate-800 pt-6 text-xs">
          <div>
            <p className="text-xl font-bold text-white">RAG</p>
            <p className="text-slate-400">PDF Vector Search</p>
          </div>
          <div>
            <p className="text-xl font-bold text-white">AI Quiz</p>
            <p className="text-slate-400">Auto-Graded MCQs</p>
          </div>
          <div>
            <p className="text-xl font-bold text-white">Live</p>
            <p className="text-slate-400">Mastery Analytics</p>
          </div>
        </div>
      </div>

      {/* Right Login Form */}
      <div className="flex flex-1 items-center justify-center p-6 sm:p-10">
        <div className="w-full max-w-md space-y-6">
          <div className="lg:hidden flex items-center gap-2.5 justify-center mb-4">
            <div className="flex h-10 w-10 items-center justify-center rounded-xl bg-indigo-600 text-white">
              <GraduationCap className="h-5 w-5" />
            </div>
            <span className="text-lg font-extrabold text-slate-900">Smart AI LMS</span>
          </div>

          <div>
            <h1 className="text-2xl font-extrabold text-slate-900">Sign in to your account</h1>
            <p className="mt-1 text-sm text-slate-500">
              Continue learning where you left off.
            </p>
          </div>

          <form onSubmit={handleSubmit} className="card p-6 space-y-4">
            <div>
              <label className="mb-1.5 block text-xs font-semibold text-slate-700">Email</label>
              <div className="relative">
                <Mail className="pointer-events-none absolute left-3 top-3 h-4 w-4 text-slate-400" />
                <input
                  type="email"
                  required
                  value={email}
                  onChange={(e) => setEmail(e.target.value)}
                  placeholder="student@smartlms.ai"
                  className="input-field pl-9"
                />
              </div>
            </div>

            <div>
              <label className="mb-1.5 block text-xs font-semibold text-slate-700">Password</label>
              <div className="relative">
                <Lock className="pointer-events-none absolute left-3 top-3 h-4 w-4 text-slate-400" />
                <input
                  type="password"
                  required
                  value={password}
                  onChange={(e) => setPassword(e.target.value)}
                  placeholder="Enter your password"
                  className="input-field pl-9"
                />
              </div>
            </div>

            <button type="submit" disabled={submitting} className="btn-primary w-full">
              {submitting ? "Signing in..." : "Sign in"}
              <ArrowRight className="h-4 w-4" />
            </button>

            <div className="border-t border-slate-100 pt-4">
              <p className="mb-2 text-[11px] font-semibold uppercase tracking-wide text-slate-400">
                Seeded Demo Accounts
              </p>
              <div className="grid grid-cols-2 gap-2">
                <button
                  type="button"
                  onClick={() => fillDemo("student@smartlms.ai", "Student123!")}
                  className="btn-secondary py-2 text-xs"
                >
                  Fill Student
                </button>
                <button
                  type="button"
                  onClick={() => fillDemo("instructor@smartlms.ai", "Instructor123!")}
                  className="btn-secondary py-2 text-xs"
                >
                  Fill Instructor
                </button>
              </div>
            </div>
          </form>

          <p className="text-center text-sm text-slate-500">
            New to Smart AI LMS?{" "}
            <Link to="/register" className="font-semibold text-indigo-600 hover:text-indigo-700">
              Create an account
            </Link>
          </p>
        </div>
      </div>
    </div>
  );
}
