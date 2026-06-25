/**
 * ============================================================
 *  场景状态管理 Store (Zustand)
 * ============================================================
 *
 * 【学习目标】
 * 本文件演示了树形结构数据的场景状态管理：
 * 1. locationTree（树形结构）用于 Ant Design Tree 组件展示层级关系
 * 2. locations（扁平列表）用于 Select 下拉选择器
 * 3. 父场景 children 字段递归包含子场景
 * 4. 创建/更新/删除后自动刷新树形数据
 * 5. 场景特征管理（EAV 模式 + 按特征组分类展示）
 *
 * 【数据流】
 *   场景管理页面
 *     │  fetchLocationTree / fetchLocations
 *     ▼
 *   LocationStore（本文件）
 *     │  locationApi.listTree() / locationApi.list()
 *     ▼
 *   api/locationApi.ts
 *     │  GET /api/stories/:id/locations?tree=true （树形）
 *     │  GET /api/stories/:id/locations （扁平）
 *     ▼
 *   后端 → SQLite（locations 表通过 parent_id 自引用实现层级）
 *
 * 【场景层级结构】
 *   Location 表通过 parent_id 字段实现自引用：
 *   世界（parent_id=null）
 *     ├── 东域（parent_id=世界.id）
 *     │   ├── 青石村（parent_id=东域.id）
 *     │   └── 青云宗（parent_id=东域.id）
 *     └── 西域（parent_id=世界.id）
 *         └── 荒漠（parent_id=西域.id）
 */

import { create } from 'zustand';
import {
  locationApi,
  type Location,
  type LocationFeature,
  type LocationFeaturesResponse,
} from '../api/locationApi';
import type {
  CreateLocationPayload,
  UpdateLocationPayload,
} from '../api/locationApi';

/**
 * LocationStore 接口定义
 */
interface LocationStore {
  /** 树形场景数据 —— 展示场景层级关系（带 children 递归） */
  locationTree: Location[];
  /** 扁平化场景列表 —— 用于 Select 下拉选择等简单场景 */
  locations: Location[];
  /** 当前查看的场景详情 */
  currentLocation: Location | null;
  /** 当前场景的特征值（包含按特征组分组的 groups 字段） */
  features: LocationFeaturesResponse | null;
  /** 列表/详情加载状态 */
  loading: boolean;
  /** 特征数据加载状态 */
  featuresLoading: boolean;

  /** 获取树形场景列表 ⇒ GET /api/stories/:id/locations?tree=true */
  fetchLocationTree: (storyId: string) => Promise<void>;
  /** 获取扁平场景列表 ⇒ GET /api/stories/:id/locations */
  fetchLocations: (storyId: string) => Promise<void>;
  /** 获取单个场景详情 ⇒ GET /api/stories/:id/locations/:locationId */
  fetchLocation: (storyId: string, locationId: string) => Promise<void>;
  /** 创建场景（自动刷新树形数据） */
  createLocation: (
    storyId: string,
    data: CreateLocationPayload
  ) => Promise<Location>;
  /** 更新场景（自动刷新树形数据） */
  updateLocation: (
    storyId: string,
    locationId: string,
    data: UpdateLocationPayload
  ) => Promise<Location>;
  /** 删除场景（自动刷新树形数据） */
  deleteLocation: (storyId: string, locationId: string) => Promise<void>;
  /** 获取场景的特征值（含分组信息） */
  fetchFeatures: (storyId: string, locationId: string) => Promise<void>;
  /** 更新场景特征值（全量替换） */
  updateFeatures: (
    storyId: string,
    locationId: string,
    features: Partial<LocationFeature>[]
  ) => Promise<void>;
  /** 批量导入场景（支持 JSON 数组） */
  importLocations: (
    storyId: string,
    locations: CreateLocationPayload[]
  ) => Promise<{ success: boolean; imported: number; errors: any[] }>;
  /** 清除当前场景（离开详情页时调用） */
  clearCurrentLocation: () => void;
  /** 清除特征数据 */
  clearFeatures: () => void;
  /** 清空列表数据（切换故事时调用） */
  clearLocations: () => void;
}

/**
 * ============================================================
 *  创建 LocationStore
 * ============================================================
 *
 * 【关键设计】
 * 创建/更新/删除操作后都会刷新树形数据（重新调用 listTree API），
 * 这是因为树形结构的变化（如新增子场景）很难用纯前端逻辑同步，
 * 重新请求后端获得最新数据是最可靠的方式。
 * 代价是多一次 HTTP 请求，但保证了数据一致性。
 */
export const useLocationStore = create<LocationStore>((set) => ({
  locationTree: [],
  locations: [],
  currentLocation: null,
  features: null,
  loading: false,
  featuresLoading: false,

  // ============================================================
  //  fetchLocationTree —— 获取树形场景列表
  //  ?tree=true 参数告知后端返回嵌套结构（children 字段）
  // ============================================================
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

  // ============================================================
  //  fetchLocations —— 获取扁平场景列表
  //  用于下拉框等不需要层级关系的展示场景
  // ============================================================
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

  // ============================================================
  //  fetchLocation —— 获取场景详情
  // ============================================================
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

  // ============================================================
  //  createLocation —— 创建场景
  //  创建后自动刷新树形数据以反映新的层级关系
  // ============================================================
  createLocation: async (storyId: string, data: CreateLocationPayload) => {
    const location = await locationApi.create(storyId, data);
    // 创建后刷新树形列表（因为新场景可能有父场景，影响整体树结构）
    const tree = await locationApi.listTree(storyId);
    set({ locationTree: tree });
    return location;
  },

  // ============================================================
  //  updateLocation —— 更新场景
  //  更新后同时刷新树形数据（因为可能修改了 parent_id 或名称）
  // ============================================================
  updateLocation: async (
    storyId: string,
    locationId: string,
    data: UpdateLocationPayload
  ) => {
    const location = await locationApi.update(storyId, locationId, data);
    set({ currentLocation: location });
    // 更新后刷新树（因为 parent_id 可能变了）
    const tree = await locationApi.listTree(storyId);
    set({ locationTree: tree });
    return location;
  },

  // ============================================================
  //  deleteLocation —— 删除场景
  //  如果删除的是当前查看的场景，清除 currentLocation
  // ============================================================
  deleteLocation: async (storyId: string, locationId: string) => {
    await locationApi.delete(storyId, locationId);
    // 如果当前查看的场景恰好被删除，清空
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

  // ============================================================
  //  fetchFeatures —— 获取场景特征值
  //
  //  返回格式：LocationFeaturesResponse
  //  {
  //    location_id: string,
  //    features: LocationFeature[],          // 所有特征
  //    groups: { [groupName]: LocationFeature[] }  // 按特征分组
  //  }
  // ============================================================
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

  // ============================================================
  //  updateFeatures —— 更新场景特征值（全量替换）
  //  前端传入所有特征的新值列表，后端整体替换
  // ============================================================
  updateFeatures: async (
    storyId: string,
    locationId: string,
    features: Partial<LocationFeature>[]
  ) => {
    const result = await locationApi.updateFeatures(
      storyId,
      locationId,
      features
    );
    set({ features: result });
  },

  // ============================================================
  //  importLocations —— 批量导入场景
  //  导入后刷新树形数据以更新视图
  // ============================================================
  importLocations: async (
    storyId: string,
    locations: CreateLocationPayload[]
  ) => {
    const result = await locationApi.import(storyId, { locations });
    if (!result.success && result.imported === 0) {
      throw new Error(result.errors?.join(', ') || '导入失败');
    }
    const tree = await locationApi.listTree(storyId);
    set({ locationTree: tree });
    return result;
  },

  // ── 以下为纯本地状态清理方法 ──

  clearCurrentLocation: () => set({ currentLocation: null }),
  clearFeatures: () => set({ features: null }),
  clearLocations: () => set({ locationTree: [], locations: [] }),
}));
