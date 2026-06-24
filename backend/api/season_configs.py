"""
季节配置 API

提供季节配置的 CRUD 操作。

API 端点：
- POST   /                 创建季节配置
- GET    /                 获取季节配置列表
- PUT    /{config_id}      更新季节配置
- DELETE /{config_id}      删除季节配置
"""

import json
from fastapi import APIRouter, HTTPException
from modules.common.database import get_session
from modules.common.models import SeasonConfig
from modules.common.utils import generate_id

router = APIRouter()


def _format_config(sc: SeasonConfig) -> dict:
    return {
        "id": sc.id,
        "story_id": sc.story_id,
        "season": sc.season,
        "order_index": sc.order_index,
        "weather": json.loads(sc.weather) if sc.weather else [],
        "festivals": json.loads(sc.festivals) if sc.festivals else [],
        "descriptions": json.loads(sc.descriptions) if sc.descriptions else [],
    }


@router.post("/")
async def create_season_config(story_id: str, data: dict):
    """创建季节配置"""
    session = get_session(story_id)
    try:
        sc = SeasonConfig(
            id=generate_id(),
            story_id=story_id,
            season=data.get("season"),
            order_index=data.get("order_index", 0),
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
    """获取季节配置列表"""
    session = get_session(story_id)
    try:
        configs = session.query(SeasonConfig).filter(
            SeasonConfig.story_id == story_id
        ).order_by(SeasonConfig.order_index).all()
        return [_format_config(sc) for sc in configs]
    finally:
        session.close()


@router.put("/{config_id}")
async def update_season_config(story_id: str, config_id: str, data: dict):
    """更新季节配置"""
    session = get_session(story_id)
    try:
        sc = session.query(SeasonConfig).filter(
            SeasonConfig.id == config_id,
            SeasonConfig.story_id == story_id
        ).first()
        if not sc:
            raise HTTPException(status_code=404, detail="季节配置不存在")

        for field in ["season", "order_index"]:
            if field in data:
                setattr(sc, field, data[field])
        for field in ["weather", "festivals", "descriptions"]:
            if field in data:
                setattr(sc, field, json.dumps(data[field], ensure_ascii=False))

        session.commit()
        session.refresh(sc)
        return _format_config(sc)
    except HTTPException: raise
    except Exception as e:
        session.rollback()
        raise HTTPException(status_code=500, detail=str(e))
    finally:
        session.close()


@router.delete("/{config_id}")
async def delete_season_config(story_id: str, config_id: str):
    """删除季节配置"""
    session = get_session(story_id)
    try:
        sc = session.query(SeasonConfig).filter(
            SeasonConfig.id == config_id,
            SeasonConfig.story_id == story_id
        ).first()
        if not sc:
            raise HTTPException(status_code=404, detail="季节配置不存在")
        session.delete(sc)
        session.commit()
        return {"success": True}
    except HTTPException: raise
    except Exception as e:
        session.rollback()
        raise HTTPException(status_code=500, detail=str(e))
    finally:
        session.close()
