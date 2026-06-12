# AI 故事编写引擎 - 项目文档

## 项目概述

AI 故事编写引擎是一个通用的小说写作辅助工具，支持任何类型的小说（都市言情、武侠、仙侠、科幻、奇幻等）。核心理念是"人类主导，AI 辅助"——人类作者负责创意和质量，AI 负责记忆管理和一致性维护。

## 技术栈

### 后端
- **语言**：Python 3.12
- **框架**：FastAPI
- **数据库**：SQLite（每个故事独立数据库）
- **向量存储**：ChromaDB（本地部署）
- **嵌入模型**：sentence-transformers（本地运行）
- **LLM 集成**：httpx 直接调用（兼容 OpenAI API 格式）

### 前端
- **框架**：React 18 + TypeScript
- **构建工具**：Vite 5
- **UI 组件**：Ant Design 5
- **样式**：Tailwind CSS
- **状态管理**：Zustand

### 部署
- **反向代理**：Nginx
- **HTTPS**：自签名证书
- **端口**：后端 11259，前端 5173

## 项目结构

```
D:\AI故事编写引擎\
├── backend/
│   ├── api/                    # API 路由
│   │   ├── chat.py            # 故事编写对话（核心）
│   │   ├── characters.py      # 角色管理
│   │   ├── events.py          # 事件管理
│   │   ├── features.py        # 特征定义管理
│   │   ├── feature_group_features.py  # 特征组-特征关联管理
│   │   ├── foreshadows.py     # 伏笔管理
│   │   ├── items.py           # 物品管理
│   │   ├── locations.py       # 场景管理
│   │   ├── memories.py        # 角色记忆管理
│   │   ├── quests.py          # 任务管理
│   │   ├── relationships.py   # 关系管理
│   │   ├── settings_api.py    # 系统设置
│   │   └── stories.py         # 故事管理
│   ├── modules/
│   │   ├── common/            # 公共模块
│   │   │   ├── database.py    # 数据库连接
│   │   │   ├── models.py      # 数据模型（16张表）
│   │   │   ├── utils.py       # 工具函数
│   │   │   └── exceptions.py  # 自定义异常
│   │   ├── llm/               # LLM 集成
│   │   │   └── client.py      # LLM 客户端
│   │   ├── vector/            # 向量存储
│   │   │   └── store.py       # ChromaDB 封装
│   │   └── context/           # 上下文构建
│   │       └── builder.py     # 上下文构建器
│   ├── data/                  # 数据目录
│   │   ├── main.db           # 主数据库（故事列表）
│   │   ├── settings.json     # 系统配置
│   │   └── stories/          # 故事数据
│   ├── main.py               # FastAPI 入口
│   ├── config.py             # 配置
│   └── requirements.txt      # 依赖
│
├── frontend/
│   ├── src/
│   │   ├── api/              # API 封装
│   │   │   ├── index.ts      # 基础配置和 settingsApi
│   │   │   ├── characterApi.ts
│   │   │   ├── chatApi.ts
│   │   │   ├── eventApi.ts
│   │   │   ├── featureApi.ts  # 特征管理 API
│   │   │   ├── foreshadowApi.ts
│   │   │   ├── itemApi.ts
│   │   │   ├── locationApi.ts
│   │   │   └── questApi.ts
│   │   ├── stores/           # Zustand 状态管理
│   │   │   ├── storyStore.ts
│   │   │   ├── characterStore.ts
│   │   │   ├── featureStore.ts  # 特征管理状态
│   │   │   ├── chatStore.ts
│   │   │   ├── eventStore.ts
│   │   │   ├── foreshadowStore.ts
│   │   │   ├── itemStore.ts
│   │   │   ├── locationStore.ts
│   │   │   └── questStore.ts
│   │   ├── pages/            # 页面组件
│   │   │   ├── StoryListPage.tsx
│   │   │   ├── StoryDetailPage.tsx
│   │   │   ├── ChatPage.tsx
│   │   │   ├── CharacterListPage.tsx
│   │   │   ├── CharacterDetailPage.tsx
│   │   │   ├── LocationListPage.tsx
│   │   │   ├── LocationDetailPage.tsx
│   │   │   ├── ItemListPage.tsx
│   │   │   ├── ItemDetailPage.tsx
│   │   │   ├── ForeshadowListPage.tsx
│   │   │   ├── QuestListPage.tsx
│   │   │   ├── EventListPage.tsx
│   │   │   └── SettingsPage.tsx
│   │   └── App.tsx           # 路由配置
│   └── package.json
│
├── docs/                     # 设计文档
│   ├── 架构设计.md
│   ├── 数据库表设计.md
│   ├── 功能清单.md
│   ├── 功能流程详解.md
│   ├── 开发计划.md
│   └── 模块化开发方式.md
│
└── README.md                 # 使用指南
```

## 核心设计

### 通用性设计

引擎不预设任何小说类型，所有设定都由用户配置：

- **属性系统**：用户自定义角色、场景、物品的属性
- **特征管理**：树形结构，支持任意层级
- **关系类型**：用户自定义关系类型
- **一致性规则**：用户配置检查规则

### 特征管理

采用"定义与应用分离"的设计：

1. **特征定义**（feature_definitions 表）：定义特征组和特征的结构
2. **特征值**（entity_features 表）：存储具体实体的特征值

特征值路径格式：`group_id.feature_id`（如 `group_basic.feature_name`）

### 故事隔离

每个故事有独立的：
- SQLite 数据库
- ChromaDB 向量索引
- 配置文件

### 上下文构建

每次生成章节时，系统自动构建上下文：
- **必读**：当前状态、最近章节摘要、上章结尾
- **检索**：向量语义检索相关记忆
- **按需**：伏笔、任务、写作规则

## 数据库表

| 表名 | 说明 |
|------|------|
| stories | 故事元数据（主数据库） |
| chapters | 章节内容 |
| characters | 角色基础信息 |
| feature_definitions | 特征定义 |
| entity_features | 特征值 |
| feature_group_features | 特征组-特征关联（多对多） |
| locations | 场景 |
| items | 物品 |
| character_relationships | 角色关系 |
| character_memories | 角色记忆 |
| foreshadows | 伏笔 |
| quests | 任务 |
| events | 事件 |
| location_connections | 场景连通性 |
| writing_rules | 写作规则 |

## API 端点

### 故事管理
- `POST /api/stories/` — 创建故事
- `GET /api/stories/` — 故事列表
- `GET /api/stories/{id}` — 故事详情
- `PUT /api/stories/{id}` — 更新故事
- `DELETE /api/stories/{id}` — 删除故事
- `POST /api/stories/import` — 导入故事
- `GET /api/stories/{id}/export` — 导出故事

### 角色管理
- `POST /api/stories/{id}/characters/` — 创建角色
- `GET /api/stories/{id}/characters/` — 角色列表
- `GET /api/stories/{id}/characters/{cid}` — 角色详情
- `PUT /api/stories/{id}/characters/{cid}` — 更新角色
- `DELETE /api/stories/{id}/characters/{cid}` — 删除角色
- `PUT /api/stories/{id}/characters/{cid}/features` — 更新特征值
- `GET /api/stories/{id}/characters/{cid}/features` — 获取特征值
- `POST /api/stories/{id}/characters/import` — 批量导入

### 场景管理
- `POST /api/stories/{id}/locations/` — 创建场景
- `GET /api/stories/{id}/locations/` — 场景列表
- `GET /api/stories/{id}/locations/{lid}` — 场景详情
- `PUT /api/stories/{id}/locations/{lid}` — 更新场景
- `DELETE /api/stories/{id}/locations/{lid}` — 删除场景
- `PUT /api/stories/{id}/locations/{lid}/features` — 更新特征值
- `POST /api/stories/{id}/locations/import` — 批量导入

### 物品管理
- `POST /api/stories/{id}/items/` — 创建物品
- `GET /api/stories/{id}/items/` — 物品列表
- `GET /api/stories/{id}/items/{iid}` — 物品详情
- `PUT /api/stories/{id}/items/{iid}` — 更新物品
- `DELETE /api/stories/{id}/items/{iid}` — 删除物品
- `PUT /api/stories/{id}/items/{iid}/features` — 更新特征值
- `PUT /api/stories/{id}/items/{iid}/holder` — 更新持有者

### 关系管理
- `POST /api/stories/{id}/relationships/` — 创建关系
- `GET /api/stories/{id}/relationships/` — 关系列表
- `GET /api/stories/{id}/relationships/characters/{cid}` — 角色关系
- `DELETE /api/stories/{id}/relationships/{rid}` — 删除关系

### 故事编写对话
- `POST /api/stories/{id}/chat` — 编写对话（SSE 流式）
- `POST /api/stories/{id}/chat/confirm` — 确认保存
- `POST /api/stories/{id}/chat/regenerate` — 重新生成

### 伏笔管理
- `POST /api/stories/{id}/foreshadows/` — 创建伏笔
- `GET /api/stories/{id}/foreshadows/` — 伏笔列表
- `PUT /api/stories/{id}/foreshadows/{fid}` — 更新伏笔
- `DELETE /api/stories/{id}/foreshadows/{fid}` — 删除伏笔
- `PUT /api/stories/{id}/foreshadows/{fid}/activate` — 激活伏笔

### 任务管理
- `POST /api/stories/{id}/quests/` — 创建任务
- `GET /api/stories/{id}/quests/` — 任务列表
- `PUT /api/stories/{id}/quests/{qid}` — 更新任务
- `DELETE /api/stories/{id}/quests/{qid}` — 删除任务
- `PUT /api/stories/{id}/quests/{qid}/status` — 更新状态

### 事件管理
- `POST /api/stories/{id}/events/` — 创建事件
- `GET /api/stories/{id}/events/` — 事件列表
- `PUT /api/stories/{id}/events/{eid}` — 更新事件
- `DELETE /api/stories/{id}/events/{eid}` — 删除事件
- `PUT /api/stories/{id}/events/{eid}/status` — 更新状态

### 特征定义
- `POST /api/stories/{id}/features/` — 创建特征定义
- `GET /api/stories/{id}/features/` — 特征定义列表（支持按类型筛选）
- `GET /api/stories/{id}/features/groups/tree` — 获取特征组树形结构
- `PUT /api/stories/{id}/features/{fid}` — 更新特征定义
- `DELETE /api/stories/{id}/features/{fid}` — 删除特征定义
- `POST /api/stories/{id}/features/import` — 批量导入

### 特征组-特征关联
- `GET /api/stories/{id}/feature-group-features/groups/{gid}/features` — 获取特征组下的特征
- `GET /api/stories/{id}/feature-group-features/features/{fid}/groups` — 获取特征所属的特征组
- `POST /api/stories/{id}/feature-group-features/bind` — 绑定特征到特征组
- `POST /api/stories/{id}/feature-group-features/bind-batch` — 批量绑定
- `DELETE /api/stories/{id}/feature-group-features/unbind` — 解绑特征
- `PUT /api/stories/{id}/feature-group-features/groups/{gid}/features` — 更新特征组的特征列表
- `DELETE /api/stories/{id}/feature-group-features/groups/{gid}/features` — 清空特征组

### 角色记忆
- `POST /api/stories/{id}/characters/{cid}/memories/` — 创建记忆
- `GET /api/stories/{id}/characters/{cid}/memories/` — 记忆列表
- `PUT /api/stories/{id}/characters/{cid}/memories/{mid}` — 更新记忆
- `DELETE /api/stories/{id}/characters/{cid}/memories/{mid}` — 删除记忆
- `PUT /api/stories/{id}/characters/{cid}/memories/{mid}/status` — 更新状态

### 系统设置
- `GET /api/settings/api` — 获取 API 配置
- `PUT /api/settings/api` — 更新 API 配置
- `POST /api/settings/api/test` — 测试 API 连接
- `GET /api/settings/prompt` — 获取 Prompt 配置
- `PUT /api/settings/prompt` — 更新 Prompt 配置
- `GET /api/settings/params` — 获取生成参数
- `PUT /api/settings/params` — 更新生成参数

## 启动命令

```bash
# 后端
cd D:\AI故事编写引擎\backend
python -m uvicorn main:app --host 127.0.0.1 --port 11259

# 前端
cd D:\AI故事编写引擎\frontend
npm run dev
```

## 访问地址

- 前端：http://localhost:5173
- API 文档：http://127.0.0.1:11259/docs
- 健康检查：http://127.0.0.1:11259/health

## 已知问题

1. **LLM API 401 错误**：需要在系统设置页面配置有效的 API Key
2. **Chat API bug（已修复）**：`build_system_prompt` 引用了已删除的 `story` 变量
3. **clearCurrentStory bug（已修复）**：storyStore 缺少 `clearCurrentStory` 函数

## 开发进度

| 阶段 | 内容 | 状态 |
|------|------|------|
| Phase 1 | 核心框架（故事管理、特征定义、系统设置） | ✅ 完成 |
| Phase 2 | 状态管理（角色、场景、物品、关系） | ✅ 完成 |
| Phase 3 | 核心功能（LLM、向量存储、上下文构建、聊天对话） | ✅ 完成 |
| Phase 4 | 叙事系统（伏笔、任务、事件） | ✅ 完成 |

## Git 信息

- **仓库位置**：`D:\AI故事编写引擎\.git`
- **Git 路径**：`d:\Program Files\Git\bin\git.exe`
- **最新提交**：`1328ac9 feat: AI故事编写引擎 v1.0`

## 下一步

1. 配置 LLM API Key（DeepSeek 或 OpenAI）
2. 测试完整编写流程
3. 修复测试中发现的问题

## Bug 修复记录

所有 bug 修复必须记录在 `BUGFIX.md` 中，格式如下：

```
### Bug #XXX

| 项目 | 内容 |
|------|------|
| **发现时间** | YYYY-MM-DD |
| **错误现象** | 描述错误现象 |
| **错误原因** | 分析错误原因 |
| **修复方案** | 描述修复方案 |
| **修复时间** | YYYY-MM-DD |
| **涉及文件** | 列出修改的文件 |
```

**重要规则**：
1. 每次修复 bug 后必须记录
2. 记录错误原因和修复方案
3. 记录修改时间和涉及文件
4. Bug 编号递增
