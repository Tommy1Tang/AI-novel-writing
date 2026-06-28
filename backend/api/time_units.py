"""
时间单位管理 API (Time Unit Management API)

本模块提供时间单位的 CRUD 和批量导入功能。
时间单位是故事时间系统的基础构件，定义了故事世界的时间层级结构。
支持最多 6 级时间单位（如：纪元 → 年 → 季 → 月 → 日 → 时段）。

每个时间单位的属性：
- name: 单位名称（如"年"、"月"、"日"）
- type: 单位类型标识
- parent_id: 父级单位 ID，用于构建层级树
- values: 预定义枚举值（如月份名称列表）
- conversion_factor: 换算基数（如 1 年 = 12 月）
- is_required: 是否必须显示
- default_value: 默认值

API 端点：
- POST   /                  创建时间单位
- GET    /                  获取时间单位列表（支持树形结构）
- PUT    /{unit_id}         更新时间单位
- DELETE /{unit_id}         删除时间单位
- POST   /import            批量导入时间单位

关键设计模式：
- get_session → 查询/操作 → 在 finally 中 close 的会话生命周期
- HTTPException 404 用于资源不存在，500 用于服务器内部错误
- JSON 字段的序列化/反序列化处理
"""

import json
from fastapi import APIRouter, HTTPException
from modules.common.database import get_session
from modules.common.models import TimeUnit
from modules.common.utils import generate_id

router = APIRouter()


def _format_unit(unit: TimeUnit) -> dict:
    """
    将 TimeUnit ORM 对象序列化为前端可用的 JSON 字典。

    values 字段在数据库中存为 JSON 字符串，
    返回时需要反序列化为 Python 对象。

    Args:
        unit: TimeUnit ORM 数据库对象

    Returns:
        dict: 时间单位信息字典
    """
    return {
        "id": unit.id,
        "story_id": unit.story_id,
        "name": unit.name,
        "type": unit.type,
        "parent_id": unit.parent_id,
        # values 是 JSON 字符串，反序列化为列表/字典
        "values": json.loads(unit.values) if unit.values else None,
        "conversion_factor": unit.conversion_factor,
        "is_required": unit.is_required,
        "default_value": unit.default_value,
        "order_index": unit.order_index,
    }


@router.post("/")
async def create_time_unit(story_id: str, data: dict):
    """
    创建新的时间单位。

    时间单位会按 order_index 排序，形成层级结构。
    parent_id 用于指定父级单位，构建树形关系。

    Args:
        story_id: 所属故事 ID（路径参数）
        data: 时间单位数据（请求体 JSON）：
            - name (str): 单位名称（如"年"）
            - type (str): 单位类型
            - parent_id (str, optional): 父级单位 ID
            - values (list, optional): 预定义值列表
            - conversion_factor (int, optional): 换算基数
            - is_required (bool, optional): 是否必须显示
            - default_value (any, optional): 默认值

    Returns:
        dict: 创建成功的时间单位信息

    设计要点：
        - 会话在 try 中获取，finally 中关闭
        - JSON 字段在入库前需 json.dumps 序列化
        - 异常时 rollback 确保事务完整性
    """
    session = get_session(story_id)
    try:
        # 构造 TimeUnit ORM 对象
        unit = TimeUnit(
            id=generate_id(),
            story_id=story_id,
            name=data.get("name"),
            type=data.get("type"),
            description=data.get("description"),
            parent_id=data.get("parent_id"),
            # JSON 字段需要先序列化再存入 SQLite
            values=json.dumps(data.get("values"), ensure_ascii=False) if data.get("values") else None,
            conversion_factor=data.get("conversion_factor"),
            is_required=data.get("is_required", False),
            default_value=data.get("default_value"),
        )
        session.add(unit)       # 将对象加入会话
        session.commit()        # 提交事务到数据库
        session.refresh(unit)   # 刷新以获取数据库生成的值
        return _format_unit(unit)
    except Exception as e:
        session.rollback()      # 异常时回滚事务
        raise HTTPException(status_code=500, detail=str(e))
    finally:
        session.close()         # 确保会话始终被关闭


@router.get("/")
async def list_time_units(story_id: str, tree: bool = False):
    """
    获取故事的时间单位列表。

    支持扁平列表和树形结构两种返回格式。
    树形结构通过 parent_id 递归构建，适用于前端层级选择器。

    Args:
        story_id: 所属故事 ID（路径参数）
        tree: 是否返回树形结构（查询参数），默认 false

    Returns:
        list[dict]: 时间单位列表，如果 tree=True 则返回嵌套树形结构
    """
    session = get_session(story_id)
    try:
        # 查询当前故事的所有时间单位，按 order_index 排序
        units = session.query(TimeUnit).filter(
            TimeUnit.story_id == story_id
        ).order_by(TimeUnit.order_index).all()

        result = [_format_unit(u) for u in units]

        if tree:
            # 构建树形结构：通过 parent_id 建立父子关系
            unit_map = {u["id"]: u for u in result}
            for u in result:
                u["children"] = []
            tree_result = []
            for u in result:
                if u["parent_id"] and u["parent_id"] in unit_map:
                    # 有父节点时，加入父节点的 children 列表
                    unit_map[u["parent_id"]]["children"].append(u)
                elif not u["parent_id"]:
                    # 无父节点时，作为顶层节点
                    tree_result.append(u)
            return tree_result

        return result
    finally:
        session.close()


@router.put("/{unit_id}")
async def update_time_unit(story_id: str, unit_id: str, data: dict):
    """
    更新指定时间单位的信息（部分更新/PATCH 语义）。

    通过循环 data 中的字段名，使用 setattr 动态更新模型属性，
    减少重复的 if-else 代码。

    Args:
        story_id: 所属故事 ID（路径参数）
        unit_id: 目标时间单位 ID（路径参数）
        data: 需要更新的字段字典（请求体 JSON）

    Returns:
        dict: 更新后的时间单位信息

    Raises:
        HTTPException 404: 时间单位不存在
        HTTPException 500: 数据库操作异常

    设计要点：
        - 循环 + setattr 是批量更新字段的常见模式
        - except HTTPException: raise 确保 404 异常直接透传
    """
    session = get_session(story_id)
    try:
        # 步骤 1：查找目标时间单位
        unit = session.query(TimeUnit).filter(
            TimeUnit.id == unit_id,
            TimeUnit.story_id == story_id
        ).first()
        if not unit:
            raise HTTPException(status_code=404, detail="时间单位不存在")

        # 步骤 2：使用循环 + setattr 动态更新普通字段
        for field in ["name", "type", "parent_id", "conversion_factor", "is_required", "default_value", "description"]:
            if field in data:
                setattr(unit, field, data[field])
        # JSON 字段需要特殊处理（先序列化）
        if "values" in data:
            unit.values = json.dumps(data["values"], ensure_ascii=False) if data["values"] else None

        session.commit()
        session.refresh(unit)
        return _format_unit(unit)
    except HTTPException:
        raise  # HTTPException 直接透传，不做 rollback
    except Exception as e:
        session.rollback()
        raise HTTPException(status_code=500, detail=str(e))
    finally:
        session.close()


@router.delete("/{unit_id}")
async def delete_time_unit(story_id: str, unit_id: str):
    """
    从数据库中物理删除指定的时间单位。

    注意：此操作不可逆。如果删除的是父级单位，
    子单位的 parent_id 不会自动更新，需手动处理。

    Args:
        story_id: 所属故事 ID（路径参数）
        unit_id: 目标时间单位 ID（路径参数）

    Returns:
        dict: 删除确认信息 {"success": True}

    Raises:
        HTTPException 404: 时间单位不存在
    """
    session = get_session(story_id)
    try:
        # 查询并校验
        unit = session.query(TimeUnit).filter(
            TimeUnit.id == unit_id,
            TimeUnit.story_id == story_id
        ).first()
        if not unit:
            raise HTTPException(status_code=404, detail="时间单位不存在")

        # Before deleting, set child units' parent_id to None
        session.query(TimeUnit).filter(
            TimeUnit.parent_id == unit_id,
            TimeUnit.story_id == story_id
        ).update({"parent_id": None})

        session.delete(unit)  # 物理删除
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
    """
    批量导入时间单位。

    两遍遍历策略：
    1. 第一遍：创建所有单位记录，建立 name→id 映射
    2. 第二遍：根据 parent_name 设置 parent_id 引用

    这种两遍遍历解决了批量导入时的循环依赖问题。

    Args:
        story_id: 所属故事 ID（路径参数）
        data: 导入数据，格式：
            {
                "time_units": [
                    {"name": "年", "type": "year", "conversion_factor": 12},
                    {"name": "月", "type": "month", "parent_name": "年", "values": ["一月","二月"...]}
                ]
            }

    Returns:
        dict: {"success": True, "count": int}
    """
    session = get_session(story_id)
    try:
        time_units = data.get("time_units", [])
        created = []
        # 第一遍：创建所有单位，建立 name→id 映射
        # 这样后续设置 parent_id 时就可以通过 name 查找 ID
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

        # 第二遍：通过 parent_name 设置 parent_id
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
