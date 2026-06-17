/**
 * 物品状态管理 Store
 *
 * 使用 Zustand 管理物品（Item）相关的全局状态，包括：
 * - 物品列表和当前物品详情
 * - 物品特征值管理
 * - 持有者管理（角色/场景）
 * - 故事名称缓存（用于页面标题显示）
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

interface ItemStore {
  // ── 列表状态 ──
  items: Item[];
  loading: boolean;

  // ── 当前物品 ──
  currentItem: ItemDetail | null;
  features: ItemFeature[];
  featuresLoading: boolean;

  // ── 故事名称（用于页面抬头） ──
  storyName: string;

  // ── Actions ──
  fetchStoryName: (storyId: string) => Promise<void>;
  fetchItems: (storyId: string) => Promise<void>;
  fetchCurrentItem: (storyId: string, itemId: string) => Promise<void>;
  createItem: (
    storyId: string,
    data: { name: string; description?: string; type?: string; holder_id?: string; holder_type?: string }
  ) => Promise<Item>;
  updateItem: (
    storyId: string,
    itemId: string,
    data: Partial<Pick<Item, 'name' | 'description' | 'type'>>
  ) => Promise<void>;
  deleteItem: (storyId: string, itemId: string) => Promise<void>;
  fetchFeatures: (storyId: string, itemId: string) => Promise<void>;
  updateFeatures: (
    storyId: string,
    itemId: string,
    features: FeatureUpdateItem[]
  ) => Promise<void>;
  updateHolder: (
    storyId: string,
    itemId: string,
    data: ItemHolderUpdate
  ) => Promise<void>;
  importItems: (storyId: string, data: any) => Promise<{ imported: number; skipped: number }>;
  clearCurrent: () => void;
}

export const useItemStore = create<ItemStore>((set) => ({
  items: [],
  loading: false,
  currentItem: null,
  features: [],
  featuresLoading: false,
  storyName: '',

  fetchStoryName: async (storyId: string) => {
    try {
      const story = await storyApi.get(storyId);
      set({ storyName: story.name });
    } catch {
      set({ storyName: '未知故事' });
    }
  },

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

  createItem: async (storyId, data) => {
    const item = await itemApi.create(storyId, data);
    set((state) => ({ items: [...state.items, item] }));
    return item;
  },

  updateItem: async (storyId, itemId, data) => {
    const updated = await itemApi.update(storyId, itemId, data);
    set((state) => ({
      currentItem: state.currentItem?.id === itemId
        ? { ...state.currentItem, ...updated }
        : state.currentItem,
      items: state.items.map((i) => (i.id === itemId ? { ...i, ...updated } : i)),
    }));
  },

  deleteItem: async (storyId, itemId) => {
    await itemApi.delete(storyId, itemId);
    set((state) => ({
      items: state.items.filter((i) => i.id !== itemId),
      currentItem: state.currentItem?.id === itemId ? null : state.currentItem,
    }));
  },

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

  updateFeatures: async (storyId, itemId, features) => {
    await itemApi.updateFeatures(storyId, itemId, features);
    // 刷新特征列表
    const data = await itemApi.getFeatures(storyId, itemId);
    set({ features: data });
  },

  updateHolder: async (storyId, itemId, data) => {
    const result = await itemApi.updateHolder(storyId, itemId, data);
    set((state) => ({
      currentItem: state.currentItem?.id === itemId
        ? { ...state.currentItem, holder_id: result.holder_id, holder_type: result.holder_type }
        : state.currentItem,
      items: state.items.map((i) =>
        i.id === itemId ? { ...i, holder_id: result.holder_id, holder_type: result.holder_type } : i
      ),
    }));
  },

  importItems: async (storyId, data) => {
    const result = await itemApi.import(storyId, data);
    // 导入后刷新列表
    const items = await itemApi.list(storyId);
    set({ items });
    return { imported: result.imported, skipped: result.errors?.length || 0 };
  },

  clearCurrent: () => {
    set({ currentItem: null, features: [] });
  },
}));
