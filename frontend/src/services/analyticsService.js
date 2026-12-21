import api from "./api";

export const analyticsService = {
  async overview(days = 7) {
    const { data } = await api.get("/analytics/overview", { params: { days } });
    return data;
  },
  async status() {
    const { data } = await api.get("/analytics/status");
    return data;
  },
};
