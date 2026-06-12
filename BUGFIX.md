# AI 故事编写引擎 - Bug 修复记录

## 说明

每次修复 bug 后，必须在此文件中记录：
- 发现时间
- 错误现象
- 错误原因
- 修复方案
- 修复时间
- 涉及文件

---

## Bug 记录

### Bug #001

| 项目 | 内容 |
|------|------|
| **发现时间** | 2026-06-11 |
| **错误现象** | 进入故事详情页时崩溃，控制台报错 `clearCurrentStory is not a function` |
| **错误原因** | `StoryDetailPage.tsx` 调用了 `useStoryStore()` 中的 `clearCurrentStory` 函数，但该函数未在 store 中定义 |
| **修复方案** | 在 `frontend/src/stores/storyStore.ts` 中添加 `clearCurrentStory` 函数 |
| **修复时间** | 2026-06-11 |
| **涉及文件** | `frontend/src/stores/storyStore.ts` |

---

### Bug #002

| 项目 | 内容 |
|------|------|
| **发现时间** | 2026-06-11 |
| **错误现象** | 调用 Chat API 返回 500 Internal Server Error |
| **错误原因** | `chat.py` 中 `build_system_prompt` 函数引用了 `context["story"]`，但 `build_writing_context` 返回的是 `story_id` 而不是 `story` 对象；同时 `/chat` 端点查询了 `Story` 表，但 Story 存储在 main.db 中而非故事独立数据库 |
| **修复方案** | 1. 修改 `build_system_prompt` 使用 `story_id` 代替 `story` 字典<br>2. 移除 `/chat` 端点中对 `Story` 表的查询 |
| **修复时间** | 2026-06-11 |
| **涉及文件** | `backend/api/chat.py` |

---

### Bug #003

| 项目 | 内容 |
|------|------|
| **发现时间** | 2026-06-11 |
| **错误现象** | 后端启动后新增的 API 路由（characters, locations, items, relationships）返回 404 |
| **错误原因** | 后端服务在新增模块代码之前启动，未加载新模块 |
| **修复方案** | 重启后端服务 |
| **修复时间** | 2026-06-11 |
| **涉及文件** | 无（运维问题） |

---

### Bug #004

| 项目 | 内容 |
|------|------|
| **发现时间** | 2026-06-11 |
| **错误现象** | 后端启动时报错 `ImportError: cannot import name 'llm_client' from 'modules.llm.client'` |
| **错误原因** | `modules/llm/__init__.py` 只导出了 `LLMClient` 类，未创建实例；`chat.py` 尝试导入 `llm_client` 实例 |
| **修复方案** | 在 `modules/llm/__init__.py` 中创建 `llm_client = LLMClient()` 实例并导出 |
| **修复时间** | 2026-06-11 |
| **涉及文件** | `backend/modules/llm/__init__.py` |

---

（后续 bug 记录请在此处追加）
