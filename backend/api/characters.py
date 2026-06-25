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
from modules.common.models import Character, CharacterTimeState, EntityFeature, FeatureDefinition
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
        角色详细信息，包含基本信息和 features 字段（特征值列表）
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

        feature_list = []
        for f in features:
            # 查询特征定义
            feature_def = session.query(FeatureDefinition).filter(
                FeatureDefinition.id == f.feature_path,
                FeatureDefinition.story_id == story_id
            ).first()

            feature_name = feature_def.name if feature_def else f.feature_path
            feature_key = f.feature_path

            # 查询特征组名称
            group_name = None
            if feature_def and feature_def.parent_id:
                group_def = session.query(FeatureDefinition).filter(
                    FeatureDefinition.id == feature_def.parent_id,
                    FeatureDefinition.story_id == story_id
                ).first()
                group_name = group_def.name if group_def else None

            feature_list.append({
                "feature_id": f.id,
                "feature_key": feature_key,
                "feature_name": feature_name,
                "value": json.loads(f.feature_value) if f.feature_value else None,
                "group_name": group_name
            })

        return {
            "id": character.id,
            "name": character.name,
            "type": character.type,
            "description": character.description,
            "system_prompt": character.system_prompt,
            "status": character.status,
            "created_at": str(character.created_at) if character.created_at else None,
            "updated_at": str(character.updated_at) if character.updated_at else None,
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


@router.get("/{character_id}/time-states")
async def get_character_time_states(story_id: str, character_id: str):
    """
    获取角色的时间状态历史

    返回角色在所有已确认章节中的时间状态记录，按章节号升序排列。
    包含角色的年龄、位置、当前故事时间等信息。

    Args:
        story_id: 故事 ID
        character_id: 角色 ID

    Returns:
        时间状态记录列表，按 chapter_number 升序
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

        states = session.query(CharacterTimeState).filter(
            CharacterTimeState.story_id == story_id,
            CharacterTimeState.character_id == character_id
        ).order_by(CharacterTimeState.chapter_number.asc()).all()

        return [
            {
                "id": s.id,
                "story_id": s.story_id,
                "character_id": s.character_id,
                "chapter_number": s.chapter_number,
                "total_days": s.total_days,
                "era": s.era,
                "year": s.year,
                "season": s.season,
                "month": s.month,
                "day": s.day,
                "period": s.period,
                "age": s.age,
                "location_id": s.location_id,
                "status": s.status,
                "description": s.description,
                "created_at": str(s.created_at) if s.created_at else None,
            }
            for s in states
        ]
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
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

        result = []
        for f in features:
            # 查询特征定义
            feature_def = session.query(FeatureDefinition).filter(
                FeatureDefinition.id == f.feature_path,
                FeatureDefinition.story_id == story_id
            ).first()

            feature_name = feature_def.name if feature_def else f.feature_path
            feature_key = f.feature_path

            # 查询特征组名称
            group_name = None
            if feature_def and feature_def.parent_id:
                group_def = session.query(FeatureDefinition).filter(
                    FeatureDefinition.id == feature_def.parent_id,
                    FeatureDefinition.story_id == story_id
                ).first()
                group_name = group_def.name if group_def else None

            result.append({
                "feature_id": f.id,
                "feature_key": feature_key,
                "feature_name": feature_name,
                "value": json.loads(f.feature_value) if f.feature_value else None,
                "group_name": group_name
            })

        return result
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

        result = []
        for f in features:
            # 解析 feature_path: "group_id.feature_id"
            parts = f.feature_path.split(".")
            feature_id = parts[-1]
            group_id = parts[0] if len(parts) >= 2 else None

            # 查询特征定义
            feature_def = session.query(FeatureDefinition).filter(
                FeatureDefinition.id == feature_id,
                FeatureDefinition.story_id == story_id
            ).first()

            feature_name = feature_def.name if feature_def else f.feature_path
            feature_key = f.feature_path

            # 查询特征组名称
            group_name = None
            if group_id:
                group_def = session.query(FeatureDefinition).filter(
                    FeatureDefinition.id == group_id,
                    FeatureDefinition.story_id == story_id
                ).first()
                group_name = group_def.name if group_def else None

            result.append({
                "feature_id": f.id,
                "feature_key": feature_key,
                "feature_name": feature_name,
                "value": json.loads(f.feature_value) if f.feature_value else None,
                "group_name": group_name
            })

        return result
    except HTTPException:
        raise
    finally:
        session.close()


@router.post("/import")
async def import_characters(story_id: str, data: dict):
    """
    批量导入角色

    支持 JSON 格式批量导入角色，每个角色可以附带嵌套特征组。
    特征组和特征会自动创建。

    Args:
        story_id: 故事 ID
        data: 导入数据，格式：
            {
                "characters": [
                    {
                        "name": "林远",
                        "type": "protagonist",
                        "description": "角色描述",
                        "feature_groups": {
                            "基础信息": {
                                "姓名": "林远",
                                "年龄": 18
                            },
                            "外貌": {
                                "头部": {
                                    "发型": "短发",
                                    "发色": "黑色"
                                }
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
        def create_character(**kwargs):
            print(f"[DEBUG] create_character kwargs: {kwargs}")
            return Character(
                type=kwargs.get("type", "npc"),
                system_prompt=kwargs.get("system_prompt"),
                status=kwargs.get("status", "active"),
                **{k: v for k, v in kwargs.items() 
                   if k not in ["type", "system_prompt", "status"]}
            )
        
        result = import_entities_with_features(
            session=session,
            story_id=story_id,
            entity_type="character",
            entities_data=data.get("characters", []),
            create_entity_func=create_character,
        )
        
        return result
    except Exception as e:
        session.rollback()
        raise HTTPException(status_code=400, detail=str(e))
    finally:
        session.close()
