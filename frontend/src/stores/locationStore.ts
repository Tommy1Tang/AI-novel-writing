/**
 * 场景状态管理 Store
 *
 * 使用 Zustand 管理场景相关的全局状态，包括：
 * - 树形场景列表（支持层级结构）
 * - 扁平化场景列表
 * - 当前查看的场景详情
 * - 场景特征数据
 * - 批量导入功能
 */

import { create } from 'zustand';
import {
  locationApi,
  type Location,
  type LocationFeature,
  type LocationFeaturesResponse,
} from '../api/locationApi';
import type { CreateLocationPayload, UpdateLocationPayload } from '../api/locationApi';

interface LocationStore {
  /** 树形场景数据 */
  locationTree: Location[];
  /** 扁平化场景列表 */
  locations: Location[];
  /** 当前查看的场景 */
  currentLocation: Location | null;
  /** 当前场景的特征 */
  features: LocationFeaturesResponse | null;
  /** 加载状态 */
  loading: boolean;
  /** 特征加载状态 */
  featuresLoading: boolean;

  /** 获取树形场景列表 */
  fetchLocationTree: (storyId: string) => Promise<void>;
  /** 获取扁平场景列表 */
  fetchLocations: (storyId: string) => Promise<void>;
  /** 获取单个场景 */
  fetchLocation: (storyId: string, locationId: string) => Promise<void>;
  /** 创建场景 */
  createLocation: (
    storyId: string,
    data: CreateLocationPayload
  ) => Promise<Location>;
  /** 更新场景 */
  updateLocation: (
    storyId: string,
    locationId: string,
    data: UpdateLocationPayload
  ) => Promise<Location>;
  /** 删除场景 */
  deleteLocation: (storyId: string, locationId: string) => Promise<void>;
  /** 获取场景特征 */
  fetchFeatures: (storyId: string, locationId: string) => Promise<void>;
  /** 更新场景特征 */
  updateFeatures: (
    storyId: string,
    locationId: string,
    features: Partial<LocationFeature>[]
  ) => Promise<void>;
  /** 批量导入场景 */
  importLocations: (
    storyId: string,
    locations: CreateLocationPayload[]
  ) => Promise<{ success: boolean; imported: number; errors: any[] }>;
  /** 清除当前场景 */
  clearCurrentLocation: () => void;
  /** 清除特征数据 */
  clearFeatures: () => void;
  /** 清空列表 */
  clearLocations: () => void;
}

export const useLocationStore = create<LocationStore>((set) => ({
  locationTree: [],
  locations: [],
  currentLocation: null,
  features: null,
  loading: false,
  featuresLoading: false,

  fetchLocationTree: async (storyId: string) => {
    set({ loading: true });
    try {
      const tree = await locationApi.listTree(storyId);
      set({ locationTree: tree, loading: false });
    } catch (error) {
      set({ loading: false });
      throw error;
    }
  },

  fetchLocations: async (storyId: string) => {
    set({ loading: true });
    try {
      const locations = await locationApi.list(storyId);
      set({ locations, loading: false });
    } catch (error) {
      set({ loading: false });
      throw error;
    }
  },

  fetchLocation: async (storyId: string, locationId: string) => {
    set({ loading: true });
    try {
      const location = await locationApi.get(storyId, locationId);
      set({ currentLocation: location, loading: false });
    } catch (error) {
      set({ loading: false });
      throw error;
    }
  },

  createLocation: async (storyId: string, data: CreateLocationPayload) => {
    const location = await locationApi.create(storyId, data);
    // 刷新树形数据
    const tree = await locationApi.listTree(storyId);
    set({ locationTree: tree });
    return location;
  },

  updateLocation: async (
    storyId: string,
    locationId: string,
    data: UpdateLocationPayload
  ) => {
    const location = await locationApi.update(storyId, locationId, data);
    set({ currentLocation: location });
    // 刷新树形数据
    const tree = await locationApi.listTree(storyId);
    set({ locationTree: tree });
    return location;
  },

  deleteLocation: async (storyId: string, locationId: string) => {
    await locationApi.delete(storyId, locationId);
    set((state) => ({
      currentLocation:
        state.currentLocation?.id === locationId
          ? null
          : state.currentLocation,
    }));
    // 刷新树形数据
    const tree = await locationApi.listTree(storyId);
    set({ locationTree: tree });
  },

  fetchFeatures: async (storyId: string, locationId: string) => {
    set({ featuresLoading: true });
    try {
      const features = await locationApi.getFeatures(storyId, locationId);
      set({ features, featuresLoading: false });
    } catch (error) {
      set({ featuresLoading: false });
      throw error;
    }
  },

  updateFeatures: async (
    storyId: string,
    locationId: string,
    features: Partial<LocationFeature>[]
  ) => {
    const result = await locationApi.updateFeatures(storyId, locationId, features);
    set({ features: result });
  },

  importLocations: async (storyId: string, locations: CreateLocationPayload[]) => {
    const result = await locationApi.import(storyId, { locations });
    // 检查导入结果
    if (!result.success && result.imported === 0) {
      throw new Error(result.errors?.join(', ') || '导入失败');
    }
    // 刷新树形数据
    const tree = await locationApi.listTree(storyId);
    set({ locationTree: tree });
    return result;
  },

  clearCurrentLocation: () => set({ currentLocation: null }),
  clearFeatures: () => set({ features: null }),
  clearLocations: () => set({ locationTree: [], locations: [] }),
}));
