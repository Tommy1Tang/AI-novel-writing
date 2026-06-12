"""
角色记忆管理 API (Character Memory Management API)

本模块提供角色记忆的 CRUD 操作。
记忆用于记录角色经历的重要事件，在 AI 对话中保持角色一致性。

记忆状态：
- active: 活跃记忆，优先检索
- faded: 淡忘记忆，低优先级
- forgotten: 已遗忘，不再参与上下文构建

API 端点说明：
- POST   /                              创建角色记忆
- GET    /                              获取角色的所有记忆
- PUT    /{memory_id}                   更新记忆
- DELETE /{memory_id}                   删除记忆
- PUT    /{memory_id}/status            更新记忆状态
"""

from fastapi import APIRouter, HTTPException
from typing import Optional

from modules.common.database import get_session
from modules.common.models import CharacterMemory
from modules.common.utils import generate_id

router = APIRouter()


def _format_memory(m):
    """
    将 CharacterMemory ORM 对象序列化为字典格式。

    Args:
        m: CharacterMemory ORM 数据库对象

    Returns:
        dict: 记忆信息字典
    """
    import json
    tags = None
    if m.tags:
        try:
            tags = json.loads(m.tags)
        except:
            tags = []

    return {
        "id": m.id,
        "story_id": m.story_id,
        "character_id": m.character_id,
        "content": m.content,
        "tags": tags,
        "importance": m.importance,
        "status": m.status,
        "created_chapter": m.created_chapter,
        "created_at": str(m.created_at) if m.created_at else None,
        "updated_at": str(m.updated_at) if m.updated_at else None,
    }


@router.post("/")
async def create_memory(story_id: str, character_id: str, data: dict):
    """
    为角色创建新的记忆。

    Args:
        story_id: 所属故事 ID
        character_id: 所属角色 ID
        data: 记忆数据
            - content (str, required): 记忆内容
            - tags (list[str], optional): 标签列表
            - importance (int, optional): 重要性 1-10，默认 5
            - created_chapter (int, optional): 产生的章节号

    Returns:
        dict: 创建成功的记忆信息
    """
    content = data.get("content")
    if not content:
        raise HTTPException(status_code=400, detail="content is required")

    import json
    session = get_session(story_id)
    try:
        memory = CharacterMemory(
            id=generate_id(),
            story_id=story_id,
            character_id=character_id,
            content=content,
            tags=json.dumps(data.get("tags", [])) if data.get("tags") else None,
            importance=data.get("importance", 5),
            status="active",
            created_chapter=data.get("created_chapter"),
        )
        session.add(memory)
        session.commit()
        session.refresh(memory)

        return _format_memory(memory)
    except Exception as e:
        session.rollback()
        raise HTTPException(status_code=400, detail=str(e))
    finally:
        session.close()


@router.get("/")
async def list_memories(story_id: str, character_id: str, status: Optional[str] = None):
    """
    获取角色的所有记忆。

    Args:
        story_id: 所属故事 ID
        character_id: 所属角色 ID
        status: 可选，按状态过滤

    Returns:
        list[dict]: 记忆列表
    """
    session = get_session(story_id)
    try:
        query = session.query(CharacterMemory).filter(
            CharacterMemory.story_id == story_id,
            CharacterMemory.character_id == character_id,
        )

        if status:
            query = query.filter(CharacterMemory.status == status)

        memories = query.order_by(CharacterMemory.importance.desc()).all()

        return [_format_memory(m) for m in memories]
    finally:
        session.close()


@router.put("/{memory_id}")
async def update_memory(story_id: str, character_id: str, memory_id: str, data: dict):
    """
    更新记忆内容。

    Args:
        story_id: 所属故事 ID
        character_id: 所属角色 ID
        memory_id: 记忆 ID
        data: 更新数据
            - content (str, optional): 记忆内容
            - tags (list[str], optional): 标签列表
            - importance (int, optional): 重要性 1-10

    Returns:
        dict: 更新后的记忆信息
    """
    import json
    session = get_session(story_id)
    try:
        memory = session.query(CharacterMemory).filter(
            CharacterMemory.id == memory_id,
            CharacterMemory.story_id == story_id,
            CharacterMemory.character_id == character_id,
        ).first()

        if not memory:
            raise HTTPException(status_code=404, detail="Memory not found")

        if "content" in data:
            memory.content = data["content"]
        if "tags" in data:
            memory.tags = json.dumps(data["tags"]) if data["tags"] else None
        if "importance" in data:
            memory.importance = data["importance"]

        session.commit()
        session.refresh(memory)

        return _format_memory(memory)
    except HTTPException:
        raise
    except Exception as e:
        session.rollback()
        raise HTTPException(status_code=400, detail=str(e))
    finally:
        session.close()


@router.delete("/{memory_id}")
async def delete_memory(story_id: str, character_id: str, memory_id: str):
    """
    删除记忆。

    Args:
        story_id: 所属故事 ID
        character_id: 所属角色 ID
        memory_id: 记忆 ID

    Returns:
        dict: 删除确认信息
    """
    session = get_session(story_id)
    try:
        memory = session.query(CharacterMemory).filter(
            CharacterMemory.id == memory_id,
            CharacterMemory.story_id == story_id,
            CharacterMemory.character_id == character_id,
        ).first()

        if not memory:
            raise HTTPException(status_code=404, detail="Memory not found")

        session.delete(memory)
        session.commit()

        return {"success": True, "message": "Memory deleted"}
    except HTTPException:
        raise
    except Exception as e:
        session.rollback()
        raise HTTPException(status_code=400, detail=str(e))
    finally:
        session.close()


@router.put("/{memory_id}/status")
async def update_memory_status(story_id: str, character_id: str, memory_id: str, data: dict):
    """
    更新记忆状态。

    Args:
        story_id: 所属故事 ID
        character_id: 所属角色 ID
        memory_id: 记忆 ID
        data: 状态数据
            - status (str, required): 新状态 (active/faded/forgotten)

    Returns:
        dict: 更新后的记忆信息
    """
    new_status = data.get("status")
    if not new_status or new_status not in ["active", "faded", "forgotten"]:
        raise HTTPException(status_code=400, detail="Invalid status. Must be: active, faded, forgotten")

    session = get_session(story_id)
    try:
        memory = session.query(CharacterMemory).filter(
            CharacterMemory.id == memory_id,
            CharacterMemory.story_id == story_id,
            CharacterMemory.character_id == character_id,
        ).first()

        if not memory:
            raise HTTPException(status_code=404, detail="Memory not found")

        memory.status = new_status
        session.commit()
        session.refresh(memory)

        return _format_memory(memory)
    except HTTPException:
        raise
    except Exception as e:
        session.rollback()
        raise HTTPException(status_code=400, detail=str(e))
    finally:
        session.close()
