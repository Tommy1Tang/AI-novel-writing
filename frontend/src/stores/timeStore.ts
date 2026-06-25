/**
 * ============================================================
 *  时间管理 Store (Zustand)
 * ============================================================
 *
 * 【学习目标】
 * 本文件演示了"关联数据批量刷新"模式：
 * 1. 一个操作触发多个关联 API 调用（如 applyTemplate 刷新 3 个状态）
 * 2. Promise.all 并行请求多个独立数据
 * 3. 同一个 store 管理 5 个关联但独立的状态字段
 * 4. 错误处理采用静默失败（catch 中只取消 loading，不抛出异常）
 *
 * 【时间管理系统概览】
 *   时间系统是故事世界的"时钟"，管理：
 *   - 故事日历（StoryCalendar）：当前时间点和总天数
 *   - 时间单位（TimeUnit）：自定义时间体系（纪元/年/月/日/时段）
 *   - 季节配置（SeasonConfig）：四季的天气、节日、描写
 *   - 章节时间线（ChapterTimeline）：各章节的时间分布
 *
 * 【数据流】
 *   时间管理页面 / 时间配置页面
 *     │  时间推进 → advanceTime → 更新日历
 *     │  应用模板 → applyTemplate → 批量刷新 3 个列表
 *     ▼
 *   TimeStore（本文件）
 *     │  timeApi.getCalendar() / timeApi.advanceTime()
 *     ▼
 *   api/timeApi.ts
 *     │  GET/POST/PUT /api/stories/:id/calendar
 *     │  GET /api/stories/:id/time-units
 *     │  GET /api/stories/:id/season-configs
 *     ▼
 *   后端 → SQLite（story_calendar / time_units / season_configs 等表）
 */

import { create } from 'zustand';
import {
  timeApi,
  type StoryCalendar,
  type TimeUnit,
  type SeasonConfig,
  type ChapterTimeline,
  type TimeAdvanceRequest,
  type TimeSetRequest,
} from '../api/timeApi';

/**
 * TimeStore 接口定义
 */
interface TimeStore {
  /** 故事日历（当前时间点，含纪元/年/月/日/时段等字段） */
  calendar: StoryCalendar | null;
  /** 时间单位列表（自定义时间体系的层级定义） */
  timeUnits: TimeUnit[];
  /** 季节配置列表（每个季节的天气/节日/描写参考） */
  seasonConfigs: SeasonConfig[];
  /** 章节时间线（每个章节的起止时间） */
  timeline: ChapterTimeline[];
  /** 时间线元数据（当前章节号和总时间跨度） */
  timelineMeta: {
    current_chapter: number;
    total_span: number;
  } | null;
  /** 全局加载状态 */
  loading: boolean;

  // ── 数据获取方法 ──

  /** 获取故事日历 ⇒ GET /api/stories/:id/calendar */
  fetchCalendar: (storyId: string) => Promise<void>;
  /** 获取时间单位（可选是否返回树形结构）⇒ GET /api/stories/:id/time-units */
  fetchTimeUnits: (storyId: string, tree?: boolean) => Promise<void>;
  /** 获取季节配置 ⇒ GET /api/stories/:id/season-configs */
  fetchSeasonConfigs: (storyId: string) => Promise<void>;
  /** 获取章节时间线 ⇒ GET /api/stories/:id/timeline */
  fetchTimeline: (storyId: string, chapters?: number) => Promise<void>;

  // ── 时间操作 ──

  /** 推进故事时间 ⇒ POST /api/stories/:id/calendar/advance */
  advanceTime: (
    storyId: string,
    req: TimeAdvanceRequest
  ) => Promise<void>;
  /** 设置指定时间点 ⇒ PUT /api/stories/:id/calendar */
  setTime: (storyId: string, req: TimeSetRequest) => Promise<void>;

  // ── 时间单位管理 ──

  /** 创建时间单位 ⇒ POST /api/stories/:id/time-units */
  createTimeUnit: (
    storyId: string,
    unit: Partial<TimeUnit>
  ) => Promise<void>;
  /** 更新时间单位 ⇒ PUT /api/stories/:id/time-units/:id */
  updateTimeUnit: (
    storyId: string,
    unitId: string,
    unit: Partial<TimeUnit>
  ) => Promise<void>;
  /** 删除时间单位 ⇒ DELETE /api/stories/:id/time-units/:id */
  deleteTimeUnit: (
    storyId: string,
    unitId: string
  ) => Promise<void>;

  /** 应用预设时间模板 ⇒ POST /api/stories/:id/time-templates/:id/apply */
  applyTemplate: (storyId: string, templateId: string) => Promise<void>;
}

export const useTimeStore = create<TimeStore>((set) => ({
  // ── 初始状态（所有数据为 null/[]） ──
  calendar: null,
  timeUnits: [],
  seasonConfigs: [],
  timeline: [],
  timelineMeta: null,
  loading: false,

  // ============================================================
  //  fetchCalendar —— 获取故事日历
  //  StoryCalendar 包含：当前纪元/年/月/日/时段/total_days
  // ============================================================
  fetchCalendar: async (storyId) => {
    set({ loading: true });
    try {
      const calendar = await timeApi.getCalendar(storyId);
      set({ calendar, loading: false });
    } catch {
      // 静默失败：时间数据可能尚未初始化，不阻塞页面
      set({ loading: false });
    }
  },

  // ============================================================
  //  fetchTimeUnits —— 获取时间单位列表
  //  tree=true 时返回树形嵌套结构（用于展示层级关系）
  //  tree=false 时返回扁平数组（用于编辑操作）
  // ============================================================
  fetchTimeUnits: async (storyId, tree = false) => {
    set({ loading: true });
    try {
      const timeUnits = await timeApi.getTimeUnits(storyId, tree);
      set({ timeUnits, loading: false });
    } catch {
      set({ loading: false });
    }
  },

  // ============================================================
  //  fetchSeasonConfigs —— 获取季节配置
  //  每个季节包含：天气列表、节日列表、环境描写参考文本
  // ============================================================
  fetchSeasonConfigs: async (storyId) => {
    set({ loading: true });
    try {
      const seasonConfigs = await timeApi.getSeasonConfigs(storyId);
      set({ seasonConfigs, loading: false });
    } catch {
      set({ loading: false });
    }
  },

  // ============================================================
  //  fetchTimeline —— 获取章节时间线
  //  chapters 参数控制返回最近多少章的时间线数据
  // ============================================================
  fetchTimeline: async (storyId, chapters = 5) => {
    set({ loading: true });
    try {
      const data = await timeApi.getTimeline(storyId, chapters);
      set({
        timeline: data.timeline,
        timelineMeta: {
          current_chapter: data.current_chapter,
          total_span: data.total_span,
        },
        loading: false,
      });
    } catch {
      set({ loading: false });
    }
  },

  // ============================================================
  //  advanceTime —— 推进故事时间
  //
  //  请求参数示例：
  //  { days: 30 }         → 推进 30 天
  //  { months: 3 }        → 推进 3 个月
  //  { years: 1, season: "春" } → 推进 1 年到春季
  //
  //  后端会自动更新关联的角色年龄、季节、时间线等
  // ============================================================
  advanceTime: async (storyId, req) => {
    set({ loading: true });
    try {
      const result = await timeApi.advanceTime(storyId, req);
      // 更新日历为推进后的时间
      set({ calendar: result.current_time, loading: false });
    } catch {
      set({ loading: false });
    }
  },

  // ============================================================
  //  setTime —— 直接设置到指定时间点
  //  用于"跳转到某年某月"的场景，如设置闪回的目标时间
  // ============================================================
  setTime: async (storyId, req) => {
    set({ loading: true });
    try {
      const result = await timeApi.setCalendar(storyId, req);
      set({ calendar: result, loading: false });
    } catch {
      set({ loading: false });
    }
  },

  // ── 时间单位 CRUD ──

  // ============================================================
  //  时间单位操作遵循"先调 API → 刷新列表"模式
  //  每次增/删/改后都重新获取时间单位列表以确保 UI 同步
  // ============================================================

  createTimeUnit: async (storyId, unit) => {
    set({ loading: true });
    try {
      await timeApi.createTimeUnit(storyId, unit);
      // 创建后刷新时间单位列表
      const timeUnits = await timeApi.getTimeUnits(storyId);
      set({ timeUnits, loading: false });
    } catch {
      set({ loading: false });
    }
  },

  updateTimeUnit: async (storyId, unitId, unit) => {
    set({ loading: true });
    try {
      await timeApi.updateTimeUnit(storyId, unitId, unit);
      const timeUnits = await timeApi.getTimeUnits(storyId);
      set({ timeUnits, loading: false });
    } catch {
      set({ loading: false });
    }
  },

  deleteTimeUnit: async (storyId, unitId) => {
    set({ loading: true });
    try {
      await timeApi.deleteTimeUnit(storyId, unitId);
      const timeUnits = await timeApi.getTimeUnits(storyId);
      set({ timeUnits, loading: false });
    } catch {
      set({ loading: false });
    }
  },

  // ============================================================
  //  applyTemplate —— 应用时间预设模板
  //
  //  【关键设计】一个操作刷新三个关联状态：
  //  应用时间模板会影响日历、时间单位、季节配置三方面数据，
  //  因此使用 Promise.all 并行请求三个 API，全部完成后更新状态。
  //
  //  内置模板：简单 / 标准 / 历史 / 修仙 / 科幻
  // ============================================================
  applyTemplate: async (storyId, templateId) => {
    set({ loading: true });
    try {
      await timeApi.applyTemplate(storyId, templateId);
      // 并行请求三个关联数据，比串行快 3 倍
      const [calendar, timeUnits, seasonConfigs] = await Promise.all([
        timeApi.getCalendar(storyId),
        timeApi.getTimeUnits(storyId),
        timeApi.getSeasonConfigs(storyId),
      ]);
      set({ calendar, timeUnits, seasonConfigs, loading: false });
    } catch {
      set({ loading: false });
    }
  },
}));
