import axios from 'axios';

const api = axios.create({
  baseURL: '/api',
  headers: { 'Content-Type': 'application/json' },
});

export interface Story {
  id: string;
  name: string;
  description: string | null;
  status: string;
  created_at: string;
  updated_at: string;
  chapter_count: number;
  character_count: number;
  location_count: number;
}

export interface StoryListResponse {
  items: Story[];
  total: number;
}

export const storyApi = {
  list: () => api.get<StoryListResponse>('/stories/').then(r => r.data),
  get: (id: string) => api.get<Story>(`/stories/${id}`).then(r => r.data),
  create: (data: { name: string; description?: string }) =>
    api.post<Story>('/stories/', data).then(r => r.data),
  update: (id: string, data: Partial<Story>) =>
    api.put<Story>(`/stories/${id}`, data).then(r => r.data),
  delete: (id: string) =>
    api.delete(`/stories/${id}`).then(r => r.data),
};

export const settingsApi = {
  getApiSettings: () => api.get('/settings/api').then(r => r.data),
  updateApiSettings: (data: Record<string, string>) =>
    api.put('/settings/api', data).then(r => r.data),
  testApiConnection: () => api.post('/settings/api/test').then(r => r.data),
  getPromptSettings: () => api.get('/settings/prompt').then(r => r.data),
  updatePromptSettings: (data: Record<string, string>) =>
    api.put('/settings/prompt', data).then(r => r.data),
  getGenerationParams: () => api.get('/settings/params').then(r => r.data),
  updateGenerationParams: (data: Record<string, number>) =>
    api.put('/settings/params', data).then(r => r.data),
};

export default api;
