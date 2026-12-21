import api from "./api";

export const aiService = {
  async listSessions() {
    const { data } = await api.get("/ai/sessions");
    return data.sessions;
  },
  async getSession(sessionId) {
    const { data } = await api.get(`/ai/sessions/${sessionId}`);
    return data.session;
  },
  async renameSession(sessionId, title) {
    const { data } = await api.patch(`/ai/sessions/${sessionId}`, { title });
    return data.session;
  },
  async deleteSession(sessionId) {
    await api.delete(`/ai/sessions/${sessionId}`);
  },
  async chat(payload) {
    const { data } = await api.post("/ai/chat", payload);
    return data;
  },
};
