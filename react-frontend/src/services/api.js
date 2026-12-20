import axios from 'axios';

const API_BASE_URL = import.meta.env.VITE_API_BASE_URL || 'http://localhost:8000';

const api = axios.create({
  baseURL: API_BASE_URL,
  timeout: 65000, // 65 seconds (backend timeout is 60s)
  headers: {
    'Content-Type': 'application/json',
  },
});

export const getHealth = async (options = {}) => {
  const response = await api.get('/health', options);
  return response.data;
};

export const getStats = async (options = {}) => {
  const response = await api.get('/stats', options);
  return response.data;
};

export const askAgent = async (query, maxLength = 512) => {
  const response = await api.post('/ask', {
    query,
    max_length: maxLength,
  });
  return response.data;
};

export default api;
