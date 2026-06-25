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
- **框架**：React 19 + TypeScript 6
- **构建工具**：Vite 8
- **UI 组件**：Ant Design 6
- **样式**：Tailwind CSS 4
- **状态管理**：Zustand 5

### 部署
- **反向代理**：Nginx
- **HTTPS**：自签名证书
- **端口**：后端 11259，前端 5173

## 核心设计

### 通用性设计

引擎不预设任何小说类型，所有设定都由用户配置：
- **属性系统**：用户自定义角色、场景、物品的属性
- **特征管理**：树形结构，支持任意层级
- **关系类型**：用户自定义关系类型
- **一致性规则**：用户配置检查规则

### 特征管理

采用 EAV（Entity-Attribute-Value）模式，定义与应用分离：
1. **特征定义**（feature_definitions 表）：定义特征组和特征的结构
2. **特征值**（entity_features 表）：存储具体实体的特征值

特征值路径格式：`group_id.feature_id`（如 `group_basic.feature_name`）

### 故事隔离

每个故事有独立的：
- SQLite 数据库
- ChromaDB 向量索引
- 配置文件

### 上下文构建策略

采用**按需加载**的上下文构建策略（Skill Loading），区别于传统的全量注入方式：

- **System Prompt（常驻，每轮都带）**：身份和原则、工具定义、索引/目录（轻量）
- **按需注入层（通过工具调用，重量级）**：AI 通过 21 个 LLM 工具主动查询所需信息

### Agent Loop

章节生成时采用 Agent Loop 模式，LLM 可主动调用工具获取信息，支持流式生成。总 Token 预算约 10000 tokens：
- System Prompt（固定）：~2000 tokens
- System Prompt（动态）：~500 tokens
- 工具调用：~3000 tokens
- 最终响应：~4500 tokens

## 项目结构

```
D:\AI故事编写引擎\
├── .agents/
│   └── skills/
│       └── story-importer/       # 故事导入技能
│           ├── SKILL.md
│           ├── references/
│           │   ├── config_template.json  # 导入配置模板
│           │   └── md_format_guide.md    # Markdown 格式指南
│           └── scripts/
│               └── import_engine.py      # 配置驱动导入引擎
│
├── backend/
│   ├── api/                    # API 路由（19 个路由文件，115+ 个端点）
│   │   ├── calendar.py         # 故事日历管理
│   │   ├── chapters.py         # 章节管理
│   │   ├── characters.py       # 角色管理
│   │   ├── chat.py             # 故事编写对话（SSE 流式，核心）
│   │   ├── events.py           # 事件管理
│   │   ├── feature_group_features.py  # 特征组-特征关联管理
│   │   ├── features.py         # 特征定义管理
│   │   ├── foreshadows.py      # 伏笔管理
│   │   ├── items.py            # 物品管理
│   │   ├── locations.py        # 场景管理
│   │   ├── memories.py         # 角色记忆管理
│   │   ├── quests.py           # 任务管理
│   │   ├── relationships.py    # 关系管理
│   │   ├── season_configs.py   # 季节配置管理
│   │   ├── settings_api.py     # 系统设置
│   │   ├── stories.py          # 故事管理
│   │   ├── time_units.py       # 时间单位管理
│   │   ├── timeline.py         # 时间线/检查点管理
│   │   └── writing_rules.py    # 写作规则管理
│   ├── modules/
│   │   ├── common/             # 公共模块
│   │   │   ├── database.py     # 数据库连接
│   │   │   ├── models.py       # 数据模型（22 张表）
│   │   │   ├── utils.py        # 工具函数
│   │   │   ├── import_utils.py # 批量导入工具
│   │   │   └── exceptions.py   # 自定义异常
│   │   ├── context/            # 上下文构建
│   │   │   ├── builder.py      # 全量上下文构建器
│   │   │   ├── lightweight_builder.py  # 轻量级上下文构建器（含日程/场景过滤）
│   │   │   ├── prompt_assembler.py     # Prompt 组装器（含时间/场景/特殊时段注入）
│   │   │   └── story_tools.py  # 21 个 LLM 工具定义与处理（含 NPC 日程）
│   │   ├── time/               # 时间管理模块
│   │   │   ├── season_manager.py        # 季节管理
│   │   │   ├── season_description.py    # 季节描写生成
│   │   │   ├── weather_generator.py     # 天气生成
│   │   │   ├── festival_manager.py      # 节日管理
│   │   │   └── templates.py             # 时间模板
│   │   ├── story/              # 故事管理模块
│   │   │   ├── service.py      # 故事业务逻辑
│   │   │   ├── schemas.py      # 数据模式定义
│   │   │   └── repository.py   # 数据访问层
│   │   ├── feature/            # 特征管理模块
│   │   ├── llm/                # LLM 集成
│   │   │   └── client.py       # LLM 客户端
│   │   ├── vector/             # 向量存储
│   │   │   └── store.py        # ChromaDB 封装
│   │   └── settings/           # 系统设置模块
│   ├── scripts/                # 独立脚本
│   │   └── import_engine.py    # 配置驱动的通用故事数据导入引擎
│   ├── data/                   # 数据目录
│   │   ├── main.db             # 主数据库（故事列表）
│   │   ├── settings.json       # 系统配置
│   │   └── stories/            # 故事数据
│   ├── main.py                 # FastAPI 入口
│   ├── config.py               # 配置
│   └── requirements.txt        # 依赖
│
├── frontend/
│   ├── src/
│   │   ├── api/                # API 封装（11 个模块 + index.ts）
│   │   │   ├── index.ts        # 基础配置 + 故事/系统设置 API
│   │   │   ├── chapterApi.ts
│   │   │   ├── characterApi.ts
│   │   │   ├── chatApi.ts
│   │   │   ├── eventApi.ts
│   │   │   ├── featureApi.ts
│   │   │   ├── foreshadowApi.ts
│   │   │   ├── itemApi.ts
│   │   │   ├── locationApi.ts
│   │   │   ├── questApi.ts
│   │   │   └── timeApi.ts
│   │   ├── stores/             # Zustand 状态管理（11 个 store）
│   │   │   ├── storyStore.ts
│   │   │   ├── chapterStore.ts
│   │   │   ├── characterStore.ts
│   │   │   ├── chatStore.ts
│   │   │   ├── eventStore.ts
│   │   │   ├── featureStore.ts
│   │   │   ├── foreshadowStore.ts
│   │   │   ├── itemStore.ts
│   │   │   ├── locationStore.ts
│   │   │   ├── questStore.ts
│   │   │   └── timeStore.ts
│   │   ├── pages/              # 页面组件（20 个）
│   │   │   ├── StoryListPage.tsx
│   │   │   ├── StoryDetailPage.tsx
│   │   │   ├── ChatPage.tsx
│   │   │   ├── CharacterListPage.tsx
│   │   │   ├── CharacterDetailPage.tsx  # 含 system_prompt 编辑器
│   │   │   ├── LocationListPage.tsx
│   │   │   ├── LocationDetailPage.tsx
│   │   │   ├── ItemListPage.tsx
│   │   │   ├── ItemDetailPage.tsx
│   │   │   ├── ForeshadowListPage.tsx
│   │   │   ├── QuestListPage.tsx
│   │   │   ├── EventListPage.tsx
│   │   │   ├── FeatureManagePage.tsx
│   │   │   ├── ChapterListPage.tsx
│   │   │   ├── ChapterEditPage.tsx
│   │   │   ├── WritingTemplatePage.tsx
│   │   │   ├── SettingsPage.tsx
│   │   │   ├── TimeManagePage.tsx
│   │   │   ├── TimeConfigPage.tsx
│   │   │   └── TimelineViewPage.tsx
│   │   ├── components/         # 公共组件（8 个）
│   │   │   ├── ImportDropdown.tsx
│   │   │   ├── StoryContextPanel.tsx
│   │   │   ├── TimeAdvanceModal.tsx
│   │   │   ├── TimeDisplay.tsx
│   │   │   ├── TimelineChart.tsx
│   │   │   ├── TimeSetModal.tsx
│   │   │   ├── TimeTemplateSelector.tsx
│   │   │   └── TimeUnitEditor.tsx
│   │   ├── prompts/            # Prompt 配置
│   │   ├── styles/             # 样式文件
│   │   └── App.tsx             # 路由配置（22 条路由）
│   └── package.json
│
├── docs/                       # 设计文档
│   ├── 架构设计.md
│   ├── 数据库表设计.md
│   ├── 功能清单.md
│   ├── 功能流程详解.md
│   ├── 开发计划.md
│   ├── 模块化开发方式.md
│   ├── 上下文注入改造方案.md
│   └── 时间管理模块/           # 时间管理详细设计
│       ├── 01-设计概述.md
│       ├── 02-数据模型设计.md
│       ├── 03-API设计.md
│       ├── 04-LLM集成方案.md
│       ├── 05-季节管理设计.md
│       ├── 06-前端设计.md
│       ├── 07-实现计划.md
│       └── 08-使用示例.md
│
├── PROJECT.md                  # 本文件
├── README.md                   # 使用指南
├── BUGFIX.md                   # Bug 修复记录
└── 角色导入模板.json            # 批量导入模板
```

## 数据库表（22 张）

### 故事核心
| 表名 | 说明 |
|------|------|
| stories | 故事元数据（主数据库） |
| chapters | 章节内容 |
| writing_rules | 写作规则 |

### 物品/关系
| 表名 | 说明 |
|------|------|
| characters | 角色基础信息（含 system_prompt 字段） |
| locations | 场景信息（支持层级结构，含 open_periods/unlock 控制） |
| items | 物品信息 |
| character_relationships | 角色关系 |
| location_connections | 场景连通性 |

### EAV 特征系统
| 表名 | 说明 |
|------|------|
| feature_definitions | 特征定义（组/特征） |
| entity_features | 实体特征值 |
| feature_group_features | 特征组-特征关联（多对多） |

### 叙事元素
| 表名 | 说明 |
|------|------|
| character_memories | 角色记忆 |
| foreshadows | 伏笔 |
| quests | 任务（支持时间触发） |
| events | 事件（支持时间触发） |

### 时间管理（Phase 5 新增）
| 表名 | 说明 |
|------|------|
| time_units | 时间单位定义（纪元/年/季/月/日/时段） |
| story_calendar | 故事日历（当前时间状态，每故事唯一，含 special_periods） |
| chapter_timelines | 章节时间线（每章起止时间） |
| character_time_states | 角色时间状态（年龄/位置/状态追踪） |
| season_configs | 季节配置（天气/节日/描写参考） |
| time_checkpoints | 时间检查点（闪回/时间跳跃恢复） |

### NPC 日程（Phase 5 增强新增）
| 表名 | 说明 |
|------|------|
| npc_schedules | NPC 日程表（定义 NPC 在特定时段的行为和位置） |

## API 端点（115+ 个，19 个路由文件）

### 故事管理（stories.py — 9 个）
- `GET /api/stories/` — 故事列表
- `GET /api/stories/deleted` — 已删除故事列表
- `GET /api/stories/{id}` — 故事详情
- `POST /api/stories/` — 创建故事
- `PUT /api/stories/{id}` — 更新故事
- `DELETE /api/stories/{id}` — 软删除故事
- `DELETE /api/stories/{id}/physical` — 物理删除故事
- `GET /api/stories/{id}/export` — 导出故事
- `POST /api/stories/import` — 导入故事

### 角色管理（characters.py — 9 个）
- `POST /api/stories/{id}/characters/` — 创建角色
- `GET /api/stories/{id}/characters/` — 角色列表
- `GET /api/stories/{id}/characters/{cid}` — 角色详情
- `PUT /api/stories/{id}/characters/{cid}` — 更新角色（含 system_prompt）
- `DELETE /api/stories/{id}/characters/{cid}` — 删除角色
- `GET /api/stories/{id}/characters/{cid}/time-states` — 角色时间状态
- `PUT /api/stories/{id}/characters/{cid}/features` — 更新特征值
- `GET /api/stories/{id}/characters/{cid}/features` — 获取特征值
- `POST /api/stories/{id}/characters/import` — 批量导入

### 场景管理（locations.py — 8 个）
- `POST /api/stories/{id}/locations/` — 创建场景
- `GET /api/stories/{id}/locations/` — 场景列表
- `GET /api/stories/{id}/locations/{lid}` — 场景详情
- `PUT /api/stories/{id}/locations/{lid}` — 更新场景
- `DELETE /api/stories/{id}/locations/{lid}` — 删除场景
- `PUT /api/stories/{id}/locations/{lid}/features` — 更新特征值
- `GET /api/stories/{id}/locations/{lid}/features` — 获取特征值
- `POST /api/stories/{id}/locations/import` — 批量导入

### 物品管理（items.py — 9 个）
- `POST /api/stories/{id}/items/` — 创建物品
- `GET /api/stories/{id}/items/` — 物品列表
- `GET /api/stories/{id}/items/{iid}` — 物品详情
- `PUT /api/stories/{id}/items/{iid}` — 更新物品
- `DELETE /api/stories/{id}/items/{iid}` — 删除物品
- `PUT /api/stories/{id}/items/{iid}/features` — 更新特征值
- `GET /api/stories/{id}/items/{iid}/features` — 获取特征值
- `PUT /api/stories/{id}/items/{iid}/holder` — 更新持有者
- `POST /api/stories/{id}/items/import` — 批量导入

### 关系管理（relationships.py — 4 个）
- `POST /api/stories/{id}/relationships/` — 创建关系
- `GET /api/stories/{id}/relationships/` — 关系列表
- `GET /api/stories/{id}/relationships/characters/{cid}` — 角色关系
- `DELETE /api/stories/{id}/relationships/{rid}` — 删除关系

### 故事编写对话（chat.py — 3 个）
- `POST /api/stories/{id}/chat` — 编写对话（SSE 流式）
- `POST /api/stories/{id}/chat/confirm` — 确认保存
- `POST /api/stories/{id}/chat/regenerate` — 重新生成

### 特征定义（features.py — 6 个）
- `GET /api/stories/{id}/features/` — 特征定义列表
- `GET /api/stories/{id}/features/groups/tree` — 特征组树形结构
- `POST /api/stories/{id}/features/` — 创建特征定义
- `PUT /api/stories/{id}/features/{fid}` — 更新特征定义
- `DELETE /api/stories/{id}/features/{fid}` — 删除特征定义
- `POST /api/stories/{id}/features/import` — 批量导入

### 特征组-特征关联（feature_group_features.py — 7 个）
- `GET /api/stories/{id}/feature-group-features/groups/{gid}/features`
- `GET /api/stories/{id}/feature-group-features/features/{fid}/groups`
- `POST /api/stories/{id}/feature-group-features/bind`
- `POST /api/stories/{id}/feature-group-features/bind-batch`
- `DELETE /api/stories/{id}/feature-group-features/unbind`
- `PUT /api/stories/{id}/feature-group-features/groups/{gid}/features`
- `DELETE /api/stories/{id}/feature-group-features/groups/{gid}/features`

### 角色记忆（memories.py — 5 个）
- `POST /api/stories/{id}/characters/{cid}/memories/` — 创建记忆
- `GET /api/stories/{id}/characters/{cid}/memories/` — 记忆列表
- `PUT /api/stories/{id}/characters/{cid}/memories/{mid}` — 更新记忆
- `DELETE /api/stories/{id}/characters/{cid}/memories/{mid}` — 删除记忆
- `PUT /api/stories/{id}/characters/{cid}/memories/{mid}/status` — 更新状态

### 伏笔管理（foreshadows.py — 6 个）
- `GET /api/stories/{id}/foreshadows/` — 伏笔列表
- `GET /api/stories/{id}/foreshadows/{fid}` — 伏笔详情
- `POST /api/stories/{id}/foreshadows/` — 创建伏笔
- `PUT /api/stories/{id}/foreshadows/{fid}` — 更新伏笔
- `DELETE /api/stories/{id}/foreshadows/{fid}` — 删除伏笔
- `PUT /api/stories/{id}/foreshadows/{fid}/activate` — 激活伏笔

### 任务管理（quests.py — 6 个）
- `POST /api/stories/{id}/quests/` — 创建任务
- `GET /api/stories/{id}/quests/` — 任务列表
- `GET /api/stories/{id}/quests/{qid}` — 任务详情
- `PUT /api/stories/{id}/quests/{qid}` — 更新任务
- `DELETE /api/stories/{id}/quests/{qid}` — 删除任务
- `PUT /api/stories/{id}/quests/{qid}/status` — 更新状态

### 事件管理（events.py — 6 个）
- `GET /api/stories/{id}/events/` — 事件列表
- `POST /api/stories/{id}/events/` — 创建事件
- `GET /api/stories/{id}/events/{eid}` — 事件详情
- `PUT /api/stories/{id}/events/{eid}` — 更新事件
- `DELETE /api/stories/{id}/events/{eid}` — 删除事件
- `PUT /api/stories/{id}/events/{eid}/status` — 更新状态

### 章节管理（chapters.py — 4 个）
- `GET /api/stories/{id}/chapters/` — 章节列表
- `GET /api/stories/{id}/chapters/{chid}` — 章节详情
- `PUT /api/stories/{id}/chapters/{chid}` — 更新章节
- `DELETE /api/stories/{id}/chapters/{chid}` — 删除章节

### 写作规则（writing_rules.py — 4 个）
- `POST /api/stories/{id}/writing-rules/` — 创建规则
- `GET /api/stories/{id}/writing-rules/` — 规则列表
- `PUT /api/stories/{id}/writing-rules/{rid}` — 更新规则
- `DELETE /api/stories/{id}/writing-rules/{rid}` — 删除规则

### 系统设置（settings_api.py — 7 个）
- `GET /api/settings/api` — 获取 API 配置
- `PUT /api/settings/api` — 更新 API 配置
- `POST /api/settings/api/test` — 测试 API 连接
- `GET /api/settings/prompt` — 获取 Prompt 配置
- `PUT /api/settings/prompt` — 更新 Prompt 配置
- `GET /api/settings/params` — 获取生成参数
- `PUT /api/settings/params` — 更新生成参数

### 时间管理 — 时间单位（time_units.py — 5 个）
- `POST /api/stories/{id}/time-units/` — 创建时间单位
- `GET /api/stories/{id}/time-units/` — 时间单位列表
- `PUT /api/stories/{id}/time-units/{uid}` — 更新时间单位
- `DELETE /api/stories/{id}/time-units/{uid}` — 删除时间单位
- `POST /api/stories/{id}/time-units/import` — 批量导入

### 时间管理 — 故事日历（calendar.py — 6 个）
- `GET /api/stories/{id}/calendar` — 获取当前故事时间
- `PUT /api/stories/{id}/calendar` — 设置故事时间
- `PUT /api/stories/{id}/calendar/advance` — 时间推进（PUT）
- `POST /api/stories/{id}/calendar/advance` — 时间推进（POST）
- `GET /api/stories/{id}/calendar/upcoming` — 即将触发的事件和任务
- `POST /api/stories/{id}/calendar/reset` — 重置故事日历

### 时间管理 — 时间线与检查点（timeline.py — 7 个）
- `GET /api/stories/{id}/chapters/{chid}/timeline` — 获取章节时间线
- `POST /api/stories/{id}/chapters/{chid}/timeline` — 设置章节时间线
- `GET /api/stories/{id}/timeline` — 获取完整时间线
- `POST /api/stories/{id}/time-checkpoints` — 创建检查点
- `GET /api/stories/{id}/time-checkpoints` — 检查点列表
- `POST /api/stories/{id}/time-checkpoints/{cpid}/restore` — 恢复检查点
- `DELETE /api/stories/{id}/time-checkpoints/{cpid}` — 删除检查点

### 时间管理 — 季节配置（season_configs.py — 4 个）
- `POST /api/stories/{id}/season-configs/` — 创建季节配置
- `GET /api/stories/{id}/season-configs/` — 季节配置列表
- `PUT /api/stories/{id}/season-configs/{scid}` — 更新季节配置
- `DELETE /api/stories/{id}/season-configs/{scid}` — 删除季节配置

## LLM 工具系统（21 个工具）

### 基础工具（10 个）

| 工具 | 功能 | 使用场景 |
|------|------|----------|
| `get_character` | 获取角色详细信息（含特征值、关系、记忆、年龄、日程） | 提到某个角色时 |
| `list_characters` | 列出所有角色（支持按类型筛选） | 需要了解角色列表时 |
| `get_location` | 获取场景详细信息（含特征值、开放时段、NPC 日程） | 提到某个场景时 |
| `get_item` | 获取物品详细信息（含特征值、持有者） | 提到某个物品时 |
| `get_foreshadows` | 获取伏笔列表（支持按状态筛选） | 需要了解伏笔状态时 |
| `get_quests` | 获取任务列表（支持按状态筛选） | 需要了解任务进度时 |
| `get_writing_rule` | 获取写作规则详情 | 需要参考写作风格时 |
| `search_memories` | 语义搜索角色记忆 | 需要回忆过去事件时 |
| `search_chapters` | 语义搜索章节内容 | 需要查找历史内容时 |
| `check_consistency` | 检查新内容与已有设定的一致性 | 检查新内容是否与设定冲突 |

### 时间管理工具（9 个）

| 工具 | 功能 | 使用场景 |
|------|------|----------|
| `get_current_time` | 获取故事当前时间的完整信息 | 了解当前时间点 |
| `advance_time` | 推进故事时间（自动触发到期事件/任务） | 剧情需要时间跳跃时 |
| `set_time` | 设置指定时间点（用于闪回、时间跳跃） | 切换到特定时间 |
| `get_season_info` | 获取季节的天气、节日、描写参考 | 需要环境描写素材时 |
| `calculate_time_span` | 计算两个章节之间的时间跨度 | 确认时间节奏时 |
| `get_character_age_at_time` | 获取角色在特定时间的年龄和位置 | 确认角色状态时 |
| `get_timeline` | 获取最近 N 章的时间线摘要 | 回顾故事时间节奏 |
| `save_time_checkpoint` | 保存时间快照（闪回时标记） | 闪回叙事时 |
| `restore_time_checkpoint` | 恢复到指定检查点 | 闪回结束后恢复 |

### 时间触发器工具（2 个）

| 工具 | 功能 | 使用场景 |
|------|------|----------|
| `get_upcoming_events` | 获取即将触发的事件和可解锁的任务 | 了解未来剧情走向 |
| `check_time_consistency` | 检查章节内容的时间一致性 | 验证时间线有无冲突 |

### LLM 工具更新说明

**get_character 增强**：
- 返回 `system_prompt` 字段（角色专属系统提示词）
- 返回 `current_age`、`current_location`、`current_chapter`（从 CharacterTimeState 获取）
- 返回 `daily_schedule`（从 NPCSchedule 获取，按时段分组展示 NPC 的位置和活动）

**get_location 增强**：
- 返回 `open_periods`（场景开放时段，如 ["早上","中午","下午"]）
- 返回 `is_unlocked` / `unlock_condition`（场景解锁状态）
- 返回 `typical_characters`（在此场景有日程的 NPC 列表）

## 时间管理模块

按四个优先级分阶段实现，所有阶段已完成：

### P0：核心时间系统（✅ 完成）
- **时间单位定义**：用户自定义时间体系（纪元/年/季/月/日/时段），支持 6 级层级和自定义换算关系
- **故事日历**：以 `total_days` 为唯一运算基准，记录故事当前时间，支持时间推进和设置
- **章节时间线**：记录每章起止时间，支持时间跳跃和闪回标注
- **前端页面**：时间管理页、时间配置页
- **5 种预设模板**：简单、标准、历史、修仙、科幻

### P1：季节系统（✅ 完成）
- **季节配置**：四季自定义，含天气模式、节日事件、环境描写参考
- **天气生成器**：根据季节自动生成合适的天气描述（如春季多雨、冬季飘雪）
- **节日管理**：支持配置故事世界中的节日，包括日期、习俗、氛围描述
- **描写生成器**：为不同场景类型（村庄/城镇/山岳/森林）生成季节描写
- **季节 API**：CRUD 接口，支持前端配置

### P2：高级功能（✅ 完成）
- **时间线视图**：可视化展示章节时间分布，统计各章节之间的时间间隔
- **角色年龄追踪**：在 `CharacterTimeState` 表中记录角色在不同章节的年龄、位置、状态
- **角色时间状态 API**：支持按时间和角色查询状态历史
- **LLM 时间工具集成**：9 个时间相关工具供 LLM 主动调用

### P3：时间事件触发（✅ 完成）
- **事件时间绑定**：`events.trigger_total_days` 字段，到达天数自动 pending → active
- **任务时间绑定**：`quests.start_total_days` 字段，到达天数自动 locked → ready
- **自动激活机制**：`check_time_triggers()` 在每次时间推进后被调用
- **即将发生面板**：前端显示距触发 ≤7 天的红色警告
- **AI 感知**：`get_upcoming_events` 工具供 LLM 写作时查询

## 上下文按需加载系统（Phase 5 增强）

### 轻量级上下文构建器（lightweight_builder.py）

在原有摘要基础上新增三个注入项：

| 注入项 | 来源 | 说明 |
|--------|------|------|
| `available_characters` | NPCSchedule + StoryCalendar.period | 根据当前时段+当前位置层级过滤，列出在该场景有日程的 NPC |
| `available_scenes` | Location.is_unlocked + open_periods | 已解锁且当前时段开放的可达场景列表 |
| `active_special_periods` | StoryCalendar.special_periods | 遍历特殊时段定义，匹配当前日期返回叙事提示 |

**可用角色过滤逻辑**：
1. 获取 StoryCalendar 的当前时段（period）
2. 获取最近更新的场景及其所有子场景（递归 Python 侧 parent_id 查找）
3. 查询 NPCSchedule 匹配 (当前时段 + 场景 ID 范围)
4. 返回 `角色名(活动) @ 场景名` 格式的列表

**可用场景过滤逻辑**：
1. 查询所有 `is_unlocked = True` 的场景
2. 对每个场景检查其 `open_periods` JSON 是否包含当前时段
3. 无 open_periods 定义的场景默认全程可用

### Prompt 组装器（prompt_assembler.py）

System Prompt 新增两个区域：

**第 4.5 节 — 时间信息**（`_build_time_section`）：
- 当前时间描述（纪元/年/季节/月/日/时段）
- 总天数 + 当前章节号
- 天气与临近节日
- 时间工具使用说明
- 时间一致性要求

**第 4.6 节 — 可用场景与特殊时段**（`_build_scene_context_section`）：
- 当前可用场景列表（最多 10 个）
- 活跃特殊时段叙事提示（如"雨季"、"收获节"）

**故事状态更新**（`_build_story_state_section`）：
- 优先使用 `available_characters` 展示当前时段的 NPC
- 若无日程过滤结果，回退到默认的 `active_characters` 列表

## 前端页面（22 条路由 → 20 个页面 + 8 个组件 + 11 个 Store + 11 个 API 模块）

### 路由表

| 路径 | 页面组件 | 说明 |
|------|----------|------|
| `/` | 重定向到 /stories | 根路径 |
| `/settings` | SettingsPage | 系统设置 |
| `/stories` | StoryListPage | 故事列表 |
| `/stories/:storyId` | StoryDetailPage | 故事详情 |
| `/stories/:storyId/chat` | ChatPage | 故事编写对话（核心） |
| `/stories/:storyId/characters` | CharacterListPage | 角色列表 |
| `/stories/:storyId/characters/:id` | CharacterDetailPage | 角色详情（含 system_prompt 编辑器） |
| `/stories/:storyId/locations` | LocationListPage | 场景列表 |
| `/stories/:storyId/locations/:id` | LocationDetailPage | 场景详情 |
| `/stories/:storyId/items` | ItemListPage | 物品列表 |
| `/stories/:storyId/items/:id` | ItemDetailPage | 物品详情 |
| `/stories/:storyId/chapters` | ChapterListPage | 章节列表 |
| `/stories/:storyId/chapters/:id` | ChapterEditPage | 章节编辑 |
| `/stories/:storyId/features` | FeatureManagePage | 特征管理 |
| `/stories/:storyId/writing-templates` | WritingTemplatePage | 写作模板 |
| `/stories/:storyId/foreshadows` | ForeshadowListPage | 伏笔管理 |
| `/stories/:storyId/events` | EventListPage | 事件管理 |
| `/stories/:storyId/quests` | QuestListPage | 任务管理 |
| `/stories/:storyId/time` | TimeManagePage | 时间管理 |
| `/stories/:storyId/time/timeline` | TimelineViewPage | 时间线视图 |
| `/stories/:storyId/time/config` | TimeConfigPage | 时间配置 |
| `/stories/:storyId/relationships` | 见 CharacterDetailPage | 关系管理（内嵌） |

### System Prompt 编辑器

CharacterDetailPage 在基本信息编辑中新增了 "角色提示词(System Prompt)" 字段：
- 使用 Ant Design `Input.TextArea`（6 行）
- 编辑模式下可修改，保存时通过 PUT /characters/{cid} 接口提交
- 显示模式下截断至 100 字展示
- 用于定义角色专属系统提示词，在 LLM 工具返回的 `get_character` 结果中附带

## Story Importer 技能

项目新增了配置驱动的批量导入能力：

### 位置
- **技能定义**：`.agents/skills/story-importer/SKILL.md`
- **导入脚本**：`backend/scripts/import_engine.py`
- **配置模板**：`.agents/skills/story-importer/references/config_template.json`
- **格式指南**：`.agents/skills/story-importer/references/md_format_guide.md`

### 核心功能

`import_engine.py` 是一个独立的 CLI 脚本，通过 JSON 配置文件驱动导入流程：

```bash
cd backend
python scripts/import_engine.py --config ../config.json --data "D:\故事文件夹"
```

### 导入步骤（13 步）

1. **创建故事** — 调用 StoryRepository 创建新故事
2. **创建特征定义** — 从配置的 feature_groups 生成 FeatureDefinition + FeatureGroupFeature
3. **导入角色** — 解析 Markdown 文件或 JSON 格式的角色数据
4. **导入场景** — 解析 Markdown 文件或 JSON 格式的场景数据（含开放时段）
5. **导入 NPC 日程** — 从时间维度总表解析 NPCSchedule
6. **导入角色关系** — 从家庭关系总表 + JSON 关系数据解析 CharacterRelationship
7. **导入写作规则** — 从 JSON 导入 writing_rules
8. **导入物品** — 从 JSON 导入 inventory
9. **导入事件** — 从 JSON 导入 events
10. **导入任务** — 从 JSON 导入 tasks
11. **导入伏笔** — 从 JSON 导入 plot_hooks
12. **配置时间系统** — 创建 StoryCalendar + TimeUnit + SeasonConfig
13. **设置特殊时段** — 将 special_periods 写入 StoryCalendar

### 角色 Markdown 解析模式

| 模式 | 说明 | 示例 |
|------|------|------|
| `bullet_list` | 逐行解析 `- **key**：value` | `- **年龄**：38岁` |
| `table` | 解析 Markdown 表格 | `\| 头发 \| 出油酸味 \|` |
| `text` | 整章内容作为单个特征值 | 长篇描述 |

### 配置驱动设计

导入引擎完全由 JSON 配置驱动，不硬编码任何故事设定：
- `feature_groups` — 定义故事的特征体系
- `character_sections` — 映射 .md 章节到特征组
- `system_prompt_sections` — 指定哪些章节作为角色的 system_prompt
- `time_system` — 月份/时段/起始时间
- `data_sources` — 数据文件路径

## 开发进度

| 阶段 | 内容 | 状态 |
|------|------|------|
| Phase 1 | 核心框架（故事管理、特征定义、系统设置、主数据库） | ✅ 完成 |
| Phase 2 | 状态管理（角色、场景、物品、关系、导入导出） | ✅ 完成 |
| Phase 3 | 核心功能（LLM 客户端、向量存储、上下文构建、聊天对话、Agent Loop） | ✅ 完成 |
| Phase 4 | 叙事系统（伏笔、任务、事件、角色记忆、章节管理、写作规则） | ✅ 完成 |
| Phase 5 | 时间管理模块 | ✅ 完成 |
| | P0: 核心时间系统（时间单位、故事日历、章节时间线、预设模板、前端） | ✅ 完成 |
| | P1: 季节系统（天气生成器、节日管理、描写生成器、季节配置 API/前端） | ✅ 完成 |
| | P2: 高级功能（时间线视图、角色年龄追踪、LLM 时间工具集成） | ✅ 完成 |
| | P3: 时间事件触发系统（Event/Quest 时间绑定、自动激活、即将发生面板） | ✅ 完成 |
| Phase 5 增强 | NPC 日程与上下文注入 | ✅ 完成 |
| | NPCSchedule 表（NPC 按时段的行为/位置定义） | ✅ 完成 |
| | get_character/daily_schedule 注入（LLM 工具返回 NPC 日程） | ✅ 完成 |
| | get_location/open_periods/typical_characters（场景开放控制） | ✅ 完成 |
| | lightweight_builder 注入（available_characters/scenes/special_periods） | ✅ 完成 |
| | prompt_assembler 新区域（时间/场景/特殊时段注入） | ✅ 完成 |
| | character system_prompt 编辑器（前端 + 后端） | ✅ 完成 |
| | Story Importer Skill 与 import_engine.py | ✅ 完成 |

## 最近变更（Phase 5 增强）

### NPCSchedule 表
新增 `npc_schedules` 表（第 22 张表），定义 NPC 在特定时段的行为和位置：
- `character_id` - NPC 角色 ID
- `location_id` - 所在场景 ID
- `time_period` - 时段（早上/中午/下午/晚上/深夜）
- `activity` - 活动描述
- `unlock_condition` - 解锁条件
- `day_type` - 日期类型（每日/周末/特定日）

### LLM 工具增强
- `get_character` 增加 `daily_schedule` 字段，按时段返回 NPC 的位置和活动
- `get_location` 增加 `open_periods`、`is_unlocked`、`unlock_condition`、`typical_characters` 字段
- `get_character` 增加 `system_prompt` 字段返回角色专属提示词

### 上下文注入增强
- lightweight_builder 新增 `_get_available_characters()` — 按时段+位置过滤 NPC
- lightweight_builder 新增 `_get_available_scenes()` — 检测解锁和开放时段
- lightweight_builder 新增 `_get_active_special_periods()` — 检测特殊时段叙事提示
- prompt_assembler 新增 `_build_scene_context_section()` — 场景与特殊时段注入
- prompt_assembler 新增 `_build_time_section()` — 时间信息注入

### 前端增强
- CharacterDetailPage 新增 `system_prompt` 编辑器和展示（TextArea，6 行）
- 角色更新 API 新增 `system_prompt` 字段支持

### 导入引擎
- 新增 `backend/scripts/import_engine.py` — 配置驱动的故事数据导入引擎
- 新增 `.agents/skills/story-importer/` — Story Importer 技能
- 支持从 Markdown + JSON 混合格式导入完整故事设定
- 13 步自动化导入流程，含 NPC 日程、关系、时间系统

## 设计文档

| 文件 | 说明 |
|------|------|
| `docs/架构设计.md` | 系统架构设计 |
| `docs/数据库表设计.md` | 数据库表结构设计 |
| `docs/功能清单.md` | 完整功能列表 |
| `docs/功能流程详解.md` | 核心功能流程说明 |
| `docs/开发计划.md` | 开发计划 |
| `docs/模块化开发方式.md` | 模块化开发规范 |
| `docs/上下文注入改造方案.md` | 上下文按需加载方案 |
| `docs/时间管理模块/01-设计概述.md` | 时间管理设计概述 |
| `docs/时间管理模块/02-数据模型设计.md` | 时间管理数据模型 |
| `docs/时间管理模块/03-API设计.md` | 时间管理 API 设计 |
| `docs/时间管理模块/04-LLM集成方案.md` | 时间管理 LLM 集成方案 |
| `docs/时间管理模块/05-季节管理设计.md` | 季节管理设计 |
| `docs/时间管理模块/06-前端设计.md` | 时间管理前端设计 |
| `docs/时间管理模块/07-实现计划.md` | 时间管理实现计划 |
| `docs/时间管理模块/08-使用示例.md` | 时间管理使用示例 |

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

## 下一步

1. 端到端测试 NPC 日程系统（配置日程 → AI 写作时感知 → 注入上下文）
2. 端到端测试时间触发事件流程（配置触发时间 → 推进时间 → 验证自动激活 → 确认 AI 感知）
3. 系统集成测试（跨模块流程，如创建角色 → 设定特征 → 编写章节 → 提取实体）
4. Story Importer 对多种故事类型的适配性和稳定性验证
5. 用户体验优化（加载状态、错误提示、操作引导）

## Git 信息

- **仓库位置**：`D:\AI故事编写引擎\.git`
- **Git 路径**：`d:\Program Files\Git\bin\git.exe`
- **最新提交**：`6c5fff5 fix: 修复LLM工具调用格式和角色详情显示`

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
