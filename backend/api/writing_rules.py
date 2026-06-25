"""
写作规则/模板管理 API (Writing Rule/Template Management API)

本模块提供故事写作规则/模板的 CRUD 操作。
写作模板用于指导 LLM 生成符合特定风格的章节内容，
作者可以自定义各类写作参考，让 AI 生成的文字更贴合故事风格。

模板分类：
- action:      打斗/动作描写（如战斗场面、追逐戏）
- character:   人物描写（如外貌、性格、神态刻画）
- atmosphere:  场景氛围（如环境烘托、气氛渲染）
- plot:        情节设计（如悬念设置、转折技巧）
- dialogue:    对话技巧（如语言风格、对话节奏）
- world:       世界观构建（如设定展现、背景渗透）
- other:       其他分类

API 端点说明：
- POST   /                              创建写作模板
- GET    /                              获取故事的所有写作模板
- PUT    /{template_id}                 更新写作模板
- DELETE /{template_id}                 删除写作模板

关键设计模式：
- get_session → 操作 → finally close 的会话生命周期
- init_story_db 确保表已创建（用于首次访问时的表初始化）
- 前置参数校验：在数据库操作前校验 name 和 content 必填
- entity not found → HTTPException 404 的标准错误处理
"""

from fastapi import APIRouter, HTTPException

from modules.common.database import get_session, init_story_db
from modules.common.models import WritingRule
from modules.common.utils import generate_id

router = APIRouter()


def _format_template(t):
    """
    将 WritingRule ORM 对象序列化为前端可用的 JSON 字典。

    Args:
        t: WritingRule ORM 数据库对象

    Returns:
        dict: 模板信息字典，包含：
            - id/story_id: 主键和外键
            - category: 模板分类
            - name: 模板名称
            - description: 模板描述
            - content: 模板正文内容
            - is_active: 是否启用
            - created_at/updated_at: 时间戳
    """
    return {
        "id": t.id,
        "story_id": t.story_id,
        "category": t.category,
        "name": t.name,
        "description": t.description,
        "content": t.content,
        "is_active": t.is_active,
        "created_at": str(t.created_at) if t.created_at else None,
        "updated_at": str(t.updated_at) if t.updated_at else None,
    }


@router.post("/")
async def create_template(story_id: str, data: dict):
    """
    创建新的写作模板。

    模板创建时默认启用（is_active=True）。
    name 和 content 均为必填字段。

    Args:
        story_id: 所属故事 ID（路径参数）
        data: 模板数据（请求体 JSON）：
            - name (str, required): 模板名称（必填）
            - content (str, required): 模板内容（必填）
            - category (str, optional): 模板分类，默认 'other'
            - description (str, optional): 模板描述说明
            - is_active (bool, optional): 是否启用，默认 True

    Returns:
        dict: 创建成功的模板信息

    Raises:
        HTTPException 400: name 或 content 为空时抛出

    设计要点：
        - 前置校验：先验证必填字段再操作数据库
        - 无需 JSON 序列化，所有字段均为普通字符串
    """
    name = data.get("name")
    content = data.get("content")

    # 前置参数校验
    if not name:
        raise HTTPException(status_code=400, detail="name is required")
    if not content:
        raise HTTPException(status_code=400, detail="content is required")

    session = get_session(story_id)
    try:
        template = WritingRule(
            id=generate_id(),
            story_id=story_id,
            category=data.get("category", "other"),
            name=name,
            description=data.get("description"),
            content=content,
            is_active=True,  # 新模板默认启用
        )
        session.add(template)
        session.commit()
        session.refresh(template)

        return _format_template(template)
    except Exception as e:
        session.rollback()
        raise HTTPException(status_code=400, detail=str(e))
    finally:
        session.close()


@router.get("/")
async def list_templates(story_id: str):
    """
    获取故事的所有写作模板。

    返回当前故事中定义的所有写作规则/模板，
    供 LLM 在生成章节时参考使用。

    Args:
        story_id: 所属故事 ID（路径参数）

    Returns:
        list[dict]: 模板列表
    """
    # 确保数据库表已创建（首次访问时自动建表）
    init_story_db(story_id)

    session = get_session(story_id)
    try:
        templates = session.query(WritingRule).filter(
            WritingRule.story_id == story_id
        ).all()

        return [_format_template(t) for t in templates]
    finally:
        session.close()


@router.put("/{template_id}")
async def update_template(story_id: str, template_id: str, data: dict):
    """
    更新写作模板（部分更新/PATCH 语义）。

    支持更新 name、category、description、content、is_active 字段。

    Args:
        story_id: 所属故事 ID（路径参数）
        template_id: 模板 ID（路径参数）
        data: 更新数据（请求体 JSON）

    Returns:
        dict: 更新后的模板信息

    Raises:
        HTTPException 404: 模板不存在
        HTTPException 400: 数据库写入异常
    """
    session = get_session(story_id)
    try:
        # 步骤 1：查找目标模板
        template = session.query(WritingRule).filter(
            WritingRule.id == template_id,
            WritingRule.story_id == story_id,
        ).first()

        if not template:
            raise HTTPException(status_code=404, detail="Template not found")

        # 步骤 2：部分更新
        if "name" in data:
            template.name = data["name"]
        if "category" in data:
            template.category = data["category"]
        if "description" in data:
            template.description = data["description"]
        if "content" in data:
            template.content = data["content"]
        if "is_active" in data:
            template.is_active = data["is_active"]

        session.commit()
        session.refresh(template)

        return _format_template(template)
    except HTTPException:
        raise
    except Exception as e:
        session.rollback()
        raise HTTPException(status_code=400, detail=str(e))
    finally:
        session.close()


@router.delete("/{template_id}")
async def delete_template(story_id: str, template_id: str):
    """
    从数据库中物理删除指定的写作模板。

    注意：此操作不可逆。如果正在被 LLM 引用，
    删除后 LLM 将无法参考该写作规则。

    Args:
        story_id: 所属故事 ID（路径参数）
        template_id: 模板 ID（路径参数）

    Returns:
        dict: 删除确认信息 {"success": True, "message": "Template deleted"}

    Raises:
        HTTPException 404: 模板不存在
    """
    session = get_session(story_id)
    try:
        template = session.query(WritingRule).filter(
            WritingRule.id == template_id,
            WritingRule.story_id == story_id,
        ).first()

        if not template:
            raise HTTPException(status_code=404, detail="Template not found")

        session.delete(template)
        session.commit()

        return {"success": True, "message": "Template deleted"}
    except HTTPException:
        raise
    except Exception as e:
        session.rollback()
        raise HTTPException(status_code=400, detail=str(e))
    finally:
        session.close()
