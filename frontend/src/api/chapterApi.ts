/**
 * 章节 API 封装
 *
 * 提供章节的增删改查功能：
 * - 获取章节列表
 * - 获取章节详情
 * - 更新章节
 * - 删除章节
 */

import api from './index';

/** 章节数据类型 */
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

/** 章节更新请求 */
export interface ChapterUpdate {
  title?: string;
  content?: string;
  summary?: string;
  status?: string;
}

/** 章节 API */
export const chapterApi = {
  /**
   * 获取章节列表
   *
   * @param storyId - 故事 ID
   * @returns 章节列表
   */
  async list(storyId: string): Promise<Chapter[]> {
    const response = await api.get(`/stories/${storyId}/chapters/`);
    return response.data;
  },

  /**
   * 获取章节详情
   *
   * @param storyId - 故事 ID
   * @param chapterId - 章节 ID
   * @returns 章节详情
   */
  async get(storyId: string, chapterId: string): Promise<Chapter> {
    const response = await api.get(`/stories/${storyId}/chapters/${chapterId}`);
    return response.data;
  },

  /**
   * 更新章节
   *
   * @param storyId - 故事 ID
   * @param chapterId - 章节 ID
   * @param data - 更新数据
   * @returns 更新后的章节
   */
  async update(storyId: string, chapterId: string, data: ChapterUpdate): Promise<Chapter> {
    const response = await api.put(`/stories/${storyId}/chapters/${chapterId}`, data);
    return response.data;
  },

  /**
   * 删除章节
   *
   * @param storyId - 故事 ID
   * @param chapterId - 章节 ID
   * @returns 删除结果
   */
  async delete(storyId: string, chapterId: string): Promise<{ message: string; id: string }> {
    const response = await api.delete(`/stories/${storyId}/chapters/${chapterId}`);
    return response.data;
  },
};

export default chapterApi;
