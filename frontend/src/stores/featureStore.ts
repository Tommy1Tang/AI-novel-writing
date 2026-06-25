/**
 * ============================================================
 *  特征管理 Store (Zustand)
 * ============================================================
 *
 * 【学习目标】
 * 本文件演示了元数据管理（Meta-data Management）的状态模式：
 * 1. 特征定义（FeatureDefinition）—— 定义"有哪些字段"
 * 2. 特征组树（FeatureGroupTree）—— 特征的分组结构
 * 3. 特征-特征组绑定（多对多关系）
 * 4. 使用 get() 实现"调用 API 后刷新列表"的连锁操作
 *
 * 【EAV 模式说明】
 * 本系统采用 EAV（Entity-Attribute-Value）模式：
 * - FeatureDefinition = Attribute（属性定义，如"年龄""境界"）
 * - FeatureGroup = 属性分组（如"基础信息""能力属性"）
 * - EntityFeature = Value（实体-属性-值关联，存在具体角色/场景的值）
 * 这样用户可以在不修改数据库表结构的情况下动态添加字段。
 *
 * 【数据流】
 *   特征管理页面
 *     │  fetchDefinitions / fetchGroupTree
 *     ▼
 *   FeatureStore（本文件）
 *     │  featureApi.listDefinitions() / featureApi.getGroupTree()
 *     ▼
 *   api/featureApi.ts
 *     │  GET /api/stories/:id/features
 *     │  GET /api/stories/:id/features/groups/tree
 *     ▼
 *   后端 → SQLite（feature_definitions 表）
 *
 * 【特征组与特征的多对多关系】
 *   feature_groups（特征组）←→ feature_group_features（关联表）←→ feature_definitions（特征定义）
 *   一个特征可以属于多个组，一个组可以包含多个特征。
 */

import { create } from 'zustand';
import {
  featureApi,
  type FeatureDefinition,
  type FeatureGroupTree,
  type FeatureGroupFeatureBinding,
  type FeatureBelongsToGroup,
} from '../api/featureApi';

/**
 * FeatureStore 接口定义
 */
interface FeatureStore {
  // ── 特征定义列表 ──
  /** 所有特征定义（含特征组和具体特征，通过 definition_type 区分） */
  definitions: FeatureDefinition[];
  /** 特征定义加载中 */
  definitionsLoading: boolean;

  // ── 特征组树形结构 ──
  /** 特征组的树形层级关系 */
  groupTree: FeatureGroupTree[];
  /** 特征组树加载中 */
  groupTreeLoading: boolean;

  // ── 当前选中的特征组的特征列表 ──
  /** 当前选中特征组绑定了哪些特征 */
  currentGroupFeatures: FeatureGroupFeatureBinding[];
  /** 当前特征组特征加载中 */
  currentGroupFeaturesLoading: boolean;

  // ── 当前选中的特征所属的特征组列表 ──
  /** 当前选中特征属于哪些特征组 */
  currentFeatureGroups: FeatureBelongsToGroup[];
  /** 特征所属组加载中 */
  currentFeatureGroupsLoading: boolean;

  // ── 操作方法 ──

  /** 获取特征定义列表（可选按类型和适用实体筛选）*/
  fetchDefinitions: (
    storyId: string,
    definitionType?: string,
    appliesTo?: string
  ) => Promise<void>;
  /** 获取特征组树形结构（可选按适用实体筛选）*/
  fetchGroupTree: (storyId: string, appliesTo?: string) => Promise<void>;
  /** 获取指定特征组绑定的所有特征 */
  fetchGroupFeatures: (storyId: string, groupId: string) => Promise<void>;
  /** 获取指定特征所属的所有特征组 */
  fetchFeatureGroups: (storyId: string, featureId: string) => Promise<void>;

  /** 创建特征定义（特征或特征组） */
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
    }
  ) => Promise<FeatureDefinition>;
  /** 更新特征定义 */
  updateDefinition: (
    storyId: string,
    featureId: string,
    data: Partial<FeatureDefinition>
  ) => Promise<void>;
  /** 删除特征定义 */
  deleteDefinition: (
    storyId: string,
    featureId: string
  ) => Promise<void>;
  /** 从 JSON 文件批量导入特征定义 */
  importDefinitions: (
    storyId: string,
    file: File
  ) => Promise<{ imported: number; skipped: number }>;

  /** 绑定单个特征到特征组 */
  bindFeature: (
    storyId: string,
    groupId: string,
    featureId: string
  ) => Promise<void>;
  /** 批量绑定特征到特征组 */
  bindFeaturesBatch: (
    storyId: string,
    groupId: string,
    featureIds: string[]
  ) => Promise<void>;
  /** 解绑特征和特征组 */
  unbindFeature: (
    storyId: string,
    groupId: string,
    featureId: string
  ) => Promise<void>;
  /** 批量替换特征组的特征列表（全量更新） */
  updateGroupFeatures: (
    storyId: string,
    groupId: string,
    featureIds: string[]
  ) => Promise<void>;
  /** 清空特征组下的所有特征绑定 */
  clearGroupFeatures: (
    storyId: string,
    groupId: string
  ) => Promise<void>;

  /** 清理当前选中的数据（离开页面时调用） */
  clearCurrent: () => void;
}

export const useFeatureStore = create<FeatureStore>((set, get) => ({
  // ── 初始状态 ──
  definitions: [],
  definitionsLoading: false,
  groupTree: [],
  groupTreeLoading: false,
  currentGroupFeatures: [],
  currentGroupFeaturesLoading: false,
  currentFeatureGroups: [],
  currentFeatureGroupsLoading: false,

  // ============================================================
  //  fetchDefinitions —— 获取特征定义列表
  //  可选参数定义查询范围
  // ============================================================
  fetchDefinitions: async (
    storyId: string,
    definitionType?: string,
    appliesTo?: string
  ) => {
    set({ definitionsLoading: true });
    try {
      const data = await featureApi.listDefinitions(
        storyId,
        definitionType,
        appliesTo
      );
      set({ definitions: data, definitionsLoading: false });
    } catch (error) {
      set({ definitionsLoading: false });
      throw error;
    }
  },

  // ============================================================
  //  fetchGroupTree —— 获取特征组树形结构
  //  树形结构便于在 UI 上展示分组层级
  // ============================================================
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

  // ============================================================
  //  fetchGroupFeatures —— 获取特征组绑定的特征列表
  // ============================================================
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

  // ============================================================
  //  fetchFeatureGroups —— 获取特征所属的特征组列表
  //  这是多对多关系的"反向查询"
  // ============================================================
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

  // ============================================================
  //  createDefinition —— 创建特征定义
  //  definition_type = 'group' 表示创建特征组
  //  definition_type = 'feature' 表示创建具体特征字段
  // ============================================================
  createDefinition: async (storyId, data) => {
    const definition = await featureApi.createDefinition(storyId, data);
    set((state) => ({ definitions: [...state.definitions, definition] }));
    return definition;
  },

  // ============================================================
  //  updateDefinition —— 更新特征定义
  // ============================================================
  updateDefinition: async (storyId, featureId, data) => {
    const updated = await featureApi.updateDefinition(
      storyId,
      featureId,
      data
    );
    set((state) => ({
      definitions: state.definitions.map((d) =>
        d.id === featureId ? updated : d
      ),
    }));
  },

  // ============================================================
  //  deleteDefinition —— 删除特征定义
  // ============================================================
  deleteDefinition: async (storyId, featureId) => {
    await featureApi.deleteDefinition(storyId, featureId);
    set((state) => ({
      definitions: state.definitions.filter((d) => d.id !== featureId),
    }));
  },

  // ============================================================
  //  importDefinitions —— 从文件批量导入特征定义
  //  读取 File 对象 → JSON.parse → 调 API → 刷新列表
  // ============================================================
  importDefinitions: async (storyId, file) => {
    const text = await file.text();
    const data = JSON.parse(text);
    const result = await featureApi.importDefinitions(storyId, data);
    // 导入后刷新列表（使用 get() 获取 fetchDefinitions）
    const { fetchDefinitions } = get();
    await fetchDefinitions(storyId);
    return { imported: result.imported, skipped: result.errors?.length || 0 };
  },

  // ── 特征组-特征绑定管理 ──

  // ============================================================
  //  bindFeature —— 绑定特征到特征组
  //  绑定后自动刷新当前组的特征列表
  // ============================================================
  bindFeature: async (storyId, groupId, featureId) => {
    await featureApi.bindFeature(storyId, {
      group_id: groupId,
      feature_id: featureId,
    });
    // 绑定后刷新当前组的特征列表
    const { fetchGroupFeatures } = get();
    await fetchGroupFeatures(storyId, groupId);
  },

  // ============================================================
  //  bindFeaturesBatch —— 批量绑定特征到特征组
  // ============================================================
  bindFeaturesBatch: async (storyId, groupId, featureIds) => {
    await featureApi.bindFeaturesBatch(storyId, {
      group_id: groupId,
      feature_ids: featureIds,
    });
    const { fetchGroupFeatures } = get();
    await fetchGroupFeatures(storyId, groupId);
  },

  // ============================================================
  //  unbindFeature —— 解绑特征和特征组
  // ============================================================
  unbindFeature: async (storyId, groupId, featureId) => {
    await featureApi.unbindFeature(storyId, {
      group_id: groupId,
      feature_id: featureId,
    });
    const { fetchGroupFeatures } = get();
    await fetchGroupFeatures(storyId, groupId);
  },

  // ============================================================
  //  updateGroupFeatures —— 全量替换特征组的特征列表
  //  传入完整的 featureIds 数组，后端会先清空再重新绑定
  // ============================================================
  updateGroupFeatures: async (storyId, groupId, featureIds) => {
    await featureApi.updateGroupFeatures(storyId, groupId, {
      feature_ids: featureIds,
    });
    const { fetchGroupFeatures } = get();
    await fetchGroupFeatures(storyId, groupId);
  },

  // ============================================================
  //  clearGroupFeatures —— 清空特征组的所有绑定
  // ============================================================
  clearGroupFeatures: async (storyId, groupId) => {
    await featureApi.clearGroupFeatures(storyId, groupId);
    set({ currentGroupFeatures: [] });
  },

  // ============================================================
  //  clearCurrent —— 清理当前选中数据
  // ============================================================
  clearCurrent: () => {
    set({
      currentGroupFeatures: [],
      currentFeatureGroups: [],
    });
  },
}));
