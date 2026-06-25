"""
季节配置 API (Season Configuration API)

本模块提供季节配置的 CRUD 操作。
季节配置用于定义故事世界中每个季节的天气、节日和环境描写参考，
增强故事的时间沉浸感。

每个季节配置包含：
- weather: 该季节的天气模式列表（如"晴"、"雨"、"雪"）
- festivals: 该季节的节日列表（名称、日期、习俗、氛围描述）
- descriptions: 环境描写参考文本，供 LLM 生成章节时使用

API 端点：
- POST   /                创建季节配置
- GET    /                获取季节配置列表
- PUT    /{config_id}     更新季节配置
- DELETE /{config_id}     删除季节配置

关键设计模式：
- get_session → 操作 → finally close 的会话生命周期
- JSON 字段的序列化/反序列化（weather/festivals/descriptions 均为 JSON 数组）
- 循环 + setattr 批量更新字段的通用模式
- except HTTPException: raise 确保特定异常直接透传
"""

import json
from fastapi import APIRouter, HTTPException
from modules.common.database import get_session
from modules.common.models import SeasonConfig
from modules.common.utils import generate_id

router = APIRouter()


def _format_config(sc: SeasonConfig) -> dict:
    """
    将 SeasonConfig ORM 对象序列化为前端可用的 JSON 字典。

    三个 JSON 字段（weather、festivals、descriptions）在数据库中
    存为 JSON 字符串，返回时需要反序列化为 Python 列表。

    Args:
        sc: SeasonConfig ORM 数据库对象

    Returns:
        dict: 季节配置信息字典
    """
    return {
        "id": sc.id,
        "story_id": sc.story_id,
        "season": sc.season,
        "order_index": sc.order_index,
        # 以下三个字段在库中为 JSON 字符串，反序列化为列表
        "weather": json.loads(sc.weather) if sc.weather else [],
        "festivals": json.loads(sc.festivals) if sc.festivals else [],
        "descriptions": json.loads(sc.descriptions) if sc.descriptions else [],
    }


@router.post("/")
async def create_season_config(story_id: str, data: dict):
    """
    创建新的季节配置。

    Args:
        story_id: 所属故事 ID（路径参数）
        data: 季节配置数据（请求体 JSON）：
            - season (str): 季节名称（如"春"、"夏"）
            - order_index (int, optional): 排序序号，默认 0
            - weather (list, optional): 天气模式列表
            - festivals (list, optional): 节日列表
            - descriptions (list, optional): 描写参考文本列表

    Returns:
        dict: 创建成功的季节配置信息
    """
    session = get_session(story_id)
    try:
        # 构造 SeasonConfig ORM 对象，JSON 字段需先序列化
        sc = SeasonConfig(
            id=generate_id(),
            story_id=story_id,
            season=data.get("season"),
            order_index=data.get("order_index", 0),
            # JSON 数组字段：Python list → JSON string
            weather=json.dumps(data.get("weather", []), ensure_ascii=False),
            festivals=json.dumps(data.get("festivals", []), ensure_ascii=False),
            descriptions=json.dumps(data.get("descriptions", []), ensure_ascii=False),
        )
        session.add(sc)
        session.commit()
        session.refresh(sc)
        return _format_config(sc)
    except Exception as e:
        session.rollback()
        raise HTTPException(status_code=500, detail=str(e))
    finally:
        session.close()


@router.get("/")
async def list_season_configs(story_id: str):
    """
    获取故事的所有季节配置。

    配置按 order_index 排序，通常春、夏、秋、冬依次排列。
    每个配置包含天气模式、节日列表和环境描写参考。

    Args:
        story_id: 所属故事 ID（路径参数）

    Returns:
        list[dict]: 季节配置列表
    """
    session = get_session(story_id)
    try:
        # 查询当前故事的所有季节配置，按排序序号排列
        configs = session.query(SeasonConfig).filter(
            SeasonConfig.story_id == story_id
        ).order_by(SeasonConfig.order_index).all()
        return [_format_config(sc) for sc in configs]
    finally:
        session.close()


@router.put("/{config_id}")
async def update_season_config(story_id: str, config_id: str, data: dict):
    """
    更新季节配置（部分更新/PATCH 语义）。

    使用循环 + setattr 批量更新字段，区分普通字段和 JSON 字段。
    JSON 字段需要先序列化再存入数据库。

    Args:
        story_id: 所属故事 ID（路径参数）
        config_id: 目标配置 ID（路径参数）
        data: 需要更新的字段字典（请求体 JSON）

    Returns:
        dict: 更新后的季节配置信息

    Raises:
        HTTPException 404: 配置不存在
        HTTPException 500: 数据库操作异常
    """
    session = get_session(story_id)
    try:
        # 步骤 1：查找目标配置
        sc = session.query(SeasonConfig).filter(
            SeasonConfig.id == config_id,
            SeasonConfig.story_id == story_id
        ).first()
        if not sc:
            raise HTTPException(status_code=404, detail="季节配置不存在")

        # 步骤 2：批量更新普通字符串/数字字段
        for field in ["season", "order_index"]:
            if field in data:
                setattr(sc, field, data[field])
        # 步骤 3：批量更新 JSON 字段（需先序列化）
        for field in ["weather", "festivals", "descriptions"]:
            if field in data:
                setattr(sc, field, json.dumps(data[field], ensure_ascii=False))

        session.commit()
        session.refresh(sc)
        return _format_config(sc)
    except HTTPException:
        raise  # HTTPException 直接透传
    except Exception as e:
        session.rollback()
        raise HTTPException(status_code=500, detail=str(e))
    finally:
        session.close()


@router.delete("/{config_id}")
async def delete_season_config(story_id: str, config_id: str):
    """
    从数据库中物理删除指定的季节配置。

    注意：此操作不可逆。删除后需重新创建配置。

    Args:
        story_id: 所属故事 ID（路径参数）
        config_id: 目标配置 ID（路径参数）

    Returns:
        dict: 删除确认信息 {"success": True}

    Raises:
        HTTPException 404: 配置不存在
    """
    session = get_session(story_id)
    try:
        # 查询并校验
        sc = session.query(SeasonConfig).filter(
            SeasonConfig.id == config_id,
            SeasonConfig.story_id == story_id
        ).first()
        if not sc:
            raise HTTPException(status_code=404, detail="季节配置不存在")

        session.delete(sc)  # 物理删除
        session.commit()
        return {"success": True}
    except HTTPException:
        raise
    except Exception as e:
        session.rollback()
        raise HTTPException(status_code=500, detail=str(e))
    finally:
        session.close()
