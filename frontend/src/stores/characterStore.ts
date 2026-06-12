/**
 * 角色状态管理 Store
 *
 * 使用 Zustand 管理角色相关的全局状态，包括：
 * - 角色列表和当前角色详情
 * - 角色特征值管理
 * - 批量导入功能
 * - 故事名称缓存（用于页面标题显示）
 */

import { create } from 'zustand';
import {
  characterApi,
  type Character,
  type CharacterFeature,
  type FeatureUpdateItem,
} from '../api/characterApi';
import { storyApi } from '../api';

interface CharacterStore {
  // ── 列表状态 ──
  characters: Character[];
  loading: boolean;

  // ── 当前角色 ──
  currentCharacter: Character | null;
  features: CharacterFeature[];
  featuresLoading: boolean;

  // ── 故事名称（用于页面抬头） ──
  storyName: string;

  // ── Actions ──
  fetchStoryName: (storyId: string) => Promise<void>;
  fetchCharacters: (storyId: string) => Promise<void>;
  fetchCurrentCharacter: (storyId: string, characterId: string) => Promise<void>;
  createCharacter: (
    storyId: string,
    data: { name: string; character_type?: string; description?: string }
  ) => Promise<Character>;
  updateCharacter: (
    storyId: string,
    characterId: string,
    data: Partial<Character>
  ) => Promise<void>;
  deleteCharacter: (storyId: string, characterId: string) => Promise<void>;
  fetchFeatures: (storyId: string, characterId: string) => Promise<void>;
  updateFeatures: (
    storyId: string,
    characterId: string,
    features: FeatureUpdateItem[]
  ) => Promise<void>;
  importCharacters: (storyId: string, file: File) => Promise<{ imported: number; skipped: number }>;
  clearCurrent: () => void;
}

export const useCharacterStore = create<CharacterStore>((set) => ({
  characters: [],
  loading: false,
  currentCharacter: null,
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

  fetchCharacters: async (storyId: string) => {
    set({ loading: true });
    try {
      const data = await characterApi.list(storyId);
      // 后端返回原始数组，直接赋值
      set({ characters: Array.isArray(data) ? data : data.items, loading: false });
    } catch (error) {
      set({ loading: false });
      throw error;
    }
  },

  fetchCurrentCharacter: async (storyId: string, characterId: string) => {
    set({ loading: true });
    try {
      const character = await characterApi.get(storyId, characterId);
      set({ currentCharacter: character, loading: false });
    } catch (error) {
      set({ loading: false });
      throw error;
    }
  },

  createCharacter: async (storyId, data) => {
    const character = await characterApi.create(storyId, data);
    set((state) => ({ characters: [...state.characters, character] }));
    return character;
  },

  updateCharacter: async (storyId, characterId, data) => {
    const updated = await characterApi.update(storyId, characterId, data);
    set((state) => ({
      currentCharacter: state.currentCharacter?.id === characterId ? updated : state.currentCharacter,
      characters: state.characters.map((c) => (c.id === characterId ? updated : c)),
    }));
  },

  deleteCharacter: async (storyId, characterId) => {
    await characterApi.delete(storyId, characterId);
    set((state) => ({
      characters: state.characters.filter((c) => c.id !== characterId),
      currentCharacter: state.currentCharacter?.id === characterId ? null : state.currentCharacter,
    }));
  },

  fetchFeatures: async (storyId, characterId) => {
    set({ featuresLoading: true });
    try {
      const data = await characterApi.getFeatures(storyId, characterId);
      set({ features: data, featuresLoading: false });
    } catch (error) {
      set({ featuresLoading: false });
      throw error;
    }
  },

  updateFeatures: async (storyId, characterId, features) => {
    const updated = await characterApi.updateFeatures(storyId, characterId, features);
    set({ features: updated });
  },

  importCharacters: async (storyId, file) => {
    const result = await characterApi.import(storyId, file);
    // 导入后刷新列表
    const data = await characterApi.list(storyId);
    set({ characters: data.items });
    return result;
  },

  clearCurrent: () => {
    set({ currentCharacter: null, features: [] });
  },
}));
