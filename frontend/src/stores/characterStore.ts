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
  type CharacterRelationship,
  type CharacterMemory,
  type FeatureDefinition,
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

  // ── 关系管理 ──
  relationships: CharacterRelationship[];
  relationshipsLoading: boolean;

  // ── 记忆管理 ──
  memories: CharacterMemory[];
  memoriesLoading: boolean;

  // ── 特征定义 ──
  featureDefinitions: FeatureDefinition[];
  featureDefinitionsLoading: boolean;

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
  importCharacters: (storyId: string, file: File) => Promise<{ success: boolean; imported: number; errors: any[] }>;

  // ── 关系 Actions ──
  fetchRelationships: (storyId: string, characterId: string) => Promise<void>;
  createRelationship: (storyId: string, data: { character_id_1: string; character_id_2: string; relationship_type: string; description?: string }) => Promise<CharacterRelationship>;
  deleteRelationship: (storyId: string, relationshipId: string) => Promise<void>;

  // ── 记忆 Actions ──
  fetchMemories: (storyId: string, characterId: string) => Promise<void>;
  createMemory: (storyId: string, characterId: string, data: { content: string; tags?: string[]; importance?: number; created_chapter?: number }) => Promise<CharacterMemory>;
  updateMemory: (storyId: string, characterId: string, memoryId: string, data: { content?: string; tags?: string[]; importance?: number }) => Promise<void>;
  deleteMemory: (storyId: string, characterId: string, memoryId: string) => Promise<void>;
  updateMemoryStatus: (storyId: string, characterId: string, memoryId: string, status: string) => Promise<void>;

  // ── 特征定义 Actions ──
  fetchFeatureDefinitions: (storyId: string) => Promise<void>;

  clearCurrent: () => void;
}

export const useCharacterStore = create<CharacterStore>((set) => ({
  characters: [],
  loading: false,
  currentCharacter: null,
  features: [],
  featuresLoading: false,
  relationships: [],
  relationshipsLoading: false,
  memories: [],
  memoriesLoading: false,
  featureDefinitions: [],
  featureDefinitionsLoading: false,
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
      // 后端返回数组或对象，兼容处理
      const characters = Array.isArray(data) ? data : (data.items || []);
      set({ characters, loading: false });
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
    // 检查导入结果
    if (!result.success && result.imported === 0) {
      throw new Error(result.errors?.join(', ') || '导入失败');
    }
    // 导入后刷新列表
    const data = await characterApi.list(storyId);
    set({ characters: Array.isArray(data) ? data : data.items || [] });
    return result;
  },

  // ── 关系管理 ──

  fetchRelationships: async (storyId: string, characterId: string) => {
    set({ relationshipsLoading: true });
    try {
      const data = await characterApi.getCharacterRelationships(storyId, characterId);
      set({ relationships: data, relationshipsLoading: false });
    } catch (error) {
      set({ relationshipsLoading: false });
      throw error;
    }
  },

  createRelationship: async (storyId, data) => {
    const relationship = await characterApi.createRelationship(storyId, data);
    set((state) => ({ relationships: [...state.relationships, relationship] }));
    return relationship;
  },

  deleteRelationship: async (storyId, relationshipId) => {
    await characterApi.deleteRelationship(storyId, relationshipId);
    set((state) => ({
      relationships: state.relationships.filter((r) => r.id !== relationshipId),
    }));
  },

  // ── 记忆管理 ──

  fetchMemories: async (storyId: string, characterId: string) => {
    set({ memoriesLoading: true });
    try {
      const data = await characterApi.listMemories(storyId, characterId);
      set({ memories: data, memoriesLoading: false });
    } catch (error) {
      set({ memoriesLoading: false });
      throw error;
    }
  },

  createMemory: async (storyId, characterId, data) => {
    const memory = await characterApi.createMemory(storyId, characterId, data);
    set((state) => ({ memories: [...state.memories, memory] }));
    return memory;
  },

  updateMemory: async (storyId, characterId, memoryId, data) => {
    const updated = await characterApi.updateMemory(storyId, characterId, memoryId, data);
    set((state) => ({
      memories: state.memories.map((m) => (m.id === memoryId ? updated : m)),
    }));
  },

  deleteMemory: async (storyId, characterId, memoryId) => {
    await characterApi.deleteMemory(storyId, characterId, memoryId);
    set((state) => ({
      memories: state.memories.filter((m) => m.id !== memoryId),
    }));
  },

  updateMemoryStatus: async (storyId, characterId, memoryId, status) => {
    const updated = await characterApi.updateMemoryStatus(storyId, characterId, memoryId, status);
    set((state) => ({
      memories: state.memories.map((m) => (m.id === memoryId ? updated : m)),
    }));
  },

  // ── 特征定义管理 ──

  fetchFeatureDefinitions: async (storyId: string) => {
    set({ featureDefinitionsLoading: true });
    try {
      const data = await characterApi.listFeatureDefinitions(storyId);
      set({ featureDefinitions: data, featureDefinitionsLoading: false });
    } catch (error) {
      set({ featureDefinitionsLoading: false });
      throw error;
    }
  },

  clearCurrent: () => {
    set({ currentCharacter: null, features: [], relationships: [], memories: [], featureDefinitions: [] });
  },
}));
