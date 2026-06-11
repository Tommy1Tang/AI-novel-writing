import api from './index';

export interface StoryEvent {
  id: string;
  story_id: string;
  name: string;
  description: string | null;
  event_type: string;
  status: 'pending' | 'active' | 'resolved' | 'abandoned';
  trigger_time: string | null;
  created_at: string;
  updated_at: string;
}

export interface EventListResponse {
  items: StoryEvent[];
  total: number;
}

export interface CreateEventPayload {
  name: string;
  description?: string;
  event_type?: string;
  trigger_time?: string;
}

export const eventApi = {
  list: (storyId: string, status?: string) =>
    api.get<EventListResponse>(`/stories/${storyId}/events`, {
      params: status ? { status } : undefined,
    }).then((r) => r.data),

  get: (storyId: string, eventId: string) =>
    api.get<StoryEvent>(`/stories/${storyId}/events/${eventId}`).then((r) => r.data),

  create: (storyId: string, data: CreateEventPayload) =>
    api.post<StoryEvent>(`/stories/${storyId}/events`, data).then((r) => r.data),

  update: (storyId: string, eventId: string, data: Partial<StoryEvent>) =>
    api.put<StoryEvent>(`/stories/${storyId}/events/${eventId}`, data).then((r) => r.data),

  delete: (storyId: string, eventId: string) =>
    api.delete(`/stories/${storyId}/events/${eventId}`).then((r) => r.data),

  updateStatus: (storyId: string, eventId: string, status: string) =>
    api.put<StoryEvent>(`/stories/${storyId}/events/${eventId}/status`, { status }).then((r) => r.data),
};
