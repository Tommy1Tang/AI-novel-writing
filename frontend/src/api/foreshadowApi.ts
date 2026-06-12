/**
 * 伏笔 API 封装模块
 *
 * 提供伏笔（Foreshadow）的 HTTP 接口封装。
 * 伏笔是故事中埋下的线索或暗示，可在后续章节中激活回收。
 * 支持状态流转：pending → ready → activated。
 */

import api from './index';

// ─── 类型定义 ───────────────────────────────────────────────

export type ForeshadowStatus = 'pending' | 'ready' | 'activated';

export interface Foreshadow {
  id: string;
  story_id: string;
  content: string;
  status: ForeshadowStatus;
  chapter_created: string | null;   // 创建伏笔的章节编号/标识
  chapter_activated: string | null; // 激活伏笔的章节编号/标识
  hint: string | null;              // 伏笔提示/线索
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

// ─── API 封装 ───────────────────────────────────────────────

const BASE = (storyId: string) => `/stories/${storyId}/foreshadows`;
const DETAIL = (storyId: string, foreshadowId: string) =>
  `/stories/${storyId}/foreshadows/${foreshadowId}`;
const ACTIVATE = (storyId: string, foreshadowId: string) =>
  `/stories/${storyId}/foreshadows/${foreshadowId}/activate`;

export const foreshadowApi = {
  /** 获取伏笔列表 */
  list: (storyId: string, status?: ForeshadowStatus) =>
    api.get<ForeshadowListResponse>(BASE(storyId), { params: status ? { status } : undefined }).then((r) => r.data),

  /** 获取单个伏笔 */
  get: (storyId: string, foreshadowId: string) =>
    api.get<Foreshadow>(DETAIL(storyId, foreshadowId)).then((r) => r.data),

  /** 创建伏笔 */
  create: (storyId: string, data: ForeshadowCreatePayload) =>
    api.post<Foreshadow>(BASE(storyId), data).then((r) => r.data),

  /** 更新伏笔 */
  update: (storyId: string, foreshadowId: string, data: ForeshadowUpdatePayload) =>
    api.put<Foreshadow>(DETAIL(storyId, foreshadowId), data).then((r) => r.data),

  /** 删除伏笔 */
  delete: (storyId: string, foreshadowId: string) =>
    api.delete(DETAIL(storyId, foreshadowId)).then((r) => r.data),

  /** 激活伏笔 */
  activate: (storyId: string, foreshadowId: string, chapterActivated?: string) =>
    api.put<Foreshadow>(ACTIVATE(storyId, foreshadowId), { chapter_activated: chapterActivated }).then((r) => r.data),
};
