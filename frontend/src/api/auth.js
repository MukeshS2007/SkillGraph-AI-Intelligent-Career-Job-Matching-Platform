import apiClient from './client';

export const authApi = {
  async login(email, password) {
    const response = await apiClient.post('/auth/login', { email, password });
    return response.data;
  },

  async register({ email, password, full_name }) {
    const response = await apiClient.post('/auth/register', { email, password, full_name });
    return response.data;
  },

  async getMe() {
    const response = await apiClient.get('/auth/me');
    return response.data;
  },

  async logout() {
    const response = await apiClient.post('/auth/logout');
    return response.data;
  },

  async changePassword({ current_password, new_password }) {
    const response = await apiClient.post('/auth/change-password', {
      current_password,
      new_password,
    });
    return response.data;
  },
};
