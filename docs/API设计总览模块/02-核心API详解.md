# 核心 API 详解

## 一、故事 CRUD

**文件：** `backend/api/stories.py`（第 1-240 行）
**前缀：** `/api/stories`

故事是系统的顶层实体。每个故事拥有独立的 SQLite 数据库（`data/stories/{story_id}/story.db`），
数据完全隔离。StoryService 负责协调主数据库和子数据库的创建。

### 端点清单

```
GET    /api/stories                  → 获取故事列表（仅 active）
GET    /api/stories/deleted          → 获取已软删除的故事列表
GET    /api/stories/{story_id}       → 获取单个故事详情
POST   /api/stories                  → 创建故事
PUT    /api/stories/{story_id}       → 更新故事信息
DELETE /api/stories/{story_id}       → 软删除故事（状态标记 deleted）
DELETE /api/stories/{story_id}/physical → 物理删除（不可恢复）
GET    /api/stories/{story_id}/export   → 导出故事（JSON）
POST   /api/stories/import           → 导入故事
```

### 关键实现细节

**创建故事**（第 100-118 行）：
```python
# 创建时自动执行三件事：
#   1. 在 main.db 中创建故事记录
#   2. 创建独立的 story.db（调用 StoryService）
#   3. 初始化 ChromaDB 向量索引目录
# 返回故事信息（含自动生成的 ID）
```

**软删除 vs 物理删除**（第 144-193 行）：
- 软删除：设置 `status = "deleted"`，数据完整保留，可通过回收站恢复
- 物理删除：删除 story.db 文件 + vectors/ 目录 + main.db 记录，不可恢复

### 数据模型（`models.py` 第 143-176 行）

```python
class Story(Base):
    __tablename__ = "stories"
    id         = Column(String, primary_key=True)   # UUID
    name       = Column(String, nullable=False)      # 故事名称
    description = Column(Text)                       # 故事简介
    status     = Column(String, default="active")    # active / archived / deleted
    created_at = Column(DateTime, server_default=func.now())
    updated_at = Column(DateTime, ...)
```

## 二、角色管理

**文件：** `backend/api/characters.py`（第 1-869 行）
**前缀：** `/api/stories/{story_id}/characters`

### 端点清单

```
POST   /api/stories/{sid}/characters                  → 创建角色
GET    /api/stories/{sid}/characters                   → 角色列表
GET    /api/stories/{sid}/characters/{cid}             → 角色详情（含特征值）
PUT    /api/stories/{sid}/characters/{cid}             → 更新角色
DELETE /api/stories/{sid}/characters/{cid}             → 删除角色（级联特征值）
GET    /api/stories/{sid}/characters/{cid}/time-states → 时间状态历史
PUT    /api/stories/{sid}/characters/{cid}/features    → 更新特征值（upsert）
GET    /api/stories/{sid}/characters/{cid}/features    → 获取特征值
POST   /api/stories/{sid}/characters/import            → 批量导入
```

### 特征值更新（第 538-644 行，核心模式）

特征值的更新采用 **upsert** 语义：

```
客户端请求:
  PUT /api/stories/{sid}/characters/{cid}/features
  {"features": [{"feature_path": "group_basic.feature_age", "feature_value": 18}]}

服务端逻辑:
  1. 验证角色存在 → 404 如果不存在
  2. 遍历 features 列表：
     a. 按 entity_type + entity_id + feature_path 查询 EntityFeature 表
     b. 存在 → 更新 feature_value
     c. 不存在 → 创建新 EntityFeature 记录
  3. session.commit()
  4. 返回完整特征值列表 + 特征名解析
```

### 批量导入（第 797-869 行）

导入格式支持嵌套 `feature_groups`：

```json
{
  "characters": [
    {
      "name": "林远",
      "type": "protagonist",
      "description": "山村少年",
      "feature_groups": {
        "基础信息": {"年龄": 18, "性别": "男"},
        "外貌": {"发型": "短发", "发色": "黑色"}
      }
    }
  ]
}
```

处理流程：`import_entities_with_features()` 自动创建特征定义、特征组关联和特征值。

### 角色类型

| 类型 | 说明 | 上下文策略 |
|------|------|-----------|
| `protagonist` | 主角 | 优先加载，始终在上下文中 |
| `npc` | 非玩家角色 | 按需加载 |

### 角色状态流转（`models.py` 第 242-244 行）

```
active → inactive / departed / dead
```

## 三、场景管理

**文件：** `backend/api/locations.py`（第 1-571 行）
**前缀：** `/api/stories/{story_id}/locations`

### 端点清单

```
POST   /api/stories/{sid}/locations                  → 创建场景
GET    /api/stories/{sid}/locations                   → 场景列表（支持 ?tree=true）
GET    /api/stories/{sid}/locations/{lid}             → 场景详情（含特征值）
PUT    /api/stories/{sid}/locations/{lid}             → 更新场景
DELETE /api/stories/{sid}/locations/{lid}             → 删除场景（级联处理）
PUT    /api/stories/{sid}/locations/{lid}/features    → 更新特征值（全量替换）
GET    /api/stories/{sid}/locations/{lid}/features    → 获取特征值
POST   /api/stories/{sid}/locations/import            → 批量导入
```

### 树形结构查询（第 71-98 行）

```
GET /api/stories/{sid}/locations?tree=true

_build_tree() 递归算法:
  1. 查询所有场景 → 得到一个扁平列表
  2. 遍历列表，对每个场景：
     a. 如果 loc.parent_id == parent_id → 加入当前层
     b. 递归调用 _build_tree() 构建该节点的子节点
  3. 返回嵌套树结构（每个节点含 children 列表）
```

### 删除的级联处理（第 313-370 行）

```python
# 删除场景时执行三步操作：
# 1. 删除关联的特征值（EntityFeature）
# 2. 子场景的 parent_id 置空（升为顶级场景）
# 3. 删除场景本身
#
# 注意：子场景不会被级联删除，只断开父子关系。
```

### 更新时的循环引用保护（第 276-286 行）

```python
# 更新 parent_id 时做两个校验：
# 1. 不能设置自己为父场景（location_id == parent_id）
# 2. 父场景必须存在（在数据库中查到）
```

### 详细参考

场景管理系统的完整设计见「场景管理系统模块」。

## 四、物品管理

**文件：** `backend/api/items.py`（第 1-567 行）
**前缀：** `/api/stories/{story_id}/items`

### 端点清单

```
POST   /api/stories/{sid}/items                  → 创建物品
GET    /api/stories/{sid}/items                   → 物品列表
GET    /api/stories/{sid}/items/{iid}             → 物品详情（含特征值+持有者）
PUT    /api/stories/{sid}/items/{iid}             → 更新物品
DELETE /api/stories/{sid}/items/{iid}             → 删除物品（级联特征值）
PUT    /api/stories/{sid}/items/{iid}/features    → 更新特征值（upsert）
GET    /api/stories/{sid}/items/{iid}/features    → 获取特征值
PUT    /api/stories/{sid}/items/{iid}/holder      → 更新持有者
POST   /api/stories/{sid}/items/import            → 批量导入
```

### 持有者追踪（`models.py` 第 315-350 行）

物品采用 **多态持有者模式**，通过两个字段确定谁拿着物品：

| 字段 | 值 | 含义 |
|------|-----|------|
| `holder_id` | UUID | 持有者的 ID |
| `holder_type` | `character` | 角色持有（随身携带） |
| `holder_type` | `location` | 场景放置（放在某处） |

当 `holder_id = None` 时表示物品无主。

```
持有者关系图：

  Item.holder_type = "character"     Item.holder_type = "location"
       │                                     │
       ▼                                     ▼
  Character.id                         Location.id
  （角色 ID）                          （场景 ID）

  示例：                             示例：
  林远（角色）→ 青云剑（物品）        藏宝室（场景）→ 宝箱（物品）
```

## 五、故事编写对话（chat）

**文件：** `backend/api/chat.py`（第 1-1065+ 行）
**端点前缀：** `/api/stories/{story_id}`

这是系统的核心交互层。采用**两阶段生成架构**。

### 阶段一：生成（`POST /chat`）

```
请求:
  POST /api/stories/{sid}/chat
  {"message": "写一个开篇章节，主角是一个山村少年", "conversation_id": null}

响应（SSE 流式）:
  data: {"type": "content", "content": "# 第一章 青石村的黎明"}
  data: {"type": "tool_call", "name": "get_character", "input": {...}}
  data: {"type": "tool_result", "name": "get_character", "result": "..."}
  data: {"type": "content", "content": "清晨的阳光..."}
  data: {"type": "done", "word_count": 1500, "conversation_id": "conv_xxx"}
```

### 阶段二：确认（`POST /chat/confirm`）

```
请求:
  POST /api/stories/{sid}/chat/confirm
  {
    "content": "生成的章节内容...",
    "confirm_characters": true,
    "confirm_locations": true,
    "confirm_items": true,
    "time_records": [...]    // Agent Loop 中的时间操作
  }

响应:
  {
    "success": true,
    "chapter": {"id": "...", "chapter_number": 3, ...},
    "extracted": {"characters": [...], "locations": [...], "items": [...]},
    "time_result": {"days_span": 7, "total_days": 120, ...}
  }
```

确认阶段执行的操作：
1. 创建 Chapter 记录
2. 调用 `extract_entities()` 提取新角色/场景/物品
3. 回放时间操作（`_apply_time_records()`）
4. 记录角色时间状态快照

### 重新生成（`POST /chat/regenerate`）

```
请求:
  POST /api/stories/{sid}/chat/regenerate
  {"conversation_id": "conv_xxx"}
```

保留同一对话的上下文，重新调用 Agent Loop 生成新内容。

### Agent Loop 核心（第 802-964 行）

```
Agent Loop 数据流:

  ┌─────────────────────────────────────────┐
  │  消息组合                                 │
  │  [system prompt]  [对话历史]  [用户消息]  │
  └────────────────┬────────────────────────┘
                   ▼
  ┌─────────────────────────────────────────┐
  │  调用 LLM（tools=STORY_TOOLS, 10个工具） │
  └────────────────┬────────────────────────┘
                   ▼
         ┌───────────────────┐
         │  LLM 返回了什么？  │
         └───────┬───────────┘
                 │
     ┌───────────┴───────────┐
     ▼                       ▼
  ┌──────────┐         ┌──────────┐
  │ tool_call│         │  content │
  │         │         │          │
  │ 执行工具 │         │ 流式输出 │
  │ (≤5次)  │         │ 完成信号 │
  │         │         │          │
  │ 继续循环 │         │ 结束循环 │
  └──────────┘         └──────────┘
```

**工具调用安全限制**（第 736 行、第 909-924 行）：
- `MAX_TOOL_CALLS = 5`
- 超过限制后移除所有工具定义，强制 LLM 用已有信息生成

### SSE 协议（第 61-70 行）

前端通过 EventSource 或 fetch + ReadableStream 接收：

| type | 说明 | yield 位置 |
|------|------|-----------|
| `content` | 文本片段 | 第 923 行 |
| `tool_call` | 工具调用请求 | 第 946 行 |
| `tool_result` | 工具执行结果 | 第 953 行 |
| `warning` | 警告信息 | 第 911 行 |
| `done` | 生成完成 | — |
| `error` | 错误信息 | — |

### 对话上下文压缩（第 703-730 行）

超过 20 条消息时触发压缩：

```
压缩策略：「掐头去尾，中间摘要」
  ┌─ 头部（前 3 条）：system prompt + 初始上下文
  ├─ 摘要（替代中间 N 条）："[已省略 N 条消息]"
  └─ 尾部（后 17 条）：当前工作上下文
```

### 时间回放策略（第 386-538 行）

确认时执行的时间操作：

```python
def _apply_time_records(session, story_id, chapter_id, chapter_number, time_records):
    # 策略：取最后一条时间操作记录
    # 无记录 → 默认推进 1 天（兜底）
    # 有记录 → 回放最后的 advance_time 或 set_time 操作
    # 然后：
    #   1. 从 total_days 反算年月日季节（360 天 = 1 年）
    #   2. 创建 ChapterTimeline 记录
    #   3. 为每个活跃角色记录 CharacterTimeState
```
