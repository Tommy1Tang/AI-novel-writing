/**
 * 章节状态管理 Store
 *
 * 使用 Zustand 管理章节列表和当前编辑的章节。
 */

import { create } from 'zustand';
import { chapterApi, type Chapter, type ChapterUpdate } from '../api/chapterApi';

interface ChapterStore {
  /** 章节列表 */
  chapters: Chapter[];
  /** 当前编辑的章节 */
  currentChapter: Chapter | null;
  /** 加载状态 */
  loading: boolean;
  /** 错误信息 */
  error: string | null;

  /** 获取章节列表 */
  fetchChapters: (storyId: string) => Promise<void>;
  /** 获取章节详情 */
  fetchChapter: (storyId: string, chapterId: string) => Promise<void>;
  /** 更新章节 */
  updateChapter: (storyId: string, chapterId: string, data: ChapterUpdate) => Promise<void>;
  /** 删除章节 */
  deleteChapter: (storyId: string, chapterId: string) => Promise<void>;
  /** 清除当前章节 */
  clearCurrent: () => void;
  /** 清除错误 */
  clearError: () => void;
}

export const useChapterStore = create<ChapterStore>((set, get) => ({
  chapters: [],
  currentChapter: null,
  loading: false,
  error: null,

  fetchChapters: async (storyId: string) => {
    set({ loading: true, error: null });
    try {
      const chapters = await chapterApi.list(storyId);
      set({ chapters, loading: false });
    } catch (error: any) {
      set({
        loading: false,
        error: error.response?.data?.detail || '获取章节列表失败',
      });
    }
  },

  fetchChapter: async (storyId: string, chapterId: string) => {
    set({ loading: true, error: null });
    try {
      const chapter = await chapterApi.get(storyId, chapterId);
      set({ currentChapter: chapter, loading: false });
    } catch (error: any) {
      set({
        loading: false,
        error: error.response?.data?.detail || '获取章节详情失败',
      });
    }
  },

  updateChapter: async (storyId: string, chapterId: string, data: ChapterUpdate) => {
    set({ loading: true, error: null });
    try {
      const updated = await chapterApi.update(storyId, chapterId, data);
      const chapters = get().chapters.map((ch) =>
        ch.id === chapterId ? updated : ch
      );
      set({ chapters, currentChapter: updated, loading: false });
    } catch (error: any) {
      set({
        loading: false,
        error: error.response?.data?.detail || '更新章节失败',
      });
    }
  },

  deleteChapter: async (storyId: string, chapterId: string) => {
    set({ loading: true, error: null });
    try {
      await chapterApi.delete(storyId, chapterId);
      const chapters = get().chapters.filter((ch) => ch.id !== chapterId);
      set({ chapters, loading: false });
    } catch (error: any) {
      set({
        loading: false,
        error: error.response?.data?.detail || '删除章节失败',
      });
    }
  },

  clearCurrent: () => set({ currentChapter: null }),
  clearError: () => set({ error: null }),
}));

export default useChapterStore;
