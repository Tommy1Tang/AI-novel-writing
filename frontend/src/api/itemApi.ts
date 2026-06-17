/**
 * 物品 API 封装模块
 *
 * 提供物品（Item）的 HTTP 接口封装。
 * 物品可以被角色持有，具有自定义特征（EAV 模式）。
 * 支持持有者管理、特征值 CRUD 操作。
 */

import api from './index';

// ─── 类型定义 ───────────────────────────────────────────────

export interface Item {
  id: string;
  story_id: string;
  name: string;
  description: string | null;
  type: string | null;
  holder_id: string | null;
  holder_type: string | null;   // 'character' | 'location' | null
  created_at: string | null;
  updated_at: string | null;
}

export interface ItemDetail extends Item {
  holder: { holder_id: string; holder_type: string } | null;
  features: ItemFeature[];
}

export interface ItemFeature {
  id: string;
  feature_path: string;
  feature_value: unknown;
  updated_at: string | null;
}

export interface FeatureUpdateItem {
  feature_path: string;
  feature_value: unknown;
}

export interface ItemHolderUpdate {
  holder_id: string | null;
  holder_type: string | null;
}

// ─── API 封装 ───────────────────────────────────────────────

const BASE = (storyId: string) => `/stories/${storyId}/items`;
const DETAIL = (storyId: string, itemId: string) =>
  `/stories/${storyId}/items/${itemId}`;
const FEATURES = (storyId: string, itemId: string) =>
  `/stories/${storyId}/items/${itemId}/features`;
const HOLDER = (storyId: string, itemId: string) =>
  `/stories/${storyId}/items/${itemId}/holder`;

export const itemApi = {
  /** 创建物品 */
  create: (storyId: string, data: { name: string; description?: string; type?: string; holder_id?: string; holder_type?: string }) =>
    api.post<Item>(BASE(storyId), data).then((r) => r.data),

  /** 获取物品列表 */
  list: (storyId: string) =>
    api.get<Item[]>(BASE(storyId)).then((r) => r.data),

  /** 获取单个物品（含特征和持有者） */
  get: (storyId: string, itemId: string) =>
    api.get<ItemDetail>(DETAIL(storyId, itemId)).then((r) => r.data),

  /** 更新物品信息 */
  update: (storyId: string, itemId: string, data: Partial<Pick<Item, 'name' | 'description' | 'type'>>) =>
    api.put<Item>(DETAIL(storyId, itemId), data).then((r) => r.data),

  /** 删除物品 */
  delete: (storyId: string, itemId: string) =>
    api.delete(DETAIL(storyId, itemId)).then((r) => r.data),

  /** 更新物品特征 */
  updateFeatures: (storyId: string, itemId: string, features: FeatureUpdateItem[]) =>
    api.put<{ success: boolean; updated: unknown[] }>(FEATURES(storyId, itemId), { features }).then((r) => r.data),

  /** 获取物品特征 */
  getFeatures: (storyId: string, itemId: string) =>
    api.get<ItemFeature[]>(FEATURES(storyId, itemId)).then((r) => r.data),

  /** 更新物品持有者 */
  updateHolder: (storyId: string, itemId: string, data: ItemHolderUpdate) =>
    api.put<{ id: string; holder_id: string | null; holder_type: string | null; updated_at: string | null }>(HOLDER(storyId, itemId), data).then((r) => r.data),

  /** 批量导入物品 */
  import: (storyId: string, data: any) =>
    api.post<{ success: boolean; imported: number; errors: any[] }>(`${BASE(storyId)}/import`, data).then((r) => r.data),
};
