"""
特征定义管理 API (Feature Definition Management API)

本模块提供特征定义的 CRUD 操作和批量导入功能。

特征定义采用 EAV（Entity-Attribute-Value，实体-属性-值）模式，
允许用户自定义角色、场景、物品的属性，实现高度灵活的数据建模。

定义类型：
- group:   特征分组（如「基础信息」、「外貌」、「能力」），用于组织特征
- feature: 具体特征（如「姓名」、「年龄」、「武功境界」），描述实体的属性

数据类型（data_type）：
- text:    文本
- number:  数字
- boolean: 布尔值
- enum:    枚举（需在 config 中定义选项列表）
- list:    列表（多个值）

关键设计模式：
- applies_to 字段在数据库中存为 JSON 字符串（如 '["character","npc"]'）
- config 字段存为 JSON 字符串（枚举值定义等）
- sort_order 控制显示顺序
- parent_id 支持特征组嵌套

API 端点：
- GET    /                    获取特征定义列表（支持筛选）
- GET    /groups/tree         获取特征组树形结构
- POST   /                    创建特征定义
- PUT    /{feature_id}        更新特征定义
- DELETE /{feature_id}        删除特征定义
- POST   /import              批量导入特征定义

通用模式（适用于本模块所有端点）：
1. get_session(story_id) → 获取故事专属数据库会话
2. try 中执行查询/操作 → finally 中确保 session.close()
3. JSON 字段读时反序列化（json.loads），写时序列化（json.dumps）
4. 实体不存在 → HTTPException 404
5. 操作异常 → rollback + HTTPException 400
"""

from fastapi import APIRouter, HTTPException
from typing import List, Optional
import json

from modules.common.database import get_session
from modules.common.models import FeatureDefinition, EntityFeature, FeatureGroupFeature
from modules.common.utils import generate_id

router = APIRouter()


@router.get("/")
async def list_features(story_id: str, definition_type: Optional[str] = None, applies_to: Optional[str] = None):
    """
    获取特征定义列表。

    支持按定义类型（group/feature）和适用类型（character/location/item）筛选。
    applies_to 字段在数据库中存为 JSON 字符串，使用 contains 做模糊匹配。

    Args:
        story_id: 故事 ID（路径参数）
        definition_type: 可选，按定义类型筛选（查询参数）
        applies_to: 可选，按适用类型筛选（查询参数）

    Returns:
        list[dict]: 特征定义列表，按 sort_order 排序。

        每个特征定义字典包含：
        - id/name: 特征标识
        - definition_type: group 或 feature
        - parent_id: 父级 ID（用于分组嵌套）
        - description: 描述说明
        - applies_to: 适用实体类型列表（JSON 反序列化后）
        - data_type: 数据类型（仅 feature 类型有值）
        - config: 配置对象（仅 enum 类型有选项列表）
        - sort_order: 排序序号
    """
    # 步骤 1：获取数据库会话
    session = get_session(story_id)
    try:
        # 步骤 2：构建查询——按 story_id 筛选
        query = session.query(FeatureDefinition).filter(
            FeatureDefinition.story_id == story_id
        )

        # 可选：按定义类型过滤
        if definition_type:
            query = query.filter(FeatureDefinition.definition_type == definition_type)

        # 可选：按适用类型过滤（JSON 模糊匹配）
        if applies_to:
            query = query.filter(FeatureDefinition.applies_to.contains(f'"{applies_to}"'))

        # 步骤 3：执行查询，按 sort_order 排序
        features = query.order_by(FeatureDefinition.sort_order).all()

        # 步骤 4：格式化结果——JSON 字段反序列化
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
        # 步骤 5：确保会话关闭
        session.close()


@router.get("/groups/tree")
async def get_feature_groups_tree(story_id: str, applies_to: Optional[str] = None):
    """
    获取特征组的树形结构。

    将扁平的特征组列表通过 parent_id 递归构建为嵌套树。
    仅返回 definition_type=group 的记录。
    前端用此接口渲染特征组选择器。

    Args:
        story_id: 故事 ID（路径参数）
        applies_to: 可选，按适用类型筛选（查询参数）

    Returns:
        list[dict]: 树形结构的特征组列表，每个节点包含 children 字段
    """
    session = get_session(story_id)
    try:
        # 步骤 1：获取所有特征组（仅 group 类型）
        query = session.query(FeatureDefinition).filter(
            FeatureDefinition.story_id == story_id,
            FeatureDefinition.definition_type == "group",
        )

        if applies_to:
            query = query.filter(FeatureDefinition.applies_to.contains(f'"{applies_to}"'))

        groups = query.order_by(FeatureDefinition.sort_order).all()

        # 步骤 2：将 ORM 对象格式化为字典列表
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

        # 步骤 3：构建 ID→对象 映射（用于快速查找父节点）
        group_map = {g["id"]: g for g in group_list}

        # 步骤 4：递归构建树形结构
        tree = []
        for group in group_list:
            if group["parent_id"] and group["parent_id"] in group_map:
                # 有父节点时，加入父节点的 children 列表
                parent = group_map[group["parent_id"]]
                if "children" not in parent:
                    parent["children"] = []
                parent["children"].append(group)
            else:
                # 无父节点时，作为顶层节点
                tree.append(group)

        return tree
    finally:
        session.close()


@router.post("/")
async def create_feature(story_id: str, data: dict):
    """
    创建新的特征定义（group 或 feature）。

    特征定义的创建遵循以下规则：
    - 可以为 feature 类型指定 data_type（数据类型）
    - 可以为 enum 类型在 config 中定义选项列表
    - applies_to 控制该特征适用于哪些实体类型

    Args:
        story_id: 故事 ID（路径参数）
        data: 特征定义数据（请求体 JSON）：
            - name (str, required): 特征名称
            - definition_type (str): 类型，默认 "feature"
            - parent_id (str, optional): 父特征组 ID
            - description (str, optional): 描述说明
            - applies_to (list, optional): 适用实体类型列表
            - data_type (str, optional): 数据类型（text/number/boolean/enum/list）
            - config (dict, optional): 额外配置（如 enum 的选项列表）
            - sort_order (int, optional): 排序序号，默认 0

    Returns:
        dict: 创建成功的特征定义信息
    """
    session = get_session(story_id)
    try:
        # 构造 FeatureDefinition ORM 对象
        feature = FeatureDefinition(
            id=data.get("id", generate_id()),
            story_id=story_id,
            name=data.get("name"),
            definition_type=data.get("definition_type", "feature"),
            parent_id=data.get("parent_id"),
            description=data.get("description"),
            # applies_to 是 JSON 数组，序列化为字符串存储
            applies_to=json.dumps(data.get("applies_to", []), ensure_ascii=False),
            data_type=data.get("data_type"),
            # config 是 JSON 对象，序列化为字符串存储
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
    更新特征定义（部分更新/PATCH 语义）。

    只修改请求体中存在的字段，未传字段保持不变。
    JSON 字段（applies_to、config）在更新时需重新序列化。

    Args:
        story_id: 故事 ID（路径参数）
        feature_id: 特征定义 ID（路径参数）
        data: 需要更新的字段字典（请求体 JSON）

    Returns:
        dict: 更新后的特征定义信息

    Raises:
        HTTPException 404: 特征定义不存在
        HTTPException 400: 数据库写入异常

    设计要点：
        - except HTTPException: raise 确保 404 直接透传
        - 其他异常时 rollback 保证事务一致性
    """
    session = get_session(story_id)
    try:
        # 步骤 1：查找目标特征定义
        feature = session.query(FeatureDefinition).filter(
            FeatureDefinition.id == feature_id,
            FeatureDefinition.story_id == story_id
        ).first()

        if not feature:
            raise HTTPException(status_code=404, detail="Feature not found")

        # 步骤 2：部分更新各个字段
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
    从数据库中物理删除指定的特征定义。

    注意：此操作不可逆。删除后，使用该特征的实体（角色/场景/物品）
    的特征值将变为孤立数据。

    Args:
        story_id: 故事 ID（路径参数）
        feature_id: 特征定义 ID（路径参数）

    Returns:
        dict: 删除确认信息 {"success": True, "message": "Feature deleted"}

    Raises:
        HTTPException 404: 特征定义不存在
    """
    session = get_session(story_id)
    try:
        # 步骤 1：查找并校验
        feature = session.query(FeatureDefinition).filter(
            FeatureDefinition.id == feature_id,
            FeatureDefinition.story_id == story_id
        ).first()

        if not feature:
            raise HTTPException(status_code=404, detail="Feature not found")

        # 步骤 2：级联清理 — 删除关联的 EntityFeature 和 FeatureGroupFeature 记录
        session.query(EntityFeature).filter(
            EntityFeature.story_id == story_id,
            EntityFeature.feature_path == feature_id
        ).delete(synchronize_session='fetch')
        session.query(FeatureGroupFeature).filter(
            FeatureGroupFeature.story_id == story_id,
            FeatureGroupFeature.feature_id == feature_id
        ).delete(synchronize_session='fetch')
        # 如果是 group 类型，还需清理 group_id 指向该 group 的关联
        if feature.definition_type == 'group':
            session.query(FeatureGroupFeature).filter(
                FeatureGroupFeature.story_id == story_id,
                FeatureGroupFeature.group_id == feature_id
            ).delete(synchronize_session='fetch')

        # 步骤 3：执行物理删除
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
    批量导入特征定义。

    逐条导入特征定义，遇到错误时跳过该条继续处理后续数据。
    最终返回成功导入数量和错误列表。

    Args:
        story_id: 故事 ID（路径参数）
        data: 导入数据（请求体 JSON）：
            {"feature_definitions": [{...}, {...}, ...]}

    Returns:
        dict: 导入结果：
            - success (bool): 是否全部成功
            - imported (int): 成功导入的数量
            - errors (list): 错误列表，每项包含 index 和 message
    """
    session = get_session(story_id)
    errors = []
    imported = 0

    try:
        features_data = data.get("feature_definitions", [])

        # 逐条导入（允许部分失败）
        for i, fd_data in enumerate(features_data):
            try:
                # 前置校验：name 为必填字段
                if not fd_data.get("name"):
                    errors.append({"index": i, "message": "name is required"})
                    continue

                # 构造 ORM 对象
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
