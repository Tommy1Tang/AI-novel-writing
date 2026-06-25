/**
 * ============================================================
 *  任务状态管理 Store (Zustand)
 * ============================================================
 *
 * 【学习目标】
 * 本文件演示了最精简的 Zustand store 写法：
 * 1. 仅 4 个状态字段 + 6 个方法
 * 2. createQuest 和 updateQuest 都返回完整的 Quest 对象
 * 3. 状态筛选（statusFilter）与 API 筛选参数（status）分开管理
 *
 * 【任务状态机说明】
 *   locked（锁定）—— 前置条件未满足，不可接取
 *      │
 *      ▼
 *   ready（就绪）  —— 条件满足，等待角色接取
 *      │
 *      ▼
 *   active（进行中）—— 正在执行
 *      │
 *   ┌────┴────┐
 *   ▼         ▼
 * completed  failed
 * （完成）   （失败）
 *
 * 【数据流】
 *   任务管理页面
 *     │  fetchQuests(storyId, status?) → 获取列表
 *     │  createQuest() → 创建新任务
 *     │  updateStatus() → 推进任务状态
 *     ▼
 *   QuestStore（本文件）
 *     │  questApi.list() / questApi.create() / questApi.updateStatus()
 *     ▼
 *   api/questApi.ts
 *     │  GET/POST/PUT /api/stories/:id/quests/
 *     ▼
 *   后端 → SQLite（quests 表）
 *
 * 【与时间系统的关联】
 *   任务可以通过 start_total_days 字段绑定到故事日历，
 *   到达指定天数时自动从 locked 变为 ready。
 */

import { create } from 'zustand';
import {
  questApi,
  type Quest,
  type CreateQuestPayload,
  type UpdateQuestPayload,
} from '../api/questApi';

/**
 * QuestStore 接口定义
 */
interface QuestStore {
  /** 任务列表（当前故事的所有任务） */
  quests: Quest[];
  /** 加载状态 */
  loading: boolean;
  /** 状态筛选（前端筛选，'all' = 显示全部） */
  statusFilter: string;

  /** 获取任务列表 ⇒ GET /api/stories/:id/quests（可选按状态筛选） */
  fetchQuests: (storyId: string, status?: string) => Promise<void>;
  /** 创建新任务 ⇒ POST /api/stories/:id/quests */
  createQuest: (
    storyId: string,
    data: CreateQuestPayload
  ) => Promise<Quest>;
  /** 更新任务信息 ⇒ PUT /api/stories/:id/quests/:id */
  updateQuest: (
    storyId: string,
    questId: string,
    data: UpdateQuestPayload
  ) => Promise<Quest>;
  /** 删除任务 ⇒ DELETE /api/stories/:id/quests/:id */
  deleteQuest: (storyId: string, questId: string) => Promise<void>;
  /** 更新任务状态（状态机流转）⇒ PUT /.../quests/:id/status */
  updateStatus: (
    storyId: string,
    questId: string,
    status: Quest['status']
  ) => Promise<Quest>;
  /** 设置状态筛选条件（纯本地操作） */
  setStatusFilter: (filter: string) => void;
}

/**
 * ============================================================
 *  创建 QuestStore
 * ============================================================
 *
 * 【设计特点】
 * - 没有 currentQuest 字段（相对于其他 store 的简化设计）
 * - 任务详情直接在列表行内编辑，不需要单独的详情页
 * - createQuest 和 updateQuest 都返回 Promise<Quest>，方便调用方获取结果
 */
export const useQuestStore = create<QuestStore>((set) => ({
  // ── 初始状态 ──
  quests: [],
  loading: false,
  statusFilter: 'all',

  // ============================================================
  //  fetchQuests —— 获取任务列表
  //  当 status 参数为 'all' 时，后端返回所有状态的任务
  // ============================================================
  fetchQuests: async (storyId: string, status?: string) => {
    set({ loading: true });
    try {
      const data = await questApi.list(storyId, status);
      // 兼容后端返回数组或 { items } 对象
      set({
        quests: Array.isArray(data) ? data : data.items,
        loading: false,
      });
    } catch (error) {
      set({ loading: false });
      throw error;
    }
  },

  // ============================================================
  //  createQuest —— 创建任务
  //  成功后自动追加到本地列表
  // ============================================================
  createQuest: async (storyId: string, data: CreateQuestPayload) => {
    const quest = await questApi.create(storyId, data);
    set((state) => ({ quests: [...state.quests, quest] }));
    return quest;
  },

  // ============================================================
  //  updateQuest —— 更新任务（部分更新）
  //  返回更新后的完整 Quest 对象
  // ============================================================
  updateQuest: async (
    storyId: string,
    questId: string,
    data: UpdateQuestPayload
  ) => {
    const quest = await questApi.update(storyId, questId, data);
    set((state) => ({
      quests: state.quests.map((q) => (q.id === questId ? quest : q)),
    }));
    return quest;
  },

  // ============================================================
  //  deleteQuest —— 删除任务
  // ============================================================
  deleteQuest: async (storyId: string, questId: string) => {
    await questApi.delete(storyId, questId);
    set((state) => ({
      quests: state.quests.filter((q) => q.id !== questId),
    }));
  },

  // ============================================================
  //  updateStatus —— 更新任务状态（状态机流转）
  //
  //  状态转换规则（由后端校验）：
  //  - locked → ready（条件满足）
  //  - ready → active（接取任务）
  //  - active → completed（执行完成）
  //  - active → failed（执行失败）
  // ============================================================
  updateStatus: async (
    storyId: string,
    questId: string,
    status: Quest['status']
  ) => {
    const quest = await questApi.updateStatus(storyId, questId, status);
    set((state) => ({
      quests: state.quests.map((q) => (q.id === questId ? quest : q)),
    }));
    return quest;
  },

  // ============================================================
  //  setStatusFilter —— 设置本地筛选条件
  //  只影响前端列表展示，不触发 API 请求
  // ============================================================
  setStatusFilter: (filter: string) => set({ statusFilter: filter }),
}));
