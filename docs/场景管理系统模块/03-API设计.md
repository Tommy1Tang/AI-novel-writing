# 场景管理系统 — API 设计

**源文件：** `backend/api/locations.py`（共 571 行）
**基础前缀：** `/api/stories/{story_id}/locations`

## 一、端点头部一览

```
POST   /api/stories/{sid}/locations                    → 创建场景
GET    /api/stories/{sid}/locations                     → 获取场景列表（支持 ?tree=true）
GET    /api/stories/{sid}/locations/{lid}               → 获取场景详情（含特征值）
PUT    /api/stories/{sid}/locations/{lid}               → 更新场景
DELETE /api/stories/{sid}/locations/{lid}               → 删除场景
PUT    /api/stories/{sid}/locations/{lid}/features      → 更新特征值（全量替换）
GET    /api/stories/{sid}/locations/{lid}/features      → 获取特征值
POST   /api/stories/{sid}/locations/import              → 批量导入
```

## 二、场景 CRUD

### 2.1 创建场景 — `POST /`

**位置：** `locations.py` 第 101-156 行

请求体：

```json
{
  "name": "青石村",
  "parent_id": null,
  "description": "林远出生的小村庄",
  "type": "village",
  "open_hours": {"weekday": [6, 22]},
  "open_periods": ["早上", "下午", "晚上"]
}
```

前置校验（第 126-134 行）：

```python
# 如果传了 parent_id，先检查父场景是否存在
parent_id = data.get("parent_id")
if parent_id:
    parent = session.query(Location).filter(
        Location.id == parent_id,
        Location.story_id == story_id
    ).first()
    if not parent:
        raise HTTPException(status_code=400, detail="Parent location not found")
```

### 2.2 获取场景列表 — `GET /`

**位置：** `locations.py` 第 159-188 行

查询参数：

| 参数 | 类型 | 默认值 | 说明 |
|------|------|--------|------|
| `tree` | bool | `false` | 是否返回树形结构 |

- `tree=false`：返回扁平列表，按名称排序
- `tree=true`：返回嵌套树形结构（见「02-数据模型设计.md」中的 `_build_tree()` 算法）

### 2.3 获取场景详情 — `GET /{location_id}`

**位置：** `locations.py` 第 191-242 行

返回结构：

```json
{
  "id": "loc_uuid",
  "story_id": "story_uuid",
  "name": "青云城",
  "parent_id": "parent_loc_uuid",
  "description": "青云国的都城...",
  "type": "city",
  "open_hours": null,
  "created_at": "...",
  "updated_at": "...",
  "features": [
    {
      "id": "feat_uuid",
      "feature_path": "group_basic.feature_climate",
      "feature_value": "温带"
    }
  ]
}
```

### 2.4 更新场景 — `PUT /{location_id}`

**位置：** `locations.py` 第 245-310 行

使用 PATCH 语义（部分更新）。可更新字段：

| 字段 | 类型 | 说明 |
|------|------|------|
| `name` | string | 场景名称 |
| `parent_id` | string | 父场景 ID |
| `description` | string | 场景描述 |
| `type` | string | 场景类型标签 |
| `open_hours` | object | 开放时间（JSON） |
| `open_periods` | array | 开放时段（JSON） |

**循环引用校验**（第 278-286 行）：

```python
# 阻止：location.set_parent(location) → 自己当自己的父亲
if parent_id == location_id:
    raise HTTPException(status_code=400,
        detail="Location cannot be its own parent")

# 阻止：parent_id 指向不存在的场景
parent = session.query(Location).filter(...).first()
if not parent:
    raise HTTPException(status_code=400,
        detail="Parent location not found")
```

### 2.5 删除场景 — `DELETE /{location_id}`

**位置：** `locations.py` 第 313-370 行

删除时执行**三级级联操作**：

```python
# 第 1 步：删除该场景的所有特征值
session.query(EntityFeature).filter(
    EntityFeature.entity_type == "location",
    EntityFeature.entity_id == location_id,
).delete()

# 第 2 步：子场景的 parent_id 置空（升为顶级）
session.query(Location).filter(
    Location.parent_id == location_id,
).update({"parent_id": None})

# 第 3 步：删除场景本身
session.delete(location)
session.commit()
```

```
删除前后对比：

删除前：
  ┌─────────┐
  │ 青云国   │ ← parent_id → 东域大陆
  └────┬────┘
       │
  ┌────┴────┐  ┌─────────┐
  │ 青云城  │  │ 青石村  │
  └─────────┘  └─────────┘

删除「青云国」后：
  ┌─────────┐  ┌─────────┐
  │ 青云城  │  │ 青石村  │  ← parent_id 都变成 null
  │(顶级)   │  │(顶级)    │
  └─────────┘  └─────────┘
```

**不会**级联删除子场景，只断开父子关系。

## 三、树形结构查询

### `?tree=true` 参数

**位置：** `locations.py` 第 159-188 行（路由）和第 71-98 行（算法）

```
请求：GET /api/stories/{sid}/locations?tree=true

响应：[
  {
    "id": "loc_1",
    "name": "东域大陆",
    "parent_id": null,
    "children": [
      {
        "id": "loc_2",
        "name": "青云国",
        "parent_id": "loc_1",
        "children": [
          {
            "id": "loc_3",
            "name": "青云城",
            "parent_id": "loc_2",
            "children": [
              {"id": "loc_4", "name": "青云宗", "parent_id": "loc_3", "children": [...]}
            ]
          }
        ]
      }
    ]
  }
]
```

### 调用 `_build_tree()` 的时序：

```
客户端请求 GET /locations?tree=true
  │
  ▼
list_locations(story_id, tree=True)
  │
  ├── 1. 查询所有场景：SELECT * FROM locations WHERE story_id = ?
  │     → 扁平列表 [Location, Location, ...]
  │
  ├── 2. 调用 _build_tree(locations, parent_id=None)
  │     → 递归构建树
  │
  └── 3. 返回嵌套 JSON
```

## 四、特征值管理

### 4.1 更新特征值（全量替换）— `PUT /{location_id}/features`

**位置：** `locations.py` 第 373-446 行

```python
def update_location_features(story_id, location_id, data):
    # 1. 校验场景存在
    # 2. 删除该场景的所有旧特征值
    session.query(EntityFeature).filter(
        EntityFeature.entity_type == "location",
        EntityFeature.entity_id == location_id,
    ).delete()

    # 3. 创建新的特征值（接收到的全部）
    for f in data.get("features", []):
        feature = EntityFeature(
            id=generate_id(),
            story_id=story_id,
            entity_type="location",
            entity_id=location_id,
            feature_path=f.get("feature_path"),
            feature_value=json.dumps(f.get("feature_value")),
        )
        session.add(feature)

    # 4. 返回新特征值列表
    return {"success": true, "features": [...]}
```

**重要语义：全量替换而非增量更新**

```
操作前特征值：
  {"气候": "温带", "人口": "1000"}

请求体：
  PUT /features
  {"features": [{"feature_path": "climate", "feature_value": "热带"}]}

操作后特征值：
  {"气候": "热带"}  ← "人口" 被删除了！
```

这与角色管理的 `upsert` 语义不同，设计上的考虑是：
- 场景特征的变动通常是一次性全部修改（前端表单提交）
- upsert 适合增量修改（如只改年龄不改姓名）

### 4.2 获取特征值 — `GET /{location_id}/features`

**位置：** `locations.py` 第 449-490 行

返回：

```json
[
  {
    "id": "feat_uuid",
    "feature_path": "group_basic.climate",
    "feature_value": "温带"
  },
  {
    "id": "feat_uuid_2",
    "feature_path": "group_basic.population",
    "feature_value": 1000
  }
]
```

## 五、批量导入

### 5.1 导入端点 — `POST /import`

**位置：** `locations.py` 第 493-571 行

请求体格式：

```json
{
  "locations": [
    {
      "name": "青石村",
      "description": "村庄描述",
      "type": "village",
      "parent_id": null,
      "feature_groups": {
        "地理信息": {
          "位置": "东域",
          "气候": "温带"
        },
        "建筑": {
          "房屋数量": 100,
          "主要建筑": "村长家"
        }
      }
    }
  ]
}
```

### 5.2 处理流程（第 527-566 行）

```
import_locations() 处理流程：

1. 构建 valid_parent_ids 集合
   查询数据库中已有的所有场景 ID，用于校验 parent_id 的有效性

2. 对每个要导入的场景：
   a. 校验 parent_id 是否在 valid_parent_ids 或本次导入的 created_ids 中
   b. 创建 Location 记录（使用 create_location 回调函数）
   c. 将新 ID 加入 created_ids（支持本次导入内的相互引用）

3. 调用 import_entities_with_features() 通用工具：
   ├── 遍历 feature_groups 嵌套字典
   ├── 自动创建 FeatureDefinition（特征定义，如"位置""气候"）
   ├── 自动创建 FeatureGroupFeature（特征组关联）
   ├── 自动创建 EntityFeature（特征值）
   └── 收集错误信息（单条失败不影响其他条）

4. 返回结果：
   {"success": true, "imported": 3, "errors": []}
```

### 5.3 校验 parent_id 的引用有效性

```python
# 第 531-543 行：parent_id 跨导入批次校验
valid_parent_ids = {loc.id for loc in existing_locations}
created_ids = set()

def create_location(**kwargs):
    parent_id = kwargs.get("parent_id")
    # parent_id 必须在已有场景 ID 或本次创建 ID 中
    if parent_id and parent_id not in valid_parent_ids and parent_id not in created_ids:
        raise ValueError(f"Parent location {parent_id} not found")

    location_id = kwargs.get("id", generate_id())
    created_ids.add(location_id)
    return Location(id=location_id, ...)
```

### 5.4 导入格式兼容

**嵌套特征组格式**（推荐）：

```json
{
  "locations": [{
    "name": "青云城",
    "feature_groups": {
      "地理": {"位置": "大陆中部"},
      "人文": {"人口": 10000}
    }
  }]
}
```

**旧格式**（自动兼容）：

```json
{
  "locations": [{
    "name": "青云城",
    "features": {
      "位置": "大陆中部",
      "人口": 10000
    }
  }]
}
```

## 六、通用错误处理模式

所有场景 API 端点遵循同一错误处理模板（第 150-156 行）：

```python
try:
    # 业务逻辑
    session.commit()
    return result
except HTTPException:
    raise                     # 已知错误（如 404/400）直接透传
except Exception as e:
    session.rollback()        # 未知错误：事务回滚，防止脏数据
    raise HTTPException(status_code=400, detail=str(e))
finally:
    session.close()           # 始终释放数据库连接
```

## 七、数据序列化

`_format_location()` 函数（第 45-68 行）控制场景的 JSON 序列化格式：

```python
def _format_location(loc):
    return {
        "id": loc.id,
        "story_id": loc.story_id,
        "name": loc.name,
        "parent_id": loc.parent_id,
        "description": loc.description,
        "type": loc.type,
        "open_hours": json.loads(loc.open_hours) if loc.open_hours else None,
        "created_at": str(loc.created_at) if loc.created_at else None,
        "updated_at": str(loc.updated_at) if loc.updated_at else None,
    }
```

**注：** `open_hours` 在数据库中存为 JSON 字符串，返回时反序列化为 Python 对象。
`open_periods`、`unlock_condition`、`is_unlocked` 三个字段在序列化函数中未包含，
如需前端展示需要在 `_format_location()` 中补充。
