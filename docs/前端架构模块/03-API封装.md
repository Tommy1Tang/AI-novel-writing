# 前端架构模块 — API 封装

> 对应代码：`frontend/src/api/` 目录
> 共 11 个 API 模块文件
> 编写于 2026-06-25

---

## 1. Axios 实例配置

### 统一实例（`api/index.ts` 第 58-61 行）

所有 API 模块共享一个 Axios 实例：

```typescript
import axios from 'axios';

const api = axios.create({
  baseURL: '/api',                              // 通过 Vite proxy 转发到后端
  headers: { 'Content-Type': 'application/json' },
});
```

**baseURL 说明**：
- 开发时，Vite 将 `/api/stories/` → `http://127.0.0.1:11259/api/stories/`
- 无需在每个请求中拼接完整 URL，只需写路径（如 `'/stories/'`）

### 独立实例特例（`locationApi.ts` 第 37-43 行）

`locationApi.ts` 是唯一一个使用独立 Axios 实例的模块：

```typescript
const api = axios.create({
  baseURL: '/api',
  headers: { 'Content-Type': 'application/json' },
});
```

两种方式效果一样，独立实例的好处是不会被其他模块的拦截器影响。

### 响应解构约定

所有 API 方法使用 `.then(r => r.data)` 解构，只取后端返回的 JSON 体（`index.ts` 第 108 行）：

```typescript
api.get<StoryListResponse>('/stories/').then((r) => r.data)
// Axios 的 response 包含 data/status/headers，这里只取 .data
```

---

## 2. 11 个 API 模块清单

| # | 模块 | 文件 | 行数 | 端点数量 | 特点 |
|---|------|------|------|---------|------|
| 1 | story | `api/index.ts`（内联） | 38 | 5 | 基础 CRUD |
| 2 | settings | `api/index.ts`（内联） | 14 | 7 | 系统设置 |
| 3 | chat | `chatApi.ts` | 229 | 3（含 SSE） | SSE 流式 + 普通 POST |
| 4 | character | `characterApi.ts` | 297 | 15+ | 最完整，含特征/关系/记忆 |
| 5 | location | `locationApi.ts` | 196 | 8 | 树形层级，独立 axios |
| 6 | item | `itemApi.ts` | ~160 | 8 | 物品 + 特征 + 持有者 |
| 7 | chapter | `chapterApi.ts` | ~100 | 5 | 章节 CRUD |
| 8 | feature | `featureApi.ts` | ~120 | 6 | 特征定义 + 特征组 |
| 9 | event | `eventApi.ts` | ~100 | 5 | 事件 CRUD |
| 10 | quest | `questApi.ts` | ~80 | 5 | 任务 CRUD |
| 11 | time | `timeApi.ts` | 379 | 20+ | 最大文件，多资源类型 |

### 各模块端点概览

**chatApi.ts** — 3 个导出方法：

| 方法 | HTTP | 端点 | 类型 |
|------|------|------|------|
| `chatStream()` | POST `/api/stories/:id/chat` | SSE 流式 |
| `chatConfirm()` | POST `/api/stories/:id/chat/confirm` | 普通 POST |
| `chatRegenerate()` | POST `/api/stories/:id/chat/regenerate` | 普通 POST |

**characterApi.ts** — 15+ 个端点（`characterApi.ts` 第 13-31 行）：

| 方法 | HTTP | 端点 |
|------|------|------|
| `create()` | POST | `/stories/:id/characters` |
| `list()` | GET | `/stories/:id/characters` |
| `get()` | GET | `/stories/:id/characters/:characterId` |
| `update()` | PUT | `/stories/:id/characters/:characterId` |
| `delete()` | DELETE | `/stories/:id/characters/:characterId` |
| `getFeatures()` | GET | `/stories/:id/characters/:characterId/features` |
| `updateFeatures()` | PUT | `/stories/:id/characters/:characterId/features` |
| `import()` | POST | `/stories/:id/characters/import` |
| `getRelationships()` | GET | `/stories/:id/relationships/characters/:characterId` |
| `createRelationship()` | POST | `/stories/:id/relationships` |
| `getMemories()` | GET | `/stories/:id/characters/:characterId/memories` |
| `createMemory()` | POST | `/stories/:id/characters/:characterId/memories` |
| 等 | | |

**timeApi.ts** — 最大模块（379 行），管理 5 个子资源：

| 资源 | 方法数 | 端点前缀 |
|------|--------|----------|
| 日历 (Calendar) | 5 | `/stories/:id/calendar` |
| 时间单位 (TimeUnit) | 6 | `/stories/:id/time-units` |
| 时间线 (Timeline) | 1 | `/stories/:id/timeline` |
| 季节 (SeasonConfig) | 4 | `/stories/:id/season-configs` |
| 检查点 (Checkpoint) | 3 | `/stories/:id/time-checkpoints` |

---

## 3. SSE 流式请求处理

**文件**：`chatApi.ts`（第 104-176 行）

### 为什么用 fetch 而不是 Axios

Axios 适合"一次性"的请求-响应模式。SSE 需要持续读取流式数据（逐行解析），fetch 的 `ReadableStream` API 更适合这种场景。

### chatStream() 实现

```typescript
export function chatStream(
  storyId: string,
  message: string,
  onChunk: (text: string) => void,
  onDone: (conversationId?: string, chapterId?: string) => void,
  onError: (error: Error) => void
): AbortController {
  const controller = new AbortController();

  fetch(`/api/stories/${storyId}/chat`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ message }),
    signal: controller.signal,       // 可取消
  })
    .then(async (response) => {
      const reader = response.body?.getReader();
      const decoder = new TextDecoder();
      let buffer = '';

      while (true) {
        const { done, value } = await reader.read();
        if (done) break;

        buffer += decoder.decode(value, { stream: true });
        const lines = buffer.split('\n');
        buffer = lines.pop() || '';   // 保留不完整的最后一行

        for (const line of lines) {
          if (line.trim().startsWith('data: ')) {
            const jsonStr = line.trim().slice(6);
            if (jsonStr === '[DONE]') { onDone(); return; }

            const data = JSON.parse(jsonStr);
            if (data.type === 'content' && data.content) onChunk(data.content);
            if (data.type === 'done') onDone(data.conversation_id, data.chapter_id);
          }
        }
      }
      onDone();  // 流自然结束
    })
    .catch((error) => {
      if (error.name !== 'AbortError') onError(error);
    });

  return controller;  // 返回供调用方取消
}
```

### SSE 解析关键点

**1. signal 参数**（第 117 行）
传入 `AbortController.signal`，调用 `controller.abort()` 即可取消请求。用户在生成过程中点击"停止"按钮时使用。

**2. ReadableStream 读取器**（第 124 行）
`response.body?.getReader()` 获取可读流的读取器，通过 `reader.read()` 逐块获取数据。

**3. 缓冲区机制**（第 130-139 行）
SSE 数据可能在任何位置被截断，需要用缓冲区拼接不完整的行。每次读取后按 `\n` 分割，最后一行保留到下次处理：

```
初次读取:    "data: {\"type\": \"content\", \"content\": \"第一章"
分割后:      ["data: {\"type\": \"content\", \"content\": \"第一章"]
缓冲区:     ""   ← 最后一行完整的（被 pop 出去后缓冲区为空）

第二次读取:  "\"}"
拼接缓冲区: "\"}"
分割后:      ["\"}"]
缓冲区:     ""
```

**4. SSE 行解析**（第 143-144 行）

有效行以 `data: ` 开头，截掉前缀后就是 JSON 字符串。`[DONE]` 是特殊标记，表示流结束。

---

## 4. 端点路径函数模式

**典型实现**（`characterApi.ts` 第 120-140 行）：

```typescript
// 端点路径构建函数 — 集中管理 URL 模板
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
```

**优势**（注释第 124-128 行）：
- 集中管理 URL 模板，修改时只需改一处
- 避免在各个方法中重复拼接 URL
- 路径统一使用短参数名

### 模块间的路径差异

大多数模块从 `index.ts` 导入共用 `api` 实例，但各模块的路径构建方式有细微差异：

| 模块 | Axios 来源 | 端点路径函数 |
|------|-----------|-------------|
| characterApi | `import api from './index'` | 有（BASE/DETAIL/FEATURES/...） |
| chatApi | `import api from './index'` | 无（直接拼接 URL） |
| locationApi | 独立 `axios.create()` | 无（直接拼接） |
| timeApi | `import api from './index'` | 无（直接拼接） |
| 其他 | `import api from './index'` | 无 |

### 端点路径对照表总览

```
baseURL: /api

/stories/                                     GET   故事列表
/stories/:id                                  GET   故事详情
/stories/                                     POST  创建故事
/stories/:id/chat                             POST  对话（SSE）
/stories/:id/chat/confirm                     POST  确认保存
/stories/:id/chat/regenerate                  POST  重新生成
/stories/:id/characters                       GET   角色列表
/stories/:id/characters                       POST  创建角色
/stories/:id/characters/import                POST  批量导入
/stories/:id/characters/:cid                  GET   角色详情
/stories/:id/characters/:cid/features         GET   角色特征
/stories/:id/characters/:cid/memories         GET   角色记忆
/stories/:id/locations                        GET   场景列表
/stories/:id/locations                        POST  创建场景
/stories/:id/locations/:lid                   GET   场景详情
/stories/:id/items                            GET   物品列表
/stories/:id/chapters                         GET   章节列表
/stories/:id/features                         GET   特征定义
/stories/:id/foreshadows                      GET   伏笔列表
/stories/:id/events                           GET   事件列表
/stories/:id/quests                           GET   任务列表
/stories/:id/calendar                         GET   故事日历
/stories/:id/time-units                       GET   时间单位
/stories/:id/timeline                         GET   时间线
/stories/:id/season-configs                   GET   季节配置
/stories/:id/time-checkpoints                 GET   时间检查点
/settings/api                                 GET   API 设置
/settings/prompt                              GET   Prompt 设置
/settings/params                              GET   生成参数
```
