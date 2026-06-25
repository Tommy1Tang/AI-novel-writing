/**
 * ============================================================
 *  场景 API 模块
 * ============================================================
 *
 * 【学习目标】
 * 本文件演示了"树形结构 + 独立 Axios 实例"的 API 封装：
 * 1. 场景支持树形层级（parent_id 自引用）和扁平列表两种查询
 * 2. 特征值按特征组分组展示（groups 字段）
 * 3. 本文件有独立的 Axios 实例（区别于从 index.ts 导入）
 *
 * 【API 端点对照表】
 *   POST   /api/stories/:id/locations                          → 创建场景
 *   GET    /api/stories/:id/locations?tree=true                → 场景列表（树形）
 *   GET    /api/stories/:id/locations                          → 场景列表（扁平）
 *   GET    /api/stories/:id/locations/:id                      → 场景详情
 *   PUT    /api/stories/:id/locations/:id                      → 更新场景
 *   DELETE /api/stories/:id/locations/:id                      → 删除场景
 *   GET    /api/stories/:id/locations/:id/features             → 获取特征
 *   PUT    /api/stories/:id/locations/:id/features             → 更新特征
 *   POST   /api/stories/:id/locations/import                   → 批量导入
 *
 * 【场景层级结构】
 *   locations 表通过 parent_id 自引用实现树形层级：
 *   - id="1", name="世界", parent_id=null        （顶层场景）
 *   - id="2", name="东域", parent_id="1"          （世界的子场景）
 *   - id="3", name="青石村", parent_id="2"         （东域的子场景）
 *   - id="4", name="林远家", parent_id="3"         （青石村的子场景）
 *
 * 【关于独立 Axios 实例】
 *   本项目大部分 API 模块从 index.ts 导入共用的 api 实例，
 *   locationApi.ts 是唯一一个创建了独立 axios.create 实例的模块。
 *   两种方式效果一样，独立实例的好处是不会被其他模块的拦截器影响，
 *   缺点是多了一个实例占用内存。这里可以视为一种风格选择。
 */

import axios from 'axios';

/** 本模块专用的 Axios 实例（不依赖 index.ts） */
const api = axios.create({
  baseURL: '/api',
  headers: { 'Content-Type': 'application/json' },
});

// ═══════════════════════════════════════════════════════════════
//  类型定义
// ═══════════════════════════════════════════════════════════════

/** 场景数据接口，对应后端 Location 模型 */
export interface Location {
  id: string;
  name: string;
  location_type: string;
  description: string | null;
  parent_id: string | null;
  story_id: string;
  sort_order: number;
  created_at: string;
  updated_at: string;
  children?: Location[];
}

/** 场景树形节点（适配 Ant Design Tree 组件） */
export interface LocationTreeNode {
  key: string;
  title: string;
  location_type: string;
  parent_id: string | null;
  children?: LocationTreeNode[];
  raw: Location;
}

/** 场景特征值 */
export interface LocationFeature {
  id: string;
  location_id: string;
  feature_group: string;
  feature_name: string;
  feature_value: string;
  created_at: string;
  updated_at: string;
}

/** 场景特征响应（含按组分组的特征） */
export interface LocationFeaturesResponse {
  location_id: string;
  features: LocationFeature[];
  groups: Record<string, LocationFeature[]>;
}

/** 创建场景的请求参数 */
export interface CreateLocationPayload {
  name: string;
  location_type: string;
  description?: string;
  parent_id?: string | null;
  sort_order?: number;
}

/** 更新场景的请求参数（全部可选） */
export interface UpdateLocationPayload {
  name?: string;
  location_type?: string;
  description?: string;
  parent_id?: string | null;
  sort_order?: number;
}

/** 批量导入场景的请求参数 */
export interface ImportLocationsPayload {
  locations: CreateLocationPayload[];
}

// ═══════════════════════════════════════════════════════════════
//  端点路径构建
// ═══════════════════════════════════════════════════════════════

const storyLocationsBase = (storyId: string) =>
  `/stories/${storyId}/locations`;

const storyLocationItemBase = (storyId: string, locationId: string) =>
  `/stories/${storyId}/locations/${locationId}`;

// ═══════════════════════════════════════════════════════════════
//  API 封装
// ═══════════════════════════════════════════════════════════════

export const locationApi = {
  create: (storyId: string, data: CreateLocationPayload) =>
    api.post<Location>(storyLocationsBase(storyId), data).then((r) => r.data),

  /** 获取树形结构列表（?tree=true） */
  listTree: (storyId: string) =>
    api
      .get<Location[]>(`${storyLocationsBase(storyId)}?tree=true`)
      .then((r) => r.data),

  /** 获取扁平列表 */
  list: (storyId: string) =>
    api
      .get<Location[]>(storyLocationsBase(storyId))
      .then((r) => r.data),

  get: (storyId: string, locationId: string) =>
    api
      .get<Location>(storyLocationItemBase(storyId, locationId))
      .then((r) => r.data),

  update: (
    storyId: string,
    locationId: string,
    data: UpdateLocationPayload
  ) =>
    api
      .put<Location>(
        storyLocationItemBase(storyId, locationId),
        data
      )
      .then((r) => r.data),

  delete: (storyId: string, locationId: string) =>
    api
      .delete(`/stories/${storyId}/locations/${locationId}`)
      .then((r) => r.data),

  /** 获取场景特征（含按特征组 groups 分组） */
  getFeatures: (storyId: string, locationId: string) =>
    api
      .get<LocationFeaturesResponse>(
        `/stories/${storyId}/locations/${locationId}/features`
      )
      .then((r) => r.data),

  /** 更新场景特征（全量替换） */
  updateFeatures: (
    storyId: string,
    locationId: string,
    features: Partial<LocationFeature>[]
  ) =>
    api
      .put<LocationFeaturesResponse>(
        `/stories/${storyId}/locations/${locationId}/features`,
        { features }
      )
      .then((r) => r.data),

  import: (storyId: string, data: ImportLocationsPayload) =>
    api
      .post<{ success: boolean; imported: number; errors: any[] }>(
        `${storyLocationsBase(storyId)}/import`,
        data
      )
      .then((r) => r.data),
};

export default locationApi;
