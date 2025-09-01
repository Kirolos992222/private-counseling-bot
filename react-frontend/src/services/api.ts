import axios from 'axios';

// Create API services that use JWT authentication
export const createApiServices = (getToken: () => Promise<string | null>) => {
  const api = axios.create({
    baseURL: process.env.REACT_APP_API_BASE_URL || 'http://localhost:8001/api',
    headers: {
      'Content-Type': 'application/json',
    },
  });

  // Add token to requests manually with better error handling
  const addTokenToRequest = async (config: any = {}) => {
    try {
      console.log('🔑 Getting JWT token from Clerk...');
      const token = await getToken();
      
      if (token) {
        config.headers = config.headers || {};
        config.headers.Authorization = `Bearer ${token}`;
        console.log('✅ JWT token added to request:', token.substring(0, 50) + '...');
      } else {
        console.warn('⚠️ No JWT token available from Clerk');
      }
    } catch (error) {
      console.error('❌ Failed to get auth token:', error);
    }
    return config;
  };

  // Response interceptor to handle auth errors
  api.interceptors.response.use(
    (response) => response,
    (error) => {
      if (error.response?.status === 401) {
        console.error('Authentication failed - token may be invalid');
        // Handle auth error - Clerk will manage sign out
      }
      return Promise.reject(error);
    }
  );

  return {
    authService: {
      // Login now just verifies JWT token on backend
      login: async () => {
        const config = await addTokenToRequest({});
        return api.post('/login', {}, config);
      },
      
      // Register with JWT verification
      register: async (username: string) => {
        const config = await addTokenToRequest({});
        return api.post('/register', { username }, config);
      },
    },

    conversationService: {
      // All conversation endpoints now use JWT - no email needed
      getUserConversations: async () => {
        const config = await addTokenToRequest({});
        return api.get('/conversations', config);
      },
      
      createConversation: async (title: string) => {
        const config = await addTokenToRequest({});
        return api.post('/conversations', { title }, config);
      },
      
      deleteConversation: async (conversationId: string) => {
        const config = await addTokenToRequest({});
        return api.delete(`/conversations/${conversationId}`, config);
      },
      
      getMessages: async (conversationId: string) => {
        const config = await addTokenToRequest({});
        return api.get(`/conversations/${conversationId}/messages`, config);
      },
      
      sendMessage: async (conversationId: string, content: string) => {
        const config = await addTokenToRequest({});
        return api.post(`/conversations/${conversationId}/messages/stream`, { 
          content, 
          role: 'user' 
        }, config);
      },
    }
  };
};

// Backward compatibility exports for existing code
export const authService = {
  login: (email: string, username: string) => {
    console.warn('Using deprecated authService.login - switch to JWT-based auth');
    return axios.post('http://localhost:8001/api/login', { email, username });
  },
  register: (email: string, username: string) => {
    console.warn('Using deprecated authService.register - switch to JWT-based auth');
    return axios.post('http://localhost:8001/api/register', { email, username });
  },
};

export const conversationService = {
  getUserConversations: (email: string) => {
    console.warn('Using deprecated conversationService - switch to JWT-based auth');
    return axios.get(`http://localhost:8001/api/conversations?email=${encodeURIComponent(email)}`);
  },
  createConversation: (email: string, title: string) => {
    console.warn('Using deprecated conversationService - switch to JWT-based auth');
    return axios.post('http://localhost:8001/api/conversations', { email, title });
  },
  deleteConversation: (conversationId: string, email: string) => {
    console.warn('Using deprecated conversationService - switch to JWT-based auth');
    return axios.delete(`http://localhost:8001/api/conversations/${conversationId}?email=${encodeURIComponent(email)}`);
  },
  getMessages: (conversationId: string, email: string) => {
    console.warn('Using deprecated conversationService - switch to JWT-based auth');
    return axios.get(`http://localhost:8001/api/conversations/${conversationId}/messages?email=${encodeURIComponent(email)}`);
  },
  sendMessage: (conversationId: string, content: string, email: string) => {
    console.warn('Using deprecated conversationService - switch to JWT-based auth');
    return axios.post(`http://localhost:8001/api/conversations/${conversationId}/messages/stream`, { content, email });
  },
};
