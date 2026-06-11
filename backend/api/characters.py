"""
角色管理 API

本模块提供角色的 CRUD 操作和特征值管理功能。

API 端点：
- POST   /                         创建角色
- GET    /                         获取角色列表
- GET    /{character_id}           获取角色详情（含特征值）
- PUT    /{character_id}           更新角色信息
- DELETE /{character_id}           删除角色（同时删除关联的特征值）
- PUT    /{character_id}/features  更新角色特征值
- GET    /{character_id}/features  获取角色特征值
- POST   /import                   批量导入角色（JSON 格式）
"""

from fastapi import APIRouter, HTTPException
from typing import List, Optional
import json

from modules.common.database import get_session
from modules.common.models import Character, EntityFeature, FeatureDefinition
from modules.common.utils import generate_id

router = APIRouter()


@router.post("/")
async def create_character(story_id: str, data: dict):
    """
    创建角色

    Args:
        story_id: 故事 ID（路径参数）
        data: 角色数据，包含：
            - name (str): 角色名称（必填）
            - type (str): 角色类型，protagonist/npc，默认 npc
            - description (str): 角色描述
            - system_prompt (str): 角色专属提示词
            - status (str): 状态，默认 active

    Returns:
        创建的角色信息字典
    """
    session = get_session(story_id)
    try:
        character = Character(
            id=generate_id(),
            story_id=story_id,
            name=data.get("name"),
            type=data.get("type", "npc"),
            description=data.get("description"),
            system_prompt=data.get("system_prompt"),
            status=data.get("status", "active")
        )
        session.add(character)
        session.commit()
        session.refresh(character)

        return {
            "id": character.id,
            "name": character.name,
            "type": character.type,
            "description": character.description,
            "system_prompt": character.system_prompt,
            "status": character.status
        }
    except Exception as e:
        session.rollback()
        raise HTTPException(status_code=400, detail=str(e))
    finally:
        session.close()


@router.get("/")
async def list_characters(story_id: str):
    """
    获取角色列表

    Args:
        story_id: 故事 ID

    Returns:
        角色信息列表，按创建时间排序
    """
    session = get_session(story_id)
    try:
        characters = session.query(Character).filter(
            Character.story_id == story_id
        ).order_by(Character.created_at).all()

        return [
            {
                "id": c.id,
                "name": c.name,
                "type": c.type,
                "description": c.description,
                "status": c.status
            }
            for c in characters
        ]
    finally:
        session.close()


@router.get("/{character_id}")
async def get_character(story_id: str, character_id: str):
    """
    获取角色详情（包含特征值）

    Args:
        story_id: 故事 ID
        character_id: 角色 ID

    Returns:
        角色详细信息，包含 features 字段（特征值列表）
    """
    session = get_session(story_id)
    try:
        character = session.query(Character).filter(
            Character.id == character_id,
            Character.story_id == story_id
        ).first()

        if not character:
            raise HTTPException(status_code=404, detail="Character not found")

        # 获取角色的特征值
        features = session.query(EntityFeature).filter(
            EntityFeature.entity_type == "character",
            EntityFeature.entity_id == character_id,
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

        return {
            "id": character.id,
            "name": character.name,
            "type": character.type,
            "description": character.description,
            "system_prompt": character.system_prompt,
            "status": character.status,
            "features": feature_list
        }
    except HTTPException:
        raise
    finally:
        session.close()


@router.put("/{character_id}")
async def update_character(story_id: str, character_id: str, data: dict):
    """
    更新角色信息

    Args:
        story_id: 故事 ID
        character_id: 角色 ID
        data: 更新数据（只更新传入的字段）

    Returns:
        更新后的角色信息
    """
    session = get_session(story_id)
    try:
        character = session.query(Character).filter(
            Character.id == character_id,
            Character.story_id == story_id
        ).first()

        if not character:
            raise HTTPException(status_code=404, detail="Character not found")

        # 只更新传入的字段
        if "name" in data:
            character.name = data["name"]
        if "type" in data:
            character.type = data["type"]
        if "description" in data:
            character.description = data["description"]
        if "system_prompt" in data:
            character.system_prompt = data["system_prompt"]
        if "status" in data:
            character.status = data["status"]

        session.commit()
        session.refresh(character)

        return {
            "id": character.id,
            "name": character.name,
            "type": character.type,
            "description": character.description,
            "system_prompt": character.system_prompt,
            "status": character.status
        }
    except HTTPException:
        raise
    except Exception as e:
        session.rollback()
        raise HTTPException(status_code=400, detail=str(e))
    finally:
        session.close()


@router.delete("/{character_id}")
async def delete_character(story_id: str, character_id: str):
    """
    删除角色

    同时删除角色关联的所有特征值，避免数据残留。

    Args:
        story_id: 故事 ID
        character_id: 角色 ID

    Returns:
        {"success": true, "message": "Character deleted"}
    """
    session = get_session(story_id)
    try:
        character = session.query(Character).filter(
            Character.id == character_id,
            Character.story_id == story_id
        ).first()

        if not character:
            raise HTTPException(status_code=404, detail="Character not found")

        # 删除角色关联的特征值
        session.query(EntityFeature).filter(
            EntityFeature.entity_type == "character",
            EntityFeature.entity_id == character_id,
            EntityFeature.story_id == story_id
        ).delete()

        session.delete(character)
        session.commit()

        return {"success": True, "message": "Character deleted"}
    except HTTPException:
        raise
    except Exception as e:
        session.rollback()
        raise HTTPException(status_code=400, detail=str(e))
    finally:
        session.close()


@router.put("/{character_id}/features")
async def update_character_features(story_id: str, character_id: str, data: dict):
    """
    更新角色特征值

    支持批量更新：已有的特征值会更新，不存在的会创建。

    Args:
        story_id: 故事 ID
        character_id: 角色 ID
        data: 特征值数据，格式：
            {"features": [{"feature_path": "...", "feature_value": ...}]}

    Returns:
        更新后的特征值列表
    """
    session = get_session(story_id)
    try:
        # 验证角色存在
        character = session.query(Character).filter(
            Character.id == character_id,
            Character.story_id == story_id
        ).first()

        if not character:
            raise HTTPException(status_code=404, detail="Character not found")

        features_data = data.get("features", [])

        for fd in features_data:
            feature_path = fd.get("feature_path")
            feature_value = fd.get("feature_value")

            if not feature_path:
                continue

            # 查找已有特征值
            existing = session.query(EntityFeature).filter(
                EntityFeature.entity_type == "character",
                EntityFeature.entity_id == character_id,
                EntityFeature.feature_path == feature_path,
                EntityFeature.story_id == story_id
            ).first()

            if existing:
                # 更新已有特征值
                existing.feature_value = json.dumps(feature_value, ensure_ascii=False)
            else:
                # 创建新特征值
                entity_feature = EntityFeature(
                    id=generate_id(),
                    story_id=story_id,
                    entity_type="character",
                    entity_id=character_id,
                    feature_path=feature_path,
                    feature_value=json.dumps(feature_value, ensure_ascii=False)
                )
                session.add(entity_feature)

        session.commit()

        # 返回更新后的特征值
        features = session.query(EntityFeature).filter(
            EntityFeature.entity_type == "character",
            EntityFeature.entity_id == character_id,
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
    except Exception as e:
        session.rollback()
        raise HTTPException(status_code=400, detail=str(e))
    finally:
        session.close()


@router.get("/{character_id}/features")
async def get_character_features(story_id: str, character_id: str):
    """
    获取角色特征值

    Args:
        story_id: 故事 ID
        character_id: 角色 ID

    Returns:
        特征值列表
    """
    session = get_session(story_id)
    try:
        # 验证角色存在
        character = session.query(Character).filter(
            Character.id == character_id,
            Character.story_id == story_id
        ).first()

        if not character:
            raise HTTPException(status_code=404, detail="Character not found")

        features = session.query(EntityFeature).filter(
            EntityFeature.entity_type == "character",
            EntityFeature.entity_id == character_id,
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
async def import_characters(story_id: str, data: dict):
    """
    批量导入角色

    支持 JSON 格式批量导入角色，每个角色可以附带特征值。
    特征值会校验特征定义是否存在。

    Args:
        story_id: 故事 ID
        data: 导入数据，格式：
            {"characters": [{"name": "...", "type": "...", "features": [...]}]}

    Returns:
        {"success": bool, "imported": int, "errors": [...]}
    """
    session = get_session(story_id)
    errors = []
    imported = 0

    try:
        characters_data = data.get("characters", [])

        # 预加载特征定义用于校验
        feature_defs = session.query(FeatureDefinition).filter(
            FeatureDefinition.story_id == story_id
        ).all()
        valid_feature_paths = {fd.id for fd in feature_defs}

        for i, char_data in enumerate(characters_data):
            try:
                # 验证必填字段
                if not char_data.get("name"):
                    errors.append({"index": i, "message": "name is required"})
                    continue

                # 创建角色
                character = Character(
                    id=generate_id(),
                    story_id=story_id,
                    name=char_data.get("name"),
                    type=char_data.get("type", "npc"),
                    description=char_data.get("description"),
                    system_prompt=char_data.get("system_prompt"),
                    status=char_data.get("status", "active")
                )
                session.add(character)

                # 处理特征值
                features_data = char_data.get("features", [])
                for fd in features_data:
                    feature_path = fd.get("feature_path")
                    feature_value = fd.get("feature_value")

                    if not feature_path:
                        continue

                    # 校验特征定义是否存在
                    if feature_path not in valid_feature_paths:
                        errors.append({
                            "index": i,
                            "message": f"Feature '{feature_path}' not found in feature_definitions"
                        })
                        continue

                    entity_feature = EntityFeature(
                        id=generate_id(),
                        story_id=story_id,
                        entity_type="character",
                        entity_id=character.id,
                        feature_path=feature_path,
                        feature_value=json.dumps(feature_value, ensure_ascii=False)
                    )
                    session.add(entity_feature)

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
