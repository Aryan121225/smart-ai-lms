import api from "./api";

export const documentService = {
  async list(courseId = null) {
    const params = courseId ? { course_id: courseId } : {};
    const { data } = await api.get("/documents", { params });
    return data.documents;
  },
  async upload(file, courseId = null) {
    const formData = new FormData();
    formData.append("file", file);
    if (courseId) {
      formData.append("course_id", courseId);
    }
    const { data } = await api.post("/documents/upload", formData, {
      headers: { "Content-Type": "multipart/form-data" },
    });
    return data.document;
  },
  async search(query, courseId = null, topK = 4) {
    const { data } = await api.post("/documents/search", {
      query,
      course_id: courseId || undefined,
      top_k: topK,
    });
    return data.results;
  },
  async remove(documentId) {
    await api.delete(`/documents/${documentId}`);
  },
};
