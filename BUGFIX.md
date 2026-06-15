# AI 故事编写引擎 - Bug 修复记录

## 说明

每次修复 bug 后，必须在此文件中记录：
- 发现时间
- 错误现象
- 错误原因
- 修复方案
- 修复时间
- 涉及文件

## 工作流程规则

**修复 bug 的标准流程：**

1. **用户报告问题** — 描述错误现象
2. **分析原因** — 我先查找问题的根本原因
3. **提出方案** — 告诉用户我需要怎么做，等待确认
4. **用户确认** — 用户确认方案后再动手
5. **执行修复** — 进行代码修改
6. **记录文档** — 更新 BUGFIX.md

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

### Bug #005

| 项目 | 内容 |
|------|------|
| **发现时间** | 2026-06-12 |
| **错误现象** | 角色详情页点击"添加特征"后显示空白，无法添加特征 |
| **错误原因** | 前端代码逻辑问题：当 features 为空时显示"添加特征"按钮，但点击后只是切换编辑模式，由于没有预定义的特征定义（feature_definitions），所以编辑界面无内容可编辑 |
| **修复方案** | 优化用户体验：当没有特征定义时，提示用户先创建特征定义；或者允许在角色页面直接创建特征值（需要配合特征定义管理） |
| **修复时间** | 2026-06-12 |
| **涉及文件** | `frontend/src/pages/CharacterDetailPage.tsx` |

---

### Bug #006

| 项目 | 内容 |
|------|------|
| **发现时间** | 2026-06-12 |
| **错误现象** | 角色详情页"关系"Tab 显示"关系管理功能将在 Phase 3 实现"占位符 |
| **错误原因** | 后端 relationships.py 已实现完整 CRUD API，但前端未实现对应功能：characterApi.ts 无关系管理方法，characterStore.ts 无关系状态，CharacterDetailPage.tsx 只是占位符 |
| **修复方案** | 实现完整的关系管理前端功能：API 方法、状态管理、UI 界面 |
| **修复时间** | 2026-06-12 |
| **涉及文件** | `frontend/src/api/characterApi.ts`, `frontend/src/stores/characterStore.ts`, `frontend/src/pages/CharacterDetailPage.tsx` |

---

### Bug #007

| 项目 | 内容 |
|------|------|
| **发现时间** | 2026-06-12 |
| **错误现象** | 角色详情页"记忆"Tab 显示"记忆功能将在 Phase 3 实现"占位符 |
| **错误原因** | 前后端均未实现角色记忆功能：后端无 memories.py 文件，前端无记忆相关 API 和状态管理 |
| **修复方案** | 实现完整的角色记忆功能：后端 API、前端 API 封装、状态管理、UI 界面 |
| **修复时间** | 2026-06-12 |
| **涉及文件** | `backend/api/memories.py`, `backend/modules/common/models.py`, `frontend/src/api/characterApi.ts`, `frontend/src/stores/characterStore.ts`, `frontend/src/pages/CharacterDetailPage.tsx` |

---

### Bug #008

| 项目 | 内容 |
|------|------|
| **发现时间** | 2026-06-12 |
| **错误现象** | 进入角色详情页时报错 `Cannot read properties of undefined (reading 'filter')` |
| **错误原因** | CharacterDetailPage.tsx 从 useStoryStore() 解构了 `characters` 和 `fetchCharacters`，但 storyStore 中没有这两个属性，应从 characterStore 获取 |
| **修复方案** | 修改 CharacterDetailPage.tsx，从 useCharacterStore() 获取 `characters` 和 `fetchCharacters` |
| **修复时间** | 2026-06-12 |
| **涉及文件** | `frontend/src/pages/CharacterDetailPage.tsx` |

---

### Bug #009

| 项目 | 内容 |
|------|------|
| **发现时间** | 2026-06-12 |
| **错误现象** | 特征管理页面绑定特征时报错 500 Internal Server Error |
| **错误原因** | FeatureGroupFeature 表是在新功能中添加的，但已有的故事数据库中没有这个表 |
| **修复方案** | 在 feature_group_features.py 的每个 API 函数中添加 init_story_db(story_id) 调用，确保数据库表已创建 |
| **修复时间** | 2026-06-12 |
| **涉及文件** | `backend/api/feature_group_features.py` |

---

### Bug #010

| 项目 | 内容 |
|------|------|
| **发现时间** | 2026-06-12 |
| **错误现象** | 特征管理页面绑定特征时报错 400 Bad Request |
| **错误原因** | 后端 API 的 data: dict 参数没有使用 Body(...) 装饰器，导致 FastAPI 无法正确解析请求体 |
| **修复方案** | 为所有接收请求体的 API 添加 Body(...) 参数装饰器 |
| **修复时间** | 2026-06-12 |
| **涉及文件** | `backend/api/feature_group_features.py` |

---

### Bug #011

| 项目 | 内容 |
|------|------|
| **发现时间** | 2026-06-12 |
| **错误现象** | 特征管理页面报错 UnlinkOutlined 图标不存在 |
| **错误原因** | @ant-design/icons 中没有 UnlinkOutlined 图标 |
| **修复方案** | 替换为 DisconnectOutlined 图标 |
| **修复时间** | 2026-06-12 |
| **涉及文件** | `frontend/src/pages/FeatureManagePage.tsx` |

---

（后续 bug 记录请在此处追加）
