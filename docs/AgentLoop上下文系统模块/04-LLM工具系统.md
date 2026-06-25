# LLM 工具系统 — Agent Loop 的执行引擎

## 架构概览

`story_tools.py` 实现了 LLM Agent 在写作过程中调用的所有工具。采用"定义 + 实现"分离的双组件模式：

```
STORY_TOOLS 列表（工具定义）     → story_tools.py:155-534
  ↓ 通过 API tools 参数注入 LLM
LLM 在 Agent Loop 中调用工具
  ↓
StoryToolHandlers 类（工具实现）  → story_tools.py:628-1049
  ↓ 将结果返回给 LLM
```

## 完整工具定义（21 个）

`STORY_TOOLS` 列表（`story_tools.py:155-534`）中的每个工具定义包含三个字段：

```python
{
    "name": "get_character",                    # 工具名称
    "description": "获取角色详细信息...",        # 工具说明
    "input_schema": {                           # JSON Schema 参数定义
        "type": "object",
        "properties": {
            "name": {"type": "string", "description": "角色名称"}
        },
        "required": ["name"]
    }
}
```

### 工具分类详情

#### 1. 角色工具（2 个）— `story_tools.py:159-191`

**get_character**（`story_tools.py:163-173`）：
- 核心查询工具，在写作中提到某个角色时使用
- 返回：特征分组（EAV 模式）、关系网络、角色记忆、NPCSchedule 日程、当前时间状态
- 使用场景频率：高（每轮写作通常调用 1-3 次）
- 输入：`{name: "角色名称"}`

**list_characters**（`story_tools.py:177-191`）：
- 探索性工具，了解"这个故事有哪些角色"
- 返回：角色名称 + 类型 + 短描述
- 支持按类型筛选：`protagonist` / `npc` / `all`
- 使用场景：写作初期或需要引入新角色时

#### 2. 场景工具（1 个）— `story_tools.py:196-210`

**get_location**：
- 返回：场景详细描述、特征值、开放时段（open_periods）、解锁状态（is_unlocked）
- **典型_characters**：在此场景中活动的 NPC 列表（来自 NPCSchedule）
- 这是三通道 NPCSchedule 注入的**通道 3**——从场景视角查看谁在此出没

#### 3. 物品/剧情/规则工具（4 个）— `story_tools.py:214-290`

| 工具 | 位置 | 功能 |
|------|------|------|
| `get_item` | `story_tools.py:218-227` | 物品描述+类型+特征值+持有者 |
| `get_foreshadows` | `story_tools.py:237-250` | 伏笔列表，按状态筛选 |
| `get_quests` | `story_tools.py:259-272` | 任务列表，按状态筛选 |
| `get_writing_rule` | `story_tools.py:281-290` | 写作规则完整内容（按名称查询） |

#### 4. 搜索工具（2 个）— `story_tools.py:294-331`

采用"向量检索优先，降级模糊查询"的双引擎策略：

```
第一引擎：VectorStore（ChromaDB 向量检索）
  优势：语义理解，"主角的童年"能匹配到"林远五岁那年"
  前提：需要 sentence-transformers 模型支持

第二引擎：SQL LIKE 模糊查询（降级方案）
  优势：零依赖，只要有数据库就能工作
  劣势：只能精确匹配关键词

为什么要有降级方案？
  不是所有部署环境都支持 ChromaDB。降级保证功能永远可用。
```

| 工具 | 位置 | 用途 |
|------|------|------|
| `search_memories` | `story_tools.py:311-320` | 搜索角色记忆 |
| `search_chapters` | `story_tools.py:322-331` | 搜索章节历史内容 |

#### 5. 一致性检查工具（2 个）— `story_tools.py:336-349, 524-533`

| 工具 | 位置 | 检查内容 |
|------|------|---------|
| `check_consistency` | `story_tools.py:340-349` | 简化版：检查提到的角色是否存在 |
| `check_time_consistency` | `story_tools.py:524-533` | 时间倒流、季节匹配、角色年龄 |

#### 6. 时间管理工具（10 个）— `story_tools.py:352-533`

按使用场景分组：

| 分组 | 工具 | 位置 |
|------|------|------|
| 查询 | `get_current_time` | `story_tools.py:368-372` |
| 查询 | `get_season_info` | `story_tools.py:417-426` |
| 查询 | `get_upcoming_events` | `story_tools.py:504-513` |
| 推进 | `advance_time` | `story_tools.py:377-390` |
| 推进 | `set_time` | `story_tools.py:396-410` |
| 计算 | `calculate_time_span` | `story_tools.py:431-441` |
| 计算 | `get_character_age_at_time` | `story_tools.py:445-456` |
| 计算 | `get_timeline` | `story_tools.py:460-469` |
| 快照 | `save_time_checkpoint` | `story_tools.py:475-484` |
| 快照 | `restore_time_checkpoint` | `story_tools.py:486-495` |

## StoryToolHandlers 调度模式

`StoryToolHandlers` 类位于 `story_tools.py:628-1049`，采用**字典分发模式**而非 if/else 链：

```python
# story_tools.py:714-745
handlers = {
    "get_character": self.get_character,
    "list_characters": self.list_characters,
    "get_location": self.get_location,
    ...
}

handler = handlers.get(tool_name)
if not handler:
    return f"Unknown tool: {tool_name}"
```

### 为什么用字典分发而不是 if/else 链？

1. **可维护性**：21 个工具的 if/elif 链长达 42 行，难以阅读
2. **可扩展性**：新增工具只需在字典中添加一行 + 实现对应方法
3. **性能**：字典查找 O(1)，if/else 链 O(n)

### handle_tool_call 完整流程

`story_tools.py:682-759`：

```
handle_tool_call(tool_name, tool_input)
  │
  ├─ 1. 通过 handlers 字典查找方法
  │
  ├─ 2. 未找到 → 返回 "Unknown tool: {tool_name}"
  │
  ├─ 3. 找到 → 用 **tool_input 解包参数并调用
  │
  ├─ 4. 结果超长（>3000 tokens）→ 截断
  │
  └─ 5. 异常 → 捕获并返回友好错误信息
```

## get_character 特征分组实现

`StoryToolHandlers.get_character()` 的实现（`story_tools.py` 后续部分，约 780-830 行）返回按特征组分组的 JSON：

```python
# 伪代码逻辑
result = {
    "name": char.name,
    "type": char.type,
    "description": char.description,
    "features": {
        "基础信息": {
            "年龄": 18,
            "性别": "男"
        },
        "能力": {
            "境界": "练气",
            "灵力": 500
        }
    },
    "relationships": [...],
    "memories": [...],
    "daily_schedule": {     # ← NPCSchedule 通道 2
        "上午": {"activity": "修炼", "location": "练功房"},
        "下午": {"activity": "讲道", "location": "讲经堂"}
    },
    "current_time_state": {...}
}
```

`features` 部分的 EAV 查询逻辑：
1. 查询 `EntityFeature` 表：`WHERE entity_type='character' AND entity_id=角色ID`
2. 通过 `FeatureGroupFeature` 表关联到特征组
3. 构造成 `{group_name: {feature_name: value}}` 的嵌套字典

## get_location 场景日程注入

`StoryToolHandlers.get_location()` 返回中的 `typical_characters` 段是三通道 NPCSchedule 注入的**通道 3**：

```python
"typical_characters": [
    {"name": "林远", "time_period": "上午", "activity": "修炼"},
    {"name": "林远", "time_period": "下午", "activity": "练剑"},
    {"name": "清虚道人", "time_period": "上午", "activity": "讲道"}
]
```

查询逻辑：按 `location_id` 过滤 NPCSchedule，关联角色名，按时段分组。

## 工具返回的 3000 token 截断策略

`story_tools.py:752-755` 中的截断逻辑：

```python
result = handler(**tool_input)
if len(result) > 3000:
    result = result[:3000] + "\n\n[内容已截断，使用更具体的查询获取完整信息]"
```

### 为什么截断 3000 tokens？

`get_character` 等工具可能返回很长的 JSON（尤其是记忆列表和关系列表）。如果单个工具调用结果太长，会挤占最终章节输出的 token 空间。3000 tokens 是一个经验值——足够返回角色完整信息（约 10 个特征 + 5 条记忆 + 5 个关系），且不会超过总 token 预算的 30%。

### 截断场景举例

```
get_character("林远"):
  特征值: ~200 tokens
  关系列表（5条）: ~300 tokens
  记忆列表（10条）: ~800 tokens
  日程表: ~200 tokens
  时间状态: ~100 tokens
  ───────────────────
  合计: ~1600 tokens ✓（安全）

get_character("清虚道人"):
  特征值: ~300 tokens
  关系列表（20条）: ~1200 tokens
  记忆列表（30条）: ~2400 tokens
  ───────────────────
  原始: ~3900 tokens → 截断到 3000
  提示: 使用更具体的查询
```

Agent Loop 中，SSE 通知前端时还有第二层截断（`chat.py:953`）：

```python
yield {"type": "tool_result", "name": tool_name, "result": tool_result[:500]}
```

前端仅需知道工具调用的大概结果，不需要完整 JSON。
