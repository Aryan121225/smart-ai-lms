import React, { useCallback, useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";
import {
  Search,
  Plus,
  BookOpen,
  CheckCircle2,
  Circle,
  Upload,
  FileText,
  Trash2,
  Bot,
  FileQuestion,
} from "lucide-react";
import { useAuth } from "../context/AuthContext";
import { useToast } from "../context/ToastContext";
import { courseService } from "../services/courseService";
import { documentService } from "../services/documentService";
import { getErrorMessage } from "../services/api";
import CourseCard from "../components/CourseCard";
import Modal from "../components/Modal";
import EmptyState from "../components/EmptyState";

const CATEGORIES = [
  "All",
  "Artificial Intelligence",
  "Generative AI",
  "Backend Engineering",
  "Frontend Engineering",
];

const INITIAL_NEW_COURSE = {
  title: "",
  description: "",
  category: "Artificial Intelligence",
  difficulty: "intermediate",
  estimated_hours: 6,
  tags: "python, ai",
  module_title: "Getting Started",
  lesson_title: "Introduction & Overview",
  lesson_content: "Core concepts, goals, and practical examples for this module.",
};

export default function Courses() {
  const { user, refreshUser } = useAuth();
  const toast = useToast();
  const navigate = useNavigate();

  const [courses, setCourses] = useState([]);
  const [loading, setLoading] = useState(true);
  const [search, setSearch] = useState("");
  const [category, setCategory] = useState("All");
  const [enrolledOnly, setEnrolledOnly] = useState(false);
  const [enrollingId, setEnrollingId] = useState(null);

  // Selected Course Detail Modal
  const [selectedCourse, setSelectedCourse] = useState(null);
  const [detailLoading, setDetailLoading] = useState(false);
  const [uploadingPdf, setUploadingPdf] = useState(false);

  // Create Course Modal (instructor/admin)
  const [showCreate, setShowCreate] = useState(false);
  const [newCourse, setNewCourse] = useState(INITIAL_NEW_COURSE);
  const [creating, setCreating] = useState(false);

  // Direct RAG semantic search inside Course PDF modal
  const [ragQuery, setRagQuery] = useState("");
  const [ragResults, setRagResults] = useState([]);
  const [ragSearching, setRagSearching] = useState(false);

  const canManage = user?.role === "instructor" || user?.role === "admin";

  const fetchCourses = useCallback(async () => {
    setLoading(true);
    try {
      const list = await courseService.list({
        search: search || undefined,
        category: category !== "All" ? category : undefined,
        enrolled_only: enrolledOnly || undefined,
      });
      setCourses(list);
    } catch (err) {
      toast.error(getErrorMessage(err, "Failed to load courses."));
    } finally {
      setLoading(false);
    }
  }, [search, category, enrolledOnly, toast]);

  useEffect(() => {
    const timer = setTimeout(fetchCourses, 200);
    return () => clearTimeout(timer);
  }, [fetchCourses]);

  const openCourseDetail = async (course) => {
    setSelectedCourse(course);
    setDetailLoading(true);
    try {
      const full = await courseService.get(course.id);
      setSelectedCourse(full);
    } catch (err) {
      toast.error(getErrorMessage(err, "Could not load course details."));
    } finally {
      setDetailLoading(false);
    }
  };

  const handleEnroll = async (courseId) => {
    setEnrollingId(courseId);
    try {
      await courseService.enroll(courseId);
      toast.success("Enrolled! +25 XP earned.");
      await fetchCourses();
      await refreshUser();
      if (selectedCourse?.id === courseId) {
        const full = await courseService.get(courseId);
        setSelectedCourse(full);
      }
    } catch (err) {
      toast.error(getErrorMessage(err, "Could not enroll in course."));
    } finally {
      setEnrollingId(null);
    }
  };

  const handleToggleLesson = async (lesson, currentlyDone) => {
    if (!selectedCourse) return;
    try {
      await courseService.completeLesson(
        selectedCourse.id,
        lesson.id,
        !currentlyDone,
        lesson.duration_minutes || 15
      );
      const full = await courseService.get(selectedCourse.id);
      setSelectedCourse(full);
      await fetchCourses();
      await refreshUser();
      if (!currentlyDone) toast.success("Lesson completed! +40 XP earned.");
    } catch (err) {
      toast.error(getErrorMessage(err, "Failed to update lesson progress."));
    }
  };

  const handlePdfUpload = async (e) => {
    const file = e.target.files?.[0];
    if (!file || !selectedCourse) return;
    setUploadingPdf(true);
    try {
      const doc = await documentService.upload(file, selectedCourse.id);
      if (doc.status === "processed") {
        toast.success(`Indexed ${doc.original_filename} (${doc.chunk_count} RAG chunks)!`);
      } else {
        toast.error(doc.error_message || "PDF processing failed.");
      }
      const full = await courseService.get(selectedCourse.id);
      setSelectedCourse(full);
      await fetchCourses();
      await refreshUser();
    } catch (err) {
      toast.error(getErrorMessage(err, "PDF upload failed."));
    } finally {
      setUploadingPdf(false);
      e.target.value = "";
    }
  };

  const handleDeleteDoc = async (docId) => {
    try {
      await documentService.remove(docId);
      toast.success("PDF removed from RAG index.");
      const full = await courseService.get(selectedCourse.id);
      setSelectedCourse(full);
      await fetchCourses();
    } catch (err) {
      toast.error(getErrorMessage(err, "Could not delete PDF."));
    }
  };

  const handleRagSearch = async (e) => {
    e.preventDefault();
    if (!ragQuery.trim() || !selectedCourse) return;
    setRagSearching(true);
    try {
      const results = await documentService.search(ragQuery.trim(), selectedCourse.id, 3);
      setRagResults(results);
      if (results.length === 0) toast.info("No matching PDF chunks found for that query.");
    } catch (err) {
      toast.error(getErrorMessage(err, "PDF RAG search failed."));
    } finally {
      setRagSearching(false);
    }
  };

  const handleCreateCourse = async (e) => {
    e.preventDefault();
    setCreating(true);
    try {
      await courseService.create({
        title: newCourse.title,
        description: newCourse.description,
        category: newCourse.category,
        difficulty: newCourse.difficulty,
        estimated_hours: Number(newCourse.estimated_hours) || 4,
        tags: newCourse.tags
          .split(",")
          .map((t) => t.trim())
          .filter(Boolean),
        modules: [
          {
            id: `mod_${Date.now()}`,
            title: newCourse.module_title || "Module 1",
            lessons: [
              {
                id: `les_${Date.now()}`,
                title: newCourse.lesson_title || "Lesson 1",
                content: newCourse.lesson_content || "",
                duration_minutes: 25,
              },
            ],
          },
        ],
      });
      toast.success("Course created!");
      setShowCreate(false);
      setNewCourse(INITIAL_NEW_COURSE);
      await fetchCourses();
    } catch (err) {
      toast.error(getErrorMessage(err, "Failed to create course."));
    } finally {
      setCreating(false);
    }
  };

  return (
    <div className="space-y-6">
      {/* Filters Header */}
      <div className="card p-4 flex flex-col gap-3 lg:flex-row lg:items-center lg:justify-between">
        <div className="flex flex-1 flex-wrap items-center gap-3">
          <div className="relative w-full sm:w-72">
            <Search className="pointer-events-none absolute left-3 top-3 h-4 w-4 text-slate-400" />
            <input
              value={search}
              onChange={(e) => setSearch(e.target.value)}
              placeholder="Search courses or tags..."
              className="input-field pl-9"
            />
          </div>

          <select
            value={category}
            onChange={(e) => setCategory(e.target.value)}
            className="input-field w-auto"
          >
            {CATEGORIES.map((cat) => (
              <option key={cat} value={cat}>
                {cat}
              </option>
            ))}
          </select>

          <label className="inline-flex cursor-pointer items-center gap-2 text-xs font-semibold text-slate-600">
            <input
              type="checkbox"
              checked={enrolledOnly}
              onChange={(e) => setEnrolledOnly(e.target.checked)}
              className="h-4 w-4 rounded border-slate-300 text-indigo-600 focus:ring-indigo-500"
            />
            Enrolled only
          </label>
        </div>

        {canManage && (
          <button onClick={() => setShowCreate(true)} className="btn-primary shrink-0">
            <Plus className="h-4 w-4" />
            New Course
          </button>
        )}
      </div>

      {/* Course Grid */}
      {loading ? (
        <div className="grid gap-5 sm:grid-cols-2 xl:grid-cols-3">
          {[1, 2, 3].map((n) => (
            <div key={n} className="h-72 animate-pulse rounded-2xl bg-slate-200" />
          ))}
        </div>
      ) : courses.length === 0 ? (
        <EmptyState
          icon={BookOpen}
          title="No matching courses found"
          description="Try clearing your search filters or enroll in a new course."
        />
      ) : (
        <div className="grid gap-5 sm:grid-cols-2 xl:grid-cols-3">
          {courses.map((course) => (
            <CourseCard
              key={course.id}
              course={course}
              onOpen={openCourseDetail}
              onEnroll={handleEnroll}
              enrolling={enrollingId === course.id}
            />
          ))}
        </div>
      )}

      {/* Course Detail & RAG PDF Modal */}
      <Modal
        isOpen={Boolean(selectedCourse)}
        onClose={() => {
          setSelectedCourse(null);
          setRagQuery("");
          setRagResults([]);
        }}
        title={selectedCourse?.title || "Course"}
        subtitle={`${selectedCourse?.category || ""} • ${selectedCourse?.difficulty || ""} • ${selectedCourse?.progress_percent || 0}% complete`}
        size="xl"
      >
        {detailLoading ? (
          <div className="py-10 text-center text-sm text-slate-500">Loading course details...</div>
        ) : (
          selectedCourse && (
            <div className="space-y-6">
              <p className="text-sm text-slate-600">{selectedCourse.description}</p>

              {/* Quick Actions */}
              <div className="flex flex-wrap gap-2.5">
                {!selectedCourse.is_enrolled && (
                  <button
                    onClick={() => handleEnroll(selectedCourse.id)}
                    className="btn-primary text-xs py-2"
                  >
                    Enroll Now
                  </button>
                )}
                <button
                  onClick={() => {
                    const cid = selectedCourse.id;
                    setSelectedCourse(null);
                    navigate(`/ai-tutor?course=${cid}`);
                  }}
                  className="btn-secondary text-xs py-2"
                >
                  <Bot className="h-4 w-4 text-indigo-600" />
                  Ask AI Tutor about this Course
                </button>
                <button
                  onClick={() => {
                    const cid = selectedCourse.id;
                    setSelectedCourse(null);
                    navigate(`/ai-quiz?course=${cid}`);
                  }}
                  className="btn-secondary text-xs py-2"
                >
                  <FileQuestion className="h-4 w-4 text-violet-600" />
                  Generate RAG Quiz
                </button>
              </div>

              {/* Modules & Lessons */}
              <div>
                <h3 className="mb-3 text-sm font-bold text-slate-900">Curriculum</h3>
                <div className="space-y-3">
                  {(selectedCourse.modules || []).length === 0 ? (
                    <p className="text-xs text-slate-500">No modules added yet.</p>
                  ) : (
                    selectedCourse.modules.map((mod) => (
                      <div key={mod.id} className="rounded-xl border border-slate-200 overflow-hidden">
                        <div className="bg-slate-50 px-4 py-2.5 text-xs font-bold text-slate-800">
                          {mod.title}
                        </div>
                        <div className="divide-y divide-slate-100">
                          {(mod.lessons || []).map((lesson) => {
                            const done = (selectedCourse.completed_lesson_ids || []).includes(lesson.id);
                            return (
                              <div
                                key={lesson.id}
                                className="flex items-start justify-between gap-3 px-4 py-3 hover:bg-slate-50/70"
                              >
                                <button
                                  onClick={() => handleToggleLesson(lesson, done)}
                                  className="flex flex-1 items-start gap-3 text-left"
                                >
                                  {done ? (
                                    <CheckCircle2 className="mt-0.5 h-5 w-5 shrink-0 text-emerald-600" />
                                  ) : (
                                    <Circle className="mt-0.5 h-5 w-5 shrink-0 text-slate-300" />
                                  )}
                                  <div>
                                    <p
                                      className={`text-sm font-semibold ${
                                        done ? "text-emerald-800 line-through" : "text-slate-900"
                                      }`}
                                    >
                                      {lesson.title}
                                    </p>
                                    {lesson.content && (
                                      <p className="mt-0.5 text-xs text-slate-500">{lesson.content}</p>
                                    )}
                                  </div>
                                </button>
                                <span className="shrink-0 text-xs text-slate-400">
                                  {lesson.duration_minutes || 15}m
                                </span>
                              </div>
                            );
                          })}
                        </div>
                      </div>
                    ))
                  )}
                </div>
              </div>

              {/* PDF Documents / RAG Knowledge Base */}
              <div className="rounded-2xl border border-indigo-100 bg-indigo-50/40 p-4">
                <div className="mb-3 flex flex-wrap items-center justify-between gap-2">
                  <div>
                    <h3 className="text-sm font-bold text-slate-900">
                      Course PDF Materials (RAG Index)
                    </h3>
                    <p className="text-xs text-slate-500">
                      Upload lecture notes or textbooks to ground the AI Tutor and quizzes.
                    </p>
                  </div>
                  <label className="btn-primary cursor-pointer py-2 text-xs">
                    <Upload className="h-4 w-4" />
                    {uploadingPdf ? "Indexing PDF..." : "Upload PDF"}
                    <input
                      type="file"
                      accept=".pdf,application/pdf"
                      className="hidden"
                      disabled={uploadingPdf}
                      onChange={handlePdfUpload}
                    />
                  </label>
                </div>

                {(selectedCourse.documents || []).length === 0 ? (
                  <p className="rounded-xl bg-white p-4 text-center text-xs text-slate-500">
                    No PDFs uploaded yet for this course.
                  </p>
                ) : (
                  <div className="space-y-2">
                    {selectedCourse.documents.map((doc) => (
                      <div
                        key={doc.id}
                        className="flex items-center justify-between gap-3 rounded-xl border border-slate-200 bg-white px-3.5 py-2.5"
                      >
                        <div className="flex min-w-0 items-center gap-2.5">
                          <FileText className="h-4 w-4 shrink-0 text-indigo-600" />
                          <div className="min-w-0">
                            <p className="truncate text-xs font-semibold text-slate-900">
                              {doc.original_filename}
                            </p>
                            <p className="text-[11px] text-slate-500">
                              {doc.page_count} pages • {doc.chunk_count} chunks •{" "}
                              <span
                                className={
                                  doc.status === "processed"
                                    ? "font-semibold text-emerald-600"
                                    : "font-semibold text-rose-600"
                                }
                              >
                                {doc.status}
                              </span>{" "}
                              ({doc.embedding_model})
                            </p>
                          </div>
                        </div>
                        <button
                          onClick={() => handleDeleteDoc(doc.id)}
                          className="rounded-lg p-1.5 text-slate-400 hover:bg-rose-50 hover:text-rose-600"
                          title="Delete PDF"
                        >
                          <Trash2 className="h-4 w-4" />
                        </button>
                      </div>
                    ))}
                  </div>
                )}

                {(selectedCourse.documents || []).length > 0 && (
                  <div className="mt-4 pt-3 border-t border-indigo-100 space-y-2.5">
                    <form onSubmit={handleRagSearch} className="flex gap-2">
                      <input
                        value={ragQuery}
                        onChange={(e) => setRagQuery(e.target.value)}
                        placeholder="Search inside course PDFs (e.g. overfitting, recall)..."
                        className="input-field py-2 text-xs flex-1"
                      />
                      <button type="submit" disabled={ragSearching} className="btn-secondary py-2 px-3 text-xs shrink-0">
                        <Search className="h-3.5 w-3.5" />
                        {ragSearching ? "Searching..." : "Search RAG"}
                      </button>
                    </form>
                    {ragResults.length > 0 && (
                      <div className="space-y-2">
                        {ragResults.map((res, rIdx) => (
                          <div key={`${res.document_id}_${rIdx}`} className="rounded-xl border border-indigo-200 bg-white p-3 text-xs">
                            <div className="mb-1 flex items-center justify-between gap-2 font-semibold text-indigo-700">
                              <span>{res.filename} • p.{res.page_number}</span>
                              <span>score: {res.score}</span>
                            </div>
                            <p className="text-slate-600 leading-relaxed">{res.snippet}</p>
                          </div>
                        ))}
                      </div>
                    )}
                  </div>
                )}
              </div>
            </div>
          )
        )}
      </Modal>

      {/* Create Course Modal */}
      <Modal
        isOpen={showCreate}
        onClose={() => setShowCreate(false)}
        title="Create New Course"
        subtitle="Add a course and its initial module & lesson"
      >
        <form onSubmit={handleCreateCourse} className="space-y-4">
          <div>
            <label className="mb-1 block text-xs font-semibold text-slate-700">Course Title</label>
            <input
              required
              value={newCourse.title}
              onChange={(e) => setNewCourse((p) => ({ ...p, title: e.target.value }))}
              className="input-field"
              placeholder="e.g. Deep Learning Fundamentals"
            />
          </div>
          <div>
            <label className="mb-1 block text-xs font-semibold text-slate-700">Description</label>
            <textarea
              required
              rows={3}
              value={newCourse.description}
              onChange={(e) => setNewCourse((p) => ({ ...p, description: e.target.value }))}
              className="input-field"
              placeholder="What will learners master in this course?"
            />
          </div>
          <div className="grid gap-3 sm:grid-cols-3">
            <div>
              <label className="mb-1 block text-xs font-semibold text-slate-700">Category</label>
              <select
                value={newCourse.category}
                onChange={(e) => setNewCourse((p) => ({ ...p, category: e.target.value }))}
                className="input-field"
              >
                {CATEGORIES.filter((c) => c !== "All").map((cat) => (
                  <option key={cat} value={cat}>
                    {cat}
                  </option>
                ))}
              </select>
            </div>
            <div>
              <label className="mb-1 block text-xs font-semibold text-slate-700">Difficulty</label>
              <select
                value={newCourse.difficulty}
                onChange={(e) => setNewCourse((p) => ({ ...p, difficulty: e.target.value }))}
                className="input-field"
              >
                <option value="beginner">Beginner</option>
                <option value="intermediate">Intermediate</option>
                <option value="advanced">Advanced</option>
              </select>
            </div>
            <div>
              <label className="mb-1 block text-xs font-semibold text-slate-700">Est. Hours</label>
              <input
                type="number"
                min={1}
                max={200}
                value={newCourse.estimated_hours}
                onChange={(e) => setNewCourse((p) => ({ ...p, estimated_hours: e.target.value }))}
                className="input-field"
              />
            </div>
          </div>
          <div>
            <label className="mb-1 block text-xs font-semibold text-slate-700">
              Tags (comma-separated)
            </label>
            <input
              value={newCourse.tags}
              onChange={(e) => setNewCourse((p) => ({ ...p, tags: e.target.value }))}
              className="input-field"
            />
          </div>
          <div className="rounded-xl border border-slate-200 bg-slate-50 p-3.5 space-y-3">
            <p className="text-xs font-bold text-slate-700">Starter Module & Lesson</p>
            <input
              value={newCourse.module_title}
              onChange={(e) => setNewCourse((p) => ({ ...p, module_title: e.target.value }))}
              className="input-field"
              placeholder="Module title"
            />
            <input
              value={newCourse.lesson_title}
              onChange={(e) => setNewCourse((p) => ({ ...p, lesson_title: e.target.value }))}
              className="input-field"
              placeholder="First lesson title"
            />
            <textarea
              rows={2}
              value={newCourse.lesson_content}
              onChange={(e) => setNewCourse((p) => ({ ...p, lesson_content: e.target.value }))}
              className="input-field"
              placeholder="Lesson summary"
            />
          </div>
          <div className="flex justify-end gap-2 pt-2">
            <button type="button" onClick={() => setShowCreate(false)} className="btn-secondary">
              Cancel
            </button>
            <button type="submit" disabled={creating} className="btn-primary">
              {creating ? "Creating..." : "Create Course"}
            </button>
          </div>
        </form>
      </Modal>
    </div>
  );
}
