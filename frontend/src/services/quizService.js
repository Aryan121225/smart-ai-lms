import api from "./api";

export const quizService = {
  async list() {
    const { data } = await api.get("/quizzes");
    return data.quizzes;
  },
  async listAttempts() {
    const { data } = await api.get("/quizzes/attempts");
    return data.attempts;
  },
  async get(quizId) {
    const { data } = await api.get(`/quizzes/${quizId}`);
    return data.quiz;
  },
  async generate(payload) {
    const { data } = await api.post("/quizzes/generate", payload);
    return data.quiz;
  },
  async submit(quizId, answers, durationSeconds = 0) {
    const { data } = await api.post(`/quizzes/${quizId}/submit`, {
      answers,
      duration_seconds: durationSeconds,
    });
    return data.attempt;
  },
};
