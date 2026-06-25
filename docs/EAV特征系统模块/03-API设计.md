# EAV 特征系统 — API 设计

## 路由概述

特征系统涉及两套路由：

| 路由前缀 | 文件 | 职责 |
|---------|------|------|
| `/api/stories/{story_id}/features` | `backend/api/features.py` | 特征定义 CRUD + 特征组树形结构 |
| `/api/stories/{story_id}/features/groups` | `backend/api/feature_group_features.py` | 特征组-特征绑定管理 |

两套路由共用 `FeatureDefinition` 和 `FeatureGroupFeature` 两个 ORM 模型。

---

## 1. 特征组 CRUD

特征组即 `definition_type="group"` 的 FeatureDefinition，作为容器组织特征。

### 创建特征组

```
POST /api/stories/{story_id}/features
```

**请求体**（`features.py` 第 193-201 行）：

```json
{
  "name": "基础信息",
  "definition_type": "group",
  "description": "角色的基本属性",
  "applies_to": ["character"],
  "parent_id": null,
  "sort_order": 1
}
```

**响应**（第 227-236 行）：

```json
{
  "id": "group_basic_uuid",
  "name": "基础信息",
  "definition_type": "group",
  "parent_id": null,
  "description": "角色的基本属性",
  "applies_to": ["character"],
  "data_type": null,
  "config": null,
  "sort_order": 1
}
```

### 获取特征组列表

```
GET /api/stories/{story_id}/features?definition_type=group
```

**筛选参数**（`features.py` 第 54-57 行）：

| 参数 | 类型 | 必填 | 说明 |
|------|------|------|------|
| `story_id` | string | ✅ | 故事 ID（路径参数） |
| `definition_type` | string | ❌ | 筛选类型：`group` 或 `feature` |
| `applies_to` | string | ❌ | 按适用类型模糊匹配 |

**响应**：特征定义列表，按 sort_order 排序（第 99-112 行）。

### 更新特征组

```
PUT /api/stories/{story_id}/features/{feature_id}
```

**请求体**：需要更新的字段（部分更新，`features.py` 第 246-256 行）：

```json
{
  "name": "核心属性",
  "sort_order": 0
}
```

### 删除特征组

```
DELETE /api/stories/{story_id}/features/{feature_id}
```

**响应**（`features.py` 第 349-350 行）：

```json
{
  "success": true,
  "message": "Feature deleted"
}
```

> **警告**：删除特征组不会删除组下的特征（因为特征通过 parent_id 关联，删除组后特征变为孤立节点）。建议先解绑再删除。

---

## 2. 特征 CRUD

特征即 `definition_type="feature"` 的 FeatureDefinition，是真正存值的叶子节点。

### 创建特征

```
POST /api/stories/{story_id}/features
```

**请求体**（`features.py` 第 193-201 行）：

```json
{
  "name": "年龄",
  "definition_type": "feature",
  "parent_id": "group_basic_uuid",
  "description": "角色的年龄",
  "applies_to": ["character"],
  "data_type": "number",
  "config": {"min": 0, "max": 9999},
  "sort_order": 1
}
```

### 支持的 data_type 组合

| data_type | config 示例 | feature_value 示例 |
|-----------|------------|-------------------|
| `text` | `{"max_length": 100}` | `"林远"` |
| `number` | `{"min": 0, "max": 9999}` | `18` |
| `boolean` | `null` | `true` |
| `enum` | `{"options": ["练气","筑基","金丹"]}` | `"练气"` |
| `list` | `{"max_items": 10}` | `["剑法","炼丹"]` |

### 获取特征列表

```
GET /api/stories/{story_id}/features?definition_type=feature&applies_to=character
```

### 更新特征

```
PUT /api/stories/{story_id}/features/{feature_id}
```

支持部分更新。JSON 字段（applies_to、config）在更新时需重新序列化。参考 `features.py` 第 280-293 行。

### 删除特征

```
DELETE /api/stories/{story_id}/features/{feature_id}
```

> **警告**：删除特征后，EntityFeature 表中该特征的值变为孤立数据。需要在应用层做清理或保留（当前不级联删除）。

---

## 3. 特征组-特征绑定/解绑 API

这组 API 在 `feature_group_features.py` 中，操作多对多关联表。

### 获取特征组下的所有特征

```
GET /api/stories/{story_id}/features/groups/{group_id}/features
```

**响应**（`feature_group_features.py` 第 109-117 行）：

```json
[
  {
    "binding_id": "bind_uuid",
    "feature_id": "feat_name_uuid",
    "feature_name": "姓名",
    "feature_description": "角色的姓名",
    "data_type": "text",
    "config": null,
    "sort_order": 0
  }
]
```

### 获取特征所属的所有特征组

```
GET /api/stories/{story_id}/features/groups/features/{feature_id}/groups
```

**响应**（第 170-177 行）：

```json
[
  {
    "binding_id": "bind_uuid",
    "group_id": "group_basic_uuid",
    "group_name": "基础信息",
    "group_description": "角色的基本属性",
    "applies_to": "[\"character\"]",
    "sort_order": 0
  }
]
```

### 绑定特征到特征组

```
POST /api/stories/{story_id}/features/groups/bind
```

**请求体**（第 193-198 行）：

```json
{
  "group_id": "group_basic_uuid",
  "feature_id": "feat_name_uuid",
  "sort_order": 1
}
```

**防重复机制**：如果绑定已存在，返回 400 错误（第 216-223 行）。

### 批量绑定

```
POST /api/stories/{story_id}/features/groups/bind-batch
```

**请求体**（第 259-262 行）：

```json
{
  "group_id": "group_basic_uuid",
  "feature_ids": ["feat_name_uuid", "feat_age_uuid", "feat_gender_uuid"]
}
```

**响应**（第 314-318 行）：

```json
{
  "success": true,
  "bound": 3,
  "skipped": 0,
  "errors": []
}
```

批量操作支持部分成功：已存在的绑定自动跳过（skipped），出错的记录到 errors 列表。

### 解绑特征和特征组

```
DELETE /api/stories/{story_id}/features/groups/unbind
```

**请求体**（第 337-340 行）：

```json
{
  "group_id": "group_basic_uuid",
  "feature_id": "feat_name_uuid"
}
```

> 注意：此操作不会删除特征定义本身，只删除关联关系。

### 全量替换特征组的特征列表

```
PUT /api/stories/{story_id}/features/groups/{group_id}/features
```

**请求体**（第 393-396 行）：

```json
{
  "feature_ids": ["feat_a", "feat_b", "feat_c"]
}
```

**工作原理**（原子操作，第 382-434 行）：
1. 删除该特征组下所有现有绑定
2. 按 feature_ids 列表顺序创建新绑定
3. sort_order = 列表索引位置

### 清空特征组的特征绑定

```
DELETE /api/stories/{story_id}/features/groups/{group_id}/features
```

**响应**（第 464 行）：

```json
{
  "success": true,
  "deleted": 5
}
```

---

## 4. 实体特征值 CRUD

实体特征值的管理分散在各个实体 API 中（角色/场景/物品），但模式一致。

### 通用模式

```
# 获取实体的所有特征值
GET /api/stories/{story_id}/characters/{character_id}/features
GET /api/stories/{story_id}/locations/{location_id}/features
GET /api/stories/{story_id}/items/{item_id}/features

# 更新实体的特征值
PUT /api/stories/{story_id}/characters/{character_id}/features
PUT /api/stories/{story_id}/locations/{location_id}/features
PUT /api/stories/{story_id}/items/{item_id}/features
```

### 更新特征值请求格式

```json
{
  "features": {
    "feat_name": "林远",
    "feat_age": 18,
    "feat_gender": "男",
    "feat_skills": ["剑法", "炼丹"],
    "feat_is_married": false
  }
}
```

### 获取特征值响应格式

```json
{
  "character_id": "...",
  "character_name": "林远",
  "features": [
    {
      "feature_id": "feat_name",
      "feature_name": "姓名",
      "data_type": "text",
      "value": "林远"
    },
    {
      "feature_id": "feat_age",
      "feature_name": "年龄",
      "data_type": "number",
      "value": 18
    }
  ]
}
```

### 写入逻辑（伪代码）

```python
def update_entity_features(story_id, entity_type, entity_id, features_dict):
    session = get_session(story_id)
    try:
        for feature_id, value in features_dict.items():
            # 查找已有的特征值
            existing = session.query(EntityFeature).filter(
                EntityFeature.story_id == story_id,
                EntityFeature.entity_type == entity_type,
                EntityFeature.entity_id == entity_id,
                EntityFeature.feature_path == feature_id
            ).first()

            if existing:
                # 更新已有值
                existing.feature_value = json.dumps(value, ensure_ascii=False)
            else:
                # 创建新值
                new = EntityFeature(
                    id=generate_id(),
                    story_id=story_id,
                    entity_type=entity_type,
                    entity_id=entity_id,
                    feature_path=feature_id,
                    feature_value=json.dumps(value, ensure_ascii=False)
                )
                session.add(new)

        session.commit()
    except:
        session.rollback()
        raise
    finally:
        session.close()
```

---

## 5. 树形结构查询

### 获取特征组树

```
GET /api/stories/{story_id}/features/groups/tree
```

**代码位置**：`features.py` 第 118-178 行

**响应格式**（嵌套树）：

```json
[
  {
    "id": "group_top_uuid",
    "name": "修仙世界",
    "parent_id": null,
    "children": [
      {
        "id": "group_basic_uuid",
        "name": "基础信息",
        "parent_id": "group_top_uuid",
        "children": [
          {
            "id": "group_sub_uuid",
            "name": "身份标识",
            "parent_id": "group_basic_uuid",
            "children": []
          }
        ]
      },
      {
        "id": "group_ability_uuid",
        "name": "能力",
        "parent_id": "group_top_uuid",
        "children": []
      }
    ]
  }
]
```

**构建算法**（第 160-174 行）：

```python
# 1. 构建 ID→对象 映射
group_map = {g["id"]: g for g in group_list}

# 2. 递归构建
tree = []
for group in group_list:
    if group["parent_id"] and group["parent_id"] in group_map:
        # 有父节点时，加入父节点的 children 列表
        parent = group_map[group["parent_id"]]
        if "children" not in parent:
            parent["children"] = []
        parent["children"].append(group)
    else:
        # 无父节点时，作为顶层节点
        tree.append(group)
```

**筛选参数**：支持按 `applies_to` 筛选（第 119 行）：

```
GET /api/stories/{story_id}/features/groups/tree?applies_to=character
```

---

## 6. 导入/导出格式

### 批量导入特征定义

```
POST /api/stories/{story_id}/features/import
```

**代码位置**：`features.py` 第 360-423 行

**请求格式**（第 371 行）：

```json
{
  "feature_definitions": [
    {
      "id": "group_basic",
      "name": "基础信息",
      "definition_type": "group",
      "description": "角色的基本属性",
      "applies_to": ["character"],
      "sort_order": 1
    },
    {
      "id": "feat_name",
      "name": "姓名",
      "definition_type": "feature",
      "parent_id": "group_basic",
      "description": "角色的姓名",
      "applies_to": ["character"],
      "data_type": "text",
      "sort_order": 1
    },
    {
      "id": "feat_age",
      "name": "年龄",
      "definition_type": "feature",
      "parent_id": "group_basic",
      "data_type": "number",
      "config": {"min": 0, "max": 9999},
      "sort_order": 2
    }
  ]
}
```

**响应**（第 413-417 行）：

```json
{
  "success": true,
  "imported": 3,
  "errors": []
}
```

导入策略（第 386-408 行）：
- 逐条导入，允许部分失败
- name 为必填字段，缺失时跳过
- 每条出错时记录到 errors 列表，不影响后续处理
- 全部成功后统一 commit

### 导出格式（建议）

虽然当前没有专门的导出端点，但可以通过 `GET /features?` 获取全部定义后导出：

```json
{
  "story_id": "story_001",
  "exported_at": "2026-06-25T10:00:00Z",
  "feature_definitions": [
    // ... 特征定义列表
  ],
  "feature_bindings": [
    // ... 特征组-特征绑定列表
  ]
}
```

### 角色/场景/物品导入中的特征嵌套

在批量导入角色时，特征值以 `feature_groups` 嵌套格式传入：

```json
{
  "characters": [
    {
      "name": "林远",
      "type": "protagonist",
      "description": "山村少年",
      "feature_groups": {
        "基础信息": {
          "姓名": "林远",
          "年龄": 18,
          "性别": "男"
        },
        "能力": {
          "境界": "练气",
          "掌握技能": ["剑法", "炼丹"]
        }
      }
    }
  ]
}
```

导入引擎处理逻辑：
1. 按 `feature_groups` 的 key（组名）查找 FeatureDefinition
2. 按组内的 key（特征名）查找 FeatureDefinition
3. 写入 EntityFeature 表
4. 不存在的特征定义返回错误提示

---

## 7. 通用设计模式

### Session 管理

所有 API 端点遵循相同的 session 生命周期模式（`features.py` 第 34-39 行）：

```python
# 1. 获取数据库会话
session = get_session(story_id)
try:
    # 2. 执行查询/操作
    result = session.query(...).all()
    return result
except HTTPException:
    raise  # 404 等异常直接透传
except Exception as e:
    session.rollback()  # 3. 异常回滚
    raise HTTPException(status_code=400, detail=str(e))
finally:
    session.close()  # 4. 确保关闭
```

### JSON 序列化约定

| 操作 | 代码 | 位置 |
|------|------|------|
| 读时反序列化 | `json.loads(f.applies_to) if f.applies_to else []` | features.py 第 106 行 |
| 写时序列化 | `json.dumps(data.get("applies_to", []), ensure_ascii=False)` | features.py 第 217 行 |
| config 处理 | 同上，但 config 可为 None | features.py 第 220 行 |

### HTTP 状态码

| 状态码 | 场景 | 说明 |
|--------|------|------|
| 200 | 成功 | 所有正常响应 |
| 400 | 参数错误 / 绑定已存在 / 数据库异常 | 请求体或业务逻辑问题 |
| 404 | 特征定义不存在 / 绑定记录不存在 | 资源未找到 |

### 路由注册

在 `backend/main.py` 中注册：

```python
from api.features import router as features_router
from api.feature_group_features import router as group_features_router

# 特征定义 CRUD + 树形结构
app.include_router(
    features_router,
    prefix="/api/stories/{story_id}/features",
    tags=["Features"]
)

# 特征组-特征绑定管理
app.include_router(
    group_features_router,
    prefix="/api/stories/{story_id}/features/groups",
    tags=["Feature Group Features"]
)
```
