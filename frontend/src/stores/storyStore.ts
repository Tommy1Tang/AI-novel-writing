/**
 * 故事状态管理 Store
 *
 * 使用 Zustand 管理故事相关的全局状态。
 * Zustand 是一个轻量级的状态管理库，无需 Provider 包裹。
 *
 * 状态：
 * - stories: 故事列表
 * - currentStory: 当前查看的故事
 * - loading: 加载状态
 *
 * 操作：
 * - fetchStories: 获取故事列表
 * - fetchStory: 获取故事详情
 * - createStory: 创建故事
 * - deleteStory: 删除故事
 * - clearCurrentStory: 清除当前故事
 */

import { create } from 'zustand';
import { storyApi, type Story } from '../api';

/**
 * StoryStore 接口定义
 */
interface StoryStore {
  stories: Story[];           // 故事列表
  currentStory: Story | null; // 当前查看的故事
  loading: boolean;           // 全局加载状态

  fetchStories: () => Promise<void>;                              // 获取故事列表
  fetchStory: (id: string) => Promise<void>;                     // 获取故事详情
  createStory: (name: string, description?: string) => Promise<Story>;  // 创建故事
  updateStory: (id: string, data: Partial<Story>) => Promise<void>;  // 更新故事
  deleteStory: (id: string) => Promise<void>;                    // 删除故事
  clearCurrentStory: () => void;                                 // 清除当前故事
}

/**
 * 故事状态 Store
 *
 * 使用 create 创建 Zustand store，提供状态和操作方法。
 */
export const useStoryStore = create<StoryStore>((set) => ({
  // 初始状态
  stories: [],
  currentStory: null,
  loading: false,

  /**
   * 获取故事列表
   *
   * 从 API 获取所有故事并更新状态。
   * loading 状态会在请求前后自动切换。
   */
  fetchStories: async () => {
    set({ loading: true });
    try {
      const data = await storyApi.list();
      set({ stories: data.items, loading: false });
    } catch (error) {
      set({ loading: false });
      throw error;
    }
  },

  /**
   * 获取故事详情
   *
   * @param id - 故事 ID
   */
  fetchStory: async (id: string) => {
    set({ loading: true });
    try {
      const story = await storyApi.get(id);
      set({ currentStory: story, loading: false });
    } catch (error) {
      set({ loading: false });
      throw error;
    }
  },

  /**
   * 创建故事
   *
   * 创建成功后会自动将新故事添加到列表中。
   *
   * @param name - 故事名称
   * @param description - 故事简介（可选）
   * @returns 创建的故事对象
   */
  createStory: async (name: string, description?: string) => {
    const story = await storyApi.create({ name, description });
    set((state) => ({ stories: [...state.stories, story] }));
    return story;
  },

  /**
   * 更新故事
   *
   * @param id - 故事 ID
   * @param data - 要更新的字段
   */
  updateStory: async (id: string, data: Partial<Story>) => {
    const updated = await storyApi.update(id, data);
    set((state) => ({
      currentStory: state.currentStory?.id === id ? { ...state.currentStory, ...updated } : state.currentStory,
      stories: state.stories.map((s) => (s.id === id ? { ...s, ...updated } : s)),
    }));
  },

  /**
   * 删除故事
   *
   * 删除成功后会从列表中移除该故事。
   * 如果删除的是当前查看的故事，会同时清除 currentStory。
   *
   * @param id - 故事 ID
   */
  deleteStory: async (id: string) => {
    await storyApi.delete(id);
    set((state) => ({
      stories: state.stories.filter((s) => s.id !== id),
      currentStory: state.currentStory?.id === id ? null : state.currentStory,
    }));
  },

  /**
   * 清除当前故事
   *
   * 在离开故事详情页面时调用，避免残留数据。
   */
  clearCurrentStory: () => {
    set({ currentStory: null });
  },
}));
