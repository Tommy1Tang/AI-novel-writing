/**
 * ============================================================
 *  任务管理 API 模块
 * ============================================================
 *
 * 【学习目标】
 * 本文件演示了"状态机实体"的标准 API 封装模式：
 * 1. 五种任务状态：locked → ready → active → completed / failed
 * 2. 条件参数处理：status 为 'all' 时不传参
 * 3. 专门的 updateStatus 接口（区别于通用 update）
 *
 * 【API 端点对照表】
 *   GET    /api/stories/:id/quests                → 列表（可选 ?status=）
 *   GET    /api/stories/:id/quests/:questId       → 详情
 *   POST   /api/stories/:id/quests                → 创建
 *   PUT    /api/stories/:id/quests/:questId       → 更新
 *   DELETE /api/stories/:id/quests/:questId       → 删除
 *   PUT    /api/stories/:id/quests/:questId/status → 更新状态
 *
 * 【任务状态机】
 *   locked（锁定）→ ready（就绪）→ active（进行中）→ completed（完成）
 *                                                     → failed（失败）
 *
 * 【与时间系统的关联】
 *   任务可以通过 start_total_days 字段绑定到故事日历，
 *   到达指定天数时后端自动将任务从 locked 变为 ready。
 */

import api from './index';

/** 任务数据接口，对应后端 Quest 模型 */
export interface Quest {
  id: string;
  story_id: string;
  name: string;
  description: string | null;
  status: 'locked' | 'ready' | 'active' | 'completed' | 'failed';
  priority: string | null;
  start_time: string | null;
  start_total_days: number | null;
  deadline: string | null;
  reward: string | null;
  created_at: string;
  updated_at: string;
}

/** 任务列表响应接口 */
export interface QuestListResponse {
  items: Quest[];
  total: number;
}

/** 创建任务的请求体 */
export interface CreateQuestPayload {
  name: string;
  description?: string;
  priority?: string;
  deadline?: string;
  reward?: string;
}

/** 更新任务的请求体（部分更新） */
export interface UpdateQuestPayload {
  name?: string;
  description?: string;
  priority?: string;
  deadline?: string;
  reward?: string;
}

/**
 * 任务 API 方法集合
 *
 * 设计特点：
 * - list() 方法中，当 status='all' 时不传 params 参数
 * - create 和 update 都返回完整的 Quest 对象
 * - updateStatus 是独立的状态流转接口
 */
export const questApi = {
  /**
   * 获取任务列表
   * @param status 按状态筛选，'all' 或空字符串表示显示全部
   */
  list: (storyId: string, status?: string) => {
    const params = status && status !== 'all' ? { status } : undefined;
    return api
      .get<QuestListResponse>(`/stories/${storyId}/quests`, { params })
      .then((r) => r.data);
  },

  get: (storyId: string, questId: string) =>
    api
      .get<Quest>(`/stories/${storyId}/quests/${questId}`)
      .then((r) => r.data),

  create: (storyId: string, data: CreateQuestPayload) =>
    api
      .post<Quest>(`/stories/${storyId}/quests`, data)
      .then((r) => r.data),

  update: (storyId: string, questId: string, data: UpdateQuestPayload) =>
    api
      .put<Quest>(`/stories/${storyId}/quests/${questId}`, data)
      .then((r) => r.data),

  delete: (storyId: string, questId: string) =>
    api
      .delete(`/stories/${storyId}/quests/${questId}`)
      .then((r) => r.data),

  /**
   * 更新任务状态（状态机流转）
   *
   * @param status 目标状态：locked | ready | active | completed | failed
   * @returns 更新后的完整 Quest 对象
   */
  updateStatus: (storyId: string, questId: string, status: Quest['status']) =>
    api
      .put<Quest>(
        `/stories/${storyId}/quests/${questId}/status`,
        { status }
      )
      .then((r) => r.data),
};
