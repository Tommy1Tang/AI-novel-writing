/**
 * ============================================================
 *  角色管理 API 模块
 * ============================================================
 *
 * 【学习目标】
 * 本文件演示了"端点路径构建 + 类型定义 + API 封装"的完整模式：
 * 1. 端点路径函数：用 BASE/DETAIL/FEATURES 等函数统一管理 URL 模板
 * 2. 丰富的类型定义：包含 Character/Relationship/Memory/Feature 等
 * 3. 批量导入：支持 File 对象和 JSON 数据两种方式
 * 4. 完整的 CRUD + 子资源管理（特征/关系/记忆）
 *
 * 【API 端点对照表】
 *   POST   /api/stories/:id/characters                                → 创建角色
 *   GET    /api/stories/:id/characters                                → 获取角色列表
 *   GET    /api/stories/:id/characters/:characterId                   → 获取角色详情
 *   PUT    /api/stories/:id/characters/:characterId                   → 更新角色
 *   DELETE /api/stories/:id/characters/:characterId                   → 删除角色
 *   GET    /api/stories/:id/characters/:characterId/features          → 获取特征
 *   PUT    /api/stories/:id/characters/:characterId/features          → 更新特征
 *   POST   /api/stories/:id/characters/import                         → 批量导入
 *   GET    /api/stories/:id/relationships                             → 获取所有关系
 *   GET    /api/stories/:id/relationships/characters/:characterId     → 获取角色关系
 *   POST   /api/stories/:id/relationships                             → 创建关系
 *   DELETE /api/stories/:id/relationships/:relationshipId             → 删除关系
 *   GET    /api/stories/:id/characters/:characterId/memories          → 获取记忆
 *   POST   /api/stories/:id/characters/:characterId/memories          → 创建记忆
 *   PUT    /api/stories/:id/characters/:characterId/memories/:id      → 更新记忆
 *   DELETE /api/stories/:id/characters/:characterId/memories/:id      → 删除记忆
 *   PUT    /api/stories/:id/characters/:characterId/memories/:id/status → 更新记忆状态
 *   GET    /api/stories/:id/features                                  → 获取特征定义
 *
 * 【数据流】
 *   Store → characterApi.method() → api (axios) → Backend → SQLite
 *
 * 【与 index.ts 的关系】
 *   import api from './index' 获取共用的 Axios 实例
 *   所有请求都使用 baseURL = '/api'
 */

import api from './index';

// ═══════════════════════════════════════════════════════════════
//  类型定义
// ═══════════════════════════════════════════════════════════════

/** 角色数据接口，对应后端 Character 模型 */
export interface Character {
  id: string;
  story_id: string;
  name: string;
  character_type: string;
  description: string | null;
  system_prompt?: string | null;
  created_at: string;
  updated_at: string;
}

/** 角色列表响应接口 */
export interface CharacterListResponse {
  items: Character[];
  total: number;
}

/** 角色特征数据接口（EAV 模式的 Value 部分） */
export interface CharacterFeature {
  feature_id: string;
  feature_key: string;
  feature_name: string;
  value: string | null;
  group_name: string | null;
}

/** 特征更新项：前端只传 feature_key 和新的 value */
export interface FeatureUpdateItem {
  feature_key: string;
  value: string | null;
}

/** 角色关系数据接口 */
export interface CharacterRelationship {
  id: string;
  story_id: string;
  character_id_1: string;
  character_id_2: string;
  relationship_type: string;
  description: string | null;
  created_at: string;
  updated_at: string;
}

/** 角色记忆数据接口 */
export interface CharacterMemory {
  id: string;
  story_id: string;
  character_id: string;
  content: string;
  tags: string[] | null;
  importance: number;
  status: string;
  created_chapter: number | null;
  created_at: string;
  updated_at: string;
}

/** 特征定义数据接口（EAV 模式的 Attribute 部分） */
export interface FeatureDefinition {
  id: string;
  name: string;
  definition_type: string;
  parent_id: string | null;
  description: string | null;
  applies_to: string[];
  data_type: string | null;
  config: any;
  sort_order: number;
}

// ═══════════════════════════════════════════════════════════════
//  端点路径构建函数
// ═══════════════════════════════════════════════════════════════

/**
 * 端点路径函数的优势：
 * - 集中管理 URL 模板，修改时只需改一处
 * - 避免在各个方法中重复拼接 URL
 * - 路径统一使用 sthId 等短参数名（避免与参数变量重名）
 */

const BASE = (storyId: string) => `/stories/${storyId}/characters`;
const DETAIL = (storyId: string, characterId: string) =>
  `/stories/${storyId}/characters/${characterId}`;
const FEATURES = (storyId: string, characterId: string) =>
  `/stories/${storyId}/characters/${characterId}/features`;
const RELATIONSHIPS = (storyId: string) =>
  `/stories/${storyId}/relationships`;
const MEMORIES = (storyId: string, characterId: string) =>
  `/stories/${storyId}/characters/${characterId}/memories`;
const FEATURE_DEFINITIONS = (storyId: string) =>
  `/stories/${storyId}/features`;

// ═══════════════════════════════════════════════════════════════
//  API 封装
// ═══════════════════════════════════════════════════════════════

/**
 * 角色 API 方法集合
 *
 * 使用方法：
 *   import { characterApi } from '../api/characterApi';
 *   const characters = await characterApi.list(storyId);
 */
export const characterApi = {
  // ── 基础 CRUD ──

  create: (storyId: string, data: { name: string; character_type?: string; description?: string }) =>
    api.post<Character>(BASE(storyId), data).then((r) => r.data),

  list: (storyId: string) =>
    api.get<CharacterListResponse>(BASE(storyId)).then((r) => r.data),

  get: (storyId: string, characterId: string) =>
    api.get<Character>(DETAIL(storyId, characterId)).then((r) => r.data),

  update: (storyId: string, characterId: string, data: Partial<Character>) =>
    api.put<Character>(DETAIL(storyId, characterId), data).then((r) => r.data),

  delete: (storyId: string, characterId: string) =>
    api.delete(DETAIL(storyId, characterId)).then((r) => r.data),

  // ── 特征值管理 ──

  updateFeatures: (storyId: string, characterId: string, features: FeatureUpdateItem[]) =>
    api.put<CharacterFeature[]>(FEATURES(storyId, characterId), { features }).then((r) => r.data),

  getFeatures: (storyId: string, characterId: string) =>
    api.get<CharacterFeature[]>(FEATURES(storyId, characterId)).then((r) => r.data),

  // ── 批量导入 ──

  /**
   * 批量导入角色
   *
   * 支持两种传入方式：
   * 1. File 对象（用户上传 .json 文件）：自动读取文件内容并解析
   * 2. 普通 JSON 对象：直接发送
   *
   * @param data - File 对象或 JSON 数据
   */
  import: (storyId: string, data: any) => {
    if (data instanceof File) {
      return data.text().then((text) => {
        const jsonData = JSON.parse(text);
        return api
          .post<{ success: boolean; imported: number; errors: any[] }>(
            `${BASE(storyId)}/import`,
            jsonData
          )
          .then((r) => r.data);
      });
    }
    return api
      .post<{ success: boolean; imported: number; errors: any[] }>(
        `${BASE(storyId)}/import`,
        data
      )
      .then((r) => r.data);
  },

  // ── 关系管理 ──

  listRelationships: (storyId: string) =>
    api
      .get<CharacterRelationship[]>(RELATIONSHIPS(storyId))
      .then((r) => r.data),

  getCharacterRelationships: (storyId: string, characterId: string) =>
    api
      .get<CharacterRelationship[]>(
        `${RELATIONSHIPS(storyId)}/characters/${characterId}`
      )
      .then((r) => r.data),

  createRelationship: (
    storyId: string,
    data: {
      character_id_1: string;
      character_id_2: string;
      relationship_type: string;
      description?: string;
    }
  ) =>
    api
      .post<CharacterRelationship>(RELATIONSHIPS(storyId), data)
      .then((r) => r.data),

  deleteRelationship: (storyId: string, relationshipId: string) =>
    api
      .delete(`${RELATIONSHIPS(storyId)}/${relationshipId}`)
      .then((r) => r.data),

  // ── 记忆管理 ──

  listMemories: (storyId: string, characterId: string, status?: string) =>
    api
      .get<CharacterMemory[]>(MEMORIES(storyId, characterId), {
        params: status ? { status } : {},
      })
      .then((r) => r.data),

  createMemory: (
    storyId: string,
    characterId: string,
    data: { content: string; tags?: string[]; importance?: number; created_chapter?: number }
  ) =>
    api
      .post<CharacterMemory>(MEMORIES(storyId, characterId), data)
      .then((r) => r.data),

  updateMemory: (
    storyId: string,
    characterId: string,
    memoryId: string,
    data: { content?: string; tags?: string[]; importance?: number }
  ) =>
    api
      .put<CharacterMemory>(
        `${MEMORIES(storyId, characterId)}/${memoryId}`,
        data
      )
      .then((r) => r.data),

  deleteMemory: (storyId: string, characterId: string, memoryId: string) =>
    api
      .delete(`${MEMORIES(storyId, characterId)}/${memoryId}`)
      .then((r) => r.data),

  updateMemoryStatus: (
    storyId: string,
    characterId: string,
    memoryId: string,
    status: string
  ) =>
    api
      .put<CharacterMemory>(
        `${MEMORIES(storyId, characterId)}/${memoryId}/status`,
        { status }
      )
      .then((r) => r.data),

  // ── 特征定义 ──

  listFeatureDefinitions: (storyId: string) =>
    api
      .get<FeatureDefinition[]>(FEATURE_DEFINITIONS(storyId))
      .then((r) => r.data),
};
