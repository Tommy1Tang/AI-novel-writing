/**
 * ============================================================
 *  API 统一入口模块
 * ============================================================
 *
 * 【学习目标】
 * 本文件是整个前端的 API 层入口，核心功能：
 * 1. 创建并配置 Axios 实例，所有 API 请求共用该实例
 * 2. 定义故事（Story）和设置（Settings）的基础 API
 * 3. 导出 Axios 实例供其他 API 模块复用
 *
 * 【Axios 配置说明】
 * - baseURL: '/api' —— 通过 Vite 的 proxy 配置将 /api 前缀的请求转发到后端
 *   开发时，Vite 将 /api/stories/ → http://127.0.0.1:11259/api/stories/
 * - headers: 'Content-Type: application/json' —— 统一使用 JSON 格式通信
 *
 * 【API 模块架构】
 *   api/index.ts（本文件） ← 各 API 模块从这里导入 api 实例
 *     ├── api/characterApi.ts
 *     ├── api/chatApi.ts
 *     ├── api/chapterApi.ts
 *     ├── api/eventApi.ts
 *     ├── api/featureApi.ts
 *     ├── api/foreshadowApi.ts
 *     ├── api/itemApi.ts
 *     ├── api/locationApi.ts（注：该文件有自己的独立 axios 实例）
 *     ├── api/questApi.ts
 *     └── api/timeApi.ts
 *          │
 *          ▼  HTTP 请求
 *       FastAPI 后端 → SQLite 数据库
 *
 * 【Zustand Store 与 API 的关系】
 *   各 Store 通过导入 API 模块的方法发送 HTTP 请求：
 *   Page → Store.method() → API function() → Axios → Backend
 *
 *   例：useStoryStore.fetchStories()
 *       → storyApi.list()
 *       → api.get('/stories/')
 *       → 后端响应
 *       → set({ stories: data.items })
 */

import axios from 'axios';

/**
 * ============================================================
 *  Axios 实例创建
 * ============================================================
 * axios.create(config) 创建一个自定义配置的 Axios 实例。
 * 所有使用这个实例发出的请求都会自动带上 baseURL 前缀。
 *
 * 优势：
 * - 统一配置 baseURL，请求时只需写路径（如 '/stories/'）
 * - 统一请求头，无需每个请求重复设置
 * - 便于添加拦截器（interceptor）做统一错误处理/鉴权
 */
const api = axios.create({
  baseURL: '/api',
  headers: { 'Content-Type': 'application/json' },
});

// ═══════════════════════════════════════════════════════════════
//  类型定义
// ═══════════════════════════════════════════════════════════════

/**
 * 故事数据接口
 *
 * 对应后端 FastAPI 的 Story 模型。
 * 注意这里的字段名使用 snake_case，和后端保持一致。
 * Axios 的 .data 就是后端返回的 JSON 对象。
 */
export interface Story {
  id: string;
  name: string;
  description: string | null;
  status: string;
  created_at: string;
  updated_at: string;
  chapter_count: number;
  character_count: number;
  location_count: number;
}

/**
 * 故事列表响应接口
 *
 * 后端 GET /api/stories/ 的响应格式。
 * items 是故事数组，total 是总数。
 */
export interface StoryListResponse {
  items: Story[];
  total: number;
}

// ═══════════════════════════════════════════════════════════════
//  故事 API
// ═══════════════════════════════════════════════════════════════

/**
 * 故事 API 方法集合
 *
 * 封装了故事的 CRUD 操作。
 *
 * 语法说明：
 * api.get<T>(url)  → Axios 的泛型参数 T 约束响应数据类型
 * .then(r => r.data) → Axios 的 response 对象包含 data/status/headers
 *                       我们只取 .data（即后端返回的 JSON 体）
 *
 * API 端点对照表：
 *   GET    /api/stories/       → 获取故事列表
 *   GET    /api/stories/:id    → 获取故事详情
 *   POST   /api/stories/       → 创建故事
 *   PUT    /api/stories/:id    → 更新故事
 *   DELETE /api/stories/:id    → 删除故事
 */
export const storyApi = {
  list: () => api.get<StoryListResponse>('/stories/').then((r) => r.data),
  get: (id: string) =>
    api.get<Story>(`/stories/${id}`).then((r) => r.data),
  create: (data: { name: string; description?: string }) =>
    api.post<Story>('/stories/', data).then((r) => r.data),
  update: (id: string, data: Partial<Story>) =>
    api.put<Story>(`/stories/${id}`, data).then((r) => r.data),
  delete: (id: string) =>
    api.delete(`/stories/${id}`).then((r) => r.data),
};

// ═══════════════════════════════════════════════════════════════
//  系统设置 API
// ═══════════════════════════════════════════════════════════════

/**
 * 系统设置 API 方法集合
 *
 * 管理 LLM API 提供商、密钥、模型参数、Prompt 模板等系统配置。
 *
 * API 端点对照表：
 *   GET  /api/settings/api     → 获取 API 设置
 *   PUT  /api/settings/api     → 更新 API 设置
 *   POST /api/settings/api/test → 测试 API 连接
 *   GET  /api/settings/prompt   → 获取 Prompt 模板
 *   PUT  /api/settings/prompt   → 更新 Prompt 模板
 *   GET  /api/settings/params   → 获取生成参数
 *   PUT  /api/settings/params   → 更新生成参数
 */
export const settingsApi = {
  getApiSettings: () => api.get('/settings/api').then((r) => r.data),
  updateApiSettings: (data: Record<string, string>) =>
    api.put('/settings/api', data).then((r) => r.data),
  testApiConnection: () =>
    api.post('/settings/api/test').then((r) => r.data),
  getPromptSettings: () =>
    api.get('/settings/prompt').then((r) => r.data),
  updatePromptSettings: (data: Record<string, string>) =>
    api.put('/settings/prompt', data).then((r) => r.data),
  getGenerationParams: () =>
    api.get('/settings/params').then((r) => r.data),
  updateGenerationParams: (data: Record<string, number>) =>
    api.put('/settings/params', data).then((r) => r.data),
};

export default api;
