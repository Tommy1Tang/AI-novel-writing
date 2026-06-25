/**
 * ============================================================
 *  物品状态管理 Store (Zustand)
 * ============================================================
 *
 * 【学习目标】
 * 本文件演示了"明细表 + 详情表"分离的状态管理模式：
 * 1. Item（列表项，轻量）和 ItemDetail（详情，含特征和持有者）
 * 2. 持有者管理（物品可被角色或场景持有）
 * 3. 特征值管理（EAV 模式）
 * 4. 导入后的列表自动刷新策略
 *
 * 【数据流】
 *   物品管理页面
 *     │  fetchItems(storyId) / fetchCurrentItem(storyId, itemId)
 *     ▼
 *   ItemStore（本文件）
 *     │  itemApi.list() / itemApi.get()
 *     ▼
 *   api/itemApi.ts
 *     │  GET /api/stories/:id/items
 *     │  GET /api/stories/:id/items/:itemId
 *     ▼
 *   后端 → SQLite（items 表 + entity_features 表）
 *
 * 【物品的持有者机制】
 *   一个物品可以被角色（character）或场景（location）持有，
 *   通过 holder_id + holder_type 实现多态关联。
 *   例如："屠龙刀"的 holder_id = 角色ID, holder_type = 'character'
 */

import { create } from 'zustand';
import {
  itemApi,
  type Item,
  type ItemDetail,
  type ItemFeature,
  type FeatureUpdateItem,
  type ItemHolderUpdate,
} from '../api/itemApi';
import { storyApi } from '../api';

/**
 * ItemStore 接口定义
 */
interface ItemStore {
  // ── 列表状态 ──
  /** 物品列表（轻量级，不包含特征详情） */
  items: Item[];
  /** 列表加载状态 */
  loading: boolean;

  // ── 当前物品详情 ──
  /** 当前查看的物品详情（含特征列表和持有者信息） */
  currentItem: ItemDetail | null;
  /** 当前物品的特征值列表 */
  features: ItemFeature[];
  /** 特征值加载状态 */
  featuresLoading: boolean;

  // ── 故事名称（用于页面标题栏） ──
  storyName: string;

  // ── 操作方法 ──

  /** 获取故事名称 ⇒ GET /api/stories/:id */
  fetchStoryName: (storyId: string) => Promise<void>;
  /** 获取物品列表 ⇒ GET /api/stories/:id/items */
  fetchItems: (storyId: string) => Promise<void>;
  /** 获取物品详情（含特征和持有者）⇒ GET /api/stories/:id/items/:itemId */
  fetchCurrentItem: (storyId: string, itemId: string) => Promise<void>;
  /** 创建物品 ⇒ POST /api/stories/:id/items */
  createItem: (
    storyId: string,
    data: {
      name: string;
      description?: string;
      type?: string;
      holder_id?: string;
      holder_type?: string;
    }
  ) => Promise<Item>;
  /** 更新物品基本信息 ⇒ PUT /api/stories/:id/items/:itemId */
  updateItem: (
    storyId: string,
    itemId: string,
    data: Partial<Pick<Item, 'name' | 'description' | 'type'>>
  ) => Promise<void>;
  /** 删除物品 ⇒ DELETE /api/stories/:id/items/:itemId */
  deleteItem: (storyId: string, itemId: string) => Promise<void>;
  /** 获取物品特征值 ⇒ GET /.../items/:itemId/features */
  fetchFeatures: (storyId: string, itemId: string) => Promise<void>;
  /** 批量更新物品特征值 ⇒ PUT /.../items/:itemId/features */
  updateFeatures: (
    storyId: string,
    itemId: string,
    features: FeatureUpdateItem[]
  ) => Promise<void>;
  /** 更新物品持有者 ⇒ PUT /.../items/:itemId/holder */
  updateHolder: (
    storyId: string,
    itemId: string,
    data: ItemHolderUpdate
  ) => Promise<void>;
  /** 批量导入物品 ⇒ POST /.../items/import，导入后自动刷新列表 */
  importItems: (
    storyId: string,
    data: any
  ) => Promise<{ imported: number; skipped: number }>;
  /** 清除当前物品详情（离开详情页时调用） */
  clearCurrent: () => void;
}

export const useItemStore = create<ItemStore>((set) => ({
  // ── 初始状态 ──
  items: [],
  loading: false,
  currentItem: null,
  features: [],
  featuresLoading: false,
  storyName: '',

  // ============================================================
  //  fetchStoryName —— 获取故事名称用于页面标题
  //  复用 storyApi，体现 API 模块的复用性
  // ============================================================
  fetchStoryName: async (storyId: string) => {
    try {
      const story = await storyApi.get(storyId);
      set({ storyName: story.name });
    } catch {
      set({ storyName: '未知故事' });
    }
  },

  // ============================================================
  //  fetchItems —— 获取物品列表
  // ============================================================
  fetchItems: async (storyId: string) => {
    set({ loading: true });
    try {
      const data = await itemApi.list(storyId);
      set({ items: data, loading: false });
    } catch (error) {
      set({ loading: false });
      throw error;
    }
  },

  // ============================================================
  //  fetchCurrentItem —— 获取物品详情
  //  ItemDetail 比 Item 多了 features 和 holder 字段
  //  将 features 同时存到 features 字段供编辑器使用
  // ============================================================
  fetchCurrentItem: async (storyId: string, itemId: string) => {
    set({ loading: true });
    try {
      const item = await itemApi.get(storyId, itemId);
      set({ currentItem: item, features: item.features || [], loading: false });
    } catch (error) {
      set({ loading: false });
      throw error;
    }
  },

  // ============================================================
  //  createItem —— 创建物品
  // ============================================================
  createItem: async (storyId, data) => {
    const item = await itemApi.create(storyId, data);
    set((state) => ({ items: [...state.items, item] }));
    return item;
  },

  // ============================================================
  //  updateItem —— 更新物品基本信息
  //  同步更新 items 列表和 currentItem
  // ============================================================
  updateItem: async (storyId, itemId, data) => {
    const updated = await itemApi.update(storyId, itemId, data);
    set((state) => ({
      currentItem:
        state.currentItem?.id === itemId
          ? { ...state.currentItem, ...updated }
          : state.currentItem,
      items: state.items.map((i) =>
        i.id === itemId ? { ...i, ...updated } : i
      ),
    }));
  },

  // ============================================================
  //  deleteItem —— 删除物品
  // ============================================================
  deleteItem: async (storyId, itemId) => {
    await itemApi.delete(storyId, itemId);
    set((state) => ({
      items: state.items.filter((i) => i.id !== itemId),
      currentItem: state.currentItem?.id === itemId ? null : state.currentItem,
    }));
  },

  // ============================================================
  //  fetchFeatures —— 获取物品特征值
  // ============================================================
  fetchFeatures: async (storyId, itemId) => {
    set({ featuresLoading: true });
    try {
      const data = await itemApi.getFeatures(storyId, itemId);
      set({ features: data, featuresLoading: false });
    } catch (error) {
      set({ featuresLoading: false });
      throw error;
    }
  },

  // ============================================================
  //  updateFeatures —— 更新物品特征值
  //  先调 API 更新，再刷新特征列表获取最新数据
  // ============================================================
  updateFeatures: async (storyId, itemId, features) => {
    await itemApi.updateFeatures(storyId, itemId, features);
    // 更新后重新拉取最新特征值（确保与后端一致）
    const data = await itemApi.getFeatures(storyId, itemId);
    set({ features: data });
  },

  // ============================================================
  //  updateHolder —— 更新物品持有者
  //  同步更新 currentItem 和 items 列表中的持有者信息
  // ============================================================
  updateHolder: async (storyId, itemId, data) => {
    const result = await itemApi.updateHolder(storyId, itemId, data);
    set((state) => ({
      currentItem:
        state.currentItem?.id === itemId
          ? {
              ...state.currentItem,
              holder_id: result.holder_id,
              holder_type: result.holder_type,
            }
          : state.currentItem,
      items: state.items.map((i) =>
        i.id === itemId
          ? {
              ...i,
              holder_id: result.holder_id,
              holder_type: result.holder_type,
            }
          : i
      ),
    }));
  },

  // ============================================================
  //  importItems —— 批量导入物品
  //  导入后自动刷新列表以展示新数据
  // ============================================================
  importItems: async (storyId, data) => {
    const result = await itemApi.import(storyId, data);
    // 刷新列表
    const items = await itemApi.list(storyId);
    set({ items });
    return { imported: result.imported, skipped: result.errors?.length || 0 };
  },

  // ============================================================
  //  clearCurrent —— 离开物品详情页时清理状态
  // ============================================================
  clearCurrent: () => {
    set({ currentItem: null, features: [] });
  },
}));
