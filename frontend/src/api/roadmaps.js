import apiClient from './client';

export const roadmapsApi = {
  async generateRoadmapFromMatch({ match_id, title = null }) {
    const payload = { match_id };
    if (title) payload.title = title;
    const response = await apiClient.post('/roadmaps/generate', payload);
    return response.data;
  },

  async generateCustomRoadmap({ target_role, skills, known_skills = [], title = null }) {
    const payload = { target_role, skills, known_skills };
    if (title) payload.title = title;
    const response = await apiClient.post('/roadmaps/custom', payload);
    return response.data;
  },

  async listRoadmaps(skip = 0, limit = 20) {
    const response = await apiClient.get('/roadmaps', {
      params: { skip, limit },
    });
    return response.data;
  },

  async getRoadmap(id) {
    const response = await apiClient.get(`/roadmaps/${id}`);
    return response.data;
  },

  async updateMilestoneStatus(roadmapId, milestoneId, status) {
    const response = await apiClient.patch(
      `/roadmaps/${roadmapId}/milestones/${milestoneId}`,
      { status }
    );
    return response.data;
  },

  async getRoadmapProgress(id) {
    const response = await apiClient.get(`/roadmaps/${id}/progress`);
    return response.data;
  },

  async deleteRoadmap(id) {
    const response = await apiClient.delete(`/roadmaps/${id}`);
    return response.data;
  },
};
