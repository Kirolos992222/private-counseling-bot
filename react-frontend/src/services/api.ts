import axios from 'axios';

const api = axios.create({
  baseURL: process.env.REACT_APP_API_BASE_URL || 'http://localhost:8001/api',
  headers: {
    'Content-Type': 'application/json',
  },
});

// Request interceptor - no need for headers since API uses email-based auth
api.interceptors.request.use(
  (config) => {
    return config;
  },
  (error) => {
    return Promise.reject(error);
  }
);

// Response interceptor to handle errors
api.interceptors.response.use(
  (response) => response,
  (error) => {
    if (error.response?.status === 401) {
      localStorage.removeItem('currentUser');
      window.location.href = '/';
    }
    return Promise.reject(error);
  }
);

// API service methods
export const authService = {
  login: (email: string, username: string) =>
    api.post('/login', { email, username }),
  
  register: (email: string, username: string) =>
    api.post('/register', { email, username }),
};

export const conversationService = {
  getUserConversations: (email: string) =>
    api.get(`/conversations?email=${encodeURIComponent(email)}`),
  
  createConversation: (email: string, title: string) =>
    api.post('/conversations', { email, title }),
  
  deleteConversation: (conversationId: string, email: string) =>
    api.delete(`/conversations/${conversationId}?email=${encodeURIComponent(email)}`),
  
  getMessages: (conversationId: string, email: string) =>
    api.get(`/conversations/${conversationId}/messages?email=${encodeURIComponent(email)}`),
  
  sendMessage: (conversationId: string, content: string, email: string) =>
    api.post(`/conversations/${conversationId}/messages/stream`, { content, email }),
};

export default api;
