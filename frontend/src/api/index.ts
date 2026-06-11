/**
 * API 封装模块
 *
 * 本模块封装了与后端 API 的所有 HTTP 请求，提供统一的接口。
 * 使用 axios 作为 HTTP 客户端。
 *
 * 导出内容：
 * - Story: 故事数据接口类型
 * - StoryListResponse: 故事列表响应类型
 * - storyApi: 故事相关 API 方法
 * - settingsApi: 系统设置相关 API 方法
 * - api: axios 实例（供其他模块直接使用）
 */

import axios from 'axios';

/**
 * axios 实例
 *
 * 基础配置：
 * - baseURL: '/api'（通过 Vite 代理转发到后端）
 * - headers: JSON 格式
 */
const api = axios.create({
  baseURL: '/api',
  headers: { 'Content-Type': 'application/json' },
});

/**
 * 故事数据接口
 *
 * 对应后端 Story 模型的响应格式。
 */
export interface Story {
  id: string;              // 故事 ID
  name: string;            // 故事名称
  description: string | null;  // 故事简介
  status: string;          // 状态（active/archived）
  created_at: string;      // 创建时间
  updated_at: string;      // 更新时间
  chapter_count: number;   // 章节数量
  character_count: number; // 角色数量
  location_count: number;  // 场景数量
}

/**
 * 故事列表响应接口
 *
 * 包含分页信息和故事数组。
 */
export interface StoryListResponse {
  items: Story[];  // 故事列表
  total: number;   // 总数
}

/**
 * 故事 API 方法集合
 *
 * 封装了故事的 CRUD 操作。
 */
export const storyApi = {
  /** 获取故事列表 */
  list: () => api.get<StoryListResponse>('/stories/').then(r => r.data),

  /** 获取故事详情 */
  get: (id: string) => api.get<Story>(`/stories/${id}`).then(r => r.data),

  /** 创建故事 */
  create: (data: { name: string; description?: string }) =>
    api.post<Story>('/stories/', data).then(r => r.data),

  /** 更新故事 */
  update: (id: string, data: Partial<Story>) =>
    api.put<Story>(`/stories/${id}`, data).then(r => r.data),

  /** 删除故事 */
  delete: (id: string) =>
    api.delete(`/stories/${id}`).then(r => r.data),
};

/**
 * 系统设置 API 方法集合
 *
 * 封装了系统设置的读取和修改操作。
 */
export const settingsApi = {
  /** 获取 API 设置（提供商、密钥、地址、模型） */
  getApiSettings: () => api.get('/settings/api').then(r => r.data),

  /** 更新 API 设置 */
  updateApiSettings: (data: Record<string, string>) =>
    api.put('/settings/api', data).then(r => r.data),

  /** 测试 API 连接 */
  testApiConnection: () => api.post('/settings/api/test').then(r => r.data),

  /** 获取 Prompt 设置 */
  getPromptSettings: () => api.get('/settings/prompt').then(r => r.data),

  /** 更新 Prompt 设置 */
  updatePromptSettings: (data: Record<string, string>) =>
    api.put('/settings/prompt', data).then(r => r.data),

  /** 获取生成参数（温度、最大 token 等） */
  getGenerationParams: () => api.get('/settings/params').then(r => r.data),

  /** 更新生成参数 */
  updateGenerationParams: (data: Record<string, number>) =>
    api.put('/settings/params', data).then(r => r.data),
};

export default api;
