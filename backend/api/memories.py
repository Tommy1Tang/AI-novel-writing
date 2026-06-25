"""
角色记忆管理 API (Character Memory Management API)

本模块提供角色记忆的 CRUD 操作和状态管理功能。
记忆用于记录角色经历的重要事件，在 AI 故事生成中保持角色一致性。
LLM 通过 search_memories 工具语义检索相关记忆，确保角色行为不偏离设定。

记忆状态流转：
- active:    活跃记忆，优先检索（新记忆默认状态）
- faded:     淡忘记忆，低优先级，仅在需要时检索
- forgotten: 已遗忘，不再参与上下文构建

记忆的 importance（重要性 1-10）影响检索优先级：
- 高重要性记忆（8-10）：核心情节记忆，始终优先检索
- 中重要性记忆（4-7）：一般经历，常规检索
- 低重要性记忆（1-3）：日常细节，低优先级

API 端点说明：
- POST   /                              创建角色记忆
- GET    /                              获取角色的所有记忆
- PUT    /{memory_id}                   更新记忆
- DELETE /{memory_id}                   删除记忆
- PUT    /{memory_id}/status            更新记忆状态

关键设计模式：
- get_session → 查询/操作 → finally close 的会话生命周期
- entity not found → HTTPException 404 的标准错误处理
- JSON 字段的序列化（tags 字段存储为 JSON 字符串）
- 参数校验前置：在数据库操作前校验必填字段
"""

from fastapi import APIRouter, HTTPException
from typing import Optional

from modules.common.database import get_session
from modules.common.models import CharacterMemory
from modules.common.utils import generate_id

router = APIRouter()


def _format_memory(m):
    """
    将 CharacterMemory ORM 对象序列化为前端可用的 JSON 字典。

    tags 字段在数据库中存为 JSON 字符串，需反序列化为 Python 列表。
    使用 try/except 处理可能的 JSON 解析异常，确保兼容性。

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

    记忆创建时默认状态为 active（活跃），
    content 字段为必填项，importance 默认值为 5（中等重要性）。

    Args:
        story_id: 所属故事 ID（路径参数）
        character_id: 所属角色 ID（路径参数）
        data: 记忆数据（请求体 JSON）：
            - content (str, required): 记忆内容（必填）
            - tags (list[str], optional): 标签列表，用于分类检索
            - importance (int, optional): 重要性 1-10，默认 5
            - created_chapter (int, optional): 产生该记忆的章节号

    Returns:
        dict: 创建成功的记忆信息

    Raises:
        HTTPException 400: content 为空时抛出
    """
    content = data.get("content")
    if not content:
        raise HTTPException(status_code=400, detail="content is required")

    import json
    session = get_session(story_id)
    try:
        # 构造 CharacterMemory ORM 对象
        memory = CharacterMemory(
            id=generate_id(),
            story_id=story_id,
            character_id=character_id,
            content=content,
            tags=json.dumps(data.get("tags", [])) if data.get("tags") else None,
            importance=data.get("importance", 5),  # 默认中等重要性
            status="active",  # 新记忆默认活跃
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
    获取指定角色的所有记忆列表。

    支持按记忆状态（active/faded/forgotten）筛选。
    结果按重要性降序排列，最重要的记忆排在最前面。

    Args:
        story_id: 所属故事 ID（路径参数）
        character_id: 所属角色 ID（路径参数）
        status: 可选，按状态过滤（查询参数）

    Returns:
        list[dict]: 记忆列表，按重要性降序排列
    """
    session = get_session(story_id)
    try:
        # 构建基础查询：按角色筛选
        query = session.query(CharacterMemory).filter(
            CharacterMemory.story_id == story_id,
            CharacterMemory.character_id == character_id,
        )

        # 可选的状态过滤
        if status:
            query = query.filter(CharacterMemory.status == status)

        # 按重要性降序排列（高重要性优先）
        memories = query.order_by(CharacterMemory.importance.desc()).all()

        return [_format_memory(m) for m in memories]
    finally:
        session.close()


@router.put("/{memory_id}")
async def update_memory(story_id: str, character_id: str, memory_id: str, data: dict):
    """
    更新记忆的字段内容（部分更新/PATCH 语义）。

    使用三个联合条件（memory_id + story_id + character_id）精确查询，
    确保只能操作指定角色在指定故事中的记忆。

    Args:
        story_id: 所属故事 ID（路径参数）
        character_id: 所属角色 ID（路径参数）
        memory_id: 记忆 ID（路径参数）
        data: 更新数据（请求体 JSON）：
            - content (str, optional): 记忆内容
            - tags (list[str], optional): 标签列表
            - importance (int, optional): 重要性 1-10

    Returns:
        dict: 更新后的记忆信息

    Raises:
        HTTPException 404: 记忆不存在
    """
    import json
    session = get_session(story_id)
    try:
        # 步骤 1：联合查询，精确锁定目标记忆
        memory = session.query(CharacterMemory).filter(
            CharacterMemory.id == memory_id,
            CharacterMemory.story_id == story_id,
            CharacterMemory.character_id == character_id,
        ).first()

        if not memory:
            raise HTTPException(status_code=404, detail="Memory not found")

        # 步骤 2：部分更新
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
    从数据库中物理删除指定的角色记忆。

    注意：此操作不可逆。记忆删除后，角色的相关经历将无法被 LLM 检索。
    如需隐藏记忆，建议使用 status 切换到 forgotten。

    Args:
        story_id: 所属故事 ID（路径参数）
        character_id: 所属角色 ID（路径参数）
        memory_id: 记忆 ID（路径参数）

    Returns:
        dict: 删除确认信息 {"success": True, "message": "Memory deleted"}

    Raises:
        HTTPException 404: 记忆不存在
    """
    session = get_session(story_id)
    try:
        # 联合查询，精确锁定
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
    更新记忆的生命周期状态。

    状态值必须在 [active, faded, forgotten] 三个允许值中。
    与事件/任务状态机不同，记忆状态可以双向切换（如 forgotten → active）。

    Args:
        story_id: 所属故事 ID（路径参数）
        character_id: 所属角色 ID（路径参数）
        memory_id: 记忆 ID（路径参数）
        data: 状态更新请求体：
            - status (str, required): 新状态，可选值: active/faded/forgotten

    Returns:
        dict: 状态更新后的记忆信息

    Raises:
        HTTPException 400: 状态值无效
        HTTPException 404: 记忆不存在
    """
    new_status = data.get("status")
    # 前置参数校验：验证状态值是否合法
    if not new_status or new_status not in ["active", "faded", "forgotten"]:
        raise HTTPException(status_code=400, detail="Invalid status. Must be: active, faded, forgotten")

    session = get_session(story_id)
    try:
        # 查询目标记忆
        memory = session.query(CharacterMemory).filter(
            CharacterMemory.id == memory_id,
            CharacterMemory.story_id == story_id,
            CharacterMemory.character_id == character_id,
        ).first()

        if not memory:
            raise HTTPException(status_code=404, detail="Memory not found")

        # 更新状态并持久化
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
