import axios from 'axios';
import { LoginCredentials, SignupCredentials, ChatHistory, EmotionTrends, WeeklyTrends } from '../types';

const API_BASE_URL = 'http://127.0.0.1:8000';

const api = axios.create({
  baseURL: API_BASE_URL,
  headers: {
    'Content-Type': 'application/json',
  },
});

// Request interceptor to add auth token if available
api.interceptors.request.use((config) => {
  const token = localStorage.getItem('authToken');
  if (token) {
    config.headers.Authorization = `Bearer ${token}`;
  }
  return config;
});

export const authAPI = {
  login: async (credentials: LoginCredentials) => {
    const response = await api.post('/login', credentials);
    return response.data;
  },

  signup: async (credentials: SignupCredentials) => {
    const response = await api.post('/signup', credentials);
    return response.data;
  },
};

export const chatAPI = {
  predict: async (user_id: number, text: string, session_id?: string) => {
    const response = await api.post('/predict', {
      user_id,
      text,
      session_id: session_id || '',
    });
    return response.data;
  },

  // speechPredict: async (user_id: number, text: string, session_id?: string) => {
  //   const response = await api.post('/speech_predict', {
  //     user_id,
  //     text,
  //     session_id: session_id || '',
  //   });
  //   return response.data;
  // },
};

export const historyAPI = {
  getHistory: async (user_id: number): Promise<ChatHistory[]> => {
    const response = await api.get(`/history?user_id=${user_id}`);
    return response.data;
  },
};

export const trendsAPI = {
  getTrends: async (user_id: number, days: number = 7): Promise<any> => {
    const response = await api.get(`/trends?user_id=${user_id}&days=${days}`);
    return response.data;
  },
};

export default api;