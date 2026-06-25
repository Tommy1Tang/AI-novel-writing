"""
特征组-特征关联管理 API (Feature Group-Feature Binding API)

本模块提供特征组和特征之间的多对多关系管理。
支持将一个特征绑定到多个特征组，实现特征的复用。
例如，「姓名」特征可以同时属于「基础信息」和「身份标识」两个特征组。

关联表结构（FeatureGroupFeature）：
- group_id:    特征组 ID（FeatureDefinition.definition_type=group）
- feature_id:  特征 ID（FeatureDefinition.definition_type=feature）
- sort_order:  特征在组内的排序序号

API 端点说明：
- GET    /groups/{group_id}/features      获取特征组下的所有特征
- GET    /features/{feature_id}/groups    获取特征所属的所有特征组
- POST   /bind                            绑定特征到特征组（单个）
- POST   /bind-batch                      批量绑定特征到特征组
- DELETE /unbind                          解绑特征和特征组
- PUT    /groups/{group_id}/features      批量更新特征组的特征列表（全量替换）
- DELETE /groups/{group_id}/features      清空特征组下的特征绑定

关键设计模式：
- init_story_db：确保数据库表已创建（首次访问时自动建表）
- 批量操作支持部分成功（bound/skipped/errors 三个指标）
- 全量替换：删除所有旧绑定 → 创建新绑定（原子操作）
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
    将 FeatureGroupFeature ORM 对象序列化为前端可用的 JSON 字典。

    Args:
        binding: FeatureGroupFeature ORM 数据库对象

    Returns:
        dict: 绑定信息字典，包含 id、group_id、feature_id、sort_order 等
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
    获取指定特征组下的所有特征。

    通过 FeatureGroupFeature 关联表查询 group_id 的所有绑定，
    然后通过 feature_id 关联 FeatureDefinition 获取特征的详细信息。
    结果按 sort_order 排序。

    Args:
        story_id: 所属故事 ID（路径参数）
        group_id: 特征组 ID（路径参数）

    Returns:
        list[dict]: 特征列表，每个元素包含：
            - binding_id: 绑定关系 ID
            - feature_id / feature_name / feature_description: 特征定义
            - data_type: 数据类型
            - config: 特征配置
            - sort_order: 排序序号
    """
    # 确保目标故事数据库中的关联表已创建
    init_story_db(story_id)

    session = get_session(story_id)
    try:
        # 步骤 1：查询该特征组下的所有绑定记录
        bindings = session.query(FeatureGroupFeature).filter(
            FeatureGroupFeature.story_id == story_id,
            FeatureGroupFeature.group_id == group_id,
        ).order_by(FeatureGroupFeature.sort_order).all()

        # 步骤 2：提取 feature_id 列表，批量查询特征定义
        feature_ids = [b.feature_id for b in bindings]
        if not feature_ids:
            return []

        features = session.query(FeatureDefinition).filter(
            FeatureDefinition.id.in_(feature_ids),
            FeatureDefinition.story_id == story_id,
        ).all()

        # 步骤 3：构建特征 ID→对象 映射（避免 N+1 查询）
        feature_map = {f.id: f for f in features}

        # 步骤 4：组装结果——绑定信息 + 特征详细信息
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
    获取指定特征所属的所有特征组。

    与 get_group_features 相反方向的查询，
    通过 feature_id 查找该特征被绑定到了哪些特征组。

    Args:
        story_id: 所属故事 ID（路径参数）
        feature_id: 特征 ID（路径参数）

    Returns:
        list[dict]: 特征组列表，每个元素包含：
            - binding_id: 绑定关系 ID
            - group_id / group_name / group_description: 特征组信息
            - applies_to: 适用实体类型
            - sort_order: 排序序号
    """
    init_story_db(story_id)

    session = get_session(story_id)
    try:
        # 查询该特征的所有绑定记录
        bindings = session.query(FeatureGroupFeature).filter(
            FeatureGroupFeature.story_id == story_id,
            FeatureGroupFeature.feature_id == feature_id,
        ).all()

        # 批量查询特征组定义
        group_ids = [b.group_id for b in bindings]
        if not group_ids:
            return []

        groups = session.query(FeatureDefinition).filter(
            FeatureDefinition.id.in_(group_ids),
            FeatureDefinition.story_id == story_id,
        ).all()

        # 构建映射并组装结果
        group_map = {g.id: g for g in groups}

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
    将单个特征绑定到特征组。

    创建 FeatureGroupFeature 关联记录。
    同一个 (group_id, feature_id) 组合不能重复绑定。

    Args:
        story_id: 所属故事 ID（路径参数）
        data: 绑定数据（请求体 JSON）：
            - group_id (str, required): 特征组 ID（必填）
            - feature_id (str, required): 特征 ID（必填）
            - sort_order (int, optional): 组内排序序号，默认 0

    Returns:
        dict: 创建的绑定信息

    Raises:
        HTTPException 400: group_id/feature_id 缺失或绑定已存在
    """
    init_story_db(story_id)

    # 前置参数校验
    group_id = data.get("group_id")
    feature_id = data.get("feature_id")
    if not group_id or not feature_id:
        raise HTTPException(status_code=400, detail="group_id and feature_id are required")

    session = get_session(story_id)
    try:
        # 检查是否已存在绑定（防止重复创建）
        existing = session.query(FeatureGroupFeature).filter(
            FeatureGroupFeature.story_id == story_id,
            FeatureGroupFeature.group_id == group_id,
            FeatureGroupFeature.feature_id == feature_id,
        ).first()

        if existing:
            raise HTTPException(status_code=400, detail="Binding already exists")

        # 创建新的绑定记录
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
    批量将多个特征绑定到同一个特征组。

    对于每个 feature_id：
    - 如果绑定已存在，跳过（skipped +1）
    - 如果绑定不存在，创建（bound +1）
    - 如果创建异常，记录错误（errors +1）

    Args:
        story_id: 所属故事 ID（路径参数）
        data: 批量绑定数据（请求体 JSON）：
            - group_id (str, required): 特征组 ID
            - feature_ids (list[str], required): 特征 ID 列表

    Returns:
        dict: 绑定结果：
            - success (bool): 是否全部成功（errors 为空）
            - bound (int): 成功绑定的数量
            - skipped (int): 跳过的数量（已存在）
            - errors (list): 错误列表
    """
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
                # 检查是否已存在
                existing = session.query(FeatureGroupFeature).filter(
                    FeatureGroupFeature.story_id == story_id,
                    FeatureGroupFeature.group_id == group_id,
                    FeatureGroupFeature.feature_id == feature_id,
                ).first()

                if existing:
                    skipped += 1
                    continue

                # 创建新绑定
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

    删除指定的 FeatureGroupFeature 关联记录。
    此操作不会删除特征定义本身，仅删除关联关系。

    Args:
        story_id: 所属故事 ID（路径参数）
        data: 解绑数据（请求体 JSON）：
            - group_id (str, required): 特征组 ID
            - feature_id (str, required): 特征 ID

    Returns:
        dict: 删除确认信息 {"success": True, "message": "Binding deleted"}

    Raises:
        HTTPException 400: group_id/feature_id 缺失
        HTTPException 404: 绑定记录不存在
    """
    init_story_db(story_id)

    group_id = data.get("group_id")
    feature_id = data.get("feature_id")

    if not group_id or not feature_id:
        raise HTTPException(status_code=400, detail="group_id and feature_id are required")

    session = get_session(story_id)
    try:
        # 查找绑定记录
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
    全量替换特征组的特征列表。

    操作步骤（原子操作）：
    1. 删除该特征组下所有现有的绑定
    2. 根据新的 feature_ids 列表重新创建绑定
    3. sort_order 按 feature_ids 列表的索引顺序设置

    Args:
        story_id: 所属故事 ID（路径参数）
        group_id: 特征组 ID（路径参数）
        data: 更新数据（请求体 JSON）：
            - feature_ids (list[str]): 新的特征 ID 列表（按顺序）

    Returns:
        dict: 更新结果：
            - success (bool): 是否成功
            - count (int): 新的绑定数量
    """
    init_story_db(story_id)

    feature_ids = data.get("feature_ids", [])

    session = get_session(story_id)
    try:
        # 步骤 1：删除该特征组下所有现有绑定
        session.query(FeatureGroupFeature).filter(
            FeatureGroupFeature.story_id == story_id,
            FeatureGroupFeature.group_id == group_id,
        ).delete()

        # 步骤 2：按新列表顺序创建绑定
        for index, feature_id in enumerate(feature_ids):
            binding = FeatureGroupFeature(
                id=generate_id(),
                story_id=story_id,
                group_id=group_id,
                feature_id=feature_id,
                sort_order=index,  # 列表索引作为排序序号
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
    清空指定特征组下的所有特征绑定。

    删除该特征组的所有 FeatureGroupFeature 记录。
    注意：此操作不影响特征定义本身。

    Args:
        story_id: 所属故事 ID（路径参数）
        group_id: 特征组 ID（路径参数）

    Returns:
        dict: 删除确认信息 {"success": True, "deleted": count}
    """
    init_story_db(story_id)

    session = get_session(story_id)
    try:
        # 删除该特征组的所有绑定记录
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
