import apiClient from './client';

export const resumesApi = {
  async uploadResume(file) {
    const formData = new FormData();
    formData.append('file', file);
    const response = await apiClient.post('/resumes/upload', formData, {
      headers: {
        'Content-Type': 'multipart/form-data',
      },
    });
    return response.data;
  },

  async listResumes(skip = 0, limit = 20) {
    const response = await apiClient.get('/resumes', {
      params: { skip, limit },
    });
    return response.data;
  },

  async getResume(id) {
    const response = await apiClient.get(`/resumes/${id}`);
    return response.data;
  },

  async deleteResume(id) {
    const response = await apiClient.delete(`/resumes/${id}`);
    return response.data;
  },
};
