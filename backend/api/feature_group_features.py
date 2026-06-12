"""
特征组-特征关联管理 API

本模块提供特征组和特征之间的多对多关系管理。
支持将特征绑定到多个特征组，实现特征的复用。

API 端点说明：
- GET    /groups/{group_id}/features     获取特征组下的所有特征
- GET    /features/{feature_id}/groups   获取特征所属的所有特征组
- POST   /bind                           绑定特征到特征组（单个）
- POST   /bind-batch                     批量绑定特征到特征组
- DELETE /unbind                         解绑特征和特征组
- PUT    /groups/{group_id}/features     批量更新特征组的特征列表
"""

from fastapi import APIRouter, HTTPException, Body
from typing import List
import json

from modules.common.database import get_session, init_story_db
from modules.common.models import FeatureGroupFeature, FeatureDefinition
from modules.common.utils import generate_id

router = APIRouter()


def _format_binding(binding):
    """
    将 FeatureGroupFeature ORM 对象序列化为字典格式。

    Args:
        binding: FeatureGroupFeature ORM 数据库对象

    Returns:
        dict: 绑定信息字典
    """
    return {
        "id": binding.id,
        "story_id": binding.story_id,
        "group_id": binding.group_id,
        "feature_id": binding.feature_id,
        "sort_order": binding.sort_order,
        "created_at": str(binding.created_at) if binding.created_at else None,
    }


@router.get("/groups/{group_id}/features")
async def get_group_features(story_id: str, group_id: str):
    """
    获取特征组下的所有特征。

    按 sort_order 排序返回特征列表，包含特征的详细信息。

    Args:
        story_id: 所属故事 ID
        group_id: 特征组 ID

    Returns:
        list[dict]: 特征列表，包含特征定义信息
    """
    # 确保数据库表已创建
    init_story_db(story_id)

    session = get_session(story_id)
    try:
        # 查询关联关系
        bindings = session.query(FeatureGroupFeature).filter(
            FeatureGroupFeature.story_id == story_id,
            FeatureGroupFeature.group_id == group_id,
        ).order_by(FeatureGroupFeature.sort_order).all()

        # 获取特征详细信息
        feature_ids = [b.feature_id for b in bindings]
        if not feature_ids:
            return []

        features = session.query(FeatureDefinition).filter(
            FeatureDefinition.id.in_(feature_ids),
            FeatureDefinition.story_id == story_id,
        ).all()

        # 构建特征映射
        feature_map = {f.id: f for f in features}

        # 组装结果
        result = []
        for binding in bindings:
            feature = feature_map.get(binding.feature_id)
            if feature:
                result.append({
                    "binding_id": binding.id,
                    "feature_id": feature.id,
                    "feature_name": feature.name,
                    "feature_description": feature.description,
                    "data_type": feature.data_type,
                    "config": json.loads(feature.config) if feature.config else None,
                    "sort_order": binding.sort_order,
                })

        return result
    finally:
        session.close()


@router.get("/features/{feature_id}/groups")
async def get_feature_groups(story_id: str, feature_id: str):
    """
    获取特征所属的所有特征组。

    Args:
        story_id: 所属故事 ID
        feature_id: 特征 ID

    Returns:
        list[dict]: 特征组列表，包含特征组的详细信息
    """
    # 确保数据库表已创建
    init_story_db(story_id)

    session = get_session(story_id)
    try:
        # 查询关联关系
        bindings = session.query(FeatureGroupFeature).filter(
            FeatureGroupFeature.story_id == story_id,
            FeatureGroupFeature.feature_id == feature_id,
        ).all()

        # 获取特征组详细信息
        group_ids = [b.group_id for b in bindings]
        if not group_ids:
            return []

        groups = session.query(FeatureDefinition).filter(
            FeatureDefinition.id.in_(group_ids),
            FeatureDefinition.story_id == story_id,
        ).all()

        # 构建特征组映射
        group_map = {g.id: g for g in groups}

        # 组装结果
        result = []
        for binding in bindings:
            group = group_map.get(binding.group_id)
            if group:
                result.append({
                    "binding_id": binding.id,
                    "group_id": group.id,
                    "group_name": group.name,
                    "group_description": group.description,
                    "applies_to": group.applies_to,
                    "sort_order": binding.sort_order,
                })

        return result
    finally:
        session.close()


@router.post("/bind")
async def bind_feature_to_group(story_id: str, data: dict = Body(...)):
    """
    绑定特征到特征组。

    Args:
        story_id: 所属故事 ID
        data: 绑定数据
            - group_id (str, required): 特征组 ID
            - feature_id (str, required): 特征 ID
            - sort_order (int, optional): 排序序号，默认 0

    Returns:
        dict: 创建的绑定信息

    Raises:
        HTTPException 400: 必填字段缺失或绑定已存在
    """
    # 确保数据库表已创建
    init_story_db(story_id)

    group_id = data.get("group_id")
    feature_id = data.get("feature_id")

    if not group_id or not feature_id:
        raise HTTPException(status_code=400, detail="group_id and feature_id are required")

    session = get_session(story_id)
    try:
        # 检查是否已存在绑定
        existing = session.query(FeatureGroupFeature).filter(
            FeatureGroupFeature.story_id == story_id,
            FeatureGroupFeature.group_id == group_id,
            FeatureGroupFeature.feature_id == feature_id,
        ).first()

        if existing:
            raise HTTPException(status_code=400, detail="Binding already exists")

        # 创建绑定
        binding = FeatureGroupFeature(
            id=generate_id(),
            story_id=story_id,
            group_id=group_id,
            feature_id=feature_id,
            sort_order=data.get("sort_order", 0),
        )
        session.add(binding)
        session.commit()
        session.refresh(binding)

        return _format_binding(binding)
    except HTTPException:
        raise
    except Exception as e:
        session.rollback()
        raise HTTPException(status_code=400, detail=str(e))
    finally:
        session.close()


@router.post("/bind-batch")
async def bind_features_to_group_batch(story_id: str, data: dict = Body(...)):
    """
    批量绑定特征到特征组。

    Args:
        story_id: 所属故事 ID
        data: 批量绑定数据
            - group_id (str, required): 特征组 ID
            - feature_ids (list[str], required): 特征 ID 列表

    Returns:
        dict: 绑定结果
            - success (bool): 是否全部成功
            - bound (int): 成功绑定数量
            - skipped (int): 跳过数量（已存在）
            - errors (list): 错误列表
    """
    # 确保数据库表已创建
    init_story_db(story_id)

    group_id = data.get("group_id")
    feature_ids = data.get("feature_ids", [])

    if not group_id:
        raise HTTPException(status_code=400, detail="group_id is required")
    if not feature_ids:
        raise HTTPException(status_code=400, detail="feature_ids is required")

    session = get_session(story_id)
    errors = []
    bound = 0
    skipped = 0

    try:
        for feature_id in feature_ids:
            try:
                # 检查是否已存在绑定
                existing = session.query(FeatureGroupFeature).filter(
                    FeatureGroupFeature.story_id == story_id,
                    FeatureGroupFeature.group_id == group_id,
                    FeatureGroupFeature.feature_id == feature_id,
                ).first()

                if existing:
                    skipped += 1
                    continue

                # 创建绑定
                binding = FeatureGroupFeature(
                    id=generate_id(),
                    story_id=story_id,
                    group_id=group_id,
                    feature_id=feature_id,
                    sort_order=0,
                )
                session.add(binding)
                bound += 1
            except Exception as e:
                errors.append({"feature_id": feature_id, "message": str(e)})

        session.commit()

        return {
            "success": len(errors) == 0,
            "bound": bound,
            "skipped": skipped,
            "errors": errors,
        }
    except Exception as e:
        session.rollback()
        raise HTTPException(status_code=400, detail=str(e))
    finally:
        session.close()


@router.delete("/unbind")
async def unbind_feature_from_group(story_id: str, data: dict = Body(...)):
    """
    解绑特征和特征组。

    Args:
        story_id: 所属故事 ID
        data: 解绑数据
            - group_id (str, required): 特征组 ID
            - feature_id (str, required): 特征 ID

    Returns:
        dict: 删除确认信息
    """
    # 确保数据库表已创建
    init_story_db(story_id)

    group_id = data.get("group_id")
    feature_id = data.get("feature_id")

    if not group_id or not feature_id:
        raise HTTPException(status_code=400, detail="group_id and feature_id are required")

    session = get_session(story_id)
    try:
        binding = session.query(FeatureGroupFeature).filter(
            FeatureGroupFeature.story_id == story_id,
            FeatureGroupFeature.group_id == group_id,
            FeatureGroupFeature.feature_id == feature_id,
        ).first()

        if not binding:
            raise HTTPException(status_code=404, detail="Binding not found")

        session.delete(binding)
        session.commit()

        return {"success": True, "message": "Binding deleted"}
    except HTTPException:
        raise
    except Exception as e:
        session.rollback()
        raise HTTPException(status_code=400, detail=str(e))
    finally:
        session.close()


@router.put("/groups/{group_id}/features")
async def update_group_features(story_id: str, group_id: str, data: dict = Body(...)):
    """
    批量更新特征组的特征列表。

    此操作会：
    1. 删除该特征组下所有现有的绑定
    2. 根据新的特征列表重新创建绑定

    Args:
        story_id: 所属故事 ID
        group_id: 特征组 ID
        data: 更新数据
            - feature_ids (list[str]): 特征 ID 列表（按顺序）

    Returns:
        dict: 更新结果
            - success (bool): 是否成功
            - count (int): 新的绑定数量
    """
    # 确保数据库表已创建
    init_story_db(story_id)

    feature_ids = data.get("feature_ids", [])

    session = get_session(story_id)
    try:
        # 删除现有绑定
        session.query(FeatureGroupFeature).filter(
            FeatureGroupFeature.story_id == story_id,
            FeatureGroupFeature.group_id == group_id,
        ).delete()

        # 创建新绑定
        for index, feature_id in enumerate(feature_ids):
            binding = FeatureGroupFeature(
                id=generate_id(),
                story_id=story_id,
                group_id=group_id,
                feature_id=feature_id,
                sort_order=index,
            )
            session.add(binding)

        session.commit()

        return {
            "success": True,
            "count": len(feature_ids),
        }
    except Exception as e:
        session.rollback()
        raise HTTPException(status_code=400, detail=str(e))
    finally:
        session.close()


@router.delete("/groups/{group_id}/features")
async def clear_group_features(story_id: str, group_id: str):
    """
    清空特征组下的所有特征绑定。

    Args:
        story_id: 所属故事 ID
        group_id: 特征组 ID

    Returns:
        dict: 删除确认信息
    """
    # 确保数据库表已创建
    init_story_db(story_id)

    session = get_session(story_id)
    try:
        count = session.query(FeatureGroupFeature).filter(
            FeatureGroupFeature.story_id == story_id,
            FeatureGroupFeature.group_id == group_id,
        ).delete()

        session.commit()

        return {"success": True, "deleted": count}
    except Exception as e:
        session.rollback()
        raise HTTPException(status_code=400, detail=str(e))
    finally:
        session.close()
