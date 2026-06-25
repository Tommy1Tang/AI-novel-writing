/**
 * ============================================================
 *  事件管理 API 模块
 * ============================================================
 *
 * 【学习目标】
 * 本文件演示了"状态机"模式实体的 API 封装：
 * 1. 事件状态流转：pending → active → resolved / abandoned
 * 2. 条件筛选参数：status 参数透传给后端查询
 * 3. 专门的状态更新接口：updateStatus（区别于通用的 update）
 *
 * 【API 端点对照表】
 *   GET    /api/stories/:id/events              → 获取事件列表（可选 ?status=）
 *   GET    /api/stories/:id/events/:eventId     → 获取事件详情
 *   POST   /api/stories/:id/events              → 创建事件
 *   PUT    /api/stories/:id/events/:eventId     → 更新事件
 *   DELETE /api/stories/:id/events/:eventId     → 删除事件
 *   PUT    /api/stories/:id/events/:eventId/status → 更新事件状态
 *
 * 【事件状态机】
 *   pending（待触发）→ active（进行中）→ resolved（已解决）
 *                                        → abandoned（已放弃）
 *
 * 【与时间系统的关系】
 *   事件的 trigger_total_days 字段关联到故事日历，
 *   当时间推进到指定天数时，后端自动将事件从 pending 转为 active。
 */

import api from './index';

/** 故事事件接口，对应后端 Event 模型 */
export interface StoryEvent {
  id: string;
  story_id: string;
  name: string;
  description: string | null;
  event_type: string;
  status: 'pending' | 'active' | 'resolved' | 'abandoned';
  trigger_time: string | null;
  trigger_total_days: number | null;
  created_at: string;
  updated_at: string;
}

/** 事件列表响应接口 */
export interface EventListResponse {
  items: StoryEvent[];
  total: number;
}

/** 创建事件的请求体 */
export interface CreateEventPayload {
  name: string;
  description?: string;
  event_type?: string;
  trigger_time?: string;
}

/**
 * 事件 API 方法集合
 *
 * 链式调用风格：api.get<T>(url).then(r => r.data)
 * T 是泛型参数，约束 axios 响应数据的类型。
 * r => r.data 从 Axios 响应对象中解出 JSON 体。
 */
export const eventApi = {
  /**
   * 获取事件列表
   * @param status 可选，按状态筛选（pending/active/resolved/abandoned）
   */
  list: (storyId: string, status?: string) =>
    api
      .get<EventListResponse>(`/stories/${storyId}/events`, {
        params: status ? { status } : undefined,
      })
      .then((r) => r.data),

  get: (storyId: string, eventId: string) =>
    api
      .get<StoryEvent>(`/stories/${storyId}/events/${eventId}`)
      .then((r) => r.data),

  create: (storyId: string, data: CreateEventPayload) =>
    api
      .post<StoryEvent>(`/stories/${storyId}/events`, data)
      .then((r) => r.data),

  update: (storyId: string, eventId: string, data: Partial<StoryEvent>) =>
    api
      .put<StoryEvent>(`/stories/${storyId}/events/${eventId}`, data)
      .then((r) => r.data),

  delete: (storyId: string, eventId: string) =>
    api.delete(`/stories/${storyId}/events/${eventId}`).then((r) => r.data),

  /**
   * 更新事件状态（状态机流转）
   *
   * 专门的状态更新接口，和通用的 update 方法不同，
   * 这个接口只修改 status 字段，由后端校验状态转换是否合法。
   *
   * @param status 目标状态：pending | active | resolved | abandoned
   */
  updateStatus: (storyId: string, eventId: string, status: string) =>
    api
      .put<StoryEvent>(
        `/stories/${storyId}/events/${eventId}/status`,
        { status }
      )
      .then((r) => r.data),
};
