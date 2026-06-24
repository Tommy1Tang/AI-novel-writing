/**
 * 时间管理 Store（Zustand）
 *
 * 管理时间相关的全局状态：日历、时间单位、季节配置、时间线。
 */

import { create } from 'zustand';
import { timeApi, type StoryCalendar, type TimeUnit, type SeasonConfig, type ChapterTimeline, type TimeAdvanceRequest, type TimeSetRequest } from '../api/timeApi';

interface TimeStore {
  // 状态
  calendar: StoryCalendar | null;
  timeUnits: TimeUnit[];
  seasonConfigs: SeasonConfig[];
  timeline: ChapterTimeline[];
  timelineMeta: { current_chapter: number; total_span: number } | null;
  loading: boolean;

  // Actions
  fetchCalendar: (storyId: string) => Promise<void>;
  fetchTimeUnits: (storyId: string, tree?: boolean) => Promise<void>;
  fetchSeasonConfigs: (storyId: string) => Promise<void>;
  fetchTimeline: (storyId: string, chapters?: number) => Promise<void>;

  advanceTime: (storyId: string, req: TimeAdvanceRequest) => Promise<void>;
  setTime: (storyId: string, req: TimeSetRequest) => Promise<void>;

  createTimeUnit: (storyId: string, unit: Partial<TimeUnit>) => Promise<void>;
  updateTimeUnit: (storyId: string, unitId: string, unit: Partial<TimeUnit>) => Promise<void>;
  deleteTimeUnit: (storyId: string, unitId: string) => Promise<void>;

  applyTemplate: (storyId: string, templateId: string) => Promise<void>;
}

export const useTimeStore = create<TimeStore>((set) => ({
  calendar: null,
  timeUnits: [],
  seasonConfigs: [],
  timeline: [],
  timelineMeta: null,
  loading: false,

  fetchCalendar: async (storyId) => {
    set({ loading: true });
    try {
      const calendar = await timeApi.getCalendar(storyId);
      set({ calendar, loading: false });
    } catch {
      set({ loading: false });
    }
  },

  fetchTimeUnits: async (storyId, tree = false) => {
    set({ loading: true });
    try {
      const timeUnits = await timeApi.getTimeUnits(storyId, tree);
      set({ timeUnits, loading: false });
    } catch {
      set({ loading: false });
    }
  },

  fetchSeasonConfigs: async (storyId) => {
    set({ loading: true });
    try {
      const seasonConfigs = await timeApi.getSeasonConfigs(storyId);
      set({ seasonConfigs, loading: false });
    } catch {
      set({ loading: false });
    }
  },

  fetchTimeline: async (storyId, chapters = 5) => {
    set({ loading: true });
    try {
      const data = await timeApi.getTimeline(storyId, chapters);
      set({ timeline: data.timeline, timelineMeta: { current_chapter: data.current_chapter, total_span: data.total_span }, loading: false });
    } catch {
      set({ loading: false });
    }
  },

  advanceTime: async (storyId, req) => {
    set({ loading: true });
    try {
      const result = await timeApi.advanceTime(storyId, req);
      set({ calendar: result.current_time, loading: false });
    } catch {
      set({ loading: false });
    }
  },

  setTime: async (storyId, req) => {
    set({ loading: true });
    try {
      const result = await timeApi.setCalendar(storyId, req);
      set({ calendar: result, loading: false });
    } catch {
      set({ loading: false });
    }
  },

  createTimeUnit: async (storyId, unit) => {
    set({ loading: true });
    try {
      await timeApi.createTimeUnit(storyId, unit);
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

  applyTemplate: async (storyId, templateId) => {
    set({ loading: true });
    try {
      await timeApi.applyTemplate(storyId, templateId);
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
