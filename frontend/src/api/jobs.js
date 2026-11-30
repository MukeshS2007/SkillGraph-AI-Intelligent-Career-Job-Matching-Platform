import apiClient from './client';

export const jobsApi = {
  async createJob({ title, company, raw_text }) {
    const response = await apiClient.post('/jobs', {
      title,
      company: company || null,
      raw_text,
    });
    return response.data;
  },

  async listJobs(skip = 0, limit = 20) {
    const response = await apiClient.get('/jobs', {
      params: { skip, limit },
    });
    return response.data;
  },

  async getJob(id) {
    const response = await apiClient.get(`/jobs/${id}`);
    return response.data;
  },

  async deleteJob(id) {
    const response = await apiClient.delete(`/jobs/${id}`);
    return response.data;
  },
};
