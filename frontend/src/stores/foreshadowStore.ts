/**
 * 伏笔状态管理 Store
 *
 * 使用 Zustand 管理伏笔（Foreshadow）相关的全局状态。
 * 伏笔是故事中埋下的线索或暗示，可在后续章节中激活回收，
 * 支持状态流转：pending → ready → activated。
 * 页面标题使用 storyName 缓存展示。
 */

import { create } from 'zustand';
import {
  foreshadowApi,
  type Foreshadow,
  type ForeshadowStatus,
  type ForeshadowCreatePayload,
  type ForeshadowUpdatePayload,
} from '../api/foreshadowApi';

interface ForeshadowStore {
  // ── 列表状态 ──
  foreshadows: Foreshadow[];
  loading: boolean;
  total: number;

  // ── 当前筛选 ──
  filterStatus: ForeshadowStatus | undefined;

  // ── 故事名称（用于页面抬头） ──
  storyName: string;

  // ── Actions ──
  fetchStoryName: (storyId: string) => Promise<void>;
  fetchForeshadows: (storyId: string, status?: ForeshadowStatus) => Promise<void>;
  createForeshadow: (storyId: string, data: ForeshadowCreatePayload) => Promise<Foreshadow>;
  updateForeshadow: (storyId: string, foreshadowId: string, data: ForeshadowUpdatePayload) => Promise<void>;
  deleteForeshadow: (storyId: string, foreshadowId: string) => Promise<void>;
  activateForeshadow: (storyId: string, foreshadowId: string, chapterActivated?: string) => Promise<void>;
  setFilterStatus: (status: ForeshadowStatus | undefined) => void;
  clearCurrent: () => void;
}

export const useForeshadowStore = create<ForeshadowStore>((set) => ({
  foreshadows: [],
  loading: false,
  total: 0,
  filterStatus: undefined,
  storyName: '',

  fetchStoryName: async (storyId: string) => {
    try {
      const { storyApi } = await import('../api');
      const story = await storyApi.get(storyId);
      set({ storyName: story.name });
    } catch {
      set({ storyName: '未知故事' });
    }
  },

  fetchForeshadows: async (storyId: string, status?: ForeshadowStatus) => {
    set({ loading: true });
    try {
      const data = await foreshadowApi.list(storyId, status);
      // 后端返回原始数组，直接赋值
      if (Array.isArray(data)) {
        set({ foreshadows: data, total: data.length, loading: false });
      } else {
        set({ foreshadows: data.items, total: data.total, loading: false });
      }
    } catch (error) {
      set({ loading: false });
      throw error;
    }
  },

  createForeshadow: async (storyId: string, data: ForeshadowCreatePayload) => {
    const foreshadow = await foreshadowApi.create(storyId, data);
    set((state) => ({
      foreshadows: [...state.foreshadows, foreshadow],
      total: state.total + 1,
    }));
    return foreshadow;
  },

  updateForeshadow: async (storyId: string, foreshadowId: string, data: ForeshadowUpdatePayload) => {
    const updated = await foreshadowApi.update(storyId, foreshadowId, data);
    set((state) => ({
      foreshadows: state.foreshadows.map((f) => (f.id === foreshadowId ? updated : f)),
    }));
  },

  deleteForeshadow: async (storyId: string, foreshadowId: string) => {
    await foreshadowApi.delete(storyId, foreshadowId);
    set((state) => ({
      foreshadows: state.foreshadows.filter((f) => f.id !== foreshadowId),
      total: state.total - 1,
    }));
  },

  activateForeshadow: async (storyId: string, foreshadowId: string, chapterActivated?: string) => {
    const updated = await foreshadowApi.activate(storyId, foreshadowId, chapterActivated);
    set((state) => ({
      foreshadows: state.foreshadows.map((f) => (f.id === foreshadowId ? updated : f)),
    }));
  },

  setFilterStatus: (status: ForeshadowStatus | undefined) => {
    set({ filterStatus: status });
  },

  clearCurrent: () => {
    set({ foreshadows: [], total: 0, filterStatus: undefined });
  },
}));
