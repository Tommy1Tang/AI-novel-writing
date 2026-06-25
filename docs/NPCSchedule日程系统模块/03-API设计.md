# NPCSchedule API 设计

## 日程 CRUD API

NPCSchedule 的 CRUD 操作通过前端场景管理页面间接管理（通过关联的 Location 和 Character 页面进行设置）。当前版本优先通过**数据导入**（Story Importer Skill）和**手动数据库操作**来管理日程条目。

### API 端点总结

| 方法 | 路径 | 状态 | 说明 |
|------|------|------|------|
| GET | `/api/stories/{story_id}/npc-schedules` | 推荐 | 获取 NPC 日程列表 |
| POST | `/api/stories/{story_id}/npc-schedules` | 推荐 | 创建 NPC 日程 |
| PUT | `/api/stories/{story_id}/npc-schedules/{id}` | 推荐 | 更新 NPC 日程 |
| DELETE | `/api/stories/{story_id}/npc-schedules/{id}` | 推荐 | 删除 NPC 日程 |
| GET | `/api/stories/{story_id}/npc-schedules/filter` | 设计 | 按条件筛选日程 |

### 创建日程

```
POST /api/stories/{story_id}/npc-schedules

请求体:
{
    "character_id": "uuid-of-林远",
    "location_id": "uuid-of-练功房",
    "time_period": "上午",
    "activity": "修炼剑法",
    "unlock_condition": null,
    "day_type": "daily"
}

响应:
{
    "id": "uuid-new",
    "character_id": "uuid-of-林远",
    "location_id": "uuid-of-练功房",
    "character_name": "林远",
    "location_name": "练功房",
    "time_period": "上午",
    "activity": "修炼剑法",
    "day_type": "daily"
}
```

### 获取日程列表

```
GET /api/stories/{story_id}/npc-schedules
  ?character_id=uuid   (可选,按角色筛选)
  &location_id=uuid    (可选,按场景筛选)
  &time_period=上午     (可选,按时段筛选)
  &day_type=daily      (可选,按日期类型筛选)

响应:
{
    "schedules": [
        {
            "id": "uuid-1",
            "character_name": "林远",
            "location_name": "练功房",
            "time_period": "上午",
            "activity": "修炼剑法",
            "day_type": "daily"
        },
        ...
    ],
    "total": 15
}
```

### 更新日程

```
PUT /api/stories/{story_id}/npc-schedules/{id}

请求体:
{
    "location_id": "uuid-of-讲经堂",
    "time_period": "下午",
    "activity": "听师父讲道"
}
```

### 删除日程

```
DELETE /api/stories/{story_id}/npc-schedules/{id}

响应: 204 No Content
```

## 场景开放时段（open_periods）

`open_periods` 字段位于 `Location` 表（`models.py:308`），定义场景在哪些时段对角色开放：

```python
# models.py:308
open_periods = Column(Text)  # JSON 数组
```

### 格式与语义

```json
// 全天开放（不设置或为空数组）
null

// 仅在特定时段开放
["上午", "下午"]

// 复杂示例
["早上", "上午", "中午", "下午", "黄昏"]
```

`open_periods` 的值必须与 `TimeUnit.type=period` 的 values 定义一致。例如 `period` 的 values 为 `["早上", "上午", "中午", "下午", "黄昏", "晚上", "深夜"]`，则 `open_periods` 只能从中取值。

### 在上下文构建中的过滤逻辑

`lightweight_builder._get_available_scenes()` 中（`lightweight_builder.py:612-633`）：

```python
scenes = session.query(Location).filter(
    Location.story_id == self.story_id,
    Location.is_unlocked == True
).all()

for scene in scenes:
    # 无时段限制 → 始终可用
    if not scene.open_periods:
        result.append(scene.name)
        continue
    periods = json.loads(scene.open_periods)
    # 当前时段在开放时段列表中
    if current_period in periods:
        result.append(scene.name)
```

### 判定逻辑

```
一个场景在当前时段是否可用:

                  open_periods 为空?
                 /                  \
               YES                  NO
                |                    |
          始终可用              current_period in open_periods?
                                  /                  \
                                YES                  NO
                                 |                    |
                            可用                   不可用
```

### 场景示例

| 场景名 | open_periods | 上午 | 下午 | 黄昏 | 夜晚 |
|--------|-------------|------|------|------|------|
| 练功房 | `["上午","下午"]` | ✅ | ✅ | ❌ | ❌ |
| 藏经阁 | `["上午"]` | ✅ | ❌ | ❌ | ❌ |
| 禁地 | `["深夜"]` | ❌ | ❌ | ❌ | ✅ |
| 宿舍 | `无限制` | ✅ | ✅ | ✅ | ✅ |

### 设计意图

为什么 LLM 需要知道场景的开放时段？如果 LLM 不知道"藏经阁只在上午开放"，它可能在剧情需要时让主角在深夜去藏经阁，结果与数据库配置矛盾。通过注入 `available_scenes` 列表，LLM 从源头上就知道哪些场景"现在可以去"。

## 场景解锁条件（unlock_condition + is_unlocked）

`Location` 表的两个字段配合使用（`models.py:309-310`）：

```python
# models.py:309-310
unlock_condition = Column(Text)    # 人类可读的描述文本
is_unlocked = Column(Boolean, default=True)  # 默认已解锁
```

### 字段用途

| 字段 | 用途 | 使用者 |
|------|------|--------|
| `unlock_condition` | 前端展示解锁要求（如"需要完成'拜入师门'任务"） | 人类作者阅读 |
| `is_unlocked` | 程序判断场景是否可用 | `lightweight_builder` 查询过滤 |

### 工作流程

```
场景初始状态: is_unlocked = False, unlock_condition = "需要完成主线任务第三章"

    ↓ 作者手动解锁或事件触发解锁

场景最终状态: is_unlocked = True  → 出现在 available_scenes 列表中
```

### 在上下文中的效果

```
is_unlocked = False 时:
  该场景不会出现在 available_scenes 列表中
  LLM 完全不知道这个场景存在
  防止 LLM 写出角色去了"还不知道该怎么去的地方"

is_unlocked = True 时:
  如果当前时段在 open_periods 中 → 出现在列表 → LLM 可以写角色去
  如果当前时段不在 open_periods 中 → 不出现 → LLM 知道现在不能去
```

### 为什么不在 System Prompt 说明"已解锁"和"未解锁"？

只给 LLM 已解锁的场景即可——LLM 不需要知道那些不能去的场景。信息过滤原则：不给 LLM 无法操作的选择。

## 特殊时段（special_periods）

`special_periods` 字段位于 `StoryCalendar` 表（`models.py:1049`），定义非常规的叙事时段：

```python
# models.py:1049
special_periods = Column(Text)  # JSON 数组
```

### 数据格式

```json
[
    {
        "name": "中秋节",
        "start_month": 8,
        "start_day": 15,
        "end_month": 8,
        "end_day": 15,
        "narrative_hint": "月圆之夜，桂花飘香，家家户户团聚赏月。思乡之情涌上心头。"
    },
    {
        "name": "宗门大比",
        "start_month": 6,
        "start_day": 1,
        "end_month": 6,
        "end_day": 15,
        "narrative_hint": "青云宗一年一度的宗门大比正在进行，弟子们摩拳擦掌，气氛紧张热烈。"
    },
    {
        "name": "年节",
        "start_month": 12,
        "start_day": 25,
        "end_month": 1,
        "end_day": 5,
        "narrative_hint": "年节期间，家家户户张灯结彩，鞭炮声此起彼伏。"
    }
]
```

### 字段说明

| 字段 | 类型 | 必填 | 说明 |
|------|------|------|------|
| `name` | string | 是 | 特殊时段名称，如"中秋节""宗门大比" |
| `start_month` | int | 是 | 开始月份（1-12） |
| `start_day` | int | 是 | 开始日期（1-31） |
| `end_month` | int | 是 | 结束月份 |
| `end_day` | int | 是 | 结束日期 |
| `narrative_hint` | string | 是 | 叙事提示文本，注入 System Prompt |

### 跨年支持

特殊时段支持跨年区间（如 12/25 → 1/5 的年节时期）。匹配算法见 `lightweight_builder.py:699-704`：

```python
# 正常区间（start <= end）: 6月1日→6月30日
if start <= end and start <= current <= end:
    result.append(hint)

# 跨年区间（start > end）: 12月25日→1月5日
elif start > end and (current >= start or current <= end):
    result.append(hint)
```

### 在 System Prompt 中的输出格式

`prompt_assembler._build_scene_context_section()` 以 Blockquote 格式输出（`prompt_assembler.py:481-488`）：

```
## 当前可用场景
- 练功房
- 食堂

## 当前特殊时段
> 月圆之夜，桂花飘香，思乡之情涌上心头。
> 宗门大比期间，弟子们摩拳擦掌，气氛紧张热烈。
```

### 设计意图

为什么 narrative_hint 直接在 System Prompt 中展示？因为这些提示本身就是为"增强 LLM 的时令感"而设计的。不需要 LLM 额外调用工具，直接注入 Prompt 是最有效的方式。

### 与 NPCSchedule 的关系

特殊时段**不直接**影响 NPCSchedule 过滤（目前只影响 `available_scenes` 中的场景可用性），但可以通过以下方式间接联动：

```
特殊时段（如"宗门大比"）
    ↓
注入 System Prompt 的 narrative_hint
    ↓
LLM 知道现在是宗门大比期间
    ↓
LLM 可以在写作中自然反映 NPC 的活动变化
    ↓
（未来方向）根据特殊时段自动调整 NPCSchedule 过滤
```

### 与 open_periods 的关系

`special_periods` 和 `open_periods` 是互补的两种时间段控制：

| 机制 | 作用对象 | 改变什么 | 粒度 |
|------|---------|---------|------|
| `open_periods` | Location | 场景在哪些时段开放 | 每天重复 |
| `special_periods` | StoryCalendar | 特殊日期的叙事提示 | 按日期区间 |

两者目前独立运作，未来可以联动——如"中秋节期间，藏经阁整夜开放"。
