/**
 * 事件状态管理 Store
 *
 * 使用 Zustand 管理事件（Event）相关的全局状态。
 * 事件是故事中发生的重要情节节点，
 * 支持状态流转：pending → active → resolved / abandoned。
 */

import { create } from 'zustand';
import { eventApi, type StoryEvent, type CreateEventPayload } from '../api/eventApi';

interface EventStore {
  events: StoryEvent[];
  currentEvent: StoryEvent | null;
  loading: boolean;
  statusFilter: string | null;
  fetchEvents: (storyId: string, status?: string) => Promise<void>;
  fetchEvent: (storyId: string, eventId: string) => Promise<void>;
  createEvent: (storyId: string, data: CreateEventPayload) => Promise<StoryEvent>;
  updateEvent: (storyId: string, eventId: string, data: Partial<StoryEvent>) => Promise<void>;
  deleteEvent: (storyId: string, eventId: string) => Promise<void>;
  updateEventStatus: (storyId: string, eventId: string, status: string) => Promise<void>;
  setStatusFilter: (status: string | null) => void;
}

export const useEventStore = create<EventStore>((set, get) => ({
  events: [],
  currentEvent: null,
  loading: false,
  statusFilter: null,

  fetchEvents: async (storyId: string, status?: string) => {
    set({ loading: true });
    try {
      const data = await eventApi.list(storyId, status);
      // 后端返回原始数组，直接赋值
      set({ events: Array.isArray(data) ? data : data.items, loading: false });
    } catch (error) {
      set({ loading: false });
      throw error;
    }
  },

  fetchEvent: async (storyId: string, eventId: string) => {
    set({ loading: true });
    try {
      const event = await eventApi.get(storyId, eventId);
      set({ currentEvent: event, loading: false });
    } catch (error) {
      set({ loading: false });
      throw error;
    }
  },

  createEvent: async (storyId: string, data: CreateEventPayload) => {
    const event = await eventApi.create(storyId, data);
    set((state) => ({ events: [...state.events, event] }));
    return event;
  },

  updateEvent: async (storyId: string, eventId: string, data: Partial<StoryEvent>) => {
    const updated = await eventApi.update(storyId, eventId, data);
    set((state) => ({
      events: state.events.map((e) => (e.id === eventId ? updated : e)),
      currentEvent: state.currentEvent?.id === eventId ? updated : state.currentEvent,
    }));
  },

  deleteEvent: async (storyId: string, eventId: string) => {
    await eventApi.delete(storyId, eventId);
    set((state) => ({
      events: state.events.filter((e) => e.id !== eventId),
      currentEvent: state.currentEvent?.id === eventId ? null : state.currentEvent,
    }));
  },

  updateEventStatus: async (storyId: string, eventId: string, status: string) => {
    const updated = await eventApi.updateStatus(storyId, eventId, status);
    set((state) => ({
      events: state.events.map((e) => (e.id === eventId ? updated : e)),
      currentEvent: state.currentEvent?.id === eventId ? updated : state.currentEvent,
    }));
  },

  setStatusFilter: (status: string | null) => {
    set({ statusFilter: status });
  },
}));
