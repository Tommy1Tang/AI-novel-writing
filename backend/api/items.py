"""
物品管理 API (Item Management API)

本模块提供物品的 CRUD 操作、特征值管理和持有者管理功能。
物品是故事中角色可以持有或使用的对象，支持自定义属性和持有关系。

物品属性：
- name: 物品名称
- type: 物品类型（如 weapon/armor/potion/key/book）
- holder_id / holder_type: 持有者信息（可以是角色或场景）
- features: 特征值列表（EAV 模式，通过 EntityFeature 表关联）

持有者机制：
- 物品可以属于某个角色（holder_type="character"）
- 物品可以放置在某个场景（holder_type="location"）
- 持有者可为空（表示无主之物）

API 端点：
- POST   /                     创建物品
- GET    /                     获取物品列表
- GET    /{item_id}            获取物品详情（含特征值和持有者信息）
- PUT    /{item_id}            更新物品信息
- DELETE /{item_id}            删除物品（同时删除关联的特征值）
- PUT    /{item_id}/features   更新物品特征值（有则更新，无则创建）
- GET    /{item_id}/features   获取物品特征值
- PUT    /{item_id}/holder     更新物品持有者
- POST   /import               批量导入物品

关键设计模式：
- features 更新：先查是否存在，存在则 update，不存在则 create
- 删除级联：删除物品时自动清理 EntityFeature 表中的关联特征值
- holder_type 校验：仅允许 character 或 location 类型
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
    创建新的物品。

    name 字段为必填项。
    holder_id 和 holder_type 用于指定物品的持有者。

    Args:
        story_id: 故事 ID（路径参数）
        data: 物品数据（请求体 JSON）：
            - name (str, required): 物品名称（必填）
            - description (str, optional): 物品描述
            - type (str, optional): 物品类型（如 weapon, armor, potion）
            - holder_id (str, optional): 持有者 ID
            - holder_type (str, optional): 持有者类型（character/location）

    Returns:
        dict: 创建成功的物品信息

    Raises:
        HTTPException 400: name 为空时抛出
    """
    # 前置校验：name 为必填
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
    获取故事的所有物品列表。

    Args:
        story_id: 故事 ID（路径参数）

    Returns:
        list[dict]: 物品信息列表，包含名称、类型、持有者等基本信息
    """
    session = get_session(story_id)
    try:
        # 查询当前故事的所有物品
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
    获取指定物品的详细信息。

    包含该物品的特征值列表（features）和持有者信息（holder）。
    特征值通过 EntityFeature 表关联查询，entity_type="item"。

    Args:
        story_id: 故事 ID（路径参数）
        item_id: 物品 ID（路径参数）

    Returns:
        dict: 物品详细信息，包含 features 和 holder 字段

    Raises:
        HTTPException 404: 物品不存在
    """
    session = get_session(story_id)
    try:
        # 步骤 1：查询物品基本信息
        item = session.query(Item).filter(
            Item.id == item_id,
            Item.story_id == story_id
        ).first()

        if not item:
            raise HTTPException(status_code=404, detail="Item not found")

        # 步骤 2：查询该物品的特征值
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

        # 步骤 3：构建持有者信息（如果有的话）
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
    更新物品信息（部分更新/PATCH 语义）。

    仅修改请求体中存在的字段，未传字段保持不变。
    注意：holder 的更新请使用 /{item_id}/holder 接口。

    Args:
        story_id: 故事 ID（路径参数）
        item_id: 物品 ID（路径参数）
        data: 更新数据（请求体 JSON）：
            - name (str, optional): 物品名称
            - description (str, optional): 物品描述
            - type (str, optional): 物品类型

    Returns:
        dict: 更新后的物品信息

    Raises:
        HTTPException 404: 物品不存在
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
    从数据库中物理删除指定的物品。

    级联操作：同时删除该物品关联的所有特征值（EntityFeature 记录）。
    注意：此操作不可逆。

    Args:
        story_id: 故事 ID（路径参数）
        item_id: 物品 ID（路径参数）

    Returns:
        dict: 删除确认信息 {"success": True, "message": "Item deleted"}

    Raises:
        HTTPException 404: 物品不存在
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
    增量更新物品的特征值。

    与 locations 的全量替换不同，本接口采用「有则更新，无则创建」的策略：
    - 如果 feature_path 已存在：更新 feature_value
    - 如果 feature_path 不存在：创建新的 EntityFeature 记录

    这种策略适合前端逐个编辑特征值的场景。

    Args:
        story_id: 故事 ID（路径参数）
        item_id: 物品 ID（路径参数）
        data: 特征值数据（请求体 JSON）：
            {"features": [{"feature_path": "...", "feature_value": ...}]}

    Returns:
        dict: 更新结果 {"success": True, "updated": [...]}
              每个 updated 元素包含 feature_path 和 action（updated/created）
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

            # 查找是否已有该特征路径的特征值
            existing = session.query(EntityFeature).filter(
                EntityFeature.entity_type == "item",
                EntityFeature.entity_id == item_id,
                EntityFeature.feature_path == feature_path,
                EntityFeature.story_id == story_id
            ).first()

            if existing:
                # 已有：更新值
                existing.feature_value = json.dumps(feature_value, ensure_ascii=False)
                updated.append({"feature_path": feature_path, "action": "updated"})
            else:
                # 没有：创建新特征值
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
    获取指定物品的特征值列表。

    Args:
        story_id: 故事 ID（路径参数）
        item_id: 物品 ID（路径参数）

    Returns:
        list[dict]: 特征值列表，每个元素包含 id、feature_path、feature_value、updated_at

    Raises:
        HTTPException 404: 物品不存在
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
    更新物品的持有者信息。

    物品可以让角色持有（character）或放置在场景中（location）。
    holder_id 和 holder_type 同时为空表示物品无主。

    Args:
        story_id: 故事 ID（路径参数）
        item_id: 物品 ID（路径参数）
        data: 持有者数据（请求体 JSON）：
            - holder_id (str, optional): 持有者 ID，null 表示无主
            - holder_type (str, optional): 持有者类型，可选值: character/location

    Returns:
        dict: 更新后的持有者信息

    Raises:
        HTTPException 404: 物品不存在
        HTTPException 400: holder_type 值无效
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

        # 校验 holder_type 仅允许 character 或 location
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
    批量导入物品（含特征值）。

    使用 import_entities_with_features 公共工具处理：
    1. 创建物品记录
    2. 自动创建关联的特征定义和特征值
    3. 支持嵌套特征组格式

    Args:
        story_id: 故事 ID（路径参数）
        data: 导入数据（请求体 JSON）：
            {
                "items": [
                    {
                        "name": "青锋剑",
                        "description": "一把锋利的长剑",
                        "type": "weapon",
                        "feature_groups": {
                            "基础属性": {"品质": "精良", "耐久": 100},
                            "效果": {"攻击力": 50, "特殊效果": "无"}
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
