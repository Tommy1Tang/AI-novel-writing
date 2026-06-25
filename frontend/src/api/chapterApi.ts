/**
 * ============================================================
 *  章节 API 模块
 * ============================================================
 *
 * 【学习目标】
 * 本文件演示了最简 API 模块的写法：
 * 1. async/await 风格（区别于 .then() 链式调用）
 * 2. 直接返回 Axios response.data（无需额外处理）
 * 3. 类型定义 + CRUD 四个方法的完整结构
 *
 * 【API 端点对照表】
 *   GET    /api/stories/:id/chapters/                → 获取章节列表
 *   GET    /api/stories/:id/chapters/:chapterId      → 获取章节详情
 *   PUT    /api/stories/:id/chapters/:chapterId      → 更新章节
 *   DELETE /api/stories/:id/chapters/:chapterId      → 删除章节
 *
 * 【数据流】
 *   ChapterStore → chapterApi.method() → api (Axios) → Backend
 *
 * 【与 Store 的协作模式】
 *   本模块使用 async/await 风格，和 .then() 风格功能相同，
 *   只是写法不同。Store 中两种风格都可以使用。
 */

import api from './index';

/** 章节数据类型（对应后端 Chapter 模型） */
export interface Chapter {
  id: string;
  story_id: string;
  chapter_number: number;
  title: string | null;
  content: string | null;
  summary: string | null;
  status: string;
  word_count: number;
  created_at: string;
  updated_at: string;
}

/** 章节更新请求体（所有字段可选，支持部分更新） */
export interface ChapterUpdate {
  title?: string;
  content?: string;
  summary?: string;
  status?: string;
}

/**
 * 章节 API 方法集合
 *
 * 注意这里用了 async/await 风格（区别于 characterApi 的 .then 链式风格），
 * 两种风格完全等价。async/await 的优点是错误处理更直观（try-catch），
 * .then() 链式风格在某些场景下更简洁。
 */
export const chapterApi = {
  /**
   * 获取章节列表
   * GET /api/stories/{storyId}/chapters/
   *
   * @param storyId 故事 ID
   * @returns Chapter[] 数组（直接返回数组，不需要 .items 提取）
   */
  async list(storyId: string): Promise<Chapter[]> {
    const response = await api.get(`/stories/${storyId}/chapters/`);
    return response.data;
  },

  /**
   * 获取章节详情
   * GET /api/stories/{storyId}/chapters/{chapterId}
   */
  async get(storyId: string, chapterId: string): Promise<Chapter> {
    const response = await api.get(
      `/stories/${storyId}/chapters/${chapterId}`
    );
    return response.data;
  },

  /**
   * 更新章节（部分更新）
   * PUT /api/stories/{storyId}/chapters/{chapterId}
   *
   * @param data 要更新的字段（title/content/summary/status）
   */
  async update(
    storyId: string,
    chapterId: string,
    data: ChapterUpdate
  ): Promise<Chapter> {
    const response = await api.put(
      `/stories/${storyId}/chapters/${chapterId}`,
      data
    );
    return response.data;
  },

  /**
   * 删除章节
   * DELETE /api/stories/{storyId}/chapters/{chapterId}
   *
   * @returns { message: string, id: string } 删除确认信息
   */
  async delete(
    storyId: string,
    chapterId: string
  ): Promise<{ message: string; id: string }> {
    const response = await api.delete(
      `/stories/${storyId}/chapters/${chapterId}`
    );
    return response.data;
  },
};

export default chapterApi;
