/**
 * 任务状态管理 Store
 *
 * 使用 Zustand 管理任务（Quest）相关的全局状态。
 * 任务是故事中的目标或挑战，
 * 支持状态流转：locked → ready → active → completed / failed。
 * 支持按状态筛选。
 */

import { create } from 'zustand';
import { questApi, type Quest, type CreateQuestPayload, type UpdateQuestPayload } from '../api/questApi';

interface QuestStore {
  quests: Quest[];
  loading: boolean;
  statusFilter: string;
  fetchQuests: (storyId: string, status?: string) => Promise<void>;
  createQuest: (storyId: string, data: CreateQuestPayload) => Promise<Quest>;
  updateQuest: (storyId: string, questId: string, data: UpdateQuestPayload) => Promise<Quest>;
  deleteQuest: (storyId: string, questId: string) => Promise<void>;
  updateStatus: (storyId: string, questId: string, status: Quest['status']) => Promise<Quest>;
  setStatusFilter: (filter: string) => void;
}

export const useQuestStore = create<QuestStore>((set) => ({
  quests: [],
  loading: false,
  statusFilter: 'all',

  fetchQuests: async (storyId: string, status?: string) => {
    set({ loading: true });
    try {
      const data = await questApi.list(storyId, status);
      // 后端返回原始数组，直接赋值
      set({ quests: Array.isArray(data) ? data : data.items, loading: false });
    } catch (error) {
      set({ loading: false });
      throw error;
    }
  },

  createQuest: async (storyId: string, data: CreateQuestPayload) => {
    const quest = await questApi.create(storyId, data);
    set((state) => ({ quests: [...state.quests, quest] }));
    return quest;
  },

  updateQuest: async (storyId: string, questId: string, data: UpdateQuestPayload) => {
    const quest = await questApi.update(storyId, questId, data);
    set((state) => ({
      quests: state.quests.map((q) => (q.id === questId ? quest : q)),
    }));
    return quest;
  },

  deleteQuest: async (storyId: string, questId: string) => {
    await questApi.delete(storyId, questId);
    set((state) => ({
      quests: state.quests.filter((q) => q.id !== questId),
    }));
  },

  updateStatus: async (storyId: string, questId: string, status: Quest['status']) => {
    const quest = await questApi.updateStatus(storyId, questId, status);
    set((state) => ({
      quests: state.quests.map((q) => (q.id === questId ? quest : q)),
    }));
    return quest;
  },

  setStatusFilter: (filter: string) => set({ statusFilter: filter }),
}));
