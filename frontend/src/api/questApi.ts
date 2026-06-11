import api from './index';

export interface Quest {
  id: string;
  story_id: string;
  name: string;
  description: string | null;
  status: 'locked' | 'ready' | 'active' | 'completed' | 'failed';
  priority: string | null;
  deadline: string | null;
  reward: string | null;
  created_at: string;
  updated_at: string;
}

export interface QuestListResponse {
  items: Quest[];
  total: number;
}

export interface CreateQuestPayload {
  name: string;
  description?: string;
  priority?: string;
  deadline?: string;
  reward?: string;
}

export interface UpdateQuestPayload {
  name?: string;
  description?: string;
  priority?: string;
  deadline?: string;
  reward?: string;
}

export const questApi = {
  list: (storyId: string, status?: string) => {
    const params = status && status !== 'all' ? { status } : undefined;
    return api.get<QuestListResponse>(`/stories/${storyId}/quests`, { params }).then(r => r.data);
  },

  get: (storyId: string, questId: string) =>
    api.get<Quest>(`/stories/${storyId}/quests/${questId}`).then(r => r.data),

  create: (storyId: string, data: CreateQuestPayload) =>
    api.post<Quest>(`/stories/${storyId}/quests`, data).then(r => r.data),

  update: (storyId: string, questId: string, data: UpdateQuestPayload) =>
    api.put<Quest>(`/stories/${storyId}/quests/${questId}`, data).then(r => r.data),

  delete: (storyId: string, questId: string) =>
    api.delete(`/stories/${storyId}/quests/${questId}`).then(r => r.data),

  updateStatus: (storyId: string, questId: string, status: Quest['status']) =>
    api.put<Quest>(`/stories/${storyId}/quests/${questId}/status`, { status }).then(r => r.data),
};
