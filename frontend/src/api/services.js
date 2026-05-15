import client from './client';

export const authService = {
  login: async (email, password) => {
    const response = await client.post('/auth/login', { email, password });
    return response.data;
  },
  register: async (email, password) => {
    const response = await client.post('/auth/register', { email, password });
    return response.data;
  },
};

export const moviesService = {
  getTrending: async (page = 1) => {
    const response = await client.get(`/movies?page=${page}`);
    return response.data;
  },
  search: async (query, page = 1) => {
    const response = await client.get(`/movies/search?q=${query}&page=${page}`);
    return response.data;
  },
  getDetail: async (tmdbId) => {
    const response = await client.get(`/movies/${tmdbId}`);
    return response.data;
  },
};

export const interactionsService = {
  like: async (movieId) => {
    const response = await client.post(`/interactions/like/${movieId}`);
    return response.data;
  },
  unlike: async (movieId) => {
    const response = await client.delete(`/interactions/like/${movieId}`);
    return response.data;
  },
  addToWatchlist: async (movieId) => {
    const response = await client.post(`/interactions/watchlist/${movieId}`);
    return response.data;
  },
  removeFromWatchlist: async (movieId) => {
    const response = await client.delete(`/interactions/watchlist/${movieId}`);
    return response.data;
  },
  rate: async (movieId, ratingValue) => {
    const response = await client.post(`/interactions/rate/${movieId}`, { rating_value: ratingValue });
    return response.data;
  },
  getWatchlist: async (page = 1, limit = 10) => {
    const response = await client.get(`/interactions/watchlist?page=${page}&limit=${limit}`);
    return response.data;
  },
};

export const recommendationsService = {
  getMe: async (limit = 10) => {
    const response = await client.get(`/recommendations/me?limit=${limit}`);
    return response.data;
  },
};
