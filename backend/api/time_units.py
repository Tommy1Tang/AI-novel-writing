"""
时间单位管理 API

提供时间单位的 CRUD 和批量导入功能。

API 端点：
- POST   /                 创建时间单位
- GET    /                 获取时间单位列表（支持树形结构）
- PUT    /{unit_id}        更新时间单位
- DELETE /{unit_id}        删除时间单位
- POST   /import           批量导入时间单位
"""

import json
from fastapi import APIRouter, HTTPException
from modules.common.database import get_session
from modules.common.models import TimeUnit
from modules.common.utils import generate_id

router = APIRouter()


def _format_unit(unit: TimeUnit) -> dict:
    """格式化时间单位为字典"""
    return {
        "id": unit.id,
        "story_id": unit.story_id,
        "name": unit.name,
        "type": unit.type,
        "parent_id": unit.parent_id,
        "values": json.loads(unit.values) if unit.values else None,
        "conversion_factor": unit.conversion_factor,
        "is_required": unit.is_required,
        "default_value": unit.default_value,
        "order_index": unit.order_index,
    }


@router.post("/")
async def create_time_unit(story_id: str, data: dict):
    """创建时间单位"""
    session = get_session(story_id)
    try:
        unit = TimeUnit(
            id=generate_id(),
            story_id=story_id,
            name=data.get("name"),
            type=data.get("type"),
            description=data.get("description"),
            parent_id=data.get("parent_id"),
            values=json.dumps(data.get("values"), ensure_ascii=False) if data.get("values") else None,
            conversion_factor=data.get("conversion_factor"),
            is_required=data.get("is_required", False),
            default_value=data.get("default_value"),
        )
        session.add(unit)
        session.commit()
        session.refresh(unit)
        return _format_unit(unit)
    except Exception as e:
        session.rollback()
        raise HTTPException(status_code=500, detail=str(e))
    finally:
        session.close()


@router.get("/")
async def list_time_units(story_id: str, tree: bool = False):
    """获取时间单位列表"""
    session = get_session(story_id)
    try:
        units = session.query(TimeUnit).filter(
            TimeUnit.story_id == story_id
        ).order_by(TimeUnit.order_index).all()

        result = [_format_unit(u) for u in units]

        if tree:
            # 构建树形结构
            unit_map = {u["id"]: u for u in result}
            for u in result:
                u["children"] = []
            tree_result = []
            for u in result:
                if u["parent_id"] and u["parent_id"] in unit_map:
                    unit_map[u["parent_id"]]["children"].append(u)
                elif not u["parent_id"]:
                    tree_result.append(u)
            return tree_result

        return result
    finally:
        session.close()


@router.put("/{unit_id}")
async def update_time_unit(story_id: str, unit_id: str, data: dict):
    """更新时间单位"""
    session = get_session(story_id)
    try:
        unit = session.query(TimeUnit).filter(
            TimeUnit.id == unit_id,
            TimeUnit.story_id == story_id
        ).first()
        if not unit:
            raise HTTPException(status_code=404, detail="时间单位不存在")

        for field in ["name", "type", "parent_id", "conversion_factor", "is_required", "default_value", "description"]:
            if field in data:
                setattr(unit, field, data[field])
        if "values" in data:
            unit.values = json.dumps(data["values"], ensure_ascii=False) if data["values"] else None

        session.commit()
        session.refresh(unit)
        return _format_unit(unit)
    except HTTPException:
        raise
    except Exception as e:
        session.rollback()
        raise HTTPException(status_code=500, detail=str(e))
    finally:
        session.close()


@router.delete("/{unit_id}")
async def delete_time_unit(story_id: str, unit_id: str):
    """删除时间单位"""
    session = get_session(story_id)
    try:
        unit = session.query(TimeUnit).filter(
            TimeUnit.id == unit_id,
            TimeUnit.story_id == story_id
        ).first()
        if not unit:
            raise HTTPException(status_code=404, detail="时间单位不存在")

        session.delete(unit)
        session.commit()
        return {"success": True}
    except HTTPException:
        raise
    except Exception as e:
        session.rollback()
        raise HTTPException(status_code=500, detail=str(e))
    finally:
        session.close()


@router.post("/import")
async def import_time_units(story_id: str, data: dict):
    """批量导入时间单位"""
    session = get_session(story_id)
    try:
        time_units = data.get("time_units", [])
        created = []
        # 第一遍：创建所有单位，建立 name→id 映射
        name_to_id = {}
        for unit_data in time_units:
            unit = TimeUnit(
                id=generate_id(),
                story_id=story_id,
                name=unit_data.get("name"),
                type=unit_data.get("type"),
                values=json.dumps(unit_data.get("values"), ensure_ascii=False) if unit_data.get("values") else None,
                conversion_factor=unit_data.get("conversion_factor"),
                is_required=unit_data.get("is_required", False),
            )
            session.add(unit)
            name_to_id[unit_data["name"]] = unit.id
            created.append(unit)

        # 第二遍：设置 parent_id
        for i, unit_data in enumerate(time_units):
            parent_name = unit_data.get("parent_name")
            if parent_name and parent_name in name_to_id:
                created[i].parent_id = name_to_id[parent_name]

        session.commit()
        return {"success": True, "count": len(created)}
    except Exception as e:
        session.rollback()
        raise HTTPException(status_code=500, detail=str(e))
    finally:
        session.close()
