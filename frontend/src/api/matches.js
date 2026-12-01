import apiClient from './client';

export const matchesApi = {
  async computeMatch({ resume_id, job_id, config = null }) {
    const payload = { resume_id, job_id };
    if (config) {
      payload.config = config;
    }
    const response = await apiClient.post('/matches', payload);
    return response.data;
  },

  async listMatches(skip = 0, limit = 20) {
    const response = await apiClient.get('/matches', {
      params: { skip, limit },
    });
    return response.data;
  },

  async getMatch(id) {
    const response = await apiClient.get(`/matches/${id}`);
    return response.data;
  },

  async getGapSummary(limit = 50) {
    const response = await apiClient.get('/matches/gaps/summary', {
      params: { limit },
    });
    return response.data;
  },

  async getBenchmarkMetrics() {
    const response = await apiClient.get('/matches/evaluation/metrics');
    return response.data;
  },
};
