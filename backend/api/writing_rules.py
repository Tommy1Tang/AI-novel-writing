"""
写作规则/模板管理 API

本模块提供故事写作规则/模板的 CRUD 操作。
写作模板用于为不同类型的小说添加专属的写作参考。

模板分类：
- action: 打斗描写
- character: 人物描写
- atmosphere: 场景氛围
- plot: 情节设计
- dialogue: 对话技巧
- other: 其他

API 端点说明：
- POST   /                              创建写作模板
- GET    /                              获取故事的所有写作模板
- PUT    /{template_id}                 更新写作模板
- DELETE /{template_id}                 删除写作模板
"""

from fastapi import APIRouter, HTTPException

from modules.common.database import get_session, init_story_db
from modules.common.models import WritingRule
from modules.common.utils import generate_id

router = APIRouter()


def _format_template(t):
    """
    将 WritingRule ORM 对象序列化为字典格式。

    Args:
        t: WritingRule ORM 数据库对象

    Returns:
        dict: 模板信息字典
    """
    return {
        "id": t.id,
        "story_id": t.story_id,
        "category": t.category,
        "name": t.name,
        "description": t.description,
        "content": t.content,
        "is_active": t.is_active,
        "sort_order": t.sort_order,
        "created_at": str(t.created_at) if t.created_at else None,
        "updated_at": str(t.updated_at) if t.updated_at else None,
    }


@router.post("/")
async def create_template(story_id: str, data: dict):
    """
    创建写作模板。

    Args:
        story_id: 所属故事 ID
        data: 模板数据
            - name (str, required): 模板名称
            - category (str, optional): 模板分类，默认 'other'
            - description (str, optional): 模板描述
            - content (str, required): 模板内容
            - sort_order (int, optional): 排序序号，默认 0

    Returns:
        dict: 创建成功的模板信息

    Raises:
        HTTPException 400: 必填字段缺失
    """
    name = data.get("name")
    content = data.get("content")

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
            is_active=True,
            sort_order=data.get("sort_order", 0),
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

    Args:
        story_id: 所属故事 ID

    Returns:
        list[dict]: 模板列表
    """
    # 确保数据库表已创建
    init_story_db(story_id)

    session = get_session(story_id)
    try:
        templates = session.query(WritingRule).filter(
            WritingRule.story_id == story_id
        ).order_by(WritingRule.sort_order).all()

        return [_format_template(t) for t in templates]
    finally:
        session.close()


@router.put("/{template_id}")
async def update_template(story_id: str, template_id: str, data: dict):
    """
    更新写作模板。

    Args:
        story_id: 所属故事 ID
        template_id: 模板 ID
        data: 更新数据

    Returns:
        dict: 更新后的模板信息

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
        if "sort_order" in data:
            template.sort_order = data["sort_order"]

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
    删除写作模板。

    Args:
        story_id: 所属故事 ID
        template_id: 模板 ID

    Returns:
        dict: 删除确认信息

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
