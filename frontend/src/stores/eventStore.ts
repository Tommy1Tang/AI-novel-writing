/**
 * ============================================================
 *  事件状态管理 Store (Zustand)
 * ============================================================
 *
 * 【学习目标】
 * 本文件演示了"状态机流转"的状态管理：
 * 1. 事件有明确的生命周期：pending → active → resolved / abandoned
 * 2. 按状态筛选列表（statusFilter + fetchEvents 的参数）
 * 3. 精简的 store 接口（6 个操作方法，比其他 store 简单）
 *
 * 【事件状态机说明】
 *   pending（待处理）—— 事件已创建但尚未发生
 *         │
 *         ▼
 *   active（进行中） —— 事件正在发生
 *         │
 *   ┌─────┴─────┐
 *   ▼           ▼
 * resolved    abandoned
 * （已解决）  （已放弃）
 *
 * 【数据流】
 *   事件管理页面
 *     │  fetchEvents(storyId, status?) → 获取列表
 *     │  createEvent() → 创建事件
 *     │  updateEventStatus() → 推进状态机
 *     ▼
 *   EventStore（本文件）
 *     │  eventApi.list() / eventApi.create() / eventApi.updateStatus()
 *     ▼
 *   api/eventApi.ts
 *     │  GET/POST/PUT /api/stories/:id/events/
 *     ▼
 *   后端 FastAPI → SQLite（events 表）
 *
 * 【与时间系统的关联】
 *   事件可以通过 trigger_total_days 字段绑定到故事日历，
 *   当系统时间推进到指定天数时自动触发状态变更。
 */

import { create } from 'zustand';
import {
  eventApi,
  type StoryEvent,
  type CreateEventPayload,
} from '../api/eventApi';

/**
 * EventStore 接口定义
 */
interface EventStore {
  /** 事件列表（当前故事的所有事件） */
  events: StoryEvent[];
  /** 当前查看的事件详情 */
  currentEvent: StoryEvent | null;
  /** 加载状态 */
  loading: boolean;
  /** 当前筛选的状态值（null = 显示全部） */
  statusFilter: string | null;

  /** 获取事件列表（可选按状态筛选）⇒ GET /api/stories/:id/events */
  fetchEvents: (storyId: string, status?: string) => Promise<void>;
  /** 获取事件详情 ⇒ GET /api/stories/:id/events/:eventId */
  fetchEvent: (storyId: string, eventId: string) => Promise<void>;
  /** 创建新事件 ⇒ POST /api/stories/:id/events */
  createEvent: (
    storyId: string,
    data: CreateEventPayload
  ) => Promise<StoryEvent>;
  /** 更新事件信息 ⇒ PUT /api/stories/:id/events/:eventId */
  updateEvent: (
    storyId: string,
    eventId: string,
    data: Partial<StoryEvent>
  ) => Promise<void>;
  /** 删除事件 ⇒ DELETE /api/stories/:id/events/:eventId */
  deleteEvent: (storyId: string, eventId: string) => Promise<void>;
  /** 更新事件状态（状态机流转）⇒ PUT /.../events/:id/status */
  updateEventStatus: (
    storyId: string,
    eventId: string,
    status: string
  ) => Promise<void>;
  /** 设置状态筛选条件（纯本地状态，不触发 API） */
  setStatusFilter: (status: string | null) => void;
}

/**
 * ============================================================
 *  创建 EventStore
 * ============================================================
 *
 * 这是一个相对精简的 store：
 * - 没有独立的 features/relationships/memories 等子状态
 * - 事件的状态机流转通过 updateEventStatus 实现
 * - 支持本地状态筛选（statusFilter 仅影响前端展示，不影响后端请求）
 */
export const useEventStore = create<EventStore>((set, get) => ({
  events: [],
  currentEvent: null,
  loading: false,
  statusFilter: null,

  // ============================================================
  //  fetchEvents —— 获取事件列表
  //  支持按状态筛选（参数 status 会透传给后端）
  //  注意兼容处理：后端可能返回数组或 { items } 对象
  // ============================================================
  fetchEvents: async (storyId: string, status?: string) => {
    set({ loading: true });
    try {
      const data = await eventApi.list(storyId, status);
      // 兼容数组和 { items } 两种响应格式
      set({ events: Array.isArray(data) ? data : data.items, loading: false });
    } catch (error) {
      set({ loading: false });
      throw error;
    }
  },

  // ============================================================
  //  fetchEvent —— 获取事件详情
  // ============================================================
  fetchEvent: async (storyId: string, eventId: string) => {
    set({ loading: true });
    try {
      const event = await eventApi.get(storyId, eventId);
      set({ currentEvent: event, loading: false });
    } catch (error) {
      set({ loading: false });
      throw error;
    }
  },

  // ============================================================
  //  createEvent —— 创建事件
  //  成功后自动追加到 events 列表
  // ============================================================
  createEvent: async (storyId: string, data: CreateEventPayload) => {
    const event = await eventApi.create(storyId, data);
    set((state) => ({ events: [...state.events, event] }));
    return event;
  },

  // ============================================================
  //  updateEvent —— 更新事件（部分更新）
  //  同步更新列表和当前事件
  // ============================================================
  updateEvent: async (
    storyId: string,
    eventId: string,
    data: Partial<StoryEvent>
  ) => {
    const updated = await eventApi.update(storyId, eventId, data);
    set((state) => ({
      events: state.events.map((e) => (e.id === eventId ? updated : e)),
      currentEvent:
        state.currentEvent?.id === eventId ? updated : state.currentEvent,
    }));
  },

  // ============================================================
  //  deleteEvent —— 删除事件
  // ============================================================
  deleteEvent: async (storyId: string, eventId: string) => {
    await eventApi.delete(storyId, eventId);
    set((state) => ({
      events: state.events.filter((e) => e.id !== eventId),
      currentEvent:
        state.currentEvent?.id === eventId ? null : state.currentEvent,
    }));
  },

  // ============================================================
  //  updateEventStatus —— 更新事件状态（状态机流转）
  //
  //  状态转换规则（由后端校验）：
  //  - pending → active（激活事件）
  //  - active → resolved（解决事件）
  //  - active → abandoned（放弃事件）
  // ============================================================
  updateEventStatus: async (
    storyId: string,
    eventId: string,
    status: string
  ) => {
    const updated = await eventApi.updateStatus(storyId, eventId, status);
    set((state) => ({
      events: state.events.map((e) => (e.id === eventId ? updated : e)),
      currentEvent:
        state.currentEvent?.id === eventId ? updated : state.currentEvent,
    }));
  },

  // ============================================================
  //  setStatusFilter —— 设置本地状态筛选
  //  这个方法不调 API，仅在本地存储筛选值
  //  实际的筛选逻辑在组件层面通过 filter 实现
  // ============================================================
  setStatusFilter: (status: string | null) => {
    set({ statusFilter: status });
  },
}));
