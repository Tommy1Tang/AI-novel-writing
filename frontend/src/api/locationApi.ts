import axios from 'axios';

const api = axios.create({
  baseURL: '/api',
  headers: { 'Content-Type': 'application/json' },
});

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

export interface LocationTreeNode {
  key: string;
  title: string;
  location_type: string;
  parent_id: string | null;
  children?: LocationTreeNode[];
  raw: Location;
}

export interface LocationFeature {
  id: string;
  location_id: string;
  feature_group: string;
  feature_name: string;
  feature_value: string;
  created_at: string;
  updated_at: string;
}

export interface LocationFeaturesResponse {
  location_id: string;
  features: LocationFeature[];
  groups: Record<string, LocationFeature[]>;
}

export interface CreateLocationPayload {
  name: string;
  location_type: string;
  description?: string;
  parent_id?: string | null;
  sort_order?: number;
}

export interface UpdateLocationPayload {
  name?: string;
  location_type?: string;
  description?: string;
  parent_id?: string | null;
  sort_order?: number;
}

export interface ImportLocationsPayload {
  locations: CreateLocationPayload[];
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
    api.post<Location[]>(`${storyLocationsBase(storyId)}/import`, data).then(r => r.data),
};

export default locationApi;
