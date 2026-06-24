/**
 * 时间管理 API 封装
 *
 * 提供时间单位、故事日历、时间线、季节配置、检查点、预设模板的 API 调用。
 */

import api from './index';

// ═══════════════════════════════════════════════════════════════
//  类型定义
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

export interface ChapterTimeline {
  id: string;
  chapter_id: string;
  chapter_number: number;
  start: { era?: string; year?: number; season?: string; month?: number; day?: number; total_days?: number };
  end: { era?: string; year?: number; season?: string; month?: number; day?: number; total_days?: number };
  days_span: number;
  time_summary: string;
  status: string;
}

export interface SeasonConfig {
  id: string;
  story_id: string;
  season: string;
  order_index: number;
  weather: string[];
  festivals: string[];
  descriptions: string[];
}

export interface TimeAdvanceRequest {
  days?: number;
  months?: number;
  years?: number;
  season?: string;
  period?: string;
}

export interface TimeSetRequest {
  era?: string;
  year?: number;
  season?: string;
  month?: number;
  day?: number;
  period?: string;
  description?: string;
}

export interface CharacterTimeState {
  id: string;
  character_id: string;
  story_id: string;
  current_age?: number;
  age_in_days?: number;
  last_updated_chapter?: number;
  last_updated_at?: string;
}

export interface TimeAdvanceResult {
  success: boolean;
  previous_time: StoryCalendar;
  current_time: StoryCalendar;
  days_span: number;
  message: string;
}

// ═══════════════════════════════════════════════════════════════
//  时间触发器类型
// ═══════════════════════════════════════════════════════════════

export interface UpcomingEvent {
  id: string;
  name: string;
  description: string | null;
  type: string | null;
  trigger_total_days: number;
  trigger_time: string | null;
  days_remaining: number;
}

export interface UpcomingQuest {
  id: string;
  name: string;
  description: string | null;
  type: string | null;
  start_total_days: number;
  start_time: string | null;
  days_remaining: number;
}

export interface UpcomingResult {
  current_time: StoryCalendar | null;
  total_days: number;
  upcoming_events: UpcomingEvent[];
  upcoming_quests: UpcomingQuest[];
}

// ═══════════════════════════════════════════════════════════════
//  API 方法
// ═══════════════════════════════════════════════════════════════

export const timeApi = {
  // ── 故事日历 ──
  getCalendar: (storyId: string) =>
    api.get<StoryCalendar>(`/stories/${storyId}/calendar`).then(r => r.data),

  setCalendar: (storyId: string, data: Partial<StoryCalendar>) =>
    api.put<StoryCalendar>(`/stories/${storyId}/calendar`, data).then(r => r.data),

  advanceTime: (storyId: string, data: TimeAdvanceRequest) =>
    api.post<TimeAdvanceResult>(`/stories/${storyId}/calendar/advance`, data).then(r => r.data),

  resetCalendar: (storyId: string, data?: Partial<StoryCalendar>) =>
    api.post<StoryCalendar>(`/stories/${storyId}/calendar/reset`, data || {}).then(r => r.data),

  // ── 时间单位 ──
  getTimeUnits: (storyId: string, tree = false) =>
    api.get<TimeUnit[]>(`/stories/${storyId}/time-units`, { params: { tree } }).then(r => r.data),

  createTimeUnit: (storyId: string, data: Partial<TimeUnit>) =>
    api.post<TimeUnit>(`/stories/${storyId}/time-units`, data).then(r => r.data),

  updateTimeUnit: (storyId: string, unitId: string, data: Partial<TimeUnit>) =>
    api.put<TimeUnit>(`/stories/${storyId}/time-units/${unitId}`, data).then(r => r.data),

  deleteTimeUnit: (storyId: string, unitId: string) =>
    api.delete(`/stories/${storyId}/time-units/${unitId}`).then(r => r.data),

  importTimeUnits: (storyId: string, data: { time_units: Partial<TimeUnit>[] }) =>
    api.post(`/stories/${storyId}/time-units/import`, data).then(r => r.data),

  // ── 时间线 ──
  getTimeline: (storyId: string, chapters = 5) =>
    api.get<{ current_chapter: number; timeline: ChapterTimeline[]; total_span: number }>(
      `/stories/${storyId}/timeline`, { params: { chapters } }
    ).then(r => r.data),

  // ── 季节配置 ──
  getSeasonConfigs: (storyId: string) =>
    api.get<SeasonConfig[]>(`/stories/${storyId}/season-configs`).then(r => r.data),

  createSeasonConfig: (storyId: string, data: Partial<SeasonConfig>) =>
    api.post<SeasonConfig>(`/stories/${storyId}/season-configs`, data).then(r => r.data),

  updateSeasonConfig: (storyId: string, configId: string, data: Partial<SeasonConfig>) =>
    api.put<SeasonConfig>(`/stories/${storyId}/season-configs/${configId}`, data).then(r => r.data),

  deleteSeasonConfig: (storyId: string, configId: string) =>
    api.delete(`/stories/${storyId}/season-configs/${configId}`).then(r => r.data),

  // ── 时间检查点 ──
  saveCheckpoint: (storyId: string, label: string) =>
    api.post(`/stories/${storyId}/time-checkpoints`, { label }).then(r => r.data),

  getCheckpoints: (storyId: string) =>
    api.get(`/stories/${storyId}/time-checkpoints`).then(r => r.data),

  restoreCheckpoint: (storyId: string, checkpointId: string) =>
    api.post(`/stories/${storyId}/time-checkpoints/${checkpointId}/restore`).then(r => r.data),

  deleteCheckpoint: (storyId: string, checkpointId: string) =>
    api.delete(`/stories/${storyId}/time-checkpoints/${checkpointId}`).then(r => r.data),

  // ── 角色时间状态 ──
  getCharacterTimeStates: (storyId: string, characterId: string) =>
    api.get<CharacterTimeState[]>(`/stories/${storyId}/characters/${characterId}/time-states`).then(r => r.data),

  // ── 时间触发器 ──
  getUpcoming: (storyId: string, limit: number = 20) =>
    api.get<UpcomingResult>(`/stories/${storyId}/calendar/upcoming`, { params: { limit } }).then(r => r.data),

  // ── 预设模板 ──
  getTimeTemplates: (storyId: string) =>
    api.get(`/stories/${storyId}/time-templates`).then(r => r.data),

  applyTemplate: (storyId: string, templateId: string) =>
    api.post(`/stories/${storyId}/time-templates/${templateId}/apply`).then(r => r.data),
};
