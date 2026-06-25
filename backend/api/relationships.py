"""
角色关系管理 API (Character Relationship Management API)

本模块提供故事角色之间的关系 CRUD 操作。
关系是双向的，由两个角色 ID 和关系类型共同定义。
支持多重关系（例如两个角色可以同时有"父子"和"师徒"两种关系）。

关系类型示例：father（父子）、master（师徒）、lover（恋人）、
              enemy（敌对）、friend（朋友）、rival（宿敌）等。

API 端点说明：
- POST   /                              创建角色间的关系
- GET    /                              获取故事中的所有角色关系
- GET    /characters/{character_id}     获取指定角色的全部关系
- DELETE /{relationship_id}             删除指定的角色关系
"""

from fastapi import APIRouter, HTTPException

from modules.common.database import get_session
from modules.common.models import CharacterRelationship
from modules.common.utils import generate_id

router = APIRouter()


def _format_relationship(r):
    """
    将 CharacterRelationship ORM 对象序列化为前端可用的 JSON 字典。

    注意：关系是双向的，character_id_1 和 character_id_2 仅表示方向，
    不代表主次关系，查询时应同时匹配两个字段。

    Args:
        r: CharacterRelationship ORM 数据库对象（SQLAlchemy 模型实例）

    Returns:
        dict: 关系信息字典，包含：
            - id: 关系记录的唯一标识
            - story_id: 所属故事 ID
            - character_id_1 / character_id_2: 构成关系的两个角色 ID
            - relationship_type: 关系类型（如"father"、"master"等）
            - description: 关系的详细描述（可选）
            - created_at / updated_at: 时间戳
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
    在故事的两个角色之间创建关系。

    关系是双向的，由 character_id_1 和 character_id_2 共同定义方向。
    character_id_1、character_id_2 和 relationship_type 三个字段均为必填。
    支持在同一个角色组合上创建多种不同类型的关系（如同时为"父子"和"师徒"）。

    Args:
        story_id: 所属故事的 ID（路径参数）
        data: 关系创建数据（请求体 JSON），必填字段：
            - character_id_1 (str, required): 角色 1 的 ID（必填）
            - character_id_2 (str, required): 角色 2 的 ID（必填）
            - relationship_type (str, required): 关系类型标识（必填）
            - description (str, optional): 关系的详细描述或背景说明

    Returns:
        dict: 创建成功的关系信息

    Raises:
        HTTPException 400: 必填字段缺失或数据库写入异常

    设计要点：
        - 前置校验：在数据库操作前验证必填参数
        - except HTTPException: raise 确保 400 直接透传
        - 其他异常时 rollback 保证事务一致性
    """
    # 步骤 1：前置参数校验——三个字段均为必填
    character_id_1 = data.get("character_id_1")
    character_id_2 = data.get("character_id_2")
    relationship_type = data.get("relationship_type")

    if not character_id_1 or not character_id_2 or not relationship_type:
        raise HTTPException(
            status_code=400,
            detail="character_id_1, character_id_2, relationship_type are required"
        )

    # 步骤 2：获取数据库会话并创建关系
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
    获取故事中所有角色之间的关系列表。

    返回完整的角色关系网络，用于关系图谱展示或剧情分析。
    前端可用此数据渲染关系图（如力导向图）。

    Args:
        story_id: 所属故事的 ID（路径参数）

    Returns:
        list[dict]: 所有角色关系列表

    设计要点：
        - 无需校验，空列表（[]）是合法返回
        - 结果未经排序，前端可根据需要自行排序
    """
    session = get_session(story_id)
    try:
        # 查询当前故事的所有关系记录
        relationships = session.query(CharacterRelationship).filter(
            CharacterRelationship.story_id == story_id
        ).all()

        return [_format_relationship(r) for r in relationships]
    finally:
        session.close()


@router.get("/characters/{character_id}")
async def get_character_relationships(story_id: str, character_id: str):
    """
    获取指定角色的所有关系。

    由于关系是双向存储的，查询时会同时匹配 character_id_1 和 character_id_2，
    使用 SQL OR 条件确保无论角色在关系中扮演哪一方都能被检索到。

    Args:
        story_id: 所属故事的 ID（路径参数）
        character_id: 目标角色的 ID（路径参数）

    Returns:
        list[dict]: 该角色参与的所有关系列表

    设计要点：
        - 使用 | 操作符构建 SQL OR 条件
        - 结果中包含 character_id 作为 character_id_1 和 character_id_2 的记录
    """
    session = get_session(story_id)
    try:
        # 双向查询：角色可以是关系中的任意一方
        # SQL: WHERE story_id = ? AND (character_id_1 = ? OR character_id_2 = ?)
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
    从数据库中物理删除指定的角色关系。

    注意：此操作不可逆，数据会从 story.db 中永久移除。
    如需修改关系类型，建议删除旧关系后重新创建新关系。

    Args:
        story_id: 所属故事的 ID（路径参数）
        relationship_id: 目标关系记录的 ID（路径参数）

    Returns:
        dict: 删除确认信息 {"success": True, "message": "Relationship deleted"}

    Raises:
        HTTPException 404: 关系记录不存在（联合 story_id 校验）
        HTTPException 400: 数据库删除异常

    设计要点：
        - 通过 story_id + relationship_id 联合查询，确保数据隔离
        - except HTTPException: raise 让 404 异常直接透传
    """
    session = get_session(story_id)
    try:
        # 步骤 1：查找并校验关系记录是否存在
        relationship = session.query(CharacterRelationship).filter(
            CharacterRelationship.id == relationship_id,
            CharacterRelationship.story_id == story_id
        ).first()

        if not relationship:
            raise HTTPException(status_code=404, detail="Relationship not found")

        # 步骤 2：执行物理删除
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
