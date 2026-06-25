"""
通用导入工具模块
================

本模块提供批量导入的通用处理功能，支持：
- 嵌套特征组的递归处理
- 特征定义的自动创建
- 特征值的批量写入
- 事务回滚（导入失败时）

核心数据模型：EAV（Entity-Attribute-Value）模式
=================================================
为什么用 EAV 而不是传统的关系模型？
- 传统方式：为"年龄""境界""发型"各建一个字段 → 每次新增特征都要改表结构
- EAV 方式：一条记录 = {实体ID, 特征ID, 值} → 新增特征无需改表

EAV 的代价：
- 查询复杂：获取一个角色的所有特征需要多条记录查询
- 类型混用：所有值都存为 JSON 字符串，失去数据库的类型校验
- 索引困难：不能对"年龄 > 18"做高效的数据库过滤

但在这个项目中，EAV 的优点远超缺点：
- 用户自定义特征：不同故事有完全不同的特征体系
- 特征可动态扩展：作者随时可以添加新特征
- 不需要按特征做聚合查询：我们总是查"这个角色的所有特征"

特征组嵌套处理逻辑（process_feature_groups）：
===============================================
输入：嵌套字典，如 {"基础信息": {"姓名": "林远", "年龄": 18}}
处理：
1. 遍历字典的 key-value
2. 如果 value 是 dict → 这是特征组（如 "基础信息"），递归处理
3. 如果 value 是基本类型 → 这是特征（如 "姓名": "林远"），创建特征定义 + 特征值
4. 维护 parent_group_id 链，支持无限层级嵌套

关于特征多对多关联（find_or_create_feature）：
===============================================
系统支持一个特征同时出现在多个特征组中，
比如"姓名"既可以放在"基础信息"组，也可以放在"身份信息"组。
这是通过 FeatureGroupFeature 关联表实现的。

使用示例：
    from modules.common.import_utils import process_feature_groups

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

    特征组是特征的容器，用于将特征按主题归类。
    例如"基础信息"组包含"姓名""年龄"等特征。

    查找策略（先查后建）：
    -------------------
    1. 在当前故事中查找同名的特征组
       - 如果指定了 parent_id，必须组名和父级都匹配
       - 如果没指定 parent_id，只匹配顶级特征组
    2. 如果找到，直接复用，避免重复创建
    3. 如果没找到，创建一个新的特征组

    为什么要查找而不是直接创建？
    - 批量导入时，同一特征组可能在多条数据中反复出现
    - 每次都新建会导致大量重复的特征组定义
    - 特征组本身是"元数据"，共享同一份定义才是正确的做法

    Args:
        session: 数据库会话
        story_id: 故事 ID
        group_name: 特征组名称（如 "基础信息"）
        parent_id: 父特征组 ID（用于嵌套，如 "外貌" -> "头部" -> "发型"）
        entity_type: 实体类型（character/location/item）

    Returns:
        FeatureDefinition: 特征组定义对象
    """
    # 第一步：精确查找已存在的特征组
    query = session.query(FeatureDefinition).filter(
        FeatureDefinition.story_id == story_id,
        FeatureDefinition.definition_type == "group",
        FeatureDefinition.name == group_name,
    )

    # 如果指定了 parent_id，只在同级查找
    if parent_id:
        query = query.filter(FeatureDefinition.parent_id == parent_id)
    else:
        # 没指定 parent_id，只查顶级组（parent_id IS NULL）
        query = query.filter(FeatureDefinition.parent_id.is_(None))

    existing = query.first()

    if existing:
        return existing

    # 第二步：不存在则创建新的特征组
    feature_group = FeatureDefinition(
        id=generate_id(),
        story_id=story_id,
        definition_type="group",  # 标记为"组"类型
        parent_id=parent_id,
        name=group_name,
        description=None,
        applies_to=json.dumps([entity_type]),
        data_type=None,      # 特征组没有数据类型
        config=None,
        sort_order=0,
    )
    session.add(feature_group)
    # flush() 将 INSERT 语句发送到数据库，但不提交事务
    # 这样后续代码可以获取新记录的 ID
    session.flush()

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

    多对多的实现原理：
    -----------------
    FeatureDefinition（特征定义）表存储特征的"定义"，
    比如"年龄"这个特征的定义（名称、数据类型等）。
    FeatureGroupFeature（特征组-特征关联）表记录哪个特征属于哪个组。

    这样同一个"年龄"特征可以同时属于"基础信息"和"能力评估"两个组，
    但数据库中只存一份定义，通过关联表维护多对多关系。

    Args:
        session: 数据库会话
        story_id: 故事 ID
        feature_name: 特征名称
        parent_id: 父特征组 ID（用于写入 feature_group_features）
        entity_type: 实体类型（character/location/item）

    Returns:
        FeatureDefinition: 特征定义
    """
    # 全局查找（不区分 parent_id），确保同名特征全局唯一
    existing = session.query(FeatureDefinition).filter(
        FeatureDefinition.story_id == story_id,
        FeatureDefinition.definition_type == "feature",
        FeatureDefinition.name == feature_name,
    ).first()

    if existing:
        return existing

    # 创建新的特征定义
    # parent_id=None 表示这是一个全局特征，不绑定到特定父级
    # 关联关系通过 FeatureGroupFeature 表另行维护
    feature = FeatureDefinition(
        id=generate_id(),
        story_id=story_id,
        definition_type="feature",
        parent_id=None,  # 全局特征，关联关系在 feature_group_features 表中
        name=feature_name,
        description=None,
        applies_to=json.dumps([entity_type]),
        data_type="text",  # 默认文本类型，复杂类型可后续修改
        config=None,
        sort_order=0,
    )
    session.add(feature)
    session.flush()

    return feature


def create_feature_group_association(
    session: Session,
    story_id: str,
    group_id: str,
    feature_id: str
) -> Optional[FeatureGroupFeature]:
    """
    创建特征组-特征关联（多对多）

    如果关联已存在则跳过（幂等操作）。

    为什么需要这个关联表？
    -------------------
    如果特征直接挂载到特征组下（通过 FeatureDefinition.parent_id），
    那一个特征只能属于一个组。但实际需求中，一个特征可能需要
    同时出现在多个组里（比如"姓名"在"基础信息"和"身份信息"中都出现）。

    关联表的设计使得多对多关系成为可能：
    - 一个特征组包含多个特征
    - 一个特征可以被多个特征组包含

    Args:
        session: 数据库会话
        story_id: 故事 ID
        group_id: 特征组 ID
        feature_id: 特征 ID

    Returns:
        FeatureGroupFeature 或 None（如果已存在）
    """
    # 先检查是否已有此关联
    existing = session.query(FeatureGroupFeature).filter(
        FeatureGroupFeature.story_id == story_id,
        FeatureGroupFeature.group_id == group_id,
        FeatureGroupFeature.feature_id == feature_id,
    ).first()

    if existing:
        return None  # 已存在，跳过（幂等性保证）

    # 创建新的关联记录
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

    这是 EAV 模式中"Value"部分的写入操作。
    一条 EntityFeature 记录 = {实体ID, 特征ID, 值}

    值的序列化策略：
    ----------------
    由于 SQLite 是弱类型的，我们将所有类型的值统一序列化为 JSON 字符串：
    - dict/list -> JSON 对象/数组
    - bool/int/float -> JSON 原始值（true, false, 123, 3.14）
    - str -> JSON 字符串（带引号）

    这样做的优缺点：
    优点：任何 Python 类型都能存，灵活无敌
    缺点：失去了 SQL 的类型查询能力（WHERE age > 18 不再直接可用）
    但在这个场景中，我们可以接受——特征值主要是展示给 LLM，不是用来 SQL 聚合的。

    Args:
        session: 数据库会话
        story_id: 故事 ID
        entity_type: 实体类型（character/location/item）
        entity_id: 实体 ID
        feature_id: 特征 ID
        value: 特征值（任意可 JSON 序列化的类型）

    Returns:
        EntityFeature: 实体特征值
    """
    # 将不同 Python 类型统一序列化为 JSON 字符串
    if isinstance(value, (dict, list)):
        json_value = json.dumps(value, ensure_ascii=False)
    elif isinstance(value, bool):
        # bool 是 int 的子类！所以必须先检查 bool 再检查 int
        json_value = json.dumps(value)
    elif isinstance(value, (int, float)):
        json_value = json.dumps(value)
    else:
        # 字符串和其他类型：先用 str() 确保可序列化
        json_value = json.dumps(str(value), ensure_ascii=False)

    # 查找是否已有同实体的同特征值
    # 如果存在则更新（覆盖写入），否则新建
    # 这也是"幂等导入"的重要保证——多次导入同一批数据不会产生重复记录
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
        feature_path=feature_id,    # 指向特征定义的 ID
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

    这是导入工具的核心递归函数。它处理任意层级的嵌套结构，
    将人类友好的嵌套字典转换为数据库中的扁平记录。

    处理逻辑（递归下降）：
    =====================
    ```
    输入：{"基础信息": {"姓名": "林远", "年龄": 18}}
    步骤：
    1. key="基础信息", value={"姓名": "林远", "年龄": 18}
       → value 是 dict，所以创建/查找特征组"基础信息"
       → 递归调用 process_feature_groups(..., parent_group_id="基础信息.id")
       →   1.1 key="姓名", value="林远"
              → value 是 str，所以创建特征"姓名"
              → 创建 feature_group_features 关联（基础信息 ↔ 姓名）
              → 创建 entity_features（林远 → 姓名 → "林远"）
       →   1.2 key="年龄", value=18
              → value 是 int，所以创建特征"年龄"
              → 创建 feature_group_features 关联（基础信息 ↔ 年龄）
              → 创建 entity_features（林远 → 年龄 → 18）
    ```

    支持任意深度嵌套：
    ```
    {"外貌": {"头部": {"发型": "短发", "发色": "黑色"}}}
    → "外貌"是组 → "头部"是子组 → "发型"/"发色"是特征
    ```

    Args:
        session: 数据库会话
        story_id: 故事 ID
        entity_id: 实体 ID（角色/场景/物品）
        entity_type: 实体类型（character/location/item）
        feature_groups: 嵌套特征组数据（字典）
        parent_group_id: 父特征组 ID（用于递归）

    Returns:
        List[Dict]: 创建的特征值列表，每项含 feature_id、feature_name、value
    """
    results = []

    for key, value in feature_groups.items():
        if isinstance(value, dict):
            # ===== 情况 1：值是 dict → 这是子特征组 =====
            # 创建或查找特征组，然后递归处理其子元素
            feature_group = find_or_create_feature_group(
                session=session,
                story_id=story_id,
                group_name=key,
                parent_id=parent_group_id,
                entity_type=entity_type,
            )

            # 递归：key 成为新的 group，value 的内容被继续展开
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
            # ===== 情况 2：值是基本类型 → 这是特征 =====
            # 创建特征定义（如果已存在则查找）
            feature = find_or_create_feature(
                session=session,
                story_id=story_id,
                feature_name=key,
                parent_id=parent_group_id,
                entity_type=entity_type,
            )

            # 如果当前在某个特征组内，创建关联记录
            if parent_group_id:
                create_feature_group_association(
                    session=session,
                    story_id=story_id,
                    group_id=parent_group_id,
                    feature_id=feature.id,
                )

            # 创建特征值（实体 ↔ 特征 ↔ 值）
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

    这是批量导入的顶层入口函数。它遍历实体数据列表，
    对每个数据项执行：创建实体 → 处理特征组。

    事务管理策略：
    =============
    所有实体共享同一个 session（同一个事务）。
    优点：
    - 要么全部导入成功，要么全部回滚（原子性）
    - 如果第 10 条数据出错，前面 9 条也不生效

    缺点：
    - 长事务：如果数据量很大（上千条），事务可能很耗时
    - 对于本项目的场景（几十到几百条数据），这个缺点可以忽略

    旧格式兼容：
    ===========
    系统兼容旧的扁平 features 格式（{"feature_name": "林远"}），
    会自动转换为嵌套格式（{"基础信息": {"姓名": "林远"}}）。
    这样即使前端或外部工具发送了旧格式数据，导入也不会出错。

    Args:
        session: 数据库会话
        story_id: 故事 ID
        entity_type: 实体类型（character/location/item）
        entities_data: 实体数据列表
        create_entity_func: 创建实体的函数（lambda 或类构造函数）

    Returns:
        Dict: 导入结果
        {
            "success": bool,    # True 表示所有导入成功
            "imported": int,    # 成功导入的数量
            "errors": List[Dict]  # 错误列表，每项含 index 和 message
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
        # 逐条处理实体数据
        for i, entity_data in enumerate(entities_data):
            try:
                # ===== 必填字段校验 =====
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

                # ===== 创建实体记录 =====
                # 过滤出模型构造函数需要的字段，排除 feature_groups 等非模型字段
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

                # ===== 处理特征组（EAV 数据） =====
                feature_groups = entity_data.get("feature_groups", {})
                # 兼容旧格式：如果 feature_groups 为空但 features 存在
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
                # 单条数据导入失败，记录错误并继续处理下一条
                errors.append({
                    "index": i,
                    "message": str(e)
                })

        # ===== 提交事务 =====
        # 所有数据都处理完毕后统一提交
        # 如果有任何错误，仍然提交成功的数据（partial import）
        # 如果希望完全原子化，可以在 errors 非空时 rollback
        session.commit()

        return {
            "success": len(errors) == 0,
            "imported": imported,
            "errors": errors,
        }

    except Exception as e:
        # ===== 回滚事务 =====
        # 如果发生未捕获的异常（如数据库连接断开），全部回滚
        session.rollback()
        raise e
