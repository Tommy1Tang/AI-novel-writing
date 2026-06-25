/**
 * ============================================================
 *  章节状态管理 Store (Zustand)
 * ============================================================
 *
 * 【学习目标】
 * 本文件演示了"列表 + 当前项"模式的经典实现：
 * 1. 管理章节列表（用于章节选择器/时间线展示）
 * 2. 管理当前编辑的章节（用于章节编辑器）
 * 3. 错误状态管理（error 字段与错误提示）
 * 4. 使用 get() 读取当前状态进行列表操作
 *
 * 【数据流】
 *   章节列表页 / 章节编辑器
 *     │  fetchChapters(storyId) / fetchChapter(storyId, chapterId)
 *     ▼
 *   ChapterStore（本文件）
 *     │  set({ loading: true })
 *     │  chapterApi.list() / chapterApi.get()
 *     │  set({ chapters: [...], loading: false })
 *     ▼
 *   api/chapterApi.ts
 *     │  GET /api/stories/:storyId/chapters/
 *     │  GET /api/stories/:storyId/chapters/:chapterId
 *     ▼
 *   后端 FastAPI → 故事数据库 (story.db)
 *
 * 【与 API 层的协作】
 * - chapterApi.list() 返回 Chapter[]（直接是数组，无需兼容处理）
 * - 错误信息来自后端响应的 error.response.data.detail
 */

import { create } from 'zustand';
import { chapterApi, type Chapter, type ChapterUpdate } from '../api/chapterApi';

/**
 * ChapterStore 接口定义
 */
interface ChapterStore {
  /** 章节列表（按章节号排列，用于章节选择器） */
  chapters: Chapter[];
  /** 当前编辑中的章节（章节编辑器绑定的数据源） */
  currentChapter: Chapter | null;
  /** 加载状态（控制全局 loading 展示） */
  loading: boolean;
  /** 错误信息（来自后端校验或网络异常，用于 Message 提示） */
  error: string | null;

  /** 获取某个故事下的所有章节 ⇒ GET /api/stories/:id/chapters/ */
  fetchChapters: (storyId: string) => Promise<void>;
  /** 获取单个章节详情 ⇒ GET /api/stories/:id/chapters/:chapterId */
  fetchChapter: (storyId: string, chapterId: string) => Promise<void>;
  /** 更新章节（标题/内容/摘要/状态）⇒ PUT 请求 */
  updateChapter: (
    storyId: string,
    chapterId: string,
    data: ChapterUpdate
  ) => Promise<void>;
  /** 删除章节 ⇒ DELETE 请求 */
  deleteChapter: (storyId: string, chapterId: string) => Promise<void>;
  /** 清除当前选中的章节（离开编辑器时调用） */
  clearCurrent: () => void;
  /** 清除错误信息（错误提示关闭时调用） */
  clearError: () => void;
}

/**
 * ============================================================
 *  创建 ChapterStore
 * ============================================================
 *
 * ⚠️ 本 store 使用 (set, get) 两个参数：
 * - updateChapter 和 deleteChapter 需要 get() 读取当前的 chapters 列表
 * - 因为 .map() 和 .filter() 操作需要基于最新列表
 */
export const useChapterStore = create<ChapterStore>((set, get) => ({
  // ── 初始状态 ──
  chapters: [],
  currentChapter: null,
  loading: false,
  error: null,

  // ============================================================
  //  fetchChapters —— 获取章节列表
  //  请求地址：GET /api/stories/{storyId}/chapters/
  //  响应格式：Chapter[]（直接是数组，不需要 .items 提取）
  // ============================================================
  fetchChapters: async (storyId: string) => {
    set({ loading: true, error: null });
    try {
      const chapters = await chapterApi.list(storyId);
      set({ chapters, loading: false });
    } catch (error: any) {
      set({
        loading: false,
        // 从 axios 错误中提取后端返回的详细错误信息
        // error.response.data.detail 符合 FastAPI 的校验错误格式
        error: error.response?.data?.detail || '获取章节列表失败',
      });
    }
  },

  // ============================================================
  //  fetchChapter —— 获取单个章节详情
  //  请求地址：GET /api/stories/{storyId}/chapters/{chapterId}
  // ============================================================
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

  // ============================================================
  //  updateChapter —— 更新章节
  //
  //  三步操作：
  //  1. 调用 API 更新后端数据
  //  2. 用 get().chapters 获取最新列表，map 替换对应项
  //  3. 同时更新 chapters 列表和 currentChapter
  // ============================================================
  updateChapter: async (
    storyId: string,
    chapterId: string,
    data: ChapterUpdate
  ) => {
    set({ loading: true, error: null });
    try {
      const updated = await chapterApi.update(storyId, chapterId, data);
      // 在列表中替换对应章节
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

  // ============================================================
  //  deleteChapter —— 删除章节
  //  使用 filter 从列表中移除目标项，不做二次确认（由 UI 层处理）
  // ============================================================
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

  // ============================================================
  //  clearCurrent / clearError —— 清理本地状态
  //  这些方法不涉及 API 调用，只是重置本地 store 数据
  // ============================================================
  clearCurrent: () => set({ currentChapter: null }),
  clearError: () => set({ error: null }),
}));

export default useChapterStore;
