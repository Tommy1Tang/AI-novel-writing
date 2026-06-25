/**
 * ============================================================
 *  角色状态管理 Store (Zustand)
 * ============================================================
 *
 * 【学习目标】
 * 本文件演示了复杂实体的状态管理模式，角色管理涉及：
 * - 角色列表与详情（基础的 CRUD）
 * - 角色特征值管理（EAV 模式：实体-属性-值）
 * - 角色关系管理（多对多关系）
 * - 角色记忆管理（按角色归集）
 * - 特征定义管理（元数据）
 * - 批量导入（文件上传 + 刷新列表）
 *
 * 【数据流】
 *   Page 组件
 *     │  e.g. useCharacterStore().fetchCharacters(storyId)
 *     ▼
 *   CharacterStore（本文件）
 *     │  set({ loading: true }) → 展示加载状态
 *     │  characterApi.list(storyId) → HTTP 请求
 *     │  set({ characters: data, loading: false }) → 更新本地状态
 *     ▼
 *   api/characterApi.ts（API 层）
 *     │  axios.get('/api/stories/{storyId}/characters')
 *     ▼
 *   后端 FastAPI → SQLite 数据库
 *
 * 【Zustand 技巧】
 * - set({ key: value })：直接覆盖
 * - set((state) => ({ key: [...state.key, newItem] }))：基于前值更新
 * - 多个独立 loading 状态：loading / featuresLoading / relationshipsLoading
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

/**
 * CharacterStore 接口定义
 * 按功能模块分组组织，便于阅读和维护。
 */
interface CharacterStore {
  // ── 列表状态 ──
  /** 角色列表（当前故事的所有角色） */
  characters: Character[];
  /** 列表加载中标志 */
  loading: boolean;

  // ── 当前角色 ──
  /** 当前查看的角色详情 */
  currentCharacter: Character | null;
  /** 当前角色的特征值列表 */
  features: CharacterFeature[];
  /** 特征值加载中标志 */
  featuresLoading: boolean;

  // ── 关系管理 ──
  /** 当前角色的关系列表 */
  relationships: CharacterRelationship[];
  /** 关系加载中标志 */
  relationshipsLoading: boolean;

  // ── 记忆管理 ──
  /** 当前角色的记忆列表 */
  memories: CharacterMemory[];
  /** 记忆加载中标志 */
  memoriesLoading: boolean;

  // ── 特征定义 ──
  /** 整个故事的特征定义列表（用于特征值编辑时的选项展示） */
  featureDefinitions: FeatureDefinition[];
  /** 特征定义加载中标志 */
  featureDefinitionsLoading: boolean;

  // ── 故事名称（用于页面标题栏展示） ──
  storyName: string;

  // ── （以下为操作方法签名，详见下方实现） ──

  /** 获取故事名称缓存在 store 中 ⇒ GET /api/stories/:id */
  fetchStoryName: (storyId: string) => Promise<void>;
  /** 获取角色列表 ⇒ GET /api/stories/:id/characters */
  fetchCharacters: (storyId: string) => Promise<void>;
  /** 获取单个角色详情 ⇒ GET /api/stories/:id/characters/:characterId */
  fetchCurrentCharacter: (storyId: string, characterId: string) => Promise<void>;
  /** 创建新角色 ⇒ POST，成功后自动追加到本地列表 */
  createCharacter: (
    storyId: string,
    data: { name: string; character_type?: string; description?: string }
  ) => Promise<Character>;
  /** 更新角色信息 ⇒ PUT，同步更新列表和当前角色 */
  updateCharacter: (
    storyId: string,
    characterId: string,
    data: Partial<Character>
  ) => Promise<void>;
  /** 删除角色 ⇒ DELETE，从本地列表移除 */
  deleteCharacter: (storyId: string, characterId: string) => Promise<void>;
  /** 获取角色特征值 ⇒ GET /api/stories/:id/characters/:id/features */
  fetchFeatures: (storyId: string, characterId: string) => Promise<void>;
  /** 批量更新角色特征值 ⇒ PUT /.../features */
  updateFeatures: (
    storyId: string,
    characterId: string,
    features: FeatureUpdateItem[]
  ) => Promise<void>;
  /** 批量导入角色（支持 JSON 文件上传） */
  importCharacters: (
    storyId: string,
    file: File
  ) => Promise<{ success: boolean; imported: number; errors: any[] }>;

  // ── 关系管理 ──
  /** 获取指定角色的所有关系 */
  fetchRelationships: (storyId: string, characterId: string) => Promise<void>;
  /** 创建两个角色之间的关系 */
  createRelationship: (
    storyId: string,
    data: {
      character_id_1: string;
      character_id_2: string;
      relationship_type: string;
      description?: string;
    }
  ) => Promise<CharacterRelationship>;
  /** 删除指定关系 */
  deleteRelationship: (storyId: string, relationshipId: string) => Promise<void>;

  // ── 记忆管理 ──
  /** 获取角色的记忆列表 */
  fetchMemories: (storyId: string, characterId: string) => Promise<void>;
  /** 添加角色记忆 */
  createMemory: (
    storyId: string,
    characterId: string,
    data: {
      content: string;
      tags?: string[];
      importance?: number;
      created_chapter?: number;
    }
  ) => Promise<CharacterMemory>;
  /** 更新角色记忆 */
  updateMemory: (
    storyId: string,
    characterId: string,
    memoryId: string,
    data: { content?: string; tags?: string[]; importance?: number }
  ) => Promise<void>;
  /** 删除角色记忆 */
  deleteMemory: (
    storyId: string,
    characterId: string,
    memoryId: string
  ) => Promise<void>;
  /** 更新记忆状态（active/faded/forgotten） */
  updateMemoryStatus: (
    storyId: string,
    characterId: string,
    memoryId: string,
    status: string
  ) => Promise<void>;

  // ── 特征定义管理 ──
  /** 获取故事的所有特征定义 */
  fetchFeatureDefinitions: (storyId: string) => Promise<void>;

  /** 离开角色详情页时调用，清除所有当前角色相关数据 */
  clearCurrent: () => void;
}

/**
 * ============================================================
 *  创建 CharacterStore
 * ============================================================
 * 注意：本 store 的方法签名较长（每个都需要传递 storyId），
 * 这是因为一个故事下可以管理多个角色的数据。
 * storyId 由 Page 组件的 URL 参数获取，传入方法中。
 */
export const useCharacterStore = create<CharacterStore>((set) => ({
  // ── 初始状态 ──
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

  // ============================================================
  //  fetchStoryName —— 获取故事名称（用于页面标题）
  //  调用 storyApi.get() 而不是 characterApi，跨模块复用
  // ============================================================
  fetchStoryName: async (storyId: string) => {
    try {
      const story = await storyApi.get(storyId);
      set({ storyName: story.name });
    } catch {
      // 请求失败时设置一个默认值，页面不至于空白
      set({ storyName: '未知故事' });
    }
  },

  // ============================================================
  //  fetchCharacters —— 获取角色列表
  //  注意兼容处理：后端可能返回数组或 { items, total } 对象
  // ============================================================
  fetchCharacters: async (storyId: string) => {
    set({ loading: true });
    try {
      const data = await characterApi.list(storyId);
      // 兼容处理：后端不同接口返回格式可能不同
      // 有的直接返回 Character[]，有的返回 { items: Character[], total: number }
      const characters = Array.isArray(data) ? data : data.items || [];
      set({ characters, loading: false });
    } catch (error) {
      set({ loading: false });
      throw error;
    }
  },

  // ============================================================
  //  fetchCurrentCharacter —— 获取角色详情
  // ============================================================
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

  // ============================================================
  //  createCharacter —— 创建角色，创建后自动追加到列表末尾
  // ============================================================
  createCharacter: async (storyId, data) => {
    const character = await characterApi.create(storyId, data);
    set((state) => ({ characters: [...state.characters, character] }));
    return character;
  },

  // ============================================================
  //  updateCharacter —— 更新角色，同步更新列表和当前角色
  // ============================================================
  updateCharacter: async (storyId, characterId, data) => {
    const updated = await characterApi.update(storyId, characterId, data);
    set((state) => ({
      currentCharacter:
        state.currentCharacter?.id === characterId
          ? updated
          : state.currentCharacter,
      characters: state.characters.map((c) =>
        c.id === characterId ? updated : c
      ),
    }));
  },

  // ============================================================
  //  deleteCharacter —— 删除角色
  // ============================================================
  deleteCharacter: async (storyId, characterId) => {
    await characterApi.delete(storyId, characterId);
    set((state) => ({
      characters: state.characters.filter((c) => c.id !== characterId),
      currentCharacter:
        state.currentCharacter?.id === characterId
          ? null
          : state.currentCharacter,
    }));
  },

  // ============================================================
  //  fetchFeatures —— 获取角色的特征值
  //  特征（Feature）采用 EAV 模式（Entity-Attribute-Value），
  //  允许用户动态为角色自定义属性，无需修改数据库表结构。
  // ============================================================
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

  // ============================================================
  //  updateFeatures —— 批量更新特征值
  //  前端传入变更的 feature_key 和 value 列表，
  //  后端根据键名查找对应的特征定义并更新值。
  // ============================================================
  updateFeatures: async (storyId, characterId, features) => {
    const updated = await characterApi.updateFeatures(
      storyId,
      characterId,
      features
    );
    set({ features: updated });
  },

  // ============================================================
  //  importCharacters —— 批量导入角色
  //  支持 File 对象（用户上传 JSON 文件）或直接传 JSON。
  //  导入成功后自动刷新列表，确保 UI 与实际数据一致。
  // ============================================================
  importCharacters: async (storyId, file) => {
    const result = await characterApi.import(storyId, file);
    // 检查导入结果，如果没有成功导入任何角色则抛出错误
    if (!result.success && result.imported === 0) {
      throw new Error(result.errors?.join(', ') || '导入失败');
    }
    // 导入后重新拉取最新列表，保证数据一致
    const data = await characterApi.list(storyId);
    set({ characters: Array.isArray(data) ? data : data.items || [] });
    return result;
  },

  // ── 关系管理 ──

  // ============================================================
  //  角色关系管理
  //  角色之间可以建立多组关系（如 A 是 B 的"父亲"也是"师父"），
  //  这是通过 character_relationships 表独立存储的。
  // ============================================================

  fetchRelationships: async (storyId: string, characterId: string) => {
    set({ relationshipsLoading: true });
    try {
      const data = await characterApi.getCharacterRelationships(
        storyId,
        characterId
      );
      set({ relationships: data, relationshipsLoading: false });
    } catch (error) {
      set({ relationshipsLoading: false });
      throw error;
    }
  },

  createRelationship: async (storyId, data) => {
    const relationship = await characterApi.createRelationship(storyId, data);
    set((state) => ({
      relationships: [...state.relationships, relationship],
    }));
    return relationship;
  },

  deleteRelationship: async (storyId, relationshipId) => {
    await characterApi.deleteRelationship(storyId, relationshipId);
    set((state) => ({
      relationships: state.relationships.filter((r) => r.id !== relationshipId),
    }));
  },

  // ── 记忆管理 ──

  // ============================================================
  //  角色记忆管理
  //  记忆是角色的"经历"记录，用于 AI 生成章节时参考。
  //  记忆状态：active（活跃）/ faded（淡化）/ forgotten（遗忘）
  // ============================================================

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
    const memory = await characterApi.createMemory(
      storyId,
      characterId,
      data
    );
    set((state) => ({ memories: [...state.memories, memory] }));
    return memory;
  },

  updateMemory: async (storyId, characterId, memoryId, data) => {
    const updated = await characterApi.updateMemory(
      storyId,
      characterId,
      memoryId,
      data
    );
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
    const updated = await characterApi.updateMemoryStatus(
      storyId,
      characterId,
      memoryId,
      status
    );
    set((state) => ({
      memories: state.memories.map((m) => (m.id === memoryId ? updated : m)),
    }));
  },

  // ── 特征定义管理 ──

  // ============================================================
  //  特征定义（FeatureDefinition）是"元数据"，
  //  定义了角色可以有哪些字段（如"年龄""境界""性别"等）。
  //  特征定义由用户在"特征管理"页面自定义。
  // ============================================================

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

  // ============================================================
  //  clearCurrent —— 离开角色详情页时清理当前状态
  //  同时清除角色、特征、关系、记忆等所有关联数据
  // ============================================================
  clearCurrent: () => {
    set({
      currentCharacter: null,
      features: [],
      relationships: [],
      memories: [],
      featureDefinitions: [],
    });
  },
}));
