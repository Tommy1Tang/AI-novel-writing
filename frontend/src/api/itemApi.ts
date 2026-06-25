/**
 * ============================================================
 *  物品 API 模块
 * ============================================================
 *
 * 【学习目标】
 * 本文件演示了"明细/详情分离 + 多态关联"的 API 封装：
 * 1. Item（列表项）和 ItemDetail（含特征+持有者）两种数据类型
 * 2. 持有者多态关联：通过 holder_type 区分 'character' / 'location'
 * 3. 特征值管理 + 持有者管理的单独接口
 * 4. 批量导入功能
 *
 * 【API 端点对照表】
 *   POST   /api/stories/:id/items                             → 创建物品
 *   GET    /api/stories/:id/items                             → 物品列表
 *   GET    /api/stories/:id/items/:itemId                     → 物品详情（含特征）
 *   PUT    /api/stories/:id/items/:itemId                     → 更新物品
 *   DELETE /api/stories/:id/items/:itemId                     → 删除物品
 *   GET    /api/stories/:id/items/:itemId/features            → 获取特征
 *   PUT    /api/stories/:id/items/:itemId/features            → 更新特征
 *   PUT    /api/stories/:id/items/:itemId/holder              → 更新持有者
 *   POST   /api/stories/:id/items/import                      → 批量导入
 *
 * 【持有者多态关联说明】
 *   一个物品可以被角色或场景持有。
 *   holder_id + holder_type 的组合决定物品归属：
 *   - { holder_id: "角色ID", holder_type: "character" } → 角色持有
 *   - { holder_id: "场景ID", holder_type: "location" }  → 场景持有
 *   - { holder_id: null, holder_type: null }             → 无主物品
 */

import api from './index';

// ═══════════════════════════════════════════════════════════════
//  类型定义
// ═══════════════════════════════════════════════════════════════

/** 物品列表项（轻量，不含特征值） */
export interface Item {
  id: string;
  story_id: string;
  name: string;
  description: string | null;
  type: string | null;
  holder_id: string | null;
  holder_type: string | null;
  created_at: string | null;
  updated_at: string | null;
}

/** 物品详情（含持有者信息和特征值列表） */
export interface ItemDetail extends Item {
  holder: { holder_id: string; holder_type: string } | null;
  features: ItemFeature[];
}

/** 物品特征值 */
export interface ItemFeature {
  id: string;
  feature_path: string;
  feature_value: unknown;
  updated_at: string | null;
}

/** 特征更新项 */
export interface FeatureUpdateItem {
  feature_path: string;
  feature_value: unknown;
}

/** 持有者更新请求 */
export interface ItemHolderUpdate {
  holder_id: string | null;
  holder_type: string | null;
}

// ═══════════════════════════════════════════════════════════════
//  端点路径构建
// ═══════════════════════════════════════════════════════════════

const BASE = (storyId: string) => `/stories/${storyId}/items`;
const DETAIL = (storyId: string, itemId: string) =>
  `/stories/${storyId}/items/${itemId}`;
const FEATURES = (storyId: string, itemId: string) =>
  `/stories/${storyId}/items/${itemId}/features`;
const HOLDER = (storyId: string, itemId: string) =>
  `/stories/${storyId}/items/${itemId}/holder`;

// ═══════════════════════════════════════════════════════════════
//  API 封装
// ═══════════════════════════════════════════════════════════════

export const itemApi = {
  create: (
    storyId: string,
    data: {
      name: string;
      description?: string;
      type?: string;
      holder_id?: string;
      holder_type?: string;
    }
  ) => api.post<Item>(BASE(storyId), data).then((r) => r.data),

  list: (storyId: string) =>
    api.get<Item[]>(BASE(storyId)).then((r) => r.data),

  get: (storyId: string, itemId: string) =>
    api.get<ItemDetail>(DETAIL(storyId, itemId)).then((r) => r.data),

  update: (
    storyId: string,
    itemId: string,
    data: Partial<Pick<Item, 'name' | 'description' | 'type'>>
  ) =>
    api.put<Item>(DETAIL(storyId, itemId), data).then((r) => r.data),

  delete: (storyId: string, itemId: string) =>
    api.delete(DETAIL(storyId, itemId)).then((r) => r.data),

  updateFeatures: (
    storyId: string,
    itemId: string,
    features: FeatureUpdateItem[]
  ) =>
    api
      .put<{ success: boolean; updated: unknown[] }>(
        FEATURES(storyId, itemId),
        { features }
      )
      .then((r) => r.data),

  getFeatures: (storyId: string, itemId: string) =>
    api.get<ItemFeature[]>(FEATURES(storyId, itemId)).then((r) => r.data),

  updateHolder: (storyId: string, itemId: string, data: ItemHolderUpdate) =>
    api
      .put<{
        id: string;
        holder_id: string | null;
        holder_type: string | null;
        updated_at: string | null;
      }>(HOLDER(storyId, itemId), data)
      .then((r) => r.data),

  import: (storyId: string, data: any) =>
    api
      .post<{ success: boolean; imported: number; errors: any[] }>(
        `${BASE(storyId)}/import`,
        data
      )
      .then((r) => r.data),
};
