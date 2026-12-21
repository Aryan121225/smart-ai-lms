import api from "./api";

export const courseService = {
  async list(params = {}) {
    const { data } = await api.get("/courses", { params });
    return data.courses;
  },
  async get(courseId) {
    const { data } = await api.get(`/courses/${courseId}`);
    return data;
  },
  async create(payload) {
    const { data } = await api.post("/courses", payload);
    return data;
  },
  async update(courseId, payload) {
    const { data } = await api.patch(`/courses/${courseId}`, payload);
    return data;
  },
  async remove(courseId) {
    await api.delete(`/courses/${courseId}`);
  },
  async enroll(courseId) {
    const { data } = await api.post(`/courses/${courseId}/enroll`);
    return data.enrollment;
  },
  async completeLesson(courseId, lessonId, completed = true, minutesSpent = 15) {
    const { data } = await api.post(`/courses/${courseId}/lessons/complete`, {
      lesson_id: lessonId,
      completed,
      minutes_spent: minutesSpent,
    });
    return data.enrollment;
  },
};
