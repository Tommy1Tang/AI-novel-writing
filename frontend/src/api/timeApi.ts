/**
 * ============================================================
 *  时间管理 API 模块
 * ============================================================
 *
 * 【学习目标】
 * 本文件是前端 API 层中最大的一个模块，演示了：
 * 1. 多资源类型的 API 封装（日历/时间单位/时间线/季节/检查点等）
 * 2. 丰富的类型定义（7 个接口 + 4 个请求/响应类型）
 * 3. 参数对象封装（TimeAdvanceRequest、TimeSetRequest）
 * 4. 时间触发器类型（UpcomingEvent / UpcomingQuest）
 *
 * 【API 端点对照表】
 *   故事日历 (Calendar)：
 *     GET  /api/stories/:id/calendar                  → 获取当前时间
 *     PUT  /api/stories/:id/calendar                  → 设置时间点
 *     POST /api/stories/:id/calendar/advance          → 推进时间
 *     POST /api/stories/:id/calendar/reset            → 重置日历
 *     GET  /api/stories/:id/calendar/upcoming         → 即将发生的事件
 *
 *   时间单位 (TimeUnit)：
 *     GET    /api/stories/:id/time-units              → 列表（?tree=true 树形）
 *     POST   /api/stories/:id/time-units              → 创建
 *     PUT    /api/stories/:id/time-units/:id          → 更新
 *     DELETE /api/stories/:id/time-units/:id          → 删除
 *     POST   /api/stories/:id/time-units/import       → 批量导入
 *
 *   章节时间线 (Timeline)：
 *     GET  /api/stories/:id/timeline                  → 时间线
 *
 *   季节配置 (SeasonConfig)：
 *     GET    /api/stories/:id/season-configs          → 列表
 *     POST   /api/stories/:id/season-configs          → 创建
 *     PUT    /api/stories/:id/season-configs/:id      → 更新
 *     DELETE /api/stories/:id/season-configs/:id      → 删除
 *
 *   时间检查点 (TimeCheckpoint)：
 *     POST   /api/stories/:id/time-checkpoints        → 保存快照
 *     GET    /api/stories/:id/time-checkpoints        → 获取所有快照
 *     POST   /api/stories/:id/time-checkpoints/:id/restore → 恢复快照
 *     DELETE /api/stories/:id/time-checkpoints/:id    → 删除快照
 *
 *   角色时间状态：
 *     GET  /api/stories/:id/characters/:id/time-states → 角色随时间的年龄变化
 *
 *   预设模板：
 *     GET  /api/stories/:id/time-templates            → 获取可用模板
 *     POST /api/stories/:id/time-templates/:id/apply  → 应用模板
 *
 * 【数据流】
 *   TimeStore → timeApi.method() → api (Axios) → Backend
 */

import api from './index';

// ═══════════════════════════════════════════════════════════════
//  类型定义：时间单元
// ═══════════════════════════════════════════════════════════════

export interface TimeUnit {
  id: string;
  story_id: string;
  name: string;
  type: 'era' | 'year' | 'season' | 'month' | 'day' | 'period';
  parent_id?: string;
  values?: string[];
  conversion_factor?: number;
  is_required?: boolean;
  default_value?: string;
  children?: TimeUnit[];
}

// ═══════════════════════════════════════════════════════════════
//  类型定义：故事日历
// ═══════════════════════════════════════════════════════════════

export interface StoryCalendar {
  id: string;
  story_id: string;
  era?: string;
  year?: number;
  season?: string;
  month?: number;
  day?: number;
  period?: string;
  period_name?: string;
  total_days?: number;
  time_description?: string;
  current_chapter?: number;
  formatted_time?: string;
}

// ═══════════════════════════════════════════════════════════════
//  类型定义：章节时间线
// ═══════════════════════════════════════════════════════════════

export interface ChapterTimeline {
  id: string;
  chapter_id: string;
  chapter_number: number;
  start: {
    era?: string;
    year?: number;
    season?: string;
    month?: number;
    day?: number;
    total_days?: number;
  };
  end: {
    era?: string;
    year?: number;
    season?: string;
    month?: number;
    day?: number;
    total_days?: number;
  };
  days_span: number;
  time_summary: string;
  status: string;
}

// ═══════════════════════════════════════════════════════════════
//  类型定义：季节配置
// ═══════════════════════════════════════════════════════════════

export interface SeasonConfig {
  id: string;
  story_id: string;
  season: string;
  order_index: number;
  weather: string[];
  festivals: string[];
  descriptions: string[];
}

// ═══════════════════════════════════════════════════════════════
//  类型定义：时间操作请求/响应
// ═══════════════════════════════════════════════════════════════

/** 时间推进请求参数（至少指定一项） */
export interface TimeAdvanceRequest {
  days?: number;
  months?: number;
  years?: number;
  season?: string;
  period?: string;
}

/** 时间设置请求参数 */
export interface TimeSetRequest {
  era?: string;
  year?: number;
  season?: string;
  month?: number;
  day?: number;
  period?: string;
  description?: string;
}

/** 角色时间状态（用于年龄追踪） */
export interface CharacterTimeState {
  id: string;
  character_id: string;
  story_id: string;
  current_age?: number;
  age_in_days?: number;
  last_updated_chapter?: number;
  last_updated_at?: string;
}

/** 时间推进操作的结果 */
export interface TimeAdvanceResult {
  success: boolean;
  previous_time: StoryCalendar;
  current_time: StoryCalendar;
  days_span: number;
  message: string;
}

// ═══════════════════════════════════════════════════════════════
//  类型定义：时间触发器
// ═══════════════════════════════════════════════════════════════

/** 即将发生的事件（时间推进时自动检查到期事件） */
export interface UpcomingEvent {
  id: string;
  name: string;
  description: string | null;
  type: string | null;
  trigger_total_days: number;
  trigger_time: string | null;
  days_remaining: number;
}

/** 即将开始的任务（时间推进时自动检查到期任务） */
export interface UpcomingQuest {
  id: string;
  name: string;
  description: string | null;
  type: string | null;
  start_total_days: number;
  start_time: string | null;
  days_remaining: number;
}

/** 即将发生的事件/任务汇总 */
export interface UpcomingResult {
  current_time: StoryCalendar | null;
  total_days: number;
  upcoming_events: UpcomingEvent[];
  upcoming_quests: UpcomingQuest[];
}

// ═══════════════════════════════════════════════════════════════
//  API 方法封装
// ═══════════════════════════════════════════════════════════════

export const timeApi = {
  // ── 故事日历 ──

  getCalendar: (storyId: string) =>
    api.get<StoryCalendar>(`/stories/${storyId}/calendar`).then((r) => r.data),

  setCalendar: (storyId: string, data: Partial<StoryCalendar>) =>
    api
      .put<StoryCalendar>(`/stories/${storyId}/calendar`, data)
      .then((r) => r.data),

  advanceTime: (storyId: string, data: TimeAdvanceRequest) =>
    api
      .post<TimeAdvanceResult>(
        `/stories/${storyId}/calendar/advance`,
        data
      )
      .then((r) => r.data),

  resetCalendar: (storyId: string, data?: Partial<StoryCalendar>) =>
    api
      .post<StoryCalendar>(
        `/stories/${storyId}/calendar/reset`,
        data || {}
      )
      .then((r) => r.data),

  // ── 时间单位 ──

  getTimeUnits: (storyId: string, tree = false) =>
    api
      .get<TimeUnit[]>(`/stories/${storyId}/time-units`, {
        params: { tree },
      })
      .then((r) => r.data),

  createTimeUnit: (storyId: string, data: Partial<TimeUnit>) =>
    api
      .post<TimeUnit>(`/stories/${storyId}/time-units`, data)
      .then((r) => r.data),

  updateTimeUnit: (
    storyId: string,
    unitId: string,
    data: Partial<TimeUnit>
  ) =>
    api
      .put<TimeUnit>(
        `/stories/${storyId}/time-units/${unitId}`,
        data
      )
      .then((r) => r.data),

  deleteTimeUnit: (storyId: string, unitId: string) =>
    api
      .delete(`/stories/${storyId}/time-units/${unitId}`)
      .then((r) => r.data),

  importTimeUnits: (storyId: string, data: { time_units: Partial<TimeUnit>[] }) =>
    api
      .post(`/stories/${storyId}/time-units/import`, data)
      .then((r) => r.data),

  // ── 时间线 ──

  getTimeline: (storyId: string, chapters = 5) =>
    api
      .get<{
        current_chapter: number;
        timeline: ChapterTimeline[];
        total_span: number;
      }>(`/stories/${storyId}/timeline`, { params: { chapters } })
      .then((r) => r.data),

  // ── 季节配置 ──

  getSeasonConfigs: (storyId: string) =>
    api
      .get<SeasonConfig[]>(`/stories/${storyId}/season-configs`)
      .then((r) => r.data),

  createSeasonConfig: (storyId: string, data: Partial<SeasonConfig>) =>
    api
      .post<SeasonConfig>(`/stories/${storyId}/season-configs`, data)
      .then((r) => r.data),

  updateSeasonConfig: (
    storyId: string,
    configId: string,
    data: Partial<SeasonConfig>
  ) =>
    api
      .put<SeasonConfig>(
        `/stories/${storyId}/season-configs/${configId}`,
        data
      )
      .then((r) => r.data),

  deleteSeasonConfig: (storyId: string, configId: string) =>
    api
      .delete(`/stories/${storyId}/season-configs/${configId}`)
      .then((r) => r.data),

  // ── 时间检查点（用于闪回） ──

  saveCheckpoint: (storyId: string, label: string) =>
    api
      .post(`/stories/${storyId}/time-checkpoints`, { label })
      .then((r) => r.data),

  getCheckpoints: (storyId: string) =>
    api
      .get(`/stories/${storyId}/time-checkpoints`)
      .then((r) => r.data),

  restoreCheckpoint: (storyId: string, checkpointId: string) =>
    api
      .post(
        `/stories/${storyId}/time-checkpoints/${checkpointId}/restore`
      )
      .then((r) => r.data),

  deleteCheckpoint: (storyId: string, checkpointId: string) =>
    api
      .delete(
        `/stories/${storyId}/time-checkpoints/${checkpointId}`
      )
      .then((r) => r.data),

  // ── 角色时间状态 ──

  getCharacterTimeStates: (storyId: string, characterId: string) =>
    api
      .get<CharacterTimeState[]>(
        `/stories/${storyId}/characters/${characterId}/time-states`
      )
      .then((r) => r.data),

  // ── 时间触发器（未来事件/任务） ──

  getUpcoming: (storyId: string, limit = 20) =>
    api
      .get<UpcomingResult>(
        `/stories/${storyId}/calendar/upcoming`,
        { params: { limit } }
      )
      .then((r) => r.data),

  // ── 预设模板 ──

  getTimeTemplates: (storyId: string) =>
    api
      .get(`/stories/${storyId}/time-templates`)
      .then((r) => r.data),

  applyTemplate: (storyId: string, templateId: string) =>
    api
      .post(
        `/stories/${storyId}/time-templates/${templateId}/apply`
      )
      .then((r) => r.data),
};
