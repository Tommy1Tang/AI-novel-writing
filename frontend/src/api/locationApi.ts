/**
 * 场景 API 封装模块
 *
 * 提供场景（Location）的 HTTP 接口封装。
 * 场景支持树形层级结构（通过 parent_id 关联），
 * 具有自定义特征系统（EAV 模式），支持批量导入。
 */

import axios from 'axios';

/** axios 实例，baseURL 通过 Vite 代理转发到后端 */
const api = axios.create({
  baseURL: '/api',
  headers: { 'Content-Type': 'application/json' },
});

/** 场景数据接口（对应后端 Location 模型） */
export interface Location {
  id: string;                  // 场景 ID
  name: string;                // 场景名称
  location_type: string;       // 场景类型（如 village/city/forest）
  description: string | null;  // 场景描述
  parent_id: string | null;    // 父场景 ID（支持层级结构）
  story_id: string;            // 所属故事 ID
  sort_order: number;          // 排序序号
  created_at: string;          // 创建时间
  updated_at: string;          // 更新时间
  children?: Location[];       // 子场景列表（树形查询时填充）
}

/** 场景树形节点接口（用于 Ant Design Tree 组件） */
export interface LocationTreeNode {
  key: string;                 // 节点 key
  title: string;               // 显示标题
  location_type: string;       // 场景类型
  parent_id: string | null;    // 父节点 ID
  children?: LocationTreeNode[]; // 子节点
  raw: Location;               // 原始场景数据
}

/** 场景特征数据接口 */
export interface LocationFeature {
  id: string;                  // 特征 ID
  location_id: string;         // 关联场景 ID
  feature_group: string;       // 特征组名
  feature_name: string;        // 特征名
  feature_value: string;       // 特征值
  created_at: string;          // 创建时间
  updated_at: string;          // 更新时间
}

/** 场景特征列表响应 */
export interface LocationFeaturesResponse {
  location_id: string;                         // 场景 ID
  features: LocationFeature[];                  // 全部特征列表
  groups: Record<string, LocationFeature[]>;    // 按特征组分组的特征
}

/** 创建场景的请求参数 */
export interface CreateLocationPayload {
  name: string;              // 场景名称（必填）
  location_type: string;     // 场景类型（必填）
  description?: string;       // 场景描述
  parent_id?: string | null; // 父场景 ID
  sort_order?: number;       // 排序序号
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
  locations: CreateLocationPayload[];  // 场景数组
}

const storyLocationsBase = (storyId: string) =>
  `/stories/${storyId}/locations`;

const storyLocationItemBase = (storyId: string, locationId: string) =>
  `/stories/${storyId}/locations/${locationId}`;

export const locationApi = {
  /** 创建场景 */
  create: (storyId: string, data: CreateLocationPayload) =>
    api.post<Location>(storyLocationsBase(storyId), data).then(r => r.data),

  /** 获取场景列表（树形结构） */
  listTree: (storyId: string) =>
    api.get<Location[]>(`${storyLocationsBase(storyId)}?tree=true`).then(r => r.data),

  /** 获取场景列表（平铺） */
  list: (storyId: string) =>
    api.get<Location[]>(storyLocationsBase(storyId)).then(r => r.data),

  /** 获取单个场景 */
  get: (storyId: string, locationId: string) =>
    api.get<Location>(storyLocationItemBase(storyId, locationId)).then(r => r.data),

  /** 更新场景 */
  update: (storyId: string, locationId: string, data: UpdateLocationPayload) =>
    api.put<Location>(storyLocationItemBase(storyId, locationId), data).then(r => r.data),

  /** 删除场景 */
  delete: (storyId: string, locationId: string) =>
    api.delete(`/stories/${storyId}/locations/${locationId}`).then(r => r.data),

  /** 获取场景特征 */
  getFeatures: (storyId: string, locationId: string) =>
    api.get<LocationFeaturesResponse>(
      `/stories/${storyId}/locations/${locationId}/features`
    ).then(r => r.data),

  /** 更新场景特征（全量替换） */
  updateFeatures: (storyId: string, locationId: string, features: Partial<LocationFeature>[]) =>
    api.put<LocationFeaturesResponse>(
      `/stories/${storyId}/locations/${locationId}/features`,
      { features }
    ).then(r => r.data),

  /** 批量导入场景 */
  import: (storyId: string, data: ImportLocationsPayload) =>
    api.post<{ success: boolean; imported: number; errors: any[] }>(`${storyLocationsBase(storyId)}/import`, data).then(r => r.data),
};

export default locationApi;
