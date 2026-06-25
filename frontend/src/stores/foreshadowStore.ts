/**
 * ============================================================
 *  伏笔状态管理 Store (Zustand)
 * ============================================================
 *
 * 【学习目标】
 * 本文件演示了以下状态管理模式：
 * 1. 状态机 + 总数统计（total 字段与 foreshadows.length 独立记录）
 * 2. 动态 import 实现按需加载（fetchStoryName 中的延迟导入）
 * 3. 状态筛选（filterStatus 类型化为 ForeshadowStatus）
 *
 * 【伏笔状态机说明】
 *   pending（待激活）—— 伏笔已埋下但还未到激活时机
 *      │
 *      ▼
 *   ready（已就绪）—— 伏笔条件已满足，等待激活
 *      │
 *      ▼
 *   activated（已激活）—— 伏笔已回收，在章节中揭示
 *
 * 【伏笔在故事中的作用】
 * 伏笔是叙事中埋下的线索（如"神秘胎记""奇怪的梦"），
 * 在后续章节中揭示时能给读者"原来如此"的惊喜感。
 * 系统自动追踪每个伏笔的状态，帮助作者管理复杂的叙事线索。
 *
 * 【数据流】
 *   伏笔管理页面
 *     │  fetchForeshadows(storyId, status?)
 *     │  activateForeshadow(storyId, id)
 *     ▼
 *   ForeshadowStore（本文件）
 *     │  foreshadowApi.list() / foreshadowApi.activate()
 *     ▼
 *   api/foreshadowApi.ts
 *     │  GET /api/stories/:id/foreshadows
 *     │  PUT /.../foreshadows/:id/activate
 *     ▼
 *   后端 → SQLite（foreshadows 表）
 */

import { create } from 'zustand';
import {
  foreshadowApi,
  type Foreshadow,
  type ForeshadowStatus,
  type ForeshadowCreatePayload,
  type ForeshadowUpdatePayload,
} from '../api/foreshadowApi';

/**
 * ForeshadowStore 接口定义
 */
interface ForeshadowStore {
  // ── 列表状态 ──
  /** 伏笔列表 */
  foreshadows: Foreshadow[];
  /** 列表加载状态 */
  loading: boolean;
  /** 伏笔总数（与 foreshadows.length 独立，用于分页展示） */
  total: number;

  // ── 筛选状态 ──
  /** 当前筛选状态（undefined = 显示全部） */
  filterStatus: ForeshadowStatus | undefined;

  // ── 故事名称（用于页面标题） ──
  storyName: string;

  // ── 操作方法 ──

  /** 获取故事名称用于页面标题 */
  fetchStoryName: (storyId: string) => Promise<void>;
  /** 获取伏笔列表（可选按状态筛选）⇒ GET /api/stories/:id/foreshadows */
  fetchForeshadows: (
    storyId: string,
    status?: ForeshadowStatus
  ) => Promise<void>;
  /** 创建伏笔 ⇒ POST /api/stories/:id/foreshadows */
  createForeshadow: (
    storyId: string,
    data: ForeshadowCreatePayload
  ) => Promise<Foreshadow>;
  /** 更新伏笔信息 ⇒ PUT /api/stories/:id/foreshadows/:id */
  updateForeshadow: (
    storyId: string,
    foreshadowId: string,
    data: ForeshadowUpdatePayload
  ) => Promise<void>;
  /** 删除伏笔 ⇒ DELETE /api/stories/:id/foreshadows/:id */
  deleteForeshadow: (
    storyId: string,
    foreshadowId: string
  ) => Promise<void>;
  /** 激活伏笔（pending/ready → activated）⇒ PUT /.../foreshadows/:id/activate */
  activateForeshadow: (
    storyId: string,
    foreshadowId: string,
    chapterActivated?: string
  ) => Promise<void>;
  /** 设置状态筛选条件（纯本地操作） */
  setFilterStatus: (status: ForeshadowStatus | undefined) => void;
  /** 清空当前数据（离开页面时调用） */
  clearCurrent: () => void;
}

export const useForeshadowStore = create<ForeshadowStore>((set) => ({
  // ── 初始状态 ──
  foreshadows: [],
  loading: false,
  total: 0,
  filterStatus: undefined,
  storyName: '',

  // ============================================================
  //  fetchStoryName —— 使用动态 import 获取故事名称
  //
  //  这里的 import('../api') 是动态导入（Dynamic Import），
  //  和顶层的 static import 不同，它在运行时才加载模块。
  //  这可以打破循环依赖，因为 foreshadowStore 没有预先导入
  //  api/index.ts 中的 storyApi。
  //
  //  注意：这是本项目中唯一的动态 import 用法。
  //  其他 store（characterStore、itemStore）的 fetchStoryName
  //  使用的是静态 import，二者效果相同，风格不同。
  // ============================================================
  fetchStoryName: async (storyId: string) => {
    try {
      const { storyApi } = await import('../api');
      const story = await storyApi.get(storyId);
      set({ storyName: story.name });
    } catch {
      set({ storyName: '未知故事' });
    }
  },

  // ============================================================
  //  fetchForeshadows —— 获取伏笔列表
  //
  //  兼容两种响应格式：
  //  1. 直接是 Foreshadow[]（旧版后端）
  //  2. { items: Foreshadow[], total: number }（新版后端）
  // ============================================================
  fetchForeshadows: async (
    storyId: string,
    status?: ForeshadowStatus
  ) => {
    set({ loading: true });
    try {
      const data = await foreshadowApi.list(storyId, status);
      if (Array.isArray(data)) {
        set({ foreshadows: data, total: data.length, loading: false });
      } else {
        set({ foreshadows: data.items, total: data.total, loading: false });
      }
    } catch (error) {
      set({ loading: false });
      throw error;
    }
  },

  // ============================================================
  //  createForeshadow —— 创建伏笔
  //  同时更新 total 计数器
  // ============================================================
  createForeshadow: async (
    storyId: string,
    data: ForeshadowCreatePayload
  ) => {
    const foreshadow = await foreshadowApi.create(storyId, data);
    set((state) => ({
      foreshadows: [...state.foreshadows, foreshadow],
      total: state.total + 1,
    }));
    return foreshadow;
  },

  // ============================================================
  //  updateForeshadow —— 更新伏笔
  // ============================================================
  updateForeshadow: async (
    storyId: string,
    foreshadowId: string,
    data: ForeshadowUpdatePayload
  ) => {
    const updated = await foreshadowApi.update(
      storyId,
      foreshadowId,
      data
    );
    set((state) => ({
      foreshadows: state.foreshadows.map((f) =>
        f.id === foreshadowId ? updated : f
      ),
    }));
  },

  // ============================================================
  //  deleteForeshadow —— 删除伏笔
  //  同时更新 total 计数器
  // ============================================================
  deleteForeshadow: async (storyId: string, foreshadowId: string) => {
    await foreshadowApi.delete(storyId, foreshadowId);
    set((state) => ({
      foreshadows: state.foreshadows.filter((f) => f.id !== foreshadowId),
      total: state.total - 1,
    }));
  },

  // ============================================================
  //  activateForeshadow —— 激活伏笔
  //
  //  激活意味着伏笔在某个章节中被揭示/回收。
  //  chapterActivated 记录激活伏笔的章节号。
  //  状态转换：pending → activated 或 ready → activated
  // ============================================================
  activateForeshadow: async (
    storyId: string,
    foreshadowId: string,
    chapterActivated?: string
  ) => {
    const updated = await foreshadowApi.activate(
      storyId,
      foreshadowId,
      chapterActivated
    );
    set((state) => ({
      foreshadows: state.foreshadows.map((f) =>
        f.id === foreshadowId ? updated : f
      ),
    }));
  },

  // ============================================================
  //  setFilterStatus —— 设置状态筛选条件
  // ============================================================
  setFilterStatus: (status: ForeshadowStatus | undefined) => {
    set({ filterStatus: status });
  },

  // ============================================================
  //  clearCurrent —— 清理当前数据
  // ============================================================
  clearCurrent: () => {
    set({ foreshadows: [], total: 0, filterStatus: undefined });
  },
}));
