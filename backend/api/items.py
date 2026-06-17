"""
物品管理 API

本模块提供物品的 CRUD 操作、特征值管理和持有者管理功能。

API 端点：
- POST   /                     创建物品
- GET    /                     获取物品列表
- GET    /{item_id}            获取物品详情（含特征值和持有者信息）
- PUT    /{item_id}            更新物品信息
- DELETE /{item_id}            删除物品（同时删除关联的特征值）
- PUT    /{item_id}/features   更新物品特征值
- GET    /{item_id}/features   获取物品特征值
- PUT    /{item_id}/holder     更新物品持有者
"""

from fastapi import APIRouter, HTTPException
from typing import List, Optional
import json

from modules.common.database import get_session
from modules.common.models import Item, EntityFeature
from modules.common.utils import generate_id

router = APIRouter()


@router.post("/")
async def create_item(story_id: str, data: dict):
    """
    创建物品

    Args:
        story_id: 故事 ID
        data: 物品数据，包含：
            - name (str): 物品名称（必填）
            - description (str): 物品描述
            - type (str): 物品类型（如 weapon, armor, potion）
            - holder_id (str): 持有者 ID
            - holder_type (str): 持有者类型（character/location）

    Returns:
        创建的物品信息
    """
    if not data.get("name"):
        raise HTTPException(status_code=400, detail="name is required")

    session = get_session(story_id)
    try:
        item = Item(
            id=generate_id(),
            story_id=story_id,
            name=data["name"],
            description=data.get("description"),
            type=data.get("type"),
            holder_id=data.get("holder_id"),
            holder_type=data.get("holder_type")
        )
        session.add(item)
        session.commit()
        session.refresh(item)

        return {
            "id": item.id,
            "story_id": item.story_id,
            "name": item.name,
            "description": item.description,
            "type": item.type,
            "holder_id": item.holder_id,
            "holder_type": item.holder_type,
            "created_at": str(item.created_at) if item.created_at else None,
            "updated_at": str(item.updated_at) if item.updated_at else None
        }
    except HTTPException:
        raise
    except Exception as e:
        session.rollback()
        raise HTTPException(status_code=400, detail=str(e))
    finally:
        session.close()


@router.get("/")
async def list_items(story_id: str):
    """
    获取物品列表

    Args:
        story_id: 故事 ID

    Returns:
        物品信息列表
    """
    session = get_session(story_id)
    try:
        items = session.query(Item).filter(
            Item.story_id == story_id
        ).all()

        return [
            {
                "id": item.id,
                "story_id": item.story_id,
                "name": item.name,
                "description": item.description,
                "type": item.type,
                "holder_id": item.holder_id,
                "holder_type": item.holder_type,
                "created_at": str(item.created_at) if item.created_at else None,
                "updated_at": str(item.updated_at) if item.updated_at else None
            }
            for item in items
        ]
    finally:
        session.close()


@router.get("/{item_id}")
async def get_item(story_id: str, item_id: str):
    """
    获取物品详情（包含特征值和持有者信息）

    Args:
        story_id: 故事 ID
        item_id: 物品 ID

    Returns:
        物品详细信息，包含 features 和 holder 字段
    """
    session = get_session(story_id)
    try:
        item = session.query(Item).filter(
            Item.id == item_id,
            Item.story_id == story_id
        ).first()

        if not item:
            raise HTTPException(status_code=404, detail="Item not found")

        # 获取特征值
        features = session.query(EntityFeature).filter(
            EntityFeature.entity_type == "item",
            EntityFeature.entity_id == item_id,
            EntityFeature.story_id == story_id
        ).all()

        feature_list = [
            {
                "id": f.id,
                "feature_path": f.feature_path,
                "feature_value": json.loads(f.feature_value) if f.feature_value else None
            }
            for f in features
        ]

        # 构建持有者信息
        holder_info = None
        if item.holder_id and item.holder_type:
            holder_info = {
                "holder_id": item.holder_id,
                "holder_type": item.holder_type
            }

        return {
            "id": item.id,
            "story_id": item.story_id,
            "name": item.name,
            "description": item.description,
            "type": item.type,
            "holder_id": item.holder_id,
            "holder_type": item.holder_type,
            "holder": holder_info,
            "features": feature_list,
            "created_at": str(item.created_at) if item.created_at else None,
            "updated_at": str(item.updated_at) if item.updated_at else None
        }
    except HTTPException:
        raise
    finally:
        session.close()


@router.put("/{item_id}")
async def update_item(story_id: str, item_id: str, data: dict):
    """
    更新物品信息

    Args:
        story_id: 故事 ID
        item_id: 物品 ID
        data: 更新数据

    Returns:
        更新后的物品信息
    """
    session = get_session(story_id)
    try:
        item = session.query(Item).filter(
            Item.id == item_id,
            Item.story_id == story_id
        ).first()

        if not item:
            raise HTTPException(status_code=404, detail="Item not found")

        if "name" in data:
            item.name = data["name"]
        if "description" in data:
            item.description = data["description"]
        if "type" in data:
            item.type = data["type"]

        session.commit()
        session.refresh(item)

        return {
            "id": item.id,
            "story_id": item.story_id,
            "name": item.name,
            "description": item.description,
            "type": item.type,
            "holder_id": item.holder_id,
            "holder_type": item.holder_type,
            "created_at": str(item.created_at) if item.created_at else None,
            "updated_at": str(item.updated_at) if item.updated_at else None
        }
    except HTTPException:
        raise
    except Exception as e:
        session.rollback()
        raise HTTPException(status_code=400, detail=str(e))
    finally:
        session.close()


@router.delete("/{item_id}")
async def delete_item(story_id: str, item_id: str):
    """
    删除物品

    同时删除物品关联的特征值。

    Args:
        story_id: 故事 ID
        item_id: 物品 ID

    Returns:
        {"success": true, "message": "Item deleted"}
    """
    session = get_session(story_id)
    try:
        item = session.query(Item).filter(
            Item.id == item_id,
            Item.story_id == story_id
        ).first()

        if not item:
            raise HTTPException(status_code=404, detail="Item not found")

        # 删除关联的特征值
        session.query(EntityFeature).filter(
            EntityFeature.entity_type == "item",
            EntityFeature.entity_id == item_id,
            EntityFeature.story_id == story_id
        ).delete()

        session.delete(item)
        session.commit()

        return {"success": True, "message": "Item deleted"}
    except HTTPException:
        raise
    except Exception as e:
        session.rollback()
        raise HTTPException(status_code=400, detail=str(e))
    finally:
        session.close()


@router.put("/{item_id}/features")
async def update_item_features(story_id: str, item_id: str, data: dict):
    """
    更新物品特征值

    已有的特征值会更新，不存在的会创建。

    Args:
        story_id: 故事 ID
        item_id: 物品 ID
        data: {"features": [{"feature_path": "...", "feature_value": ...}]}

    Returns:
        {"success": true, "updated": [...]}
    """
    session = get_session(story_id)
    try:
        item = session.query(Item).filter(
            Item.id == item_id,
            Item.story_id == story_id
        ).first()

        if not item:
            raise HTTPException(status_code=404, detail="Item not found")

        features = data.get("features", [])
        updated = []

        for feat_data in features:
            feature_path = feat_data.get("feature_path")
            feature_value = feat_data.get("feature_value")

            if not feature_path:
                continue

            # 查找已有特征值
            existing = session.query(EntityFeature).filter(
                EntityFeature.entity_type == "item",
                EntityFeature.entity_id == item_id,
                EntityFeature.feature_path == feature_path,
                EntityFeature.story_id == story_id
            ).first()

            if existing:
                existing.feature_value = json.dumps(feature_value, ensure_ascii=False)
                updated.append({"feature_path": feature_path, "action": "updated"})
            else:
                new_feature = EntityFeature(
                    id=generate_id(),
                    story_id=story_id,
                    entity_type="item",
                    entity_id=item_id,
                    feature_path=feature_path,
                    feature_value=json.dumps(feature_value, ensure_ascii=False)
                )
                session.add(new_feature)
                updated.append({"feature_path": feature_path, "action": "created"})

        session.commit()

        return {"success": True, "updated": updated}
    except HTTPException:
        raise
    except Exception as e:
        session.rollback()
        raise HTTPException(status_code=400, detail=str(e))
    finally:
        session.close()


@router.get("/{item_id}/features")
async def get_item_features(story_id: str, item_id: str):
    """
    获取物品特征值

    Args:
        story_id: 故事 ID
        item_id: 物品 ID

    Returns:
        特征值列表
    """
    session = get_session(story_id)
    try:
        item = session.query(Item).filter(
            Item.id == item_id,
            Item.story_id == story_id
        ).first()

        if not item:
            raise HTTPException(status_code=404, detail="Item not found")

        features = session.query(EntityFeature).filter(
            EntityFeature.entity_type == "item",
            EntityFeature.entity_id == item_id,
            EntityFeature.story_id == story_id
        ).all()

        return [
            {
                "id": f.id,
                "feature_path": f.feature_path,
                "feature_value": json.loads(f.feature_value) if f.feature_value else None,
                "updated_at": str(f.updated_at) if f.updated_at else None
            }
            for f in features
        ]
    except HTTPException:
        raise
    finally:
        session.close()


@router.put("/{item_id}/holder")
async def update_item_holder(story_id: str, item_id: str, data: dict):
    """
    更新物品持有者

    Args:
        story_id: 故事 ID
        item_id: 物品 ID
        data: {"holder_id": "...", "holder_type": "character"|"location"}

    Returns:
        更新后的持有者信息
    """
    session = get_session(story_id)
    try:
        item = session.query(Item).filter(
            Item.id == item_id,
            Item.story_id == story_id
        ).first()

        if not item:
            raise HTTPException(status_code=404, detail="Item not found")

        holder_id = data.get("holder_id")
        holder_type = data.get("holder_type")

        # 验证 holder_type 有效性
        if holder_id and holder_type not in ("character", "location", None):
            raise HTTPException(status_code=400, detail="holder_type must be 'character' or 'location'")

        item.holder_id = holder_id
        item.holder_type = holder_type

        session.commit()
        session.refresh(item)

        return {
            "id": item.id,
            "holder_id": item.holder_id,
            "holder_type": item.holder_type,
            "updated_at": str(item.updated_at) if item.updated_at else None
        }
    except HTTPException:
        raise
    except Exception as e:
        session.rollback()
        raise HTTPException(status_code=400, detail=str(e))
    finally:
        session.close()


@router.post("/import")
async def import_items(story_id: str, data: dict):
    """
    批量导入物品

    支持 JSON 格式批量导入物品，每个物品可以附带嵌套特征组。
    特征组和特征会自动创建。

    Args:
        story_id: 故事 ID
        data: 导入数据，格式：
            {
                "items": [
                    {
                        "name": "青锋剑",
                        "description": "一把锋利的长剑",
                        "type": "weapon",
                        "feature_groups": {
                            "基础属性": {
                                "品质": "精良",
                                "耐久": 100
                            },
                            "效果": {
                                "攻击力": 50,
                                "特殊效果": "无"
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
        def create_item(**kwargs):
            return Item(
                story_id=story_id,
                name=kwargs.get("name"),
                description=kwargs.get("description"),
                type=kwargs.get("type"),
                holder_id=kwargs.get("holder_id"),
                holder_type=kwargs.get("holder_type"),
            )
        
        result = import_entities_with_features(
            session=session,
            story_id=story_id,
            entity_type="item",
            entities_data=data.get("items", []),
            create_entity_func=create_item,
        )
        
        return result
    except Exception as e:
        session.rollback()
        raise HTTPException(status_code=400, detail=str(e))
    finally:
        session.close()
