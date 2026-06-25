# AI 故事编写引擎

一个基于 LLM 的智能故事创作辅助系统，支持 AI 辅助的故事编写、角色管理、场景管理、物品管理等功能。

## 项目架构

```
┌─────────────────────────────────────────────────────────────┐
│                      前端 (React + TypeScript)                │
│  ┌──────────┐ ┌──────────┐ ┌──────────┐ ┌──────────┐        │
│  │ 故事列表  │ │ 故事详情  │ │ 编写对话  │ │ 系统设置  │        │
│  └──────────┘ └──────────┘ └──────────┘ └──────────┘        │
│  ┌──────────┐ ┌──────────┐ ┌──────────┐ ┌──────────┐        │
│  │ 角色管理  │ │ 场景管理  │ │ 物品管理  │ │ 伏笔任务  │        │
│  └──────────┘ └──────────┘ └──────────┘ └──────────┘        │
└─────────────────────────┬───────────────────────────────────┘
                          │ HTTP / SSE
┌─────────────────────────┴───────────────────────────────────┐
│                    后端 (FastAPI + Python)                     │
│  ┌──────────────────────────────────────────────────────┐   │
│  │                    API 路由层                          │   │
│  │  /stories  /characters  /locations  /items  /chat    │   │
│  └──────────────────────────┬───────────────────────────┘   │
│  ┌──────────────────────────┴───────────────────────────┐   │
│  │                    业务模块层                          │   │
│  │  ┌─────────┐ ┌─────────┐ ┌─────────┐ ┌─────────┐    │   │
│  │  │ 上下文   │ │ LLM     │ │ 向量    │ │ 故事    │    │   │
│  │  │ 构建器   │ │ 客户端   │ │ 存储    │ │ 服务    │    │   │
│  │  │ (轻量级) │ │ (工具调用)│ │         │ │         │    │   │
│  │  └─────────┘ └─────────┘ └─────────┘ └─────────┘    │   │
│  │  ┌─────────┐ ┌─────────┐                             │   │
│  │  │ Prompt  │ │ 工具    │                             │   │
│  │  │ 组装器   │ │ 处理器  │                             │   │
│  │  └─────────┘ └─────────┘                             │   │
│  └──────────────────────────┬───────────────────────────┘   │
│  ┌──────────────────────────┴───────────────────────────┐   │
│  │                    数据存储层                          │   │
│  │  ┌─────────────┐ ┌─────────────┐ ┌─────────────┐    │   │
│  │  │   SQLite     │ │  ChromaDB   │ │  JSON 文件   │    │   │
│  │  │ (故事数据)   │ │ (向量索引)   │ │ (配置数据)   │    │   │
│  │  └─────────────┘ └─────────────┘ └─────────────┘    │   │
│  └──────────────────────────────────────────────────────┘   │
└─────────────────────────────────────────────────────────────┘
                          │
┌─────────────────────────┴───────────────────────────────────┐
│                    外部服务                                    │
│  ┌─────────────┐ ┌─────────────┐ ┌─────────────┐            │
│  │  DeepSeek   │ │   OpenAI    │ │  自定义 LLM  │            │
│  │    API      │ │    API      │ │    API      │            │
│  └─────────────┘ └─────────────┘ └─────────────┘            │
└─────────────────────────────────────────────────────────────┘
```

### 上下文按需加载架构（Skill Loading）

章节生成时采用**按需加载**策略，通过 Agent Loop 让 LLM 主动查询需要的信息：

```
┌─────────────────────────────────────────────────────────────┐
│  System Prompt（常驻，每轮都带）                               │
│  ├── 身份和原则（固定）                                      │
│  ├── 工具定义（固定）                                        │
│  └── 索引/目录（轻量，~50 tokens/项）                        │
│      - 角色列表（仅名称）                                    │
│      - 规则索引（名称+分类）                                 │
│      - 记忆索引（角色+数量）                                 │
│      - 伏笔/任务摘要                                         │
│      - 当前可用角色（NPCSchedule 按时段+场景自动过滤）       │
│      - 可用场景+特殊时段（已解锁且当前时段开放）             │
├─────────────────────────────────────────────────────────────┤
│  按需注入层（通过工具调用，重量级）                            │
│  ├── get_character：角色详细信息（~500 tokens/角色）          │
│  ├── get_location：场景详细描述（~300 tokens/场景）           │
│  ├── get_item：物品详细信息（~200 tokens/物品）               │
│  ├── search_memories：相关记忆（~100 tokens/条）              │
│  ├── get_writing_rule：规则完整内容（~200 tokens/规则）       │
│  └── check_consistency：一致性检查结果                        │
└─────────────────────────────────────────────────────────────┘
```

**Token 预算**：总预算约 10000 tokens

| 部分 | Token 预算 | 说明 |
|------|-----------|------|
| System Prompt（固定） | ~2000 | 身份、原则、工具定义 |
| System Prompt（动态） | ~500 | 故事状态摘要、索引信息 |
| 工具调用 | ~3000 | LLM 主动查询详细信息 |
| 最终响应 | ~4500 | 生成的章节内容 |

**可用工具（10个）**：

| 工具 | 功能 | 使用场景 |
|------|------|----------|
| `get_character` | 获取角色详细信息（含日程、特征分组） | 提到某个角色时 |
| `list_characters` | 列出所有角色 | 需要了解角色列表时 |
| `get_location` | 获取场景详细信息（含开放时段、在场NPC） | 提到某个场景时 |
| `get_item` | 获取物品详细信息 | 提到某个物品时 |
| `get_foreshadows` | 获取伏笔列表 | 需要了解伏笔状态时 |
| `get_quests` | 获取任务列表 | 需要了解任务进度时 |
| `get_writing_rule` | 获取写作规则详情 | 需要参考写作风格时 |
| `search_memories` | 语义搜索角色记忆 | 需要回忆过去事件时 |
| `search_chapters` | 语义搜索章节内容 | 需要查找历史内容时 |
| `check_consistency` | 检查一致性 | 检查新内容是否与设定冲突 |

## 核心功能详细说明

### 1. AI 故事编写对话（核心）

通过与 AI 对话来创作故事内容，支持 **Agent Loop**（LLM 可主动调用工具获取信息）和流式生成。

**工作流程：**
1. 用户发送编写指令（如「写一个开篇章节，主角是一个山村少年」）
2. 系统构建轻量级上下文（故事状态摘要、索引信息）
3. 组装 System Prompt（身份 + 工具定义 + 索引信息）
4. **Agent Loop**：LLM 可主动调用工具获取角色、场景、记忆等详细信息
5. 生成章节内容（流式输出，支持工具调用通知）
6. 用户确认后，系统自动提取新出现的角色、场景、物品
7. 提取的信息自动创建到数据库中

**SSE 输出格式：**
```
data: {"type": "content", "content": "# 第一章"}
data: {"type": "tool_call", "name": "get_character", "input": {"name": "林远"}}
data: {"type": "tool_result", "name": "get_character", "result": "{...}"}
data: {"type": "content", "content": "清晨的阳光..."}
data: {"type": "done", "word_count": 1500, "conversation_id": "..."}
```

### 2. 特征定义系统

采用 EAV（Entity-Attribute-Value）模式，允许用户自定义角色、场景、物品的属性。

**特征类型：**
- `text` - 文本（如姓名、描述）
- `number` - 数字（如年龄、生命值）
- `boolean` - 布尔（如是否已婚）
- `enum` - 枚举（如性别、境界）
- `list` - 列表（如持有物品、掌握技能）

### 3. 状态管理系统

各实体支持状态流转：

**伏笔状态：** pending → ready → activated

**任务状态：** locked → ready → active → completed / failed

**事件状态：** pending → active → resolved / abandoned

### 4. 时间管理系统

时间管理系统为故事提供完整的时间维度支持，让作者可以精确控制故事的时间流逝。

**核心概念：**
- **时间单位** — 用户自定义故事的时间体系（纪元/年/季/月/日/时段），支持任意幻想世界的时间格式
- **故事日历** — 以 `total_days` 为唯一运算基准，记录故事当前时间，支持时间推进
- **章节时间线** — 记录每章起止时间，支持时间跳跃和闪回
- **角色时间状态** — 追踪角色在不同时间点的年龄、位置、状态
- **季节系统** — 配置季节的天气模式、节日事件、环境描写参考
- **时间检查点** — 保存和恢复时间状态，用于闪回叙事

**可用工具（9个）：**
- `get_current_time` — 获取故事当前时间
- `advance_time` — 推进故事时间
- `set_story_time` — 设置指定时间点
- `get_time_info` — 获取详细时间信息（季节/天气/节日）
- `get_calendar_info` — 获取故事日历和特殊日期
- `get_season_info` — 获取当前季节的天气/描写参考
- `search_time_timeline` — 搜索时间线上的事件
- `get_character_age` — 获取角色在指定时间的年龄
- `check_time_consistency` — 检查时间一致性

**前端页面：**
- **时间管理页** — 查看和设置故事时间，管理时间单位
- **时间配置页** — 配置时间单位模板、季节参数
- **时间线视图** — 可视化展示章节时间线

## 快速开始

### 1. 启动后端

```bash
cd backend
python -m uvicorn main:app --host 127.0.0.1 --port 11259
```

启动成功后访问 http://127.0.0.1:11259/docs 查看 API 文档。

### 2. 启动前端

```bash
cd frontend
npm run dev
```

启动成功后访问 http://localhost:5173 进入系统。

### 3. 配置 LLM API

首次使用需要配置 LLM API：

1. 打开系统设置页面
2. 选择 API 提供商（DeepSeek / OpenAI / 自定义）
3. 输入 API Key
4. 输入 API 地址（如果不是官方）
5. 选择模型
6. 点击"测试连接"验证配置

**DeepSeek 配置示例**：
```
提供商：deepseek
API Key：sk-xxx
API 地址：https://api.deepseek.com
模型：deepseek-chat
```

**OpenAI 配置示例**：
```
提供商：openai
API Key：sk-xxx
API 地址：https://api.openai.com
模型：gpt-4
```

---

## 使用流程

### 第一步：创建故事

1. 点击"创建新故事"
2. 输入故事名称和简介
3. 点击"创建"

### 第二步：配置时间系统

时间系统为故事提供完整的时间维度支持，让作者精确控制故事的时间流逝。

1. 进入故事详情页
2. 点击「时间管理」功能卡片
3. 选择预设时间模板（简单/标准/历史/修仙/科幻），点击「应用」
4. 或手动配置时间单位（纪元/年/月/日/时段）
5. 设置初始时间（故事开始的时间点）
6. 配置季节信息（天气、节日、描写参考）

**预设时间模板**：
- **简单** — 仅年月日，适合现当代题材
- **标准** — 年/月/日/时段，适合通用题材
- **历史** — 朝代/年号/年/月/日，适合历史题材
- **修仙** — 纪元/年/月/日/时段，适合仙侠修仙题材
- **科幻** — 星系纪元/星历/月/日/时段，适合科幻题材

**时间推进操作**：
- 在故事编写页面中，AI 将自动根据剧情推进时间
- 也可手动进入时间管理页面，点击「推进时间」
- 支持按"几天后""几个月后""几年后"等自然语言推进
- 时间推进后，角色年龄和季节状态自动更新

### 第三步：配置特征定义

特征定义决定了角色、场景、物品有哪些属性。

1. 进入故事详情页
2. 点击"特征管理"标签页
3. 点击"进入特征管理"
4. 创建特征（如：姓名、年龄、武功境界）
5. 创建特征组（如：基础信息、外貌、能力），并指定类型（角色/场景/物品）
6. 将特征绑定到特征组（支持一个特征绑定到多个组）

**特征类型**：
- text — 文本（如：姓名、描述）
- number — 数字（如：年龄、生命值）
- boolean — 布尔（如：是否已婚）
- enum — 枚举（如：性别、境界）
- list — 列表（如：持有物品、掌握技能）

**特征组类型**：
- character — 角色特征
- location — 场景特征
- item — 物品特征

### 第四步：创建角色

1. 进入角色管理页面
2. 点击"创建角色"
3. 填写角色信息（名称、类型、描述）
4. 编辑角色特征值

**角色类型**：
- protagonist — 主角
- npc — NPC

### 第五步：创建场景

1. 进入场景管理页面
2. 点击"创建场景"
3. 填写场景信息（名称、描述、类型）
4. 设置父场景（支持层级结构）
5. 编辑场景特征值

### 第六步：创建物品

1. 进入物品管理页面
2. 点击"创建物品"
3. 填写物品信息（名称、描述、类型）
4. 编辑物品特征值
5. 设置持有者

### 第七步：开始编写

1. 进入故事编写页面
2. 输入编写指令（如："写一个开篇，主角是一个山村少年"）
3. 点击"发送"
4. 等待 AI 生成内容
5. 查看生成的章节内容
6. 点击"确认保存"
7. 查看提取的信息（新角色、新场景、新物品）
8. 确认保存提取的信息

---

## 功能说明

### 故事编写对话

故事编写对话是核心功能，支持：

- **流式生成** — 实时显示 AI 生成的内容
- **信息提取** — 自动从章节中提取新角色、新场景、新物品
- **一致性检查** — 检测与已有内容的冲突
- **自动创建** — 确认后自动创建新实体

### 角色管理

- 创建、编辑、删除角色
- 管理角色特征值
- 管理角色关系
- 批量导入角色（JSON 格式）

### 场景管理

- 创建、编辑、删除场景
- 支持层级结构（父子场景）
- 管理场景特征值
- 批量导入场景（JSON 格式）

### 物品管理

- 创建、编辑、删除物品
- 管理物品特征值
- 管理物品持有者

### 关系管理

- 创建、删除角色关系
- 支持多重关系（既是父子也是师徒）
- 关系类型可配置

### 伏笔管理

- 创建、编辑、删除伏笔
- 伏笔状态：待激活 → 已就绪 → 已激活
- 支持激活条件配置

### 任务管理

- 创建、编辑、删除任务
- 任务状态：锁定 → 就绪 → 进行中 → 完成 / 失败
- 支持前置条件、截止时间

### 事件管理

- 创建、编辑、删除事件
- 事件状态：待处理 → 进行中 → 已解决 / 已放弃
- 支持触发条件配置

### 时间管理

时间管理系统为故事提供完整的时间维度支持，支持自定义时间体系、季节配置、角色年龄追踪等功能。

#### 时间单位配置

自定义故事的时间系统层级结构：

- 支持最多 6 级时间单位（纪元/年/月/日/时段），层级名称和换算关系可自定义
- 内置 5 种预设模板：
  - **简单** — 年/月/日，适合现当代题材
  - **标准** — 年/月/日/时段，适合通用题材
  - **历史** — 朝代/年号/年/月/日，适合历史题材
  - **修仙** — 纪元/年/月/日/时段，适合仙侠修仙题材
  - **科幻** — 星系纪元/星历/月/日/时段，适合科幻题材
- 每个单位可自定义名称（如将"年"改为"恒星年"）、显示格式和换算基数
- 支持一键应用模板，也可在模板基础上微调

#### 故事日历

查看和操作故事当前时间：

- **查看当前时间** — 以配置的时间单位格式展示故事当前时间点
- **推进时间** — 按指定天数向前推进，支持"几天后""几个月后""几年后"等自然语言
- **设置时间** — 直接跳转到任意指定时间点
- 时间变更后自动更新所有关联数据（角色年龄、季节、时间线）

#### 时间线视图

可视化查看章节时间分布：

- 以时间轴形式展示每个章节的起止时间和时间跨度
- 支持时间跳跃和闪回章节的标注
- 统计各章节之间的时间间隔
- 直观查看故事的整体时间节奏

#### 季节管理

配置四季变化，增强故事沉浸感：

- 自动根据当前时间计算季节（可配置季节划分规则）
- **天气生成** — 根据季节自动生成合适的天气描述（如春季多雨、冬季飘雪）
- **节日管理** — 支持配置故事世界中的节日，包括日期、习俗、氛围描述
- **描写参考** — 每个季节配置环境描写参考文本，供 LLM 生成时使用
- 所有季节参数可自定义，适应不同类型世界的季节规律

#### 角色年龄追踪

自动追踪角色随章节推进的年龄变化：

- 角色创建时可设置出生日期或初始年龄
- 每次时间推进后自动更新角色年龄
- 在章节时间线中记录角色在每个时间点的年龄状态
- 支持查看角色年龄变化曲线

#### 时间检查点

用于闪回叙事和时间跳跃后的状态恢复：

- 在闪回场景开始前保存当前时间快照
- 闪回场景结束后一键恢复之前的时间状态
- 支持命名检查点，方便回溯管理
- 检查点包含完整的时间上下文（当前时间、季节、角色年龄位置）

#### AI 时间工具

LLM 在生成章节时可主动查询和操作时间，共 9 个工具：

| 工具 | 功能 | 使用场景 |
|------|------|----------|
| `get_current_time` | 获取故事当前时间 | 了解当前时间点 |
| `advance_time` | 推进故事时间 | 剧情需要时间跳跃时 |
| `set_story_time` | 设置指定时间点 | 切换到特定时间 |
| `get_time_info` | 获取季节/天气/节日信息 | 需要环境描写时 |
| `get_calendar_info` | 获取故事日历和特殊日期 | 规划剧情日程时 |
| `get_season_info` | 获取当前季节的天气/描写参考 | 获取环境描写素材 |
| `search_time_timeline` | 搜索时间线上的事件 | 查询某时间点发生的事 |
| `get_character_age` | 获取角色在指定时间的年龄 | 确认角色年龄是否合理 |
| `check_time_consistency` | 检查时间一致性 | 验证时间线有无冲突 |

#### 时间事件触发

将故事事件和任务绑定到具体时间点，时间推进时自动激活：

- **事件时间绑定** — 创建/编辑事件时可设置 `trigger_total_days`（触发天数），到达该天数时事件自动从「待触发」变为「进行中」
- **任务时间绑定** — 创建/编辑任务时可设置 `start_total_days`（开始天数），到达后任务自动从「锁定」变为「就绪」
- **自动激活** — 每次时间推进（AI 写作或手动操作），系统自动检查是否有到期的事件/任务并激活
- **即将发生面板** — 时间管理页面显示未来事件倒计时，≤7 天红色警告
- **AI 感知** — LLM 新增 `get_upcoming_events` 工具，写作时可主动查询即将发生的事件，确保剧情与预设事件对齐

---

## API 使用示例

### 创建故事

```bash
curl -X POST http://127.0.0.1:11259/api/stories/ \
  -H "Content-Type: application/json" \
  -d '{"name": "修仙传", "description": "一个山村少年的修仙之路"}'
```

### 创建角色

```bash
curl -X POST http://127.0.0.1:11259/api/stories/{story_id}/characters/ \
  -H "Content-Type: application/json" \
  -d '{
    "name": "林远",
    "type": "protagonist",
    "description": "一个普通的山村少年，性格坚毅"
  }'
```

### 创建场景

```bash
curl -X POST http://127.0.0.1:11259/api/stories/{story_id}/locations/ \
  -H "Content-Type: application/json" \
  -d '{
    "name": "青石村",
    "description": "林远出生的小村庄",
    "type": "village"
  }'
```

### 故事编写对话（流式）

```bash
curl -X POST http://127.0.0.1:11259/api/stories/{story_id}/chat \
  -H "Content-Type: application/json" \
  -d '{"message": "写一个开篇章节，主角是一个山村少年"}'
```

响应格式（SSE）：
```
data: {"type": "content", "content": "# 第一章"}
data: {"type": "content", "content": " 青石村的黎明"}
data: {"type": "content", "content": "\n\n清晨的阳光..."}
data: {"type": "done", "chapter_id": "xxx", "word_count": 1500}
```

### 确认保存章节

```bash
curl -X POST http://127.0.0.1:11259/api/stories/{story_id}/chat/confirm \
  -H "Content-Type: application/json" \
  -d '{
    "chapter_id": "xxx",
    "confirm_characters": true,
    "confirm_locations": true,
    "confirm_items": true
  }'
```

### 批量导入角色

```bash
curl -X POST http://127.0.0.1:11259/api/stories/{story_id}/characters/import \
  -H "Content-Type: application/json" \
  -d '{
    "characters": [
      {"name": "林远", "type": "protagonist", "description": "山村少年"},
      {"name": "清虚道人", "type": "npc", "description": "青云宗长老"}
    ]
  }'
```

### 创建伏笔

```bash
curl -X POST http://127.0.0.1:11259/api/stories/{story_id}/foreshadows/ \
  -H "Content-Type: application/json" \
  -d '{
    "content": "林远手臂上的神秘胎记",
    "chapter_created": 1,
    "related_characters": ["character_id_1"]
  }'
```

### 创建任务

```bash
curl -X POST http://127.0.0.1:11259/api/stories/{story_id}/quests/ \
  -H "Content-Type: application/json" \
  -d '{
    "name": "寻找灵药",
    "description": "前往青云山寻找救命灵药",
    "type": "main",
    "deadline": "第10章"
  }'
```

### 时间管理

#### 获取当前时间

```bash
curl -X GET http://127.0.0.1:11259/api/stories/{story_id}/calendar \
  -H "Content-Type: application/json"
```

#### 推进时间

```bash
curl -X POST http://127.0.0.1:11259/api/stories/{story_id}/calendar/advance \
  -H "Content-Type: application/json" \
  -d '{
    "days": 30
  }'
```

#### 设置指定时间

```bash
curl -X POST http://127.0.0.1:11259/api/stories/{story_id}/calendar/set \
  -H "Content-Type: application/json" \
  -d '{
    "time_point": {
      "year": 5,
      "month": 3,
      "day": 15
    }
  }'
```

#### 应用时间模板

```bash
curl -X POST http://127.0.0.1:11259/api/stories/{story_id}/time-templates/{template_id}/apply \
  -H "Content-Type: application/json"
```

#### 获取季节信息

```bash
curl -X GET http://127.0.0.1:11259/api/stories/{story_id}/seasons/current \
  -H "Content-Type: application/json"
```

---

## 批量导入

### 导入角色

支持 JSON 格式批量导入角色，使用 `feature_groups` 嵌套格式：

```json
{
  "characters": [
    {
      "name": "林远",
      "type": "protagonist",
      "description": "一个普通的山村少年",
      "feature_groups": {
        "基础信息": {
          "年龄": 18,
          "性别": "男",
          "籍贯": "青石村"
        },
        "外貌": {
          "发型": "黑色短发",
          "身高": "中等"
        }
      }
    },
    {
      "name": "清虚道人",
      "type": "npc",
      "description": "青云宗长老",
      "feature_groups": {
        "基础信息": {
          "年龄": 200,
          "性别": "男"
        },
        "能力": {
          "境界": "元婴",
          "法力": 5000
        }
      }
    }
  ]
}
```

#### 字段说明

| 字段 | 必填 | 说明 | 存储位置 |
|------|------|------|----------|
| `name` | ✅ | 角色名称 | Character 表 |
| `type` | ✅ | 角色类型（protagonist/npc） | Character 表 |
| `description` | ❌ | 角色描述 | Character 表 |
| `feature_groups` | ❌ | 额外特征组 | EntityFeature 表 |

> **注意**：`name`、`type`、`description` 已存入角色表，**不要**在 `feature_groups` 中重复包含"姓名"、"角色类型"、"描述"等字段。

#### 特征多对多关联

支持一个特征同时属于多个特征组：

```json
{
  "feature_groups": {
    "基础信息": {
      "姓名": "林远",
      "年龄": 18
    },
    "外貌": {
      "姓名": "林远",
      "发型": "黑色短发"
    }
  }
}
```

系统会自动：
- 只创建 1 个"姓名"特征定义
- 在 `feature_group_features` 表中记录与多个特征组的关联关系

#### 旧格式兼容

系统兼容旧的扁平 `features` 格式，会自动转换为 `feature_groups` 格式：

```json
{
  "characters": [
    {
      "name": "林远",
      "character_type": "protagonist",
      "description": "...",
      "features": {
        "feature_name": "林远",
        "feature_age": 18
      }
    }
  ]
}
```

### 导入场景

支持 JSON 格式批量导入场景：

```json
{
  "locations": [
    {
      "name": "青石村",
      "description": "林远出生的小村庄",
      "type": "village",
      "feature_groups": {
        "地理信息": {
          "位置": "东域",
          "气候": "温带"
        }
      }
    }
  ]
}
```

### 导入特征定义

支持 JSON 格式批量导入特征定义：

```json
{
  "feature_definitions": [
    {
      "id": "group_basic",
      "name": "基础信息",
      "definition_type": "group",
      "applies_to": ["all"]
    },
    {
      "id": "feature_name",
      "name": "名称",
      "definition_type": "feature",
      "parent_id": "group_basic",
      "data_type": "text"
    }
  ]
}
```

---

## 配置文件

### 系统配置

系统配置存储在 `backend/data/settings.json`：

```json
{
  "provider": "deepseek",
  "api_key": "sk-xxx",
  "base_url": "https://api.deepseek.com",
  "model": "deepseek-chat",
  "system_prompt": "你是一个故事编写助手...",
  "chapter_prompt": "请根据以下要求生成章节内容...",
  "extract_prompt": "请从以下内容中提取结构化信息...",
  "temperature": 0.7,
  "max_tokens": 4096,
  "top_p": 1.0
}
```

### 故事配置

每个故事的配置存储在 `backend/data/stories/{story_id}/config/` 目录下。

---

## 数据存储

### 目录结构

```
backend/data/
├── main.db                    # 主数据库（故事列表）
├── settings.json              # 系统配置
├── stories/
│   ├── {story_id}/
│   │   ├── story.db           # 故事数据库
│   │   ├── vectors/           # 向量索引
│   │   └── config/            # 故事配置
│   └── ...
└── chroma/                    # ChromaDB 数据
```

### 数据库表

每个故事有独立的 SQLite 数据库，包含以下表：

- chapters — 章节
- characters — 角色
- locations — 场景
- items — 物品
- feature_definitions — 特征定义
- entity_features — 特征值
- character_relationships — 角色关系
- character_memories — 角色记忆
- foreshadows — 伏笔
- quests — 任务
- events — 事件
- writing_rules — 写作规则
- time_units — 时间单位定义
- story_calendar — 故事日历
- chapter_timelines — 章节时间线
- character_time_states — 角色时间状态
- season_configs — 季节配置
- time_checkpoints — 时间检查点
- npc_schedules — NPC 日程（按时段定义角色所在位置和行为）

---

## 新特性（Phase 5 增强）

### NPC 日程系统

通过 `npc_schedules` 表定义角色在特定时段的所在位置和行为。

**工作方式**：
- 章节生成时，`lightweight_builder` 按「当前时段 + 当前场景」自动过滤日程表
- 结果注入 System Prompt 的「当前可用角色」段，LLM 无需调用工具即可知道谁在哪
- `get_character` 和 `get_location` 工具也会自动附带日程信息
- 支持场景层级展开（如"杏花新村"会递归查询所有子场景的 NPC）

### 场景开放与解锁

- `locations` 表新增 `open_periods`（开放时段）、`is_unlocked`（是否已解锁）、`unlock_condition`（解锁条件）
- System Prompt 自动过滤并展示当前可用的场景
- 作者可手动解锁场景（前端编辑 `is_unlocked`）

### 上下文装配管道

```
NPCSchedule / Location / StoryCalendar
        ↓
lightweight_builder (build_context)
        ↓ 产出 available_characters/scenes/special_periods
prompt_assembler (assemble_system_prompt)
        ↓ 注入 System Prompt
LLM 直接可见当前时段谁在哪、哪些场景可用
```

### Story Importer Skill

通过 `.agents/skills/story-importer/` 可一键导入外部故事数据：
- 解析 Markdown 角色/场景文件 → 自动创建特征定义 + 角色 + 特征值
- 解析时间表 → NPC 日程
- 解析关系表 → 角色关系
- 解析 JSON → 物品/事件/任务/伏笔/写作规则

```bash
cd backend
python scripts/import_engine.py --config config.json --data "D:\故事文件夹"
```

---

## 常见问题

### Q: 如何备份数据？

A: 复制 `backend/data/` 目录即可。

### Q: 如何迁移数据？

A: 复制整个 `backend/data/` 目录到新服务器。

### Q: 支持哪些 LLM？

A: 支持所有兼容 OpenAI API 格式的 LLM，包括：
- DeepSeek
- OpenAI
- Claude（通过兼容层）
- 本地模型（如 Ollama）

### Q: 如何自定义写作规则？

A: 在故事设置页面的"写作规则"中添加规则，支持 Markdown 格式。

### Q: 如何批量导入数据？

A: 在角色/场景/物品管理页面点击"批量导入"按钮，支持 JSON 格式。

### Q: 如何导出故事？

A: 在故事详情页点击"导出"按钮，可导出为 JSON 格式。

---

## 技术栈

### 后端

- Python 3.12
- FastAPI
- SQLAlchemy
- SQLite
- ChromaDB
- sentence-transformers

### 前端

- React 18
- TypeScript
- Ant Design 5
- Tailwind CSS
- Zustand
- Vite 5

### 部署

- Nginx（反向代理）
- HTTPS（自签名证书）

---

## 端口配置

| 服务 | 端口 | 说明 |
|------|------|------|
| 后端 API | 11259 | FastAPI 服务 |
| 前端开发 | 5173 | Vite 开发服务器 |
| Nginx | 443 | HTTPS 访问 |

---

## 开发相关

### 项目结构

```
ai-story-engine/
├── backend/
│   ├── api/                # API 路由
│   │   ├── time_units.py   # 时间单位管理
│   │   ├── timeline.py     # 时间线管理
│   │   ├── calendar.py     # 故事日历管理
│   │   └── season_configs.py # 季节配置管理
│   ├── modules/
│   │   ├── common/         # 公共模块（数据库/模型/工具）
│   │   ├── time/           # 时间管理模块
│   │   │   ├── season_manager.py      # 季节管理
│   │   │   ├── season_description.py  # 季节描写生成
│   │   │   ├── weather_generator.py   # 天气生成
│   │   │   ├── festival_manager.py    # 节日管理
│   │   │   └── templates.py           # 时间模板
│   │   ├── llm/            # LLM 集成
│   │   ├── vector/         # 向量存储
│   │   └── context/        # 上下文构建
│   ├── main.py             # FastAPI 入口
│   ├── config.py           # 配置
│   └── requirements.txt    # 依赖
│
├── frontend/
│   ├── src/
│   │   ├── api/            # API 封装
│   │   │   ├── timeApi.ts  # 时间管理 API
│   │   │   └── ...
│   │   ├── stores/         # 状态管理
│   │   │   ├── timeStore.ts # 时间管理状态
│   │   │   └── ...
│   │   ├── pages/          # 页面组件
│   │   │   ├── TimeManagePage.tsx   # 时间管理页面
│   │   │   ├── TimeConfigPage.tsx   # 时间配置页面
│   │   │   ├── TimelineViewPage.tsx # 时间线视图页面
│   │   │   └── ...
│   │   ├── components/     # 公共组件
│   │   │   ├── TimeDisplay.tsx           # 时间显示组件
│   │   │   ├── TimeAdvanceModal.tsx      # 时间推进对话框
│   │   │   ├── TimeSetModal.tsx          # 时间设置对话框
│   │   │   ├── TimeUnitEditor.tsx        # 时间单位编辑器
│   │   │   ├── TimeTemplateSelector.tsx  # 时间模板选择器
│   │   │   ├── TimelineChart.tsx         # 时间线图表
│   │   │   └── ...
│   │   └── App.tsx         # 路由配置
│   └── package.json
│
├── docs/                   # 文档
│   ├── 架构设计.md
│   ├── 数据库表设计.md
│   ├── 功能清单.md
│   ├── 功能流程详解.md
│   ├── 开发计划.md
│   └── 模块化开发方式.md
│
└── README.md
```

### 启动命令

```bash
# 后端
cd backend
python -m uvicorn main:app --host 127.0.0.1 --port 11259

# 前端
cd frontend
npm run dev
```

### API 文档

访问 http://127.0.0.1:11259/docs 查看完整的 API 文档。

### 配置说明

#### 环境变量配置

在 `backend/.env` 文件中配置：

```env
# 应用配置
APP_NAME=AI Story Engine
APP_VERSION=0.1.0
DEBUG=true

# 服务配置
HOST=0.0.0.0
PORT=11259

# 数据目录
DATA_DIR=./data

# LLM 配置
LLM_PROVIDER=deepseek
LLM_API_KEY=sk-xxx
LLM_BASE_URL=https://api.deepseek.com
LLM_MODEL=deepseek-chat

# 嵌入模型配置
EMBEDDING_MODEL=all-MiniLM-L6-v2
EMBEDDING_DEVICE=cpu

# ChromaDB 配置
CHROMA_PERSIST_DIR=./data/chroma

# 章节生成配置
CHAPTER_TOKEN_BUDGET=8000
MAX_RECENT_SUMMARIES=3
MAX_MEMORY_RESULTS=5
```

#### 用户配置

通过前端设置页面配置，存储在 `backend/data/settings.json`：

```json
{
  "provider": "deepseek",
  "api_key": "sk-xxx",
  "base_url": "https://api.deepseek.com",
  "model": "deepseek-chat",
  "system_prompt": "你是一个故事编写助手...",
  "temperature": 0.7,
  "max_tokens": 4096,
  "top_p": 1.0
}
```

### 开发指南

#### 添加新的 API 端点

1. 在 `backend/api/` 目录下创建或编辑路由文件
2. 定义路由和处理函数
3. 在 `backend/main.py` 中注册路由

```python
# backend/api/example.py
from fastapi import APIRouter

router = APIRouter()

@router.get("/")
async def list_items():
    return {"items": []}
```

```python
# backend/main.py
from api.example import router as example_router

app.include_router(example_router, prefix="/api/example", tags=["example"])
```

#### 添加新的数据模型

1. 在 `backend/modules/common/models.py` 中定义模型
2. 继承 `Base` 类
3. 重启服务后自动创建表

```python
from modules.common.database import Base

class NewModel(Base):
    __tablename__ = "new_table"
    
    id = Column(String, primary_key=True)
    story_id = Column(String, nullable=False)
    name = Column(String, nullable=False)
```

#### 添加新的前端页面

1. 在 `frontend/src/pages/` 目录下创建页面组件
2. 在 `frontend/src/App.tsx` 中添加路由

```tsx
// frontend/src/pages/NewPage.tsx
export default function NewPage() {
  return <div>New Page</div>;
}
```

```tsx
// frontend/src/App.tsx
import NewPage from './pages/NewPage';

<Route path="/stories/:storyId/new" element={<NewPage />} />
```

#### 添加新的状态管理

1. 在 `frontend/src/stores/` 目录下创建 store 文件
2. 使用 Zustand 创建 store

```typescript
import { create } from 'zustand';

interface NewStore {
  data: any[];
  loading: boolean;
  fetchData: () => Promise<void>;
}

export const useNewStore = create<NewStore>((set) => ({
  data: [],
  loading: false,
  fetchData: async () => {
    set({ loading: true });
    // fetch data...
    set({ data: [], loading: false });
  },
}));
```
