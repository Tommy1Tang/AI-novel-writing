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
  from_character_id: string;       // 发起方角色 ID
  to_character_id: string;         // 接收方角色 ID
  to_character_name: string;       // 接收方角色名称（方便前端展示）
  relationship_type: string;       // 关系类型（如 father / master / enemy 等）
  description: string | null;      // 关系描述说明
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
   * 通过文件批量导入角色
   * @param storyId 故事 ID
   * @param file 上传的导入文件（支持 JSON/CSV 格式）
   * @returns 导入结果：imported（成功数）、skipped（跳过数）
   */
  import: (storyId: string, file: File) => {
    const formData = new FormData();
    formData.append('file', file);
    return api.post<{ imported: number; skipped: number }>(`${BASE(storyId)}/import`, formData, {
      headers: { 'Content-Type': 'multipart/form-data' },
    }).then((r) => r.data);
  },
};
