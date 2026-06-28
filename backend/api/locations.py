"""
场景管理 API (Location Management API)

本模块提供场景的 CRUD 操作、特征值管理、树形结构构建和批量导入功能。
场景是故事中角色活动的空间载体，支持层级结构（如 世界 → 国家 → 城市 → 建筑）。

场景属性：
- name: 场景名称
- type: 场景类型（如 village, city, forest, building）
- parent_id: 父场景 ID，用于构建层级树
- open_hours: 开放时段配置（JSON 格式）
- features: 特征值列表（EAV 模式）

场景层级规则：
- 通过 parent_id 构建父子关系
- 父场景删除时，子场景的 parent_id 自动置空（变为顶级场景）

API 端点：
- POST   /                       创建场景
- GET    /                       获取场景列表（支持树形结构）
- GET    /{location_id}          获取场景详情（含特征值）
- PUT    /{location_id}          更新场景信息
- DELETE /{location_id}          删除场景（子场景的 parent_id 会置空）
- PUT    /{location_id}/features 更新场景特征值（全量替换）
- GET    /{location_id}/features 获取场景特征值
- POST   /import                 批量导入场景

关键设计模式：
- _build_tree 递归构建树种，避免 N+1 查询
- 删除时级联处理：特征值 + 子场景 parent_id
- import 使用 import_entities_with_features 公共工具处理特征
"""

from fastapi import APIRouter, HTTPException
from typing import List, Optional
import json

from modules.common.database import get_session
from modules.common.models import Location, EntityFeature, FeatureDefinition, Item
from modules.common.utils import generate_id

router = APIRouter()


def _format_location(loc):
    """
    将 Location ORM 对象序列化为前端可用的 JSON 字典。

    open_hours 字段在数据库中存为 JSON 字符串，
    返回时需反序列化为 Python 对象。

    Args:
        loc: Location 数据库对象

    Returns:
        dict: 场景信息字典
    """
    return {
        "id": loc.id,
        "story_id": loc.story_id,
        "name": loc.name,
        "parent_id": loc.parent_id,
        "description": loc.description,
        "type": loc.type,
        "open_hours": json.loads(loc.open_hours) if loc.open_hours else None,
        "created_at": str(loc.created_at) if loc.created_at else None,
        "updated_at": str(loc.updated_at) if loc.updated_at else None
    }


def _build_tree(locations, parent_id=None):
    """
    递归构建场景的树形结构。

    将扁平的场景列表通过 parent_id 转换为嵌套树形结构。
    使用递归算法，每个节点包含 children 字段（空列表表示叶子节点）。

    算法思路：
    1. 遍历所有场景
    2. 找到 parent_id == 当前层参数 的场景
    3. 递归调用自身构建子树
    4. 返回当前层的树节点列表

    Args:
        locations: 所有场景的扁平列表（Location ORM 对象列表）
        parent_id: 当前层级的父场景 ID（None 表示顶级）

    Returns:
        list[dict]: 树形结构的场景列表，每个节点含 children 字段
    """
    tree = []
    for loc in locations:
        if loc.parent_id == parent_id:
            node = _format_location(loc)
            # 递归构建该节点的子节点
            node["children"] = _build_tree(locations, loc.id)
            tree.append(node)
    return tree


@router.post("/")
async def create_location(story_id: str, data: dict):
    """
    创建新的场景。

    支持指定父场景（parent_id）构建层级结构。
    如果指定了 parent_id，会先校验父场景是否存在。

    Args:
        story_id: 故事 ID（路径参数）
        data: 场景数据（请求体 JSON）：
            - name (str, required): 场景名称（必填）
            - parent_id (str, optional): 父场景 ID
            - description (str, optional): 场景描述
            - type (str, optional): 场景类型
            - open_hours (dict, optional): 开放时段配置

    Returns:
        dict: 创建成功的场景信息

    Raises:
        HTTPException 400: 父场景不存在
    """
    session = get_session(story_id)
    try:
        # 前置校验：检查 parent_id 是否有效
        parent_id = data.get("parent_id")
        if parent_id:
            parent = session.query(Location).filter(
                Location.id == parent_id,
                Location.story_id == story_id
            ).first()
            if not parent:
                raise HTTPException(status_code=400, detail="Parent location not found")

        location = Location(
            id=generate_id(),
            story_id=story_id,
            name=data.get("name"),
            parent_id=parent_id,
            description=data.get("description"),
            type=data.get("type"),
            open_hours=json.dumps(data.get("open_hours"), ensure_ascii=False) if data.get("open_hours") else None
        )
        session.add(location)
        session.commit()
        session.refresh(location)

        return _format_location(location)
    except HTTPException:
        raise
    except Exception as e:
        session.rollback()
        raise HTTPException(status_code=400, detail=str(e))
    finally:
        session.close()


@router.get("/")
async def list_locations(story_id: str, tree: bool = False):
    """
    获取故事的所有场景列表。

    支持扁平列表和树形结构两种返回格式。
    树形结构通过 parent_id 递归构建，适用于场景层级选择器。

    Args:
        story_id: 故事 ID（路径参数）
        tree: 是否返回树形结构（查询参数，默认 false）

    Returns:
        list[dict]: 场景列表。tree=True 时返回嵌套树形结构。
    """
    session = get_session(story_id)
    try:
        # 查询所有场景，按名称排序
        locations = session.query(Location).filter(
            Location.story_id == story_id
        ).order_by(Location.name).all()

        if tree:
            # 递归构建树形结构
            return _build_tree(locations)

        # 扁平列表
        return [_format_location(loc) for loc in locations]
    finally:
        session.close()


@router.get("/{location_id}")
async def get_location(story_id: str, location_id: str):
    """
    获取指定场景的详细信息，包含特征值列表。

    特征值通过 EntityFeature 表关联查询，
    entity_type="location" 确定是场景的特征。

    Args:
        story_id: 故事 ID（路径参数）
        location_id: 场景 ID（路径参数）

    Returns:
        dict: 场景详细信息，包含 features 字段（特征值列表）

    Raises:
        HTTPException 404: 场景不存在
    """
    session = get_session(story_id)
    try:
        # 步骤 1：查询场景基本信息
        location = session.query(Location).filter(
            Location.id == location_id,
            Location.story_id == story_id
        ).first()

        if not location:
            raise HTTPException(status_code=404, detail="Location not found")

        # 步骤 2：查询该场景的特征值
        features = session.query(EntityFeature).filter(
            EntityFeature.entity_type == "location",
            EntityFeature.entity_id == location_id,
            EntityFeature.story_id == story_id
        ).all()

        # 步骤 3：组合结果
        result = _format_location(location)
        result["features"] = [
            {
                "id": f.id,
                "feature_path": f.feature_path,
                "feature_value": json.loads(f.feature_value) if f.feature_value else None
            }
            for f in features
        ]

        return result
    except HTTPException:
        raise
    finally:
        session.close()


@router.put("/{location_id}")
async def update_location(story_id: str, location_id: str, data: dict):
    """
    更新场景信息（部分更新/PATCH 语义）。

    支持更新名称、父场景、描述、类型和开放时段。
    更新 parent_id 时会校验循环引用（不能设置自己为父场景）。

    Args:
        story_id: 故事 ID（路径参数）
        location_id: 场景 ID（路径参数）
        data: 更新数据（请求体 JSON）

    Returns:
        dict: 更新后的场景信息

    Raises:
        HTTPException 404: 场景不存在
        HTTPException 400: parent_id 无效或循环引用
    """
    session = get_session(story_id)
    try:
        # 步骤 1：查找目标场景
        location = session.query(Location).filter(
            Location.id == location_id,
            Location.story_id == story_id
        ).first()

        if not location:
            raise HTTPException(status_code=404, detail="Location not found")

        # 步骤 2：校验 parent_id（防止循环引用）
        parent_id = data.get("parent_id")
        if parent_id:
            if parent_id == location_id:
                raise HTTPException(status_code=400, detail="Location cannot be its own parent")
            parent = session.query(Location).filter(
                Location.id == parent_id,
                Location.story_id == story_id
            ).first()
            if not parent:
                raise HTTPException(status_code=400, detail="Parent location not found")

        # 步骤 3：更新字段
        if "name" in data:
            location.name = data["name"]
        if "parent_id" in data:
            location.parent_id = data["parent_id"]
        if "description" in data:
            location.description = data["description"]
        if "type" in data:
            location.type = data["type"]
        if "open_hours" in data:
            location.open_hours = json.dumps(data["open_hours"], ensure_ascii=False) if data["open_hours"] else None

        session.commit()
        session.refresh(location)

        return _format_location(location)
    except HTTPException:
        raise
    except Exception as e:
        session.rollback()
        raise HTTPException(status_code=400, detail=str(e))
    finally:
        session.close()


@router.delete("/{location_id}")
async def delete_location(story_id: str, location_id: str):
    """
    从数据库中物理删除指定的场景。

    级联操作：
    1. 删除该场景关联的所有特征值
    2. 将该场景的子场景的 parent_id 设为 None（升为顶级场景）
    3. 删除场景本身

    注意：子场景不会一起被删除，只是断开父子关系。

    Args:
        story_id: 故事 ID（路径参数）
        location_id: 场景 ID（路径参数）

    Returns:
        dict: 删除确认信息 {"success": True, "message": "Location deleted"}

    Raises:
        HTTPException 404: 场景不存在
    """
    session = get_session(story_id)
    try:
        # 步骤 1：查找目标场景
        location = session.query(Location).filter(
            Location.id == location_id,
            Location.story_id == story_id
        ).first()

        if not location:
            raise HTTPException(status_code=404, detail="Location not found")

        # 步骤 2：删除该场景关联的特征值
        session.query(EntityFeature).filter(
            EntityFeature.entity_type == "location",
            EntityFeature.entity_id == location_id,
            EntityFeature.story_id == story_id
        ).delete()

        # 步骤 3：将子场景的 parent_id 置空（升为顶级）
        session.query(Location).filter(
            Location.parent_id == location_id,
            Location.story_id == story_id
        ).update({"parent_id": None})

        # 步骤 4：清理以该场景为持有者的物品（解绑而非删除）
        session.query(Item).filter(
            Item.holder_type == "location",
            Item.holder_id == location_id,
            Item.story_id == story_id
        ).update({Item.holder_id: None, Item.holder_type: None})

        # 步骤 5：删除场景本身
        session.delete(location)
        session.commit()

        return {"success": True, "message": "Location deleted"}
    except HTTPException:
        raise
    except Exception as e:
        session.rollback()
        raise HTTPException(status_code=400, detail=str(e))
    finally:
        session.close()


@router.put("/{location_id}/features")
async def update_location_features(story_id: str, location_id: str, data: dict):
    """
    全量替换场景的特征值。

    操作步骤（原子操作）：
    1. 校验场景存在
    2. 删除该场景的所有旧特征值
    3. 根据请求中的数据创建新的特征值

    Args:
        story_id: 故事 ID（路径参数）
        location_id: 场景 ID（路径参数）
        data: 特征值数据（请求体 JSON）：
            {"features": [{"feature_path": "...", "feature_value": ...}]}

    Returns:
        dict: 更新确认信息和新的特征值列表

    Raises:
        HTTPException 404: 场景不存在
    """
    session = get_session(story_id)
    try:
        location = session.query(Location).filter(
            Location.id == location_id,
            Location.story_id == story_id
        ).first()
        if not location:
            raise HTTPException(status_code=404, detail="Location not found")

        features = data.get("features", [])

        # 删除旧的特征值
        session.query(EntityFeature).filter(
            EntityFeature.entity_type == "location",
            EntityFeature.entity_id == location_id,
            EntityFeature.story_id == story_id
        ).delete()

        # 创建新的特征值
        new_features = []
        for f in features:
            feature = EntityFeature(
                id=generate_id(),
                story_id=story_id,
                entity_type="location",
                entity_id=location_id,
                feature_path=f.get("feature_path"),
                feature_value=json.dumps(f.get("feature_value"), ensure_ascii=False) if f.get("feature_value") is not None else None
            )
            session.add(feature)
            new_features.append(feature)

        session.commit()

        return {
            "success": True,
            "features": [
                {
                    "id": f.id,
                    "feature_path": f.feature_path,
                    "feature_value": json.loads(f.feature_value) if f.feature_value else None
                }
                for f in new_features
            ]
        }
    except HTTPException:
        raise
    except Exception as e:
        session.rollback()
        raise HTTPException(status_code=400, detail=str(e))
    finally:
        session.close()


@router.get("/{location_id}/features")
async def get_location_features(story_id: str, location_id: str):
    """
    获取指定场景的特征值列表。

    Args:
        story_id: 故事 ID（路径参数）
        location_id: 场景 ID（路径参数）

    Returns:
        list[dict]: 特征值列表，每个元素包含 id、feature_path、feature_value

    Raises:
        HTTPException 404: 场景不存在
    """
    session = get_session(story_id)
    try:
        location = session.query(Location).filter(
            Location.id == location_id,
            Location.story_id == story_id
        ).first()
        if not location:
            raise HTTPException(status_code=404, detail="Location not found")

        features = session.query(EntityFeature).filter(
            EntityFeature.entity_type == "location",
            EntityFeature.entity_id == location_id,
            EntityFeature.story_id == story_id
        ).all()

        return [
            {
                "id": f.id,
                "feature_path": f.feature_path,
                "feature_value": json.loads(f.feature_value) if f.feature_value else None
            }
            for f in features
        ]
    except HTTPException:
        raise
    finally:
        session.close()


@router.post("/import")
async def import_locations(story_id: str, data: dict):
    """
    批量导入场景（含特征值）。

    使用 import_entities_with_features 公共工具处理：
    1. 创建场景记录
    2. 自动创建关联的特征定义和特征值
    3. 支持嵌套特征组格式

    导入时校验 parent_id 的有效性：
    - 引用已有场景 ID 必须有效
    - 本次导入中创建的场景也可以作为父场景

    Args:
        story_id: 故事 ID（路径参数）
        data: 导入数据（请求体 JSON）：
            {
                "locations": [
                    {
                        "name": "青石村",
                        "description": "村庄描述",
                        "type": "village",
                        "feature_groups": {
                            "地理信息": {"位置": "东域", "气候": "温带"},
                            "建筑": {"数量": 100, "类型": "民居"}
                        }
                    }
                ]
            }

    Returns:
        dict: 导入结果 {"success": bool, "imported": int, "errors": [...]}
    """
    from modules.common.import_utils import import_entities_with_features
    
    session = get_session(story_id)
    try:
        # 预加载现有场景 ID（用于校验 parent_id）
        existing_locations = session.query(Location).filter(
            Location.story_id == story_id
        ).all()
        valid_parent_ids = {loc.id for loc in existing_locations}
        
        # 记录本次导入中创建的 ID（支持同一个导入中的引用）
        created_ids = set()
        
        def create_location(**kwargs):
            parent_id = kwargs.get("parent_id")
            if parent_id and parent_id not in valid_parent_ids and parent_id not in created_ids:
                raise ValueError(f"Parent location {parent_id} not found")
            
            location_id = kwargs.get("id", generate_id())
            created_ids.add(location_id)
            
            return Location(
                id=location_id,
                story_id=story_id,
                name=kwargs.get("name"),
                parent_id=parent_id,
                description=kwargs.get("description"),
                type=kwargs.get("type"),
                open_hours=json.dumps(kwargs.get("open_hours"), ensure_ascii=False) if kwargs.get("open_hours") else None,
            )
        
        result = import_entities_with_features(
            session=session,
            story_id=story_id,
            entity_type="location",
            entities_data=data.get("locations", []),
            create_entity_func=create_location,
        )
        
        return result
    except Exception as e:
        session.rollback()
        raise HTTPException(status_code=400, detail=str(e))
    finally:
        session.close()
