"""
角色关系管理 API

本模块提供角色关系的 CRUD 操作。关系是双向的，通过两个角色 ID 和关系类型定义。

API 端点：
- POST   /                              创建角色关系
- GET    /                              获取故事的所有角色关系
- GET    /characters/{character_id}     获取某个角色的所有关系
- DELETE /{relationship_id}             删除角色关系

关系类型示例：father（父子）、master（师徒）、lover（恋人）、enemy（敌对）、friend（朋友）
"""

from fastapi import APIRouter, HTTPException

from modules.common.database import get_session
from modules.common.models import CharacterRelationship
from modules.common.utils import generate_id

router = APIRouter()


def _format_relationship(r):
    """
    格式化关系对象为字典

    Args:
        r: CharacterRelationship 数据库对象

    Returns:
        关系信息字典
    """
    return {
        "id": r.id,
        "story_id": r.story_id,
        "character_id_1": r.character_id_1,
        "character_id_2": r.character_id_2,
        "relationship_type": r.relationship_type,
        "description": r.description,
        "created_at": str(r.created_at) if r.created_at else None,
        "updated_at": str(r.updated_at) if r.updated_at else None,
    }


@router.post("/")
async def create_relationship(story_id: str, data: dict):
    """
    创建角色关系

    Args:
        story_id: 故事 ID
        data: 关系数据，必填字段：
            - character_id_1 (str): 角色 1 ID
            - character_id_2 (str): 角色 2 ID
            - relationship_type (str): 关系类型
            - description (str): 关系描述（可选）

    Returns:
        创建的关系信息
    """
    character_id_1 = data.get("character_id_1")
    character_id_2 = data.get("character_id_2")
    relationship_type = data.get("relationship_type")

    if not character_id_1 or not character_id_2 or not relationship_type:
        raise HTTPException(
            status_code=400,
            detail="character_id_1, character_id_2, relationship_type are required"
        )

    session = get_session(story_id)
    try:
        relationship = CharacterRelationship(
            id=generate_id(),
            story_id=story_id,
            character_id_1=character_id_1,
            character_id_2=character_id_2,
            relationship_type=relationship_type,
            description=data.get("description"),
        )
        session.add(relationship)
        session.commit()
        session.refresh(relationship)

        return _format_relationship(relationship)
    except Exception as e:
        session.rollback()
        raise HTTPException(status_code=400, detail=str(e))
    finally:
        session.close()


@router.get("/")
async def list_relationships(story_id: str):
    """
    获取故事的所有角色关系

    Args:
        story_id: 故事 ID

    Returns:
        关系列表
    """
    session = get_session(story_id)
    try:
        relationships = session.query(CharacterRelationship).filter(
            CharacterRelationship.story_id == story_id
        ).all()

        return [_format_relationship(r) for r in relationships]
    finally:
        session.close()


@router.get("/characters/{character_id}")
async def get_character_relationships(story_id: str, character_id: str):
    """
    获取某个角色的所有关系

    查询角色作为 character_id_1 或 character_id_2 的所有关系记录。

    Args:
        story_id: 故事 ID
        character_id: 角色 ID

    Returns:
        该角色的所有关系列表
    """
    session = get_session(story_id)
    try:
        relationships = session.query(CharacterRelationship).filter(
            CharacterRelationship.story_id == story_id,
            (CharacterRelationship.character_id_1 == character_id) |
            (CharacterRelationship.character_id_2 == character_id)
        ).all()

        return [_format_relationship(r) for r in relationships]
    finally:
        session.close()


@router.delete("/{relationship_id}")
async def delete_relationship(story_id: str, relationship_id: str):
    """
    删除角色关系

    Args:
        story_id: 故事 ID
        relationship_id: 关系 ID

    Returns:
        {"success": true, "message": "Relationship deleted"}
    """
    session = get_session(story_id)
    try:
        relationship = session.query(CharacterRelationship).filter(
            CharacterRelationship.id == relationship_id,
            CharacterRelationship.story_id == story_id
        ).first()

        if not relationship:
            raise HTTPException(status_code=404, detail="Relationship not found")

        session.delete(relationship)
        session.commit()

        return {"success": True, "message": "Relationship deleted"}
    except HTTPException:
        raise
    except Exception as e:
        session.rollback()
        raise HTTPException(status_code=400, detail=str(e))
    finally:
        session.close()
