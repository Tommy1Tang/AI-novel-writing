# 时间管理模块 - API 设计

## 1. API 概览

| 模块 | 端点数量 | 说明 |
|------|----------|------|
| 时间单位管理 | 5 | CRUD + 批量导入 |
| 故事日历管理 | 4 | 获取/设置/推进/重置 |
| 章节时间线 | 3 | 获取/创建/批量获取 |
| 角色时间状态 | 3 | 获取/创建/查询历史 |
| 季节配置 | 4 | CRUD |
| 预设模板 | 2 | 获取列表/应用模板 |

**总计：21 个 API 端点**

---

## 2. 时间单位管理 API

### 2.1 创建时间单位

```
POST /api/stories/{story_id}/time-units
```

**请求体**：
```json
{
    "name": "纪元",
    "type": "era",
    "parent_id": null,
    "description": "修仙世界的纪元",
    "values": ["第一纪元", "第二纪元", "第三纪元"],
    "is_required": true,
    "default_value": "第三纪元"
}
```

**响应**：
```json
{
    "id": "unit_001",
    "name": "纪元",
    "type": "era",
    "parent_id": null,
    "values": ["第一纪元", "第二纪元", "第三纪元"],
    "is_required": true,
    "default_value": "第三纪元",
    "created_at": "2024-01-01T00:00:00"
}
```

### 2.2 获取时间单位列表

```
GET /api/stories/{story_id}/time-units?tree=true
```

**查询参数**：
- `tree`：是否返回树形结构（默认 false）

**响应（树形）**：
```json
[
    {
        "id": "unit_era",
        "name": "纪元",
        "type": "era",
        "children": [
            {
                "id": "unit_year",
                "name": "年",
                "type": "year",
                "children": [
                    {
                        "id": "unit_season",
                        "name": "季节",
                        "type": "season",
                        "children": [...]
                    }
                ]
            }
        ]
    }
]
```

### 2.3 更新时间单位

```
PUT /api/stories/{story_id}/time-units/{unit_id}
```

**请求体**：
```json
{
    "name": "纪元",
    "values": ["第一纪元", "第二纪元", "第三纪元", "第四纪元"]
}
```

### 2.4 删除时间单位

```
DELETE /api/stories/{story_id}/time-units/{unit_id}
```

### 2.5 批量导入时间单位

```
POST /api/stories/{story_id}/time-units/import
```

**请求体**：
```json
{
    "time_units": [
        {
            "name": "纪元",
            "type": "era",
            "values": ["第一纪元", "第二纪元", "第三纪元"]
        },
        {
            "name": "年",
            "type": "year",
            "parent_id": "unit_era"
        }
    ]
}
```

---

## 3. 故事日历管理 API

### 3.1 获取当前时间

```
GET /api/stories/{story_id}/calendar
```

**响应**：
```json
{
    "id": "cal_001",
    "story_id": "story_001",
    "era": "第三纪元",
    "year": 15,
    "season": "春",
    "month": 3,
    "day": 15,
    "period": "morning",
    "period_name": "早晨",
    "total_days": 1245,
    "time_description": "第三纪元·天启年·春·三月十五",
    "current_chapter": 10,
    "formatted_time": "第三纪元 第15年 春 3月15日 早晨"
}
```

### 3.2 设置时间

```
PUT /api/stories/{story_id}/calendar
```

**请求体**：
```json
{
    "era": "第三纪元",
    "year": 15,
    "season": "春",
    "month": 3,
    "day": 15,
    "period": "morning",
    "time_description": "第三纪元·天启年·春·三月十五"
}
```

### 3.3 推进时间

```
POST /api/stories/{story_id}/calendar/advance
```

**请求体**：
```json
{
    "days": 3,
    "months": 0,
    "years": 0,
    "season": null,
    "period": "evening"
}
```

**响应**：
```json
{
    "success": true,
    "previous_time": {
        "era": "第三纪元",
        "year": 15,
        "season": "春",
        "month": 3,
        "day": 15,
        "period": "morning",
        "total_days": 1245
    },
    "current_time": {
        "era": "第三纪元",
        "year": 15,
        "season": "春",
        "month": 3,
        "day": 18,
        "period": "evening",
        "total_days": 1248
    },
    "message": "时间已推进3天，从三月十五早晨到三月十八傍晚"
}
```

### 3.4 重置时间

```
POST /api/stories/{story_id}/calendar/reset
```

**请求体**：
```json
{
    "era": "第一纪元",
    "year": 1,
    "season": "春",
    "month": 1,
    "day": 1,
    "period": "morning"
}
```

---

## 4. 章节时间线 API

### 4.1 获取章节时间线

```
GET /api/stories/{story_id}/chapters/{chapter_id}/timeline
```

**响应**：
```json
{
    "id": "timeline_001",
    "chapter_id": "chapter_001",
    "chapter_number": 1,
    "start_time": {
        "era": "第三纪元",
        "year": 15,
        "season": "春",
        "month": 3,
        "day": 15,
        "period": "morning",
        "total_days": 1245
    },
    "end_time": {
        "era": "第三纪元",
        "year": 15,
        "season": "春",
        "month": 3,
        "day": 16,
        "period": "evening",
        "total_days": 1246
    },
    "days_span": 1,
    "time_summary": "本章跨越1天，从三月十五早晨到三月十六傍晚"
}
```

### 4.2 创建章节时间线

```
POST /api/stories/{story_id}/chapters/{chapter_id}/timeline
```

**请求体**：
```json
{
    "start_era": "第三纪元",
    "start_year": 15,
    "start_season": "春",
    "start_month": 3,
    "start_day": 15,
    "start_period": "morning",
    "end_era": "第三纪元",
    "end_year": 15,
    "end_season": "春",
    "end_month": 3,
    "end_day": 16,
    "end_period": "evening",
    "time_summary": "本章跨越1天"
}
```

### 4.3 获取时间线摘要

```
GET /api/stories/{story_id}/timeline?chapters=5
```

**查询参数**：
- `chapters`：最近 N 章（默认 5）

**响应**：
```json
{
    "current_chapter": 10,
    "current_time": {
        "era": "第三纪元",
        "year": 15,
        "season": "春",
        "month": 3,
        "day": 15,
        "total_days": 1245
    },
    "timeline": [
        {
            "chapter_number": 8,
            "start_total_days": 1240,
            "end_total_days": 1242,
            "days_span": 2,
            "time_summary": "本章跨越2天"
        },
        {
            "chapter_number": 9,
            "start_total_days": 1242,
            "end_total_days": 1244,
            "days_span": 2,
            "time_summary": "本章跨越2天"
        },
        {
            "chapter_number": 10,
            "start_total_days": 1244,
            "end_total_days": 1245,
            "days_span": 1,
            "time_summary": "本章跨越1天"
        }
    ],
    "total_span": 5
}
```

---

## 5. 角色时间状态 API

### 5.1 创建角色时间状态

```
POST /api/stories/{story_id}/characters/{character_id}/time-states
```

**请求体**：
```json
{
    "chapter_number": 1,
    "era": "第三纪元",
    "year": 15,
    "season": "春",
    "month": 3,
    "day": 15,
    "period": "morning",
    "location_id": "loc_001",
    "age": 16,
    "status": "active",
    "description": "林远在青石村醒来"
}
```

### 5.2 获取角色时间状态

```
GET /api/stories/{story_id}/characters/{character_id}/time-states
```

**响应**：
```json
[
    {
        "id": "state_001",
        "chapter_number": 1,
        "era": "第三纪元",
        "year": 15,
        "season": "春",
        "month": 3,
        "day": 15,
        "period": "morning",
        "location_id": "loc_001",
        "location_name": "青石村",
        "age": 16,
        "status": "active",
        "description": "林远在青石村醒来"
    },
    {
        "id": "state_002",
        "chapter_number": 2,
        "era": "第三纪元",
        "year": 15,
        "season": "春",
        "month": 3,
        "day": 20,
        "period": "afternoon",
        "location_id": "loc_002",
        "location_name": "青云宗",
        "age": 16,
        "status": "active",
        "description": "林远到达青云宗"
    }
]
```

### 5.3 查询角色历史状态

```
GET /api/stories/{story_id}/characters/{character_id}/time-states/at?chapter_number=5
```

**响应**：
```json
{
    "character_name": "林远",
    "chapter_number": 5,
    "era": "第三纪元",
    "year": 15,
    "season": "夏",
    "month": 6,
    "day": 10,
    "period": "morning",
    "location_name": "青云宗",
    "age": 16,
    "status": "active",
    "description": "林远在青云宗修炼"
}
```

---

## 6. 季节配置 API

### 6.1 创建季节配置

```
POST /api/stories/{story_id}/season-configs
```

**请求体**：
```json
{
    "season": "春",
    "order_index": 0,
    "weather": ["温暖", "多雨", "微风"],
    "festivals": ["春节", "元宵", "清明"],
    "descriptions": [
        "万物复苏，百花盛开",
        "春风拂面，柳絮飘飘",
        "细雨绵绵，春意盎然"
    ]
}
```

### 6.2 获取季节配置列表

```
GET /api/stories/{story_id}/season-configs
```

### 6.3 更新季节配置

```
PUT /api/stories/{story_id}/season-configs/{config_id}
```

### 6.4 删除季节配置

```
DELETE /api/stories/{story_id}/season-configs/{config_id}
```

---

## 6.5. 时间检查点 API

> **设计修正**（2026-06-24）：新增检查点机制，解决闪回场景手动恢复的问题。

### 6.5.1 保存时间检查点

```
POST /api/stories/{story_id}/time-checkpoints
```

**请求体**：
```json
{
    "label": "闪回前",
    "chapter_number": 5
}
```

**响应**：
```json
{
    "id": "cp_001",
    "label": "闪回前",
    "era": "第三纪元",
    "year": 15,
    "season": "春",
    "month": 3,
    "day": 15,
    "total_days": 1245,
    "created_at": "2026-06-24T10:30:00"
}
```

### 6.5.2 获取检查点列表

```
GET /api/stories/{story_id}/time-checkpoints
```

### 6.5.3 恢复到指定检查点

```
POST /api/stories/{story_id}/time-checkpoints/{checkpoint_id}/restore
```

**响应**：
```json
{
    "success": true,
    "restored_to": {
        "era": "第三纪元",
        "year": 15,
        "season": "春",
        "month": 3,
        "day": 15,
        "total_days": 1245
    },
    "label": "闪回前"
}
```

### 6.5.4 删除检查点

```
DELETE /api/stories/{story_id}/time-checkpoints/{checkpoint_id}
```

---

## 7. 预设模板 API

### 7.1 获取预设模板列表

```
GET /api/stories/{story_id}/time-templates
```

**响应**：
```json
[
    {
        "id": "simple",
        "name": "简单模式",
        "description": "只使用天数，适合短篇故事",
        "units": [
            {"type": "day", "name": "天", "is_required": true},
            {"type": "period", "name": "时段", "values": ["早晨", "上午", "中午", "下午", "傍晚", "夜晚"]}
        ]
    },
    {
        "id": "standard",
        "name": "标准模式",
        "description": "年/月/日，适合现代都市",
        "units": [...]
    },
    {
        "id": "historical",
        "name": "历史模式",
        "description": "年号/年/月/日，适合历史架空",
        "units": [...]
    },
    {
        "id": "xianxia",
        "name": "修仙模式",
        "description": "纪元/年/季/月/日，适合修仙玄幻",
        "units": [...]
    },
    {
        "id": "scifi",
        "name": "科幻模式",
        "description": "星历系统，适合科幻",
        "units": [...]
    }
]
```

### 7.2 应用预设模板

```
POST /api/stories/{story_id}/time-templates/{template_id}/apply
```

**响应**：
```json
{
    "success": true,
    "message": "已应用修仙模式模板",
    "created_units": 6,
    "created_seasons": 4
}
```

---

## 8. 错误响应格式

所有 API 的错误响应格式：

```json
{
    "error": {
        "code": "TIME_UNIT_NOT_FOUND",
        "message": "时间单位不存在",
        "details": {
            "unit_id": "unit_001"
        }
    }
}
```

**错误码**：

| 错误码 | 说明 |
|--------|------|
| TIME_UNIT_NOT_FOUND | 时间单位不存在 |
| STORY_CALENDAR_NOT_FOUND | 故事日历不存在 |
| INVALID_TIME_FORMAT | 时间格式无效 |
| TIME_CONFLICT | 时间冲突（如设置早于当前时间） |
| TEMPLATE_NOT_FOUND | 模板不存在 |
| SEASON_CONFIG_NOT_FOUND | 季节配置不存在 |
