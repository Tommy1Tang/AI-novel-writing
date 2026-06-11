# 场景管理 API
from fastapi import APIRouter, HTTPException
from typing import List, Optional
import json

from modules.common.database import get_session
from modules.common.models import Location, EntityFeature, FeatureDefinition
from modules.common.utils import generate_id

router = APIRouter()


def _format_location(loc):
    """格式化场景数据"""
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
    """构建树形结构"""
    tree = []
    for loc in locations:
        if loc.parent_id == parent_id:
            node = _format_location(loc)
            node["children"] = _build_tree(locations, loc.id)
            tree.append(node)
    return tree


@router.post("/")
async def create_location(story_id: str, data: dict):
    """创建场景"""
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
    """获取场景列表"""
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
    """获取场景详情（包含特征值）"""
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
    """更新场景信息"""
    session = get_session(story_id)
    try:
        location = session.query(Location).filter(
            Location.id == location_id,
            Location.story_id == story_id
        ).first()

        if not location:
            raise HTTPException(status_code=404, detail="Location not found")

        # 校验 parent_id 是否存在（且不能是自己）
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
    """删除场景"""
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
    """更新场景特征值"""
    session = get_session(story_id)
    try:
        # 校验场景是否存在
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
    """获取场景特征值"""
    session = get_session(story_id)
    try:
        # 校验场景是否存在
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
    """批量导入场景"""
    session = get_session(story_id)
    errors = []
    imported = 0

    try:
        locations_data = data.get("locations", [])

        # 预加载所有特征定义，用于校验
        feature_defs = session.query(FeatureDefinition).filter(
            FeatureDefinition.story_id == story_id
        ).all()
        valid_feature_paths = {fd.id for fd in feature_defs}

        # 预加载所有场景，用于校验 parent_id
        existing_locations = session.query(Location).filter(
            Location.story_id == story_id
        ).all()
        valid_parent_ids = {loc.id for loc in existing_locations}

        # 记录本次导入中创建的 ID，用于相互引用校验
        created_ids = set()

        for i, loc_data in enumerate(locations_data):
            try:
                # 验证必填字段
                if not loc_data.get("name"):
                    errors.append({"index": i, "message": "name is required"})
                    continue

                # 校验 parent_id 是否存在
                parent_id = loc_data.get("parent_id")
                if parent_id and parent_id not in valid_parent_ids and parent_id not in created_ids:
                    errors.append({"index": i, "message": f"Parent location {parent_id} not found"})
                    continue

                location_id = loc_data.get("id", generate_id())

                location = Location(
                    id=location_id,
                    story_id=story_id,
                    name=loc_data.get("name"),
                    parent_id=parent_id,
                    description=loc_data.get("description"),
                    type=loc_data.get("type"),
                    open_hours=json.dumps(loc_data.get("open_hours"), ensure_ascii=False) if loc_data.get("open_hours") else None
                )
                session.add(location)
                created_ids.add(location_id)

                # 处理特征值
                features = loc_data.get("features", [])
                for f in features:
                    feature_path = f.get("feature_path")
                    # 校验特征是否存在
                    if feature_path and feature_path not in valid_feature_paths:
                        errors.append({"index": i, "message": f"Feature {feature_path} not found"})
                        continue

                    feature = EntityFeature(
                        id=generate_id(),
                        story_id=story_id,
                        entity_type="location",
                        entity_id=location_id,
                        feature_path=feature_path,
                        feature_value=json.dumps(f.get("feature_value"), ensure_ascii=False) if f.get("feature_value") is not None else None
                    )
                    session.add(feature)

                imported += 1
            except Exception as e:
                errors.append({"index": i, "message": str(e)})

        session.commit()

        return {
            "success": len(errors) == 0,
            "imported": imported,
            "errors": errors
        }
    except Exception as e:
        session.rollback()
        raise HTTPException(status_code=400, detail=str(e))
    finally:
        session.close()
