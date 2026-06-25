/**
 * ============================================================
 *  伏笔 API 模块
 * ============================================================
 *
 * 【学习目标】
 * 本文件演示了"状态机实体 + 专属状态操作"的 API 封装：
 * 1. 伏笔状态：pending → ready → activated
 * 2. 专门的 activate 方法（区别于通用的 update）
 * 3. 条件筛选参数：status 参数透传
 * 4. 伏笔特有字段：hint（线索提示）、chapter_created/activated
 *
 * 【API 端点对照表】
 *   GET    /api/stories/:id/foreshadows              → 列表（可选 ?status=）
 *   GET    /api/stories/:id/foreshadows/:id          → 详情
 *   POST   /api/stories/:id/foreshadows              → 创建
 *   PUT    /api/stories/:id/foreshadows/:id          → 更新
 *   DELETE /api/stories/:id/foreshadows/:id          → 删除
 *   PUT    /api/stories/:id/foreshadows/:id/activate → 激活
 *
 * 【伏笔状态机】
 *   pending（待激活）→ ready（已就绪）→ activated（已激活）
 *   - pending：伏笔已创建，但还需等待触发条件
 *   - ready：伏笔条件已满足，可在下一章激活
 *   - activated：伏笔已揭示/回收
 *
 * 【端点路径构建】
 *   使用 BASE / DETAIL / ACTIVATE 三个路径模板函数，
 *   集中管理 URL 避免重复拼接。
 */

import api from './index';

// ═══════════════════════════════════════════════════════════════
//  类型定义
// ═══════════════════════════════════════════════════════════════

export type ForeshadowStatus = 'pending' | 'ready' | 'activated';

export interface Foreshadow {
  id: string;
  story_id: string;
  content: string;
  status: ForeshadowStatus;
  chapter_created: string | null;
  chapter_activated: string | null;
  hint: string | null;
  created_at: string;
  updated_at: string;
}

export interface ForeshadowListResponse {
  items: Foreshadow[];
  total: number;
}

export interface ForeshadowCreatePayload {
  content: string;
  hint?: string;
  chapter_created?: string;
}

export interface ForeshadowUpdatePayload {
  content?: string;
  hint?: string;
  chapter_created?: string;
  chapter_activated?: string;
}

// ═══════════════════════════════════════════════════════════════
//  端点路径构建
// ═══════════════════════════════════════════════════════════════

const BASE = (storyId: string) => `/stories/${storyId}/foreshadows`;
const DETAIL = (storyId: string, foreshadowId: string) =>
  `/stories/${storyId}/foreshadows/${foreshadowId}`;
const ACTIVATE = (storyId: string, foreshadowId: string) =>
  `/stories/${storyId}/foreshadows/${foreshadowId}/activate`;

// ═══════════════════════════════════════════════════════════════
//  API 封装
// ═══════════════════════════════════════════════════════════════

export const foreshadowApi = {
  list: (storyId: string, status?: ForeshadowStatus) =>
    api
      .get<ForeshadowListResponse>(BASE(storyId), {
        params: status ? { status } : undefined,
      })
      .then((r) => r.data),

  get: (storyId: string, foreshadowId: string) =>
    api
      .get<Foreshadow>(DETAIL(storyId, foreshadowId))
      .then((r) => r.data),

  create: (storyId: string, data: ForeshadowCreatePayload) =>
    api
      .post<Foreshadow>(BASE(storyId), data)
      .then((r) => r.data),

  update: (
    storyId: string,
    foreshadowId: string,
    data: ForeshadowUpdatePayload
  ) =>
    api
      .put<Foreshadow>(DETAIL(storyId, foreshadowId), data)
      .then((r) => r.data),

  delete: (storyId: string, foreshadowId: string) =>
    api.delete(DETAIL(storyId, foreshadowId)).then((r) => r.data),

  /**
   * 激活伏笔
   *
   * 将伏笔状态从 pending 或 ready 变为 activated，
   * 并记录激活时所在的章节号（chapterActivated）。
   *
   * @param chapterActivated 激活该伏笔的章节标识（可选）
   */
  activate: (
    storyId: string,
    foreshadowId: string,
    chapterActivated?: string
  ) =>
    api
      .put<Foreshadow>(ACTIVATE(storyId, foreshadowId), {
        chapter_activated: chapterActivated,
      })
      .then((r) => r.data),
};
