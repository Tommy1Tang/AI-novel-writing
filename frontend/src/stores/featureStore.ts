/**
 * 特征管理状态管理 Store
 *
 * 使用 Zustand 管理特征定义和特征组关联的全局状态。
 * 支持特征组的嵌套结构和特征的多组绑定。
 */

import { create } from 'zustand';
import {
  featureApi,
  type FeatureDefinition,
  type FeatureGroupTree,
  type FeatureGroupFeatureBinding,
  type FeatureBelongsToGroup,
} from '../api/featureApi';

interface FeatureStore {
  // ── 特征定义列表 ──
  definitions: FeatureDefinition[];
  definitionsLoading: boolean;

  // ── 特征组树形结构 ──
  groupTree: FeatureGroupTree[];
  groupTreeLoading: boolean;

  // ── 当前选中的特征组的特征列表 ──
  currentGroupFeatures: FeatureGroupFeatureBinding[];
  currentGroupFeaturesLoading: boolean;

  // ── 当前选中的特征所属的特征组列表 ──
  currentFeatureGroups: FeatureBelongsToGroup[];
  currentFeatureGroupsLoading: boolean;

  // ── Actions ──
  fetchDefinitions: (storyId: string, definitionType?: string, appliesTo?: string) => Promise<void>;
  fetchGroupTree: (storyId: string, appliesTo?: string) => Promise<void>;
  fetchGroupFeatures: (storyId: string, groupId: string) => Promise<void>;
  fetchFeatureGroups: (storyId: string, featureId: string) => Promise<void>;

  createDefinition: (storyId: string, data: {
    name: string;
    definition_type?: string;
    parent_id?: string;
    description?: string;
    applies_to?: string[];
    data_type?: string;
    config?: any;
  }) => Promise<FeatureDefinition>;

  updateDefinition: (storyId: string, featureId: string, data: Partial<FeatureDefinition>) => Promise<void>;
  deleteDefinition: (storyId: string, featureId: string) => Promise<void>;
  importDefinitions: (storyId: string, file: File) => Promise<{ imported: number; skipped: number }>;

  bindFeature: (storyId: string, groupId: string, featureId: string) => Promise<void>;
  bindFeaturesBatch: (storyId: string, groupId: string, featureIds: string[]) => Promise<void>;
  unbindFeature: (storyId: string, groupId: string, featureId: string) => Promise<void>;
  updateGroupFeatures: (storyId: string, groupId: string, featureIds: string[]) => Promise<void>;
  clearGroupFeatures: (storyId: string, groupId: string) => Promise<void>;

  clearCurrent: () => void;
}

export const useFeatureStore = create<FeatureStore>((set, get) => ({
  definitions: [],
  definitionsLoading: false,
  groupTree: [],
  groupTreeLoading: false,
  currentGroupFeatures: [],
  currentGroupFeaturesLoading: false,
  currentFeatureGroups: [],
  currentFeatureGroupsLoading: false,

  fetchDefinitions: async (storyId: string, definitionType?: string, appliesTo?: string) => {
    set({ definitionsLoading: true });
    try {
      const data = await featureApi.listDefinitions(storyId, definitionType, appliesTo);
      set({ definitions: data, definitionsLoading: false });
    } catch (error) {
      set({ definitionsLoading: false });
      throw error;
    }
  },

  fetchGroupTree: async (storyId: string, appliesTo?: string) => {
    set({ groupTreeLoading: true });
    try {
      const data = await featureApi.getGroupTree(storyId, appliesTo);
      set({ groupTree: data, groupTreeLoading: false });
    } catch (error) {
      set({ groupTreeLoading: false });
      throw error;
    }
  },

  fetchGroupFeatures: async (storyId: string, groupId: string) => {
    set({ currentGroupFeaturesLoading: true });
    try {
      const data = await featureApi.getGroupFeatures(storyId, groupId);
      set({ currentGroupFeatures: data, currentGroupFeaturesLoading: false });
    } catch (error) {
      set({ currentGroupFeaturesLoading: false });
      throw error;
    }
  },

  fetchFeatureGroups: async (storyId: string, featureId: string) => {
    set({ currentFeatureGroupsLoading: true });
    try {
      const data = await featureApi.getFeatureGroups(storyId, featureId);
      set({ currentFeatureGroups: data, currentFeatureGroupsLoading: false });
    } catch (error) {
      set({ currentFeatureGroupsLoading: false });
      throw error;
    }
  },

  createDefinition: async (storyId, data) => {
    const definition = await featureApi.createDefinition(storyId, data);
    set((state) => ({ definitions: [...state.definitions, definition] }));
    return definition;
  },

  updateDefinition: async (storyId, featureId, data) => {
    const updated = await featureApi.updateDefinition(storyId, featureId, data);
    set((state) => ({
      definitions: state.definitions.map((d) => (d.id === featureId ? updated : d)),
    }));
  },

  deleteDefinition: async (storyId, featureId) => {
    await featureApi.deleteDefinition(storyId, featureId);
    set((state) => ({
      definitions: state.definitions.filter((d) => d.id !== featureId),
    }));
  },

  importDefinitions: async (storyId, file) => {
    const text = await file.text();
    const data = JSON.parse(text);
    const result = await featureApi.importDefinitions(storyId, data);
    // 导入后刷新列表
    const { fetchDefinitions } = get();
    await fetchDefinitions(storyId);
    return { imported: result.imported, skipped: result.errors?.length || 0 };
  },

  bindFeature: async (storyId, groupId, featureId) => {
    await featureApi.bindFeature(storyId, { group_id: groupId, feature_id: featureId });
    // 刷新当前特征组的特征列表
    const { fetchGroupFeatures } = get();
    await fetchGroupFeatures(storyId, groupId);
  },

  bindFeaturesBatch: async (storyId, groupId, featureIds) => {
    await featureApi.bindFeaturesBatch(storyId, { group_id: groupId, feature_ids: featureIds });
    // 刷新当前特征组的特征列表
    const { fetchGroupFeatures } = get();
    await fetchGroupFeatures(storyId, groupId);
  },

  unbindFeature: async (storyId, groupId, featureId) => {
    await featureApi.unbindFeature(storyId, { group_id: groupId, feature_id: featureId });
    // 刷新当前特征组的特征列表
    const { fetchGroupFeatures } = get();
    await fetchGroupFeatures(storyId, groupId);
  },

  updateGroupFeatures: async (storyId, groupId, featureIds) => {
    await featureApi.updateGroupFeatures(storyId, groupId, { feature_ids: featureIds });
    // 刷新当前特征组的特征列表
    const { fetchGroupFeatures } = get();
    await fetchGroupFeatures(storyId, groupId);
  },

  clearGroupFeatures: async (storyId, groupId) => {
    await featureApi.clearGroupFeatures(storyId, groupId);
    set({ currentGroupFeatures: [] });
  },

  clearCurrent: () => {
    set({
      currentGroupFeatures: [],
      currentFeatureGroups: [],
    });
  },
}));
