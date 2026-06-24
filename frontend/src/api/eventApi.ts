/**
 * 事件管理 API 模块
 *
 * 封装了故事中事件的 CRUD 操作和状态管理请求。
 * 事件状态流转：pending → active → resolved / abandoned
 */

import api from './index';

/** 故事事件的接口定义，对应后端 Event 模型 */
export interface StoryEvent {
  id: string;                    // 事件唯一标识
  story_id: string;              // 所属故事 ID
  name: string;                  // 事件名称
  description: string | null;     // 事件描述
  event_type: string;             // 事件类型分类
  status: 'pending' | 'active' | 'resolved' | 'abandoned';  // 事件生命周期状态
  trigger_time: string | null;    // 计划触发时间（自由文本描述）
  trigger_total_days: number | null;  // 计划触发总天数（与日历对齐的精确触发点）
  created_at: string;             // 创建时间
  updated_at: string;             // 最后更新时间
}

/** 事件列表响应接口 */
export interface EventListResponse {
  items: StoryEvent[];  // 事件列表
  total: number;         // 事件总数
}

/** 创建事件时的请求体接口 */
export interface CreateEventPayload {
  name: string;               // 事件名称（必填）
  description?: string;       // 事件描述（可选）
  event_type?: string;        // 事件类型（可选）
  trigger_time?: string;      // 触发时间（可选）
}

/** 事件 API 方法集合 */
export const eventApi = {
  /**
   * 获取事件列表，支持按状态筛选
   * @param storyId 故事 ID
   * @param status 按状态筛选（pending/active/resolved/abandoned），可选
   */
  list: (storyId: string, status?: string) =>
    api.get<EventListResponse>(`/stories/${storyId}/events`, {
      params: status ? { status } : undefined,
    }).then((r) => r.data),

  /**
   * 获取单个事件的详细信息
   * @param storyId 故事 ID
   * @param eventId 事件 ID
   */
  get: (storyId: string, eventId: string) =>
    api.get<StoryEvent>(`/stories/${storyId}/events/${eventId}`).then((r) => r.data),

  /**
   * 创建新事件
   * @param storyId 故事 ID
   * @param data 事件创建数据
   */
  create: (storyId: string, data: CreateEventPayload) =>
    api.post<StoryEvent>(`/stories/${storyId}/events`, data).then((r) => r.data),

  /**
   * 更新事件信息（部分更新）
   * @param storyId 故事 ID
   * @param eventId 事件 ID
   * @param data 需要更新的字段
   */
  update: (storyId: string, eventId: string, data: Partial<StoryEvent>) =>
    api.put<StoryEvent>(`/stories/${storyId}/events/${eventId}`, data).then((r) => r.data),

  /**
   * 删除事件
   * @param storyId 故事 ID
   * @param eventId 事件 ID
   */
  delete: (storyId: string, eventId: string) =>
    api.delete(`/stories/${storyId}/events/${eventId}`).then((r) => r.data),

  /**
   * 更新事件状态（状态机流转）
   * @param storyId 故事 ID
   * @param eventId 事件 ID
   * @param status 目标状态（pending/active/resolved/abandoned）
   */
  updateStatus: (storyId: string, eventId: string, status: string) =>
    api.put<StoryEvent>(`/stories/${storyId}/events/${eventId}/status`, { status }).then((r) => r.data),
};
