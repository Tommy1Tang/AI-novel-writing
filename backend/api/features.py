"""
特征定义管理 API

本模块提供特征定义的 CRUD 操作和批量导入功能。

特征定义采用 EAV（Entity-Attribute-Value）模式，允许用户自定义角色、场景、物品的属性。
定义类型：
- group: 特征分组（如「基础信息」、「外貌」、「能力」）
- feature: 具体特征（如「姓名」、「年龄」、「武功境界」）

数据类型：
- text: 文本
- number: 数字
- boolean: 布尔值
- enum: 枚举（需在 config 中定义选项）
- list: 列表

API 端点：
- GET    /              获取特征定义列表
- POST   /              创建特征定义
- PUT    /{feature_id}  更新特征定义
- DELETE /{feature_id}  删除特征定义
- POST   /import        批量导入特征定义
"""

from fastapi import APIRouter, HTTPException
from typing import List, Optional
import json

from modules.common.database import get_session
from modules.common.models import FeatureDefinition
from modules.common.utils import generate_id

router = APIRouter()


@router.get("/")
async def list_features(story_id: str, definition_type: Optional[str] = None, applies_to: Optional[str] = None):
    """
    获取特征定义列表

    Args:
        story_id: 故事 ID
        definition_type: 可选，按定义类型筛选（group/feature）
        applies_to: 可选，按适用类型筛选（character/location/item）

    Returns:
        特征定义列表，按 sort_order 排序
    """
    session = get_session(story_id)
    try:
        query = session.query(FeatureDefinition).filter(
            FeatureDefinition.story_id == story_id
        )

        if definition_type:
            query = query.filter(FeatureDefinition.definition_type == definition_type)

        if applies_to:
            query = query.filter(FeatureDefinition.applies_to.contains(f'"{applies_to}"'))

        features = query.order_by(FeatureDefinition.sort_order).all()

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


@router.get("/groups/tree")
async def get_feature_groups_tree(story_id: str, applies_to: Optional[str] = None):
    """
    获取特征组树形结构

    Args:
        story_id: 故事 ID
        applies_to: 可选，按适用类型筛选（character/location/item）

    Returns:
        树形结构的特征组列表
    """
    session = get_session(story_id)
    try:
        # 获取所有特征组
        query = session.query(FeatureDefinition).filter(
            FeatureDefinition.story_id == story_id,
            FeatureDefinition.definition_type == "group",
        )

        if applies_to:
            query = query.filter(FeatureDefinition.applies_to.contains(f'"{applies_to}"'))

        groups = query.order_by(FeatureDefinition.sort_order).all()

        # 构建树形结构
        group_list = [
            {
                "id": g.id,
                "name": g.name,
                "description": g.description,
                "applies_to": json.loads(g.applies_to) if g.applies_to else [],
                "parent_id": g.parent_id,
                "sort_order": g.sort_order,
            }
            for g in groups
        ]

        # 构建映射
        group_map = {g["id"]: g for g in group_list}

        # 构建树
        tree = []
        for group in group_list:
            if group["parent_id"] and group["parent_id"] in group_map:
                parent = group_map[group["parent_id"]]
                if "children" not in parent:
                    parent["children"] = []
                parent["children"].append(group)
            else:
                tree.append(group)

        return tree
    finally:
        session.close()


@router.post("/")
async def create_feature(story_id: str, data: dict):
    """
    创建特征定义

    Args:
        story_id: 故事 ID
        data: 特征定义数据，包含：
            - name (str): 特征名称（必填）
            - definition_type (str): group/feature，默认 feature
            - parent_id (str): 父级 ID（用于分组）
            - description (str): 描述
            - applies_to (list): 适用实体类型列表
            - data_type (str): 数据类型
            - config (dict): 额外配置
            - sort_order (int): 排序序号

    Returns:
        创建的特征定义信息
    """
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
    """
    更新特征定义

    Args:
        story_id: 故事 ID
        feature_id: 特征定义 ID
        data: 更新数据

    Returns:
        更新后的特征定义信息
    """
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
    """
    删除特征定义

    Args:
        story_id: 故事 ID
        feature_id: 特征定义 ID

    Returns:
        {"success": true, "message": "Feature deleted"}
    """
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
    """
    批量导入特征定义

    支持 JSON 格式批量导入特征定义。

    Args:
        story_id: 故事 ID
        data: {"feature_definitions": [{...}, ...]}

    Returns:
        {"success": bool, "imported": int, "errors": [...]}
    """
    session = get_session(story_id)
    errors = []
    imported = 0

    try:
        features_data = data.get("feature_definitions", [])

        for i, fd_data in enumerate(features_data):
            try:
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
