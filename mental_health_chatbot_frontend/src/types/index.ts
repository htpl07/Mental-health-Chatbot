export interface User {
  user_id: number;
  username: string;
  email?: string;
}

export interface ChatMessage {
  id: string;
  text: string;
  isUser: boolean;
  timestamp: Date;
  emotions?: string[];
  distortions?: string[];
  suggestions?: string[];
  session_id?: string;
}

export interface ChatHistory {
  id: number;
  user_id: number;
  user_input: string;
  bot_response: string;
  emotions: string[];
  cognitive_distortions: string[];
  suggestions: string[];
  timestamp: string;
  session_id?: string | null;
}

export interface EmotionTrends {
  emotions: { [emotion: string]: number };
  total_interactions: number;
}

export interface WeeklyTrends {
  current_week: EmotionTrends;
  previous_week: EmotionTrends;
  insights: string[];
}

export interface LoginCredentials {
  username: string;
  password: string;
}

export interface SignupCredentials {
  username: string;
  email: string;
  password: string;
}

export interface TrendsData {
  window_days: number;
  current_period_counts: { [key: string]: number };
  previous_period_counts: { [key: string]: number };
  summary: string;
}