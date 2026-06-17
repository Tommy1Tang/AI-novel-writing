"""
场景管理 API

本模块提供场景的 CRUD 操作、特征值管理、树形结构构建和批量导入功能。

API 端点：
- POST   /                       创建场景
- GET    /                       获取场景列表（支持树形结构）
- GET    /{location_id}          获取场景详情（含特征值）
- PUT    /{location_id}          更新场景信息
- DELETE /{location_id}          删除场景（子场景的 parent_id 会置空）
- PUT    /{location_id}/features 更新场景特征值
- GET    /{location_id}/features 获取场景特征值
- POST   /import                 批量导入场景

场景支持层级结构，通过 parent_id 构建父子关系。
"""

from fastapi import APIRouter, HTTPException
from typing import List, Optional
import json

from modules.common.database import get_session
from modules.common.models import Location, EntityFeature, FeatureDefinition
from modules.common.utils import generate_id

router = APIRouter()


def _format_location(loc):
    """
    格式化场景数据为字典

    Args:
        loc: Location 数据库对象

    Returns:
        场景信息字典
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
    递归构建场景树形结构

    将扁平的场景列表转换为嵌套的树形结构，每个节点包含 children 字段。

    Args:
        locations: 所有场景的扁平列表
        parent_id: 当前层级的父场景 ID（None 表示顶级）

    Returns:
        树形结构的场景列表
    """
    tree = []
    for loc in locations:
        if loc.parent_id == parent_id:
            node = _format_location(loc)
            node["children"] = _build_tree(locations, loc.id)  # 递归构建子树
            tree.append(node)
    return tree


@router.post("/")
async def create_location(story_id: str, data: dict):
    """
    创建场景

    Args:
        story_id: 故事 ID
        data: 场景数据，包含：
            - name (str): 场景名称（必填）
            - parent_id (str): 父场景 ID（可选）
            - description (str): 场景描述
            - type (str): 场景类型
            - open_hours (dict): 开放时间

    Returns:
        创建的场景信息
    """
    session = get_session(story_id)
    try:
        # 校验 parent_id 是否存在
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
    获取场景列表

    Args:
        story_id: 故事 ID
        tree: 是否返回树形结构，默认 false 返回扁平列表

    Returns:
        场景列表（扁平或树形）
    """
    session = get_session(story_id)
    try:
        locations = session.query(Location).filter(
            Location.story_id == story_id
        ).order_by(Location.name).all()

        if tree:
            return _build_tree(locations)

        return [_format_location(loc) for loc in locations]
    finally:
        session.close()


@router.get("/{location_id}")
async def get_location(story_id: str, location_id: str):
    """
    获取场景详情（包含特征值）

    Args:
        story_id: 故事 ID
        location_id: 场景 ID

    Returns:
        场景详细信息，包含 features 字段
    """
    session = get_session(story_id)
    try:
        location = session.query(Location).filter(
            Location.id == location_id,
            Location.story_id == story_id
        ).first()

        if not location:
            raise HTTPException(status_code=404, detail="Location not found")

        # 获取特征值
        features = session.query(EntityFeature).filter(
            EntityFeature.entity_type == "location",
            EntityFeature.entity_id == location_id,
            EntityFeature.story_id == story_id
        ).all()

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
    更新场景信息

    Args:
        story_id: 故事 ID
        location_id: 场景 ID
        data: 更新数据

    Returns:
        更新后的场景信息
    """
    session = get_session(story_id)
    try:
        location = session.query(Location).filter(
            Location.id == location_id,
            Location.story_id == story_id
        ).first()

        if not location:
            raise HTTPException(status_code=404, detail="Location not found")

        # 校验 parent_id（不能设置自己为父场景）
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

        # 更新字段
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
    删除场景

    删除时会：
    1. 删除场景关联的特征值
    2. 将子场景的 parent_id 设为 None（变为顶级场景）

    Args:
        story_id: 故事 ID
        location_id: 场景 ID

    Returns:
        {"success": true, "message": "Location deleted"}
    """
    session = get_session(story_id)
    try:
        location = session.query(Location).filter(
            Location.id == location_id,
            Location.story_id == story_id
        ).first()

        if not location:
            raise HTTPException(status_code=404, detail="Location not found")

        # 删除关联的特征值
        session.query(EntityFeature).filter(
            EntityFeature.entity_type == "location",
            EntityFeature.entity_id == location_id,
            EntityFeature.story_id == story_id
        ).delete()

        # 将子场景的 parent_id 设为 None
        session.query(Location).filter(
            Location.parent_id == location_id,
            Location.story_id == story_id
        ).update({"parent_id": None})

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
    更新场景特征值（全量替换）

    Args:
        story_id: 故事 ID
        location_id: 场景 ID
        data: {"features": [{"feature_path": "...", "feature_value": ...}]}

    Returns:
        更新后的特征值列表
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
    获取场景特征值

    Args:
        story_id: 故事 ID
        location_id: 场景 ID

    Returns:
        特征值列表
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
    批量导入场景

    支持 JSON 格式批量导入场景，每个场景可以附带嵌套特征组。
    特征组和特征会自动创建。

    Args:
        story_id: 故事 ID
        data: 导入数据，格式：
            {
                "locations": [
                    {
                        "name": "青石村",
                        "description": "村庄描述",
                        "type": "village",
                        "feature_groups": {
                            "地理信息": {
                                "位置": "东域",
                                "气候": "温带"
                            },
                            "建筑": {
                                "数量": 100,
                                "类型": "民居"
                            }
                        }
                    }
                ]
            }

    Returns:
        {"success": bool, "imported": int, "errors": [...]}
    """
    from modules.common.import_utils import import_entities_with_features
    
    session = get_session(story_id)
    try:
        # 预加载现有场景 ID（用于校验 parent_id）
        existing_locations = session.query(Location).filter(
            Location.story_id == story_id
        ).all()
        valid_parent_ids = {loc.id for loc in existing_locations}
        
        # 记录本次导入中创建的 ID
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
