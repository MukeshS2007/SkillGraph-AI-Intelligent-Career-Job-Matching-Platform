import axios from 'axios';

function resolveApiBaseUrl() {
  const raw = (import.meta.env.VITE_API_BASE_URL || '/api/v1').trim().replace(/\/+$/, '');
  if (!raw) return '/api/v1';
  if (raw.endsWith('/api/v1')) return raw;
  if (raw.startsWith('http://') || raw.startsWith('https://')) {
    return `${raw}/api/v1`;
  }
  return raw;
}

const API_BASE_URL = resolveApiBaseUrl();

const apiClient = axios.create({
  baseURL: API_BASE_URL,
  headers: {
    'Content-Type': 'application/json',
  },
});

// Request Interceptor: Attach JWT token if available
apiClient.interceptors.request.use(
  (config) => {
    const token = localStorage.getItem('skillgraph_token');
    if (token) {
      config.headers.Authorization = `Bearer ${token}`;
    }
    return config;
  },
  (error) => Promise.reject(error)
);

// Response Interceptor: Handle 401 Unauthorized globally
apiClient.interceptors.response.use(
  (response) => response,
  (error) => {
    if (error.response && error.response.status === 401) {
      const isAuthRoute = error.config?.url?.includes('/auth/login') || error.config?.url?.includes('/auth/register');
      if (!isAuthRoute) {
        localStorage.removeItem('skillgraph_token');
        localStorage.removeItem('skillgraph_user');
        window.dispatchEvent(new Event('skillgraph_auth_expired'));
      }
    }
    return Promise.reject(error);
  }
);

/**
 * Extracts a human-readable error message from backend Axios error
 */
export function getErrorMessage(error) {
  if (!error) return 'An unexpected error occurred.';
  if (error.response?.data) {
    const data = error.response.data;
    if (typeof data.detail === 'string') {
      return data.detail;
    }
    if (Array.isArray(data.detail)) {
      // Pydantic validation errors
      return data.detail.map((err) => `${err.loc?.slice(-1)[0] || 'Field'}: ${err.msg}`).join(', ');
    }
    if (data.message) return data.message;
  }
  if (error.response?.status === 404) {
    return 'API endpoint not found (404). Ensure the FastAPI backend is running and VITE_API_BASE_URL points to your /api/v1 server.';
  }
  return error.message || 'Network request failed. Please check your connection.';
}

export default apiClient;
