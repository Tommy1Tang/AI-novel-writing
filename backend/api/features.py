# 特征管理 API
from fastapi import APIRouter, HTTPException
from typing import List, Optional
import json

from modules.common.database import get_session
from modules.common.models import FeatureDefinition
from modules.common.utils import generate_id

router = APIRouter()


@router.get("/")
async def list_features(story_id: str):
    """获取特征定义列表"""
    session = get_session(story_id)
    try:
        features = session.query(FeatureDefinition).filter(
            FeatureDefinition.story_id == story_id
        ).order_by(FeatureDefinition.sort_order).all()
        
        return [
            {
                "id": f.id,
                "name": f.name,
                "definition_type": f.definition_type,
                "parent_id": f.parent_id,
                "description": f.description,
                "applies_to": json.loads(f.applies_to) if f.applies_to else [],
                "data_type": f.data_type,
                "config": json.loads(f.config) if f.config else None,
                "sort_order": f.sort_order
            }
            for f in features
        ]
    finally:
        session.close()


@router.post("/")
async def create_feature(story_id: str, data: dict):
    """创建特征定义"""
    session = get_session(story_id)
    try:
        feature = FeatureDefinition(
            id=data.get("id", generate_id()),
            story_id=story_id,
            name=data.get("name"),
            definition_type=data.get("definition_type", "feature"),
            parent_id=data.get("parent_id"),
            description=data.get("description"),
            applies_to=json.dumps(data.get("applies_to", []), ensure_ascii=False),
            data_type=data.get("data_type"),
            config=json.dumps(data.get("config"), ensure_ascii=False) if data.get("config") else None,
            sort_order=data.get("sort_order", 0)
        )
        session.add(feature)
        session.commit()
        session.refresh(feature)
        
        return {
            "id": feature.id,
            "name": feature.name,
            "definition_type": feature.definition_type,
            "parent_id": feature.parent_id,
            "description": feature.description,
            "applies_to": json.loads(feature.applies_to) if feature.applies_to else [],
            "data_type": feature.data_type,
            "config": json.loads(feature.config) if feature.config else None,
            "sort_order": feature.sort_order
        }
    except Exception as e:
        session.rollback()
        raise HTTPException(status_code=400, detail=str(e))
    finally:
        session.close()


@router.put("/{feature_id}")
async def update_feature(story_id: str, feature_id: str, data: dict):
    """更新特征定义"""
    session = get_session(story_id)
    try:
        feature = session.query(FeatureDefinition).filter(
            FeatureDefinition.id == feature_id,
            FeatureDefinition.story_id == story_id
        ).first()
        
        if not feature:
            raise HTTPException(status_code=404, detail="Feature not found")
        
        if "name" in data:
            feature.name = data["name"]
        if "description" in data:
            feature.description = data["description"]
        if "applies_to" in data:
            feature.applies_to = json.dumps(data["applies_to"], ensure_ascii=False)
        if "data_type" in data:
            feature.data_type = data["data_type"]
        if "config" in data:
            feature.config = json.dumps(data["config"], ensure_ascii=False) if data["config"] else None
        if "sort_order" in data:
            feature.sort_order = data["sort_order"]
        
        session.commit()
        session.refresh(feature)
        
        return {
            "id": feature.id,
            "name": feature.name,
            "definition_type": feature.definition_type,
            "parent_id": feature.parent_id,
            "description": feature.description,
            "applies_to": json.loads(feature.applies_to) if feature.applies_to else [],
            "data_type": feature.data_type,
            "config": json.loads(feature.config) if feature.config else None,
            "sort_order": feature.sort_order
        }
    except HTTPException:
        raise
    except Exception as e:
        session.rollback()
        raise HTTPException(status_code=400, detail=str(e))
    finally:
        session.close()


@router.delete("/{feature_id}")
async def delete_feature(story_id: str, feature_id: str):
    """删除特征定义"""
    session = get_session(story_id)
    try:
        feature = session.query(FeatureDefinition).filter(
            FeatureDefinition.id == feature_id,
            FeatureDefinition.story_id == story_id
        ).first()
        
        if not feature:
            raise HTTPException(status_code=404, detail="Feature not found")
        
        session.delete(feature)
        session.commit()
        
        return {"success": True, "message": "Feature deleted"}
    except HTTPException:
        raise
    except Exception as e:
        session.rollback()
        raise HTTPException(status_code=400, detail=str(e))
    finally:
        session.close()


@router.post("/import")
async def import_features(story_id: str, data: dict):
    """批量导入特征定义"""
    session = get_session(story_id)
    errors = []
    imported = 0
    
    try:
        features_data = data.get("feature_definitions", [])
        
        for i, fd_data in enumerate(features_data):
            try:
                # 验证必填字段
                if not fd_data.get("name"):
                    errors.append({"index": i, "message": "name is required"})
                    continue
                
                feature = FeatureDefinition(
                    id=fd_data.get("id", generate_id()),
                    story_id=story_id,
                    name=fd_data.get("name"),
                    definition_type=fd_data.get("definition_type", "feature"),
                    parent_id=fd_data.get("parent_id"),
                    description=fd_data.get("description"),
                    applies_to=json.dumps(fd_data.get("applies_to", []), ensure_ascii=False),
                    data_type=fd_data.get("data_type"),
                    config=json.dumps(fd_data.get("config"), ensure_ascii=False) if fd_data.get("config") else None,
                    sort_order=fd_data.get("sort_order", 0)
                )
                session.add(feature)
                imported += 1
            except Exception as e:
                errors.append({"index": i, "message": str(e)})
        
        session.commit()
        
        return {
            "success": len(errors) == 0,
            "imported": imported,
            "errors": errors
        }
    except Exception as e:
        session.rollback()
        raise HTTPException(status_code=400, detail=str(e))
    finally:
        session.close()
