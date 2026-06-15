/**
 * 特征管理 API 模块
 *
 * 封装了特征定义和特征组关联的 CRUD 操作。
 * 支持特征组的嵌套结构和特征的多组绑定。
 */

import api from './index';

// ─── 类型定义 ───────────────────────────────────────────────

/** 特征定义数据接口 */
export interface FeatureDefinition {
  id: string;                      // 特征定义唯一标识
  name: string;                    // 特征名称
  definition_type: string;         // 类型：group=分组, feature=特征
  parent_id: string | null;        // 父级 ID（用于特征组嵌套）
  description: string | null;      // 描述
  applies_to: string[];            // 适用实体类型：character/location/item
  data_type: string | null;        // 数据类型：text/number/boolean/enum/list
  config: any;                     // 额外配置
  sort_order: number;              // 排序序号
}

/** 特征组树形结构接口 */
export interface FeatureGroupTree extends FeatureDefinition {
  children?: FeatureGroupTree[];   // 子特征组
}

/** 特征组-特征绑定信息接口 */
export interface FeatureGroupFeatureBinding {
  binding_id: string;              // 绑定 ID
  feature_id: string;              // 特征 ID
  feature_name: string;            // 特征名称
  feature_description: string | null; // 特征描述
  data_type: string | null;        // 数据类型
  config: any;                     // 配置
  sort_order: number;              // 排序
}

/** 特征所属的特征组信息接口 */
export interface FeatureBelongsToGroup {
  binding_id: string;              // 绑定 ID
  group_id: string;                // 特征组 ID
  group_name: string;              // 特征组名称
  group_description: string | null; // 特征组描述
  applies_to: string[];            // 适用类型
  sort_order: number;              // 排序
}

// ─── API 端点路径构建函数 ──────────────────────────────────

/** 构建特征定义基础端点路径 */
const FEATURES_BASE = (storyId: string) => `/stories/${storyId}/features`;

/** 构建特征组-特征关联端点路径 */
const GROUP_FEATURES_BASE = (storyId: string) => `/stories/${storyId}/feature-group-features`;

// ─── API 封装 ───────────────────────────────────────────────

/** 特征管理 API 方法集合 */
export const featureApi = {
  // ─── 特征定义管理 ─────────────────────────────────────────

  /**
   * 获取特征定义列表
   * @param storyId 故事 ID
   * @param definitionType 可选，按定义类型筛选（group/feature）
   * @param appliesTo 可选，按适用类型筛选（character/location/item）
   */
  listDefinitions: (storyId: string, definitionType?: string, appliesTo?: string) => {
    const params: Record<string, string> = {};
    if (definitionType) params.definition_type = definitionType;
    if (appliesTo) params.applies_to = appliesTo;
    return api.get<FeatureDefinition[]>(FEATURES_BASE(storyId), { params }).then((r) => r.data);
  },

  /**
   * 获取特征组树形结构
   * @param storyId 故事 ID
   * @param appliesTo 可选，按适用类型筛选（character/location/item）
   */
  getGroupTree: (storyId: string, appliesTo?: string) => {
    const params: Record<string, string> = {};
    if (appliesTo) params.applies_to = appliesTo;
    return api.get<FeatureGroupTree[]>(`${FEATURES_BASE(storyId)}/groups/tree`, { params }).then((r) => r.data);
  },

  /**
   * 创建特征定义
   * @param storyId 故事 ID
   * @param data 特征定义数据
   */
  createDefinition: (storyId: string, data: {
    name: string;
    definition_type?: string;
    parent_id?: string;
    description?: string;
    applies_to?: string[];
    data_type?: string;
    config?: any;
    sort_order?: number;
  }) => api.post<FeatureDefinition>(FEATURES_BASE(storyId), data).then((r) => r.data),

  /**
   * 更新特征定义
   * @param storyId 故事 ID
   * @param featureId 特征定义 ID
   * @param data 更新数据
   */
  updateDefinition: (storyId: string, featureId: string, data: Partial<FeatureDefinition>) =>
    api.put<FeatureDefinition>(`${FEATURES_BASE(storyId)}/${featureId}`, data).then((r) => r.data),

  /**
   * 删除特征定义
   * @param storyId 故事 ID
   * @param featureId 特征定义 ID
   */
  deleteDefinition: (storyId: string, featureId: string) =>
    api.delete(`${FEATURES_BASE(storyId)}/${featureId}`).then((r) => r.data),

  /**
   * 批量导入特征定义
   * @param storyId 故事 ID
   * @param data 特征定义数据
   */
  importDefinitions: (storyId: string, data: { feature_definitions: FeatureDefinition[] }) =>
    api.post<{ success: boolean; imported: number; errors: any[] }>(`${FEATURES_BASE(storyId)}/import`, data).then((r) => r.data),

  // ─── 特征组-特征关联管理 ─────────────────────────────────

  /**
   * 获取特征组下的所有特征
   * @param storyId 故事 ID
   * @param groupId 特征组 ID
   */
  getGroupFeatures: (storyId: string, groupId: string) =>
    api.get<FeatureGroupFeatureBinding[]>(`${GROUP_FEATURES_BASE(storyId)}/groups/${groupId}/features`).then((r) => r.data),

  /**
   * 获取特征所属的所有特征组
   * @param storyId 故事 ID
   * @param featureId 特征 ID
   */
  getFeatureGroups: (storyId: string, featureId: string) =>
    api.get<FeatureBelongsToGroup[]>(`${GROUP_FEATURES_BASE(storyId)}/features/${featureId}/groups`).then((r) => r.data),

  /**
   * 绑定特征到特征组
   * @param storyId 故事 ID
   * @param data 绑定数据
   */
  bindFeature: (storyId: string, data: { group_id: string; feature_id: string; sort_order?: number }) =>
    api.post(`${GROUP_FEATURES_BASE(storyId)}/bind`, data).then((r) => r.data),

  /**
   * 批量绑定特征到特征组
   * @param storyId 故事 ID
   * @param data 批量绑定数据
   */
  bindFeaturesBatch: (storyId: string, data: { group_id: string; feature_ids: string[] }) =>
    api.post(`${GROUP_FEATURES_BASE(storyId)}/bind-batch`, data).then((r) => r.data),

  /**
   * 解绑特征和特征组
   * @param storyId 故事 ID
   * @param data 解绑数据
   */
  unbindFeature: (storyId: string, data: { group_id: string; feature_id: string }) =>
    api.delete(`${GROUP_FEATURES_BASE(storyId)}/unbind`, { data }).then((r) => r.data),

  /**
   * 批量更新特征组的特征列表
   * @param storyId 故事 ID
   * @param groupId 特征组 ID
   * @param data 特征 ID 列表
   */
  updateGroupFeatures: (storyId: string, groupId: string, data: { feature_ids: string[] }) =>
    api.put(`${GROUP_FEATURES_BASE(storyId)}/groups/${groupId}/features`, data).then((r) => r.data),

  /**
   * 清空特征组下的所有特征绑定
   * @param storyId 故事 ID
   * @param groupId 特征组 ID
   */
  clearGroupFeatures: (storyId: string, groupId: string) =>
    api.delete(`${GROUP_FEATURES_BASE(storyId)}/groups/${groupId}/features`).then((r) => r.data),
};
