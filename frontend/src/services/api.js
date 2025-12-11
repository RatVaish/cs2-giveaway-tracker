import axios from 'axios';

const API_URL = 'http://localhost:8001';

const api = axios.create({
  baseURL: API_URL,
  headers: {
    'Content-Type': 'application/json',
  },
});

export const giveawayService = {
  // Get all giveaways with filters
  getGiveaways: async (params = {}) => {
    const response = await api.get('/api/giveaways/', { params });
    return response.data;
  },

  // Get giveaway by ID
  getGiveaway: async (id) => {
    const response = await api.get(`/api/giveaways/${id}`);
    return response.data;
  },

  // Update giveaway status
  updateGiveaway: async (id, data) => {
    const response = await api.patch(`/api/giveaways/${id}`, data);
    return response.data;
  },

  // Delete giveaway
  deleteGiveaway: async (id) => {
    const response = await api.delete(`/api/giveaways/${id}`);
    return response.data;
  },

  // Get statistics
  getStats: async () => {
    const response = await api.get('/api/giveaways/stats');
    return response.data;
  },

  // Trigger YouTube scrape
  triggerYouTubeScrape: async () => {
    const response = await api.post('/api/giveaways/scrape/youtube');
    return response.data;
  },

  // Get recent scrape logs
  getScrapeLogs: async (limit = 10) => {
    const response = await api.get('/api/giveaways/logs/recent', {
      params: { limit }
    });
    return response.data;
  },
};

export default api;