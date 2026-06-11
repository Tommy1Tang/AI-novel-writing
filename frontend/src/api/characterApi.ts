import api from './index';

// ─── 类型定义 ───────────────────────────────────────────────

export interface Character {
  id: string;
  story_id: string;
  name: string;
  character_type: string;        // 'protagonist' | 'antagonist' | 'supporting' | 'npc'
  description: string | null;
  created_at: string;
  updated_at: string;
}

export interface CharacterListResponse {
  items: Character[];
  total: number;
}

export interface CharacterFeature {
  feature_id: string;
  feature_key: string;
  feature_name: string;
  value: string | null;
  group_name: string | null;
}

export interface FeatureUpdateItem {
  feature_key: string;
  value: string | null;
}

export interface CharacterRelationship {
  id: string;
  from_character_id: string;
  to_character_id: string;
  to_character_name: string;
  relationship_type: string;
  description: string | null;
}

// ─── API 封装 ───────────────────────────────────────────────

const BASE = (storyId: string) => `/stories/${storyId}/characters`;
const DETAIL = (storyId: string, characterId: string) =>
  `/stories/${storyId}/characters/${characterId}`;
const FEATURES = (storyId: string, characterId: string) =>
  `/stories/${storyId}/characters/${characterId}/features`;

export const characterApi = {
  /** 创建角色 */
  create: (storyId: string, data: { name: string; character_type?: string; description?: string }) =>
    api.post<Character>(BASE(storyId), data).then((r) => r.data),

  /** 获取角色列表 */
  list: (storyId: string) =>
    api.get<CharacterListResponse>(BASE(storyId)).then((r) => r.data),

  /** 获取单个角色 */
  get: (storyId: string, characterId: string) =>
    api.get<Character>(DETAIL(storyId, characterId)).then((r) => r.data),

  /** 更新角色 */
  update: (storyId: string, characterId: string, data: Partial<Character>) =>
    api.put<Character>(DETAIL(storyId, characterId), data).then((r) => r.data),

  /** 删除角色 */
  delete: (storyId: string, characterId: string) =>
    api.delete(DETAIL(storyId, characterId)).then((r) => r.data),

  /** 更新角色特征 */
  updateFeatures: (storyId: string, characterId: string, features: FeatureUpdateItem[]) =>
    api.put<CharacterFeature[]>(FEATURES(storyId, characterId), { features }).then((r) => r.data),

  /** 获取角色特征 */
  getFeatures: (storyId: string, characterId: string) =>
    api.get<CharacterFeature[]>(FEATURES(storyId, characterId)).then((r) => r.data),

  /** 批量导入角色 */
  import: (storyId: string, file: File) => {
    const formData = new FormData();
    formData.append('file', file);
    return api.post<{ imported: number; skipped: number }>(`${BASE(storyId)}/import`, formData, {
      headers: { 'Content-Type': 'multipart/form-data' },
    }).then((r) => r.data);
  },
};
