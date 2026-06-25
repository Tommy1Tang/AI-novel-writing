/**
 * ============================================================
 *  特征管理 API 模块
 * ============================================================
 *
 * 【学习目标】
 * 本文件演示了"元数据管理"的 API 封装：
 * 1. 特征定义（FeatureDefinition）的 CRUD
 * 2. 特征组（Group）的树形结构查询
 * 3. 特征组与特征的多对多关联管理（绑定/解绑/批量操作）
 * 4. 条件查询参数（definitionType, appliesTo）
 *
 * 【EAV 模式说明】
 *   FeatureDefinition 是 EAV 模式的 Attribute（属性定义）层：
 *   - definition_type = 'group' → 特征组（如"基础信息"）
 *   - definition_type = 'feature' → 具体特征（如"年龄""境界"）
 *   - parent_id 实现特征组的嵌套层级
 *
 * 【特征组与特征的多对多关系】
 *   一个特征组可以包含多个特征；
 *   一个特征可以属于多个特征组。
 *   通过 feature_group_features 关联表实现。
 *
 * 【API 端点对照表】
 *   特征定义管理：
 *     GET    /api/stories/:id/features                  → 列表（可选 ?definition_type=&applies_to=）
 *     GET    /api/stories/:id/features/groups/tree      → 特征组树形结构
 *     POST   /api/stories/:id/features                  → 创建
 *     PUT    /api/stories/:id/features/:id              → 更新
 *     DELETE /api/stories/:id/features/:id              → 删除
 *     POST   /api/stories/:id/features/import           → 批量导入
 *
 *   特征组-特征关联管理：
 *     GET    /api/stories/:id/feature-group-features/groups/:id/features  → 特征组的特征列表
 *     GET    /api/stories/:id/feature-group-features/features/:id/groups  → 特征所属的特征组
 *     POST   /api/stories/:id/feature-group-features/bind                 → 绑定
 *     POST   /api/stories/:id/feature-group-features/bind-batch           → 批量绑定
 *     DELETE /api/stories/:id/feature-group-features/unbind               → 解绑
 *     PUT    /api/stories/:id/feature-group-features/groups/:id/features  → 全量更新
 *     DELETE /api/stories/:id/feature-group-features/groups/:id/features  → 清空
 */

import api from './index';

// ═══════════════════════════════════════════════════════════════
//  类型定义
// ═══════════════════════════════════════════════════════════════

/** 特征定义数据接口 */
export interface FeatureDefinition {
  id: string;
  name: string;
  definition_type: string;
  parent_id: string | null;
  description: string | null;
  applies_to: string[];
  data_type: string | null;
  config: any;
  sort_order: number;
}

/** 特征组树形结构（递归包含 children） */
export interface FeatureGroupTree extends FeatureDefinition {
  children?: FeatureGroupTree[];
}

/** 特征组中绑定的特征信息 */
export interface FeatureGroupFeatureBinding {
  binding_id: string;
  feature_id: string;
  feature_name: string;
  feature_description: string | null;
  data_type: string | null;
  config: any;
  sort_order: number;
}

/** 特征所属的特征组信息 */
export interface FeatureBelongsToGroup {
  binding_id: string;
  group_id: string;
  group_name: string;
  group_description: string | null;
  applies_to: string[];
  sort_order: number;
}

// ═══════════════════════════════════════════════════════════════
//  端点路径构建函数
// ═══════════════════════════════════════════════════════════════

const FEATURES_BASE = (storyId: string) => `/stories/${storyId}/features`;
const GROUP_FEATURES_BASE = (storyId: string) =>
  `/stories/${storyId}/feature-group-features`;

// ═══════════════════════════════════════════════════════════════
//  API 封装
// ═══════════════════════════════════════════════════════════════

export const featureApi = {
  // ── 特征定义管理 ──

  /**
   * 获取特征定义列表
   * @param definitionType 按类型筛选：'group' | 'feature'
   * @param appliesTo 按适用实体筛选：'character' | 'location' | 'item'
   */
  listDefinitions: (
    storyId: string,
    definitionType?: string,
    appliesTo?: string
  ) => {
    const params: Record<string, string> = {};
    if (definitionType) params.definition_type = definitionType;
    if (appliesTo) params.applies_to = appliesTo;
    return api
      .get<FeatureDefinition[]>(FEATURES_BASE(storyId), { params })
      .then((r) => r.data);
  },

  /**
   * 获取特征组树形结构
   * @param appliesTo 可选，按适用实体类型筛选
   */
  getGroupTree: (storyId: string, appliesTo?: string) => {
    const params: Record<string, string> = {};
    if (appliesTo) params.applies_to = appliesTo;
    return api
      .get<FeatureGroupTree[]>(
        `${FEATURES_BASE(storyId)}/groups/tree`,
        { params }
      )
      .then((r) => r.data);
  },

  createDefinition: (
    storyId: string,
    data: {
      name: string;
      definition_type?: string;
      parent_id?: string;
      description?: string;
      applies_to?: string[];
      data_type?: string;
      config?: any;
      sort_order?: number;
    }
  ) =>
    api
      .post<FeatureDefinition>(FEATURES_BASE(storyId), data)
      .then((r) => r.data),

  updateDefinition: (
    storyId: string,
    featureId: string,
    data: Partial<FeatureDefinition>
  ) =>
    api
      .put<FeatureDefinition>(
        `${FEATURES_BASE(storyId)}/${featureId}`,
        data
      )
      .then((r) => r.data),

  deleteDefinition: (storyId: string, featureId: string) =>
    api
      .delete(`${FEATURES_BASE(storyId)}/${featureId}`)
      .then((r) => r.data),

  importDefinitions: (
    storyId: string,
    data: { feature_definitions: FeatureDefinition[] }
  ) =>
    api
      .post<{ success: boolean; imported: number; errors: any[] }>(
        `${FEATURES_BASE(storyId)}/import`,
        data
      )
      .then((r) => r.data),

  // ── 特征组-特征关联管理 ──

  getGroupFeatures: (storyId: string, groupId: string) =>
    api
      .get<FeatureGroupFeatureBinding[]>(
        `${GROUP_FEATURES_BASE(storyId)}/groups/${groupId}/features`
      )
      .then((r) => r.data),

  getFeatureGroups: (storyId: string, featureId: string) =>
    api
      .get<FeatureBelongsToGroup[]>(
        `${GROUP_FEATURES_BASE(storyId)}/features/${featureId}/groups`
      )
      .then((r) => r.data),

  bindFeature: (
    storyId: string,
    data: { group_id: string; feature_id: string; sort_order?: number }
  ) =>
    api
      .post(`${GROUP_FEATURES_BASE(storyId)}/bind`, data)
      .then((r) => r.data),

  bindFeaturesBatch: (
    storyId: string,
    data: { group_id: string; feature_ids: string[] }
  ) =>
    api
      .post(`${GROUP_FEATURES_BASE(storyId)}/bind-batch`, data)
      .then((r) => r.data),

  unbindFeature: (
    storyId: string,
    data: { group_id: string; feature_id: string }
  ) =>
    api
      .delete(`${GROUP_FEATURES_BASE(storyId)}/unbind`, { data })
      .then((r) => r.data),

  /**
   * 全量更新特征组的特征列表
   * 替换整个特征列表，旧的不在列表中的特征会被移除
   */
  updateGroupFeatures: (
    storyId: string,
    groupId: string,
    data: { feature_ids: string[] }
  ) =>
    api
      .put(
        `${GROUP_FEATURES_BASE(storyId)}/groups/${groupId}/features`,
        data
      )
      .then((r) => r.data),

  clearGroupFeatures: (storyId: string, groupId: string) =>
    api
      .delete(
        `${GROUP_FEATURES_BASE(storyId)}/groups/${groupId}/features`
      )
      .then((r) => r.data),
};
