/**
 * 任务管理 API 模块
 *
 * 封装了故事中任务的 CRUD 操作和状态管理请求。
 * 任务状态流转：locked → ready → active → completed / failed
 */

import api from './index';

/** 任务数据接口，对应后端 Quest 模型 */
export interface Quest {
  id: string;                    // 任务唯一标识
  story_id: string;              // 所属故事 ID
  name: string;                  // 任务名称
  description: string | null;    // 任务描述
  status: 'locked' | 'ready' | 'active' | 'completed' | 'failed';  // 任务状态
  priority: string | null;       // 优先级（如 high/medium/low）
  start_time: string | null;     // 开始时间（自由文本描述）
  start_total_days: number | null;  // 开始总天数（到达后自动 locked→ready）
  deadline: string | null;       // 截止时间
  reward: string | null;         // 完成任务后的奖励描述
  created_at: string;             // 创建时间
  updated_at: string;             // 最后更新时间
}

/** 任务列表响应接口 */
export interface QuestListResponse {
  items: Quest[];  // 任务列表
  total: number;    // 任务总数
}

/** 创建任务时的请求体 */
export interface CreateQuestPayload {
  name: string;              // 任务名称（必填）
  description?: string;      // 任务描述（可选）
  priority?: string;         // 优先级（可选）
  deadline?: string;         // 截止时间（可选）
  reward?: string;           // 奖励描述（可选）
}

/** 更新任务时的请求体（所有字段可选，部分更新） */
export interface UpdateQuestPayload {
  name?: string;
  description?: string;
  priority?: string;
  deadline?: string;
  reward?: string;
}

/** 任务 API 方法集合 */
export const questApi = {
  /**
   * 获取任务列表，支持按状态筛选
   * @param storyId 故事 ID
   * @param status 按状态筛选，传 'all' 或空则不筛选
   */
  list: (storyId: string, status?: string) => {
    const params = status && status !== 'all' ? { status } : undefined;
    return api.get<QuestListResponse>(`/stories/${storyId}/quests`, { params }).then(r => r.data);
  },

  /**
   * 获取单个任务的详细信息
   * @param storyId 故事 ID
   * @param questId 任务 ID
   */
  get: (storyId: string, questId: string) =>
    api.get<Quest>(`/stories/${storyId}/quests/${questId}`).then(r => r.data),

  /**
   * 创建新任务
   * @param storyId 故事 ID
   * @param data 任务创建数据
   */
  create: (storyId: string, data: CreateQuestPayload) =>
    api.post<Quest>(`/stories/${storyId}/quests`, data).then(r => r.data),

  /**
   * 更新任务信息（部分更新）
   * @param storyId 故事 ID
   * @param questId 任务 ID
   * @param data 需要更新的字段
   */
  update: (storyId: string, questId: string, data: UpdateQuestPayload) =>
    api.put<Quest>(`/stories/${storyId}/quests/${questId}`, data).then(r => r.data),

  /**
   * 删除任务
   * @param storyId 故事 ID
   * @param questId 任务 ID
   */
  delete: (storyId: string, questId: string) =>
    api.delete(`/stories/${storyId}/quests/${questId}`).then(r => r.data),

  /**
   * 更新任务状态（状态机流转）
   * @param storyId 故事 ID
   * @param questId 任务 ID
   * @param status 目标状态（locked/ready/active/completed/failed）
   */
  updateStatus: (storyId: string, questId: string, status: Quest['status']) =>
    api.put<Quest>(`/stories/${storyId}/quests/${questId}/status`, { status }).then(r => r.data),
};
