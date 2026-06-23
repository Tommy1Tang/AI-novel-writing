"""
通用导入工具模块

本模块提供批量导入的通用处理功能，支持：
- 嵌套特征组的递归处理
- 特征定义的自动创建
- 特征值的批量写入
- 事务回滚（导入失败时）

使用示例：
    from modules.common.import_utils import process_feature_groups
    
    # 处理嵌套特征组
    process_feature_groups(
        session=session,
        story_id=story_id,
        entity_id=character_id,
        entity_type="character",
        feature_groups={
            "基础信息": {
                "姓名": "林远",
                "年龄": 18
            },
            "外貌": {
                "头部": {
                    "发型": "短发",
                    "发色": "黑色"
                }
            }
        }
    )
"""

import json
from typing import Dict, Any, Optional, List
from sqlalchemy.orm import Session

from modules.common.models import FeatureDefinition, EntityFeature, FeatureGroupFeature
from modules.common.utils import generate_id


def find_or_create_feature_group(
    session: Session,
    story_id: str,
    group_name: str,
    parent_id: Optional[str] = None,
    entity_type: str = "character"
) -> FeatureDefinition:
    """
    查找或创建特征组
    
    Args:
        session: 数据库会话
        story_id: 故事 ID
        group_name: 特征组名称
        parent_id: 父特征组 ID（用于嵌套）
        entity_type: 实体类型（character/location/item）
    
    Returns:
        FeatureDefinition: 特征组定义
    """
    # 查找已存在的特征组
    query = session.query(FeatureDefinition).filter(
        FeatureDefinition.story_id == story_id,
        FeatureDefinition.definition_type == "group",
        FeatureDefinition.name == group_name,
    )
    
    if parent_id:
        query = query.filter(FeatureDefinition.parent_id == parent_id)
    else:
        query = query.filter(FeatureDefinition.parent_id.is_(None))
    
    existing = query.first()
    
    if existing:
        return existing
    
    # 创建新的特征组
    feature_group = FeatureDefinition(
        id=generate_id(),
        story_id=story_id,
        definition_type="group",
        parent_id=parent_id,
        name=group_name,
        description=None,
        applies_to=json.dumps([entity_type]),
        data_type=None,
        config=None,
        sort_order=0,
    )
    session.add(feature_group)
    session.flush()  # 获取 ID
    
    return feature_group


def find_or_create_feature(
    session: Session,
    story_id: str,
    feature_name: str,
    parent_id: Optional[str] = None,
    entity_type: str = "character"
) -> FeatureDefinition:
    """
    查找或创建特征
    
    支持多对多：同一个特征名称只创建一个 FeatureDefinition，
    通过 feature_group_features 表记录与多个特征组的关联关系。
    
    Args:
        session: 数据库会话
        story_id: 故事 ID
        feature_name: 特征名称
        parent_id: 父特征组 ID（用于写入 feature_group_features）
        entity_type: 实体类型（character/location/item）
    
    Returns:
        FeatureDefinition: 特征定义
    """
    # 查找已存在的同名特征（全局查找，不区分 parent_id）
    existing = session.query(FeatureDefinition).filter(
        FeatureDefinition.story_id == story_id,
        FeatureDefinition.definition_type == "feature",
        FeatureDefinition.name == feature_name,
    ).first()
    
    if existing:
        return existing
    
    # 创建新的特征（parent_id=None，表示全局特征）
    # 通过 feature_group_features 表记录与特征组的关联
    feature = FeatureDefinition(
        id=generate_id(),
        story_id=story_id,
        definition_type="feature",
        parent_id=None,  # 全局特征，不绑定特定父级
        name=feature_name,
        description=None,
        applies_to=json.dumps([entity_type]),
        data_type="text",  # 默认文本类型
        config=None,
        sort_order=0,
    )
    session.add(feature)
    session.flush()  # 获取 ID
    
    return feature


def create_feature_group_association(
    session: Session,
    story_id: str,
    group_id: str,
    feature_id: str
) -> Optional[FeatureGroupFeature]:
    """
    创建特征组-特征关联（多对多）
    
    如果关联已存在则跳过。
    
    Args:
        session: 数据库会话
        story_id: 故事 ID
        group_id: 特征组 ID
        feature_id: 特征 ID
    
    Returns:
        FeatureGroupFeature 或 None（如果已存在）
    """
    # 检查关联是否已存在
    existing = session.query(FeatureGroupFeature).filter(
        FeatureGroupFeature.story_id == story_id,
        FeatureGroupFeature.group_id == group_id,
        FeatureGroupFeature.feature_id == feature_id,
    ).first()
    
    if existing:
        return None  # 已存在，跳过
    
    # 创建新关联
    association = FeatureGroupFeature(
        id=generate_id(),
        story_id=story_id,
        group_id=group_id,
        feature_id=feature_id,
        sort_order=0,
    )
    session.add(association)
    session.flush()
    
    return association


def create_entity_feature(
    session: Session,
    story_id: str,
    entity_type: str,
    entity_id: str,
    feature_id: str,
    value: Any
) -> EntityFeature:
    """
    创建实体特征值
    
    Args:
        session: 数据库会话
        story_id: 故事 ID
        entity_type: 实体类型（character/location/item）
        entity_id: 实体 ID
        feature_id: 特征 ID
        value: 特征值
    
    Returns:
        EntityFeature: 实体特征值
    """
    # 转换值为 JSON 格式
    if isinstance(value, (dict, list)):
        json_value = json.dumps(value, ensure_ascii=False)
    elif isinstance(value, bool):
        json_value = json.dumps(value)
    elif isinstance(value, (int, float)):
        json_value = json.dumps(value)
    else:
        json_value = json.dumps(str(value), ensure_ascii=False)
    
    # 查找已存在的特征值
    existing = session.query(EntityFeature).filter(
        EntityFeature.story_id == story_id,
        EntityFeature.entity_type == entity_type,
        EntityFeature.entity_id == entity_id,
        EntityFeature.feature_path == feature_id,
    ).first()
    
    if existing:
        # 更新已存在的特征值
        existing.feature_value = json_value
        return existing
    
    # 创建新的特征值
    entity_feature = EntityFeature(
        id=generate_id(),
        story_id=story_id,
        entity_type=entity_type,
        entity_id=entity_id,
        feature_path=feature_id,
        feature_value=json_value,
    )
    session.add(entity_feature)
    
    return entity_feature


def process_feature_groups(
    session: Session,
    story_id: str,
    entity_id: str,
    entity_type: str,
    feature_groups: Dict[str, Any],
    parent_group_id: Optional[str] = None
) -> List[Dict[str, Any]]:
    """
    递归处理嵌套特征组
    
    Args:
        session: 数据库会话
        story_id: 故事 ID
        entity_id: 实体 ID（角色/场景/物品）
        entity_type: 实体类型（character/location/item）
        feature_groups: 嵌套特征组数据
        parent_group_id: 父特征组 ID（用于递归）
    
    Returns:
        List[Dict]: 创建的特征值列表
    
    处理逻辑：
    1. 遍历 feature_groups
    2. 如果值是对象 → 创建/查找特征组，递归处理
    3. 如果值是基本类型 → 创建/查找特征，创建特征值
    4. 写入 feature_group_features 关联表（支持多对多）
    """
    results = []
    
    for key, value in feature_groups.items():
        if isinstance(value, dict):
            # 值是对象 → 这是子特征组
            feature_group = find_or_create_feature_group(
                session=session,
                story_id=story_id,
                group_name=key,
                parent_id=parent_group_id,
                entity_type=entity_type,
            )
            
            # 递归处理子特征组
            sub_results = process_feature_groups(
                session=session,
                story_id=story_id,
                entity_id=entity_id,
                entity_type=entity_type,
                feature_groups=value,
                parent_group_id=feature_group.id,
            )
            results.extend(sub_results)
        else:
            # 值是基本类型 → 这是特征
            feature = find_or_create_feature(
                session=session,
                story_id=story_id,
                feature_name=key,
                parent_id=parent_group_id,
                entity_type=entity_type,
            )
            
            # 创建特征组-特征关联（多对多）
            if parent_group_id:
                create_feature_group_association(
                    session=session,
                    story_id=story_id,
                    group_id=parent_group_id,
                    feature_id=feature.id,
                )
            
            # 创建特征值
            entity_feature = create_entity_feature(
                session=session,
                story_id=story_id,
                entity_type=entity_type,
                entity_id=entity_id,
                feature_id=feature.id,
                value=value,
            )
            
            results.append({
                "feature_id": feature.id,
                "feature_name": feature.name,
                "value": value,
            })
    
    return results


def import_entities_with_features(
    session: Session,
    story_id: str,
    entity_type: str,
    entities_data: List[Dict[str, Any]],
    create_entity_func: callable
) -> Dict[str, Any]:
    """
    通用导入函数，支持嵌套特征组
    
    Args:
        session: 数据库会话
        story_id: 故事 ID
        entity_type: 实体类型（character/location/item）
        entities_data: 实体数据列表
        create_entity_func: 创建实体的函数
    
    Returns:
        Dict: 导入结果
        {
            "success": bool,
            "imported": int,
            "errors": List[Dict]
        }
    
    使用示例：
        result = import_entities_with_features(
            session=session,
            story_id=story_id,
            entity_type="character",
            entities_data=data.get("characters", []),
            create_entity_func=lambda **kwargs: Character(**kwargs)
        )
    """
    errors = []
    imported = 0
    
    try:
        for i, entity_data in enumerate(entities_data):
            try:
                # 验证必填字段
                if not entity_data.get("name"):
                    errors.append({
                        "index": i,
                        "message": "name is required"
                    })
                    continue
                
                print(f"[DEBUG] entity_data: {entity_data}")
                print(f"[DEBUG] name: {entity_data.get('name')}")
                print(f"[DEBUG] description: {entity_data.get('description')}")
                print(f"[DEBUG] type: {entity_data.get('type')}")
                
                # 创建实体
                entity = create_entity_func(
                    id=generate_id(),
                    story_id=story_id,
                    name=entity_data.get("name"),
                    description=entity_data.get("description"),
                    **{k: v for k, v in entity_data.items() 
                       if k not in ["name", "description", "feature_groups", "features"]}
                )
                session.add(entity)
                session.flush()  # 获取 ID
                
                # 处理特征组
                feature_groups = entity_data.get("feature_groups", {})
                # 兼容旧格式：如果 feature_groups 为空但 features 存在，将 features 转换为 feature_groups 格式
                if not feature_groups and entity_data.get("features"):
                    flat_features = entity_data.get("features", {})
                    # 将扁平格式 {"feature_name": "林远", "feature_age": 18}
                    # 转换为嵌套格式 {"基础信息": {"姓名": "林远", "年龄": 18}}
                    feature_groups = {"基础信息": flat_features}
                print(f"[DEBUG] Entity: {entity_data.get('name')}, feature_groups: {feature_groups}")
                if feature_groups:
                    result = process_feature_groups(
                        session=session,
                        story_id=story_id,
                        entity_id=entity.id,
                        entity_type=entity_type,
                        feature_groups=feature_groups,
                    )
                    print(f"[DEBUG] Processed {len(result)} features")
                
                imported += 1
                
            except Exception as e:
                errors.append({
                    "index": i,
                    "message": str(e)
                })
        
        # 提交事务
        session.commit()
        
        return {
            "success": len(errors) == 0,
            "imported": imported,
            "errors": errors,
        }
        
    except Exception as e:
        # 回滚事务
        session.rollback()
        raise e
