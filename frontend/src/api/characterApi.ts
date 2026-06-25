/**
 * 角色管理 API 模块
 *
 * 封装了故事角色的 CRUD 操作、特征管理和批量导入功能。
 * 角色类型包括：protagonist（主角）、antagonist（反派）、supporting（配角）、npc（普通角色）
 */

import api from './index';

// ─── 类型定义 ───────────────────────────────────────────────

/** 角色数据接口，对应后端 Character 模型 */
export interface Character {
  id: string;                         // 角色唯一标识
  story_id: string;                   // 所属故事 ID
  name: string;                       // 角色名称
  character_type: string;             // 角色类型: 'protagonist' | 'antagonist' | 'supporting' | 'npc'
  description: string | null;         // 角色描述
  system_prompt?: string | null;      // 角色专属系统提示词
  created_at: string;                 // 创建时间
  updated_at: string;                 // 最后更新时间
}

/** 角色列表响应接口 */
export interface CharacterListResponse {
  items: Character[];   // 角色列表
  total: number;         // 角色总数
}

/** 角色特征数据接口 */
export interface CharacterFeature {
  feature_id: string;     // 特征 ID
  feature_key: string;    // 特征键名
  feature_name: string;   // 特征显示名称
  value: string | null;   // 特征值
  group_name: string | null;  // 所属特征组名（用于分组展示）
}

/** 特征更新项接口 */
export interface FeatureUpdateItem {
  feature_key: string;     // 要更新的特征键名
  value: string | null;    // 新的特征值（传 null 清空）
}

/** 角色关系数据接口 */
export interface CharacterRelationship {
  id: string;                      // 关系唯一标识
  story_id: string;                // 所属故事 ID
  character_id_1: string;          // 角色 1 ID
  character_id_2: string;          // 角色 2 ID
  relationship_type: string;       // 关系类型（如 father / master / enemy 等）
  description: string | null;      // 关系描述说明
  created_at: string;              // 创建时间
  updated_at: string;              // 更新时间
}

/** 角色记忆数据接口 */
export interface CharacterMemory {
  id: string;                      // 记忆唯一标识
  story_id: string;                // 所属故事 ID
  character_id: string;            // 所属角色 ID
  content: string;                 // 记忆内容
  tags: string[] | null;           // 标签列表
  importance: number;              // 重要性 1-10
  status: string;                  // 状态：active/faded/forgotten
  created_chapter: number | null;  // 产生的章节号
  created_at: string;              // 创建时间
  updated_at: string;              // 更新时间
}

/** 特征定义数据接口 */
export interface FeatureDefinition {
  id: string;                      // 特征定义唯一标识
  name: string;                    // 特征名称
  definition_type: string;         // 类型：group=分组, feature=特征
  parent_id: string | null;        // 父级 ID（用于分组）
  description: string | null;      // 描述
  applies_to: string[];            // 适用实体类型
  data_type: string | null;        // 数据类型：text, number, boolean, enum, list
  config: any;                     // 额外配置
  sort_order: number;              // 排序序号
}

// ─── API 端点路径构建函数 ──────────────────────────────────

/** 构建角色基础端点路径 */
const BASE = (storyId: string) => `/stories/${storyId}/characters`;
/** 构建单个角色详情端点路径 */
const DETAIL = (storyId: string, characterId: string) =>
  `/stories/${storyId}/characters/${characterId}`;
/** 构建角色特征管理端点路径 */
const FEATURES = (storyId: string, characterId: string) =>
  `/stories/${storyId}/characters/${characterId}/features`;

/** 构建角色关系管理端点路径 */
const RELATIONSHIPS = (storyId: string) => `/stories/${storyId}/relationships`;

/** 构建角色记忆管理端点路径 */
const MEMORIES = (storyId: string, characterId: string) =>
  `/stories/${storyId}/characters/${characterId}/memories`;

/** 构建特征定义端点路径 */
const FEATURE_DEFINITIONS = (storyId: string) => `/stories/${storyId}/features`;

// ─── API 封装 ───────────────────────────────────────────────

/** 角色 API 方法集合 */
export const characterApi = {
  /**
   * 创建新角色
   * @param storyId 故事 ID
   * @param data 角色创建数据（名称、类型、描述）
   */
  create: (storyId: string, data: { name: string; character_type?: string; description?: string }) =>
    api.post<Character>(BASE(storyId), data).then((r) => r.data),

  /**
   * 获取角色的列表
   * @param storyId 故事 ID
   */
  list: (storyId: string) =>
    api.get<CharacterListResponse>(BASE(storyId)).then((r) => r.data),

  /**
   * 获取单个角色的详细信息
   * @param storyId 故事 ID
   * @param characterId 角色 ID
   */
  get: (storyId: string, characterId: string) =>
    api.get<Character>(DETAIL(storyId, characterId)).then((r) => r.data),

  /**
   * 更新角色信息（部分更新）
   * @param storyId 故事 ID
   * @param characterId 角色 ID
   * @param data 需要更新的字段
   */
  update: (storyId: string, characterId: string, data: Partial<Character>) =>
    api.put<Character>(DETAIL(storyId, characterId), data).then((r) => r.data),

  /**
   * 删除角色
   * @param storyId 故事 ID
   * @param characterId 角色 ID
   */
  delete: (storyId: string, characterId: string) =>
    api.delete(DETAIL(storyId, characterId)).then((r) => r.data),

  /**
   * 批量更新角色特征值
   * @param storyId 故事 ID
   * @param characterId 角色 ID
   * @param features 特征更新项列表
   */
  updateFeatures: (storyId: string, characterId: string, features: FeatureUpdateItem[]) =>
    api.put<CharacterFeature[]>(FEATURES(storyId, characterId), { features }).then((r) => r.data),

  /**
   * 获取角色的所有特征值
   * @param storyId 故事 ID
   * @param characterId 角色 ID
   */
  getFeatures: (storyId: string, characterId: string) =>
    api.get<CharacterFeature[]>(FEATURES(storyId, characterId)).then((r) => r.data),

  /**
   * 批量导入角色
   * @param storyId 故事 ID
   * @param data 导入数据（JSON 对象或文件）
   * @returns 导入结果：success（是否成功）、imported（成功数）、errors（错误列表）
   */
  import: (storyId: string, data: any) => {
    // 如果是文件，先读取内容
    if (data instanceof File) {
      return data.text().then((text) => {
        const jsonData = JSON.parse(text);
        return api.post<{ success: boolean; imported: number; errors: any[] }>(`${BASE(storyId)}/import`, jsonData).then((r) => r.data);
      });
    }
    // 直接发送 JSON 数据
    return api.post<{ success: boolean; imported: number; errors: any[] }>(`${BASE(storyId)}/import`, data).then((r) => r.data);
  },

  // ─── 关系管理 ─────────────────────────────────────────────

  /**
   * 获取故事中的所有角色关系
   * @param storyId 故事 ID
   */
  listRelationships: (storyId: string) =>
    api.get<CharacterRelationship[]>(RELATIONSHIPS(storyId)).then((r) => r.data),

  /**
   * 获取指定角色的所有关系
   * @param storyId 故事 ID
   * @param characterId 角色 ID
   */
  getCharacterRelationships: (storyId: string, characterId: string) =>
    api.get<CharacterRelationship[]>(`${RELATIONSHIPS(storyId)}/characters/${characterId}`).then((r) => r.data),

  /**
   * 创建角色关系
   * @param storyId 故事 ID
   * @param data 关系数据
   */
  createRelationship: (storyId: string, data: { character_id_1: string; character_id_2: string; relationship_type: string; description?: string }) =>
    api.post<CharacterRelationship>(RELATIONSHIPS(storyId), data).then((r) => r.data),

  /**
   * 删除角色关系
   * @param storyId 故事 ID
   * @param relationshipId 关系 ID
   */
  deleteRelationship: (storyId: string, relationshipId: string) =>
    api.delete(`${RELATIONSHIPS(storyId)}/${relationshipId}`).then((r) => r.data),

  // ─── 记忆管理 ─────────────────────────────────────────────

  /**
   * 获取角色的所有记忆
   * @param storyId 故事 ID
   * @param characterId 角色 ID
   * @param status 可选，按状态过滤
   */
  listMemories: (storyId: string, characterId: string, status?: string) =>
    api.get<CharacterMemory[]>(MEMORIES(storyId, characterId), { params: status ? { status } : {} }).then((r) => r.data),

  /**
   * 创建角色记忆
   * @param storyId 故事 ID
   * @param characterId 角色 ID
   * @param data 记忆数据
   */
  createMemory: (storyId: string, characterId: string, data: { content: string; tags?: string[]; importance?: number; created_chapter?: number }) =>
    api.post<CharacterMemory>(MEMORIES(storyId, characterId), data).then((r) => r.data),

  /**
   * 更新角色记忆
   * @param storyId 故事 ID
   * @param characterId 角色 ID
   * @param memoryId 记忆 ID
   * @param data 更新数据
   */
  updateMemory: (storyId: string, characterId: string, memoryId: string, data: { content?: string; tags?: string[]; importance?: number }) =>
    api.put<CharacterMemory>(`${MEMORIES(storyId, characterId)}/${memoryId}`, data).then((r) => r.data),

  /**
   * 删除角色记忆
   * @param storyId 故事 ID
   * @param characterId 角色 ID
   * @param memoryId 记忆 ID
   */
  deleteMemory: (storyId: string, characterId: string, memoryId: string) =>
    api.delete(`${MEMORIES(storyId, characterId)}/${memoryId}`).then((r) => r.data),

  /**
   * 更新记忆状态
   * @param storyId 故事 ID
   * @param characterId 角色 ID
   * @param memoryId 记忆 ID
   * @param status 新状态
   */
  updateMemoryStatus: (storyId: string, characterId: string, memoryId: string, status: string) =>
    api.put<CharacterMemory>(`${MEMORIES(storyId, characterId)}/${memoryId}/status`, { status }).then((r) => r.data),

  // ─── 特征定义管理 ─────────────────────────────────────────

  /**
   * 获取故事的特征定义列表
   * @param storyId 故事 ID
   */
  listFeatureDefinitions: (storyId: string) =>
    api.get<FeatureDefinition[]>(FEATURE_DEFINITIONS(storyId)).then((r) => r.data),
};
