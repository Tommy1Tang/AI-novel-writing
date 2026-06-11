# 角色关系管理 API
from fastapi import APIRouter, HTTPException

from modules.common.database import get_session
from modules.common.models import CharacterRelationship
from modules.common.utils import generate_id

router = APIRouter()


def _format_relationship(r):
    """格式化关系对象为字典"""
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
    """创建角色关系"""
    # 验证必填字段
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
    """获取故事的所有角色关系"""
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
    """获取某个角色的所有关系"""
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
    """删除角色关系"""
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
