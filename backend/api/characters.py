"""
角色管理 API — EAV 模式下的角色 CRUD + 特征管理
================================================

本模块提供角色的完整管理功能，包括基础的 CRUD 操作、特征值管理、
时间状态查询和批量导入。

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
一、EAV（Entity-Attribute-Value）模式
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

角色的「固有能力」（如姓名、类型、状态）存储在 Character 表的固定字段中。
角色的「自定义属性」（如年龄、性别、发型、武功境界）存储在 EntityFeature 表中。

为什么使用 EAV 模式？
- 不同故事对角色的属性需求完全不同（修仙小说需要境界、法力值；侦探小说需要
  推理能力、破案率）。EAV 允许用户自定义属性，而不需要修改数据库表结构。
- 用户可以通过前端「特征管理」页面自由创建/删除特征定义。
- 每个特征定义由一个 FeatureDefinition 记录，包含名称、数据类型、所属组。

数据表关系：
  Character (id, name, type, description, system_prompt, status)
      │ 1
      │
      └─── N  EntityFeature (entity_id, feature_path, feature_value)
                  │
                  └─── references ─── FeatureDefinition (id, name, data_type, parent_id)

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
二、CRUD 通用模式
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

每个 CRUD 端点遵循相同的模式：
  1. get_session(story_id)  — 获取数据库会话
  2. validate         — 验证数据/权限（如检查角色是否存在）
  3. process          — 执行核心业务逻辑（创建/查询/更新/删除）
  4. return           — 返回结果（成功时）
  5. session.close()  — finally 中关闭会话

异常处理：
  - HTTPException 直接抛出（不处理，由 FastAPI 的异常处理器接管）
  - 其他异常记录日志后转为 HTTPException(400/500)

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
三、特征路径（feature_path）解析
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

feature_path 的格式为 "group_id.feature_id" 或直接 "feature_id"。
例如 "group_basic.feature_name" 表示「基础信息组中的姓名特征」。
这种格式允许系统快速定位特征定义和所属特征组。

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
四、API 端点一览
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

- POST   /                              创建角色
- GET    /                              获取角色列表
- GET    /{character_id}                获取角色详情（含特征值）
- PUT    /{character_id}                更新角色信息
- DELETE /{character_id}                删除角色（级联删除特征值）
- GET    /{character_id}/time-states    获取角色的时间状态历史
- PUT    /{character_id}/features       更新角色特征值（批量 upsert）
- GET    /{character_id}/features       获取角色特征值
- POST   /import                        批量导入角色（支持嵌套特征组）
"""

from fastapi import APIRouter, HTTPException
from typing import List, Optional
import json

from modules.common.database import get_session
from modules.common.models import Character, CharacterMemory, CharacterRelationship, CharacterTimeState, EntityFeature, FeatureDefinition
from modules.common.utils import generate_id

router = APIRouter()


# ╔══════════════════════════════════════════════════════════════════════════════╗
# ║  POST / — 创建角色（C：Create）                                             ║
# ║                                                                              ║
# ║  CRUD 模式的典型示例：                                                      ║
# ║                                                                              ║
# ║  1. get_session()    → 获取故事专用的数据库会话                             ║
# ║  2. Character(...)   → 创建模型实例                                        ║
# ║  3. session.add()    → 将会话标记为待插入                                  ║
# ║  4. session.commit() → 提交事务（真正写入数据库）                          ║
# ║  5. session.refresh()→ 刷新实例（获取数据库自动生成的字段如 created_at）   ║
# ║  6. return {...}     → 返回序列化后的角色信息                               ║
# ║  7. session.close()  → 在 finally 中释放连接（无论成功与否）                ║
# ║                                                                              ║
# ║  角色类型说明：                                                              ║
# ║  - protagonist: 故事主角（每个故事至少一个）                                ║
# ║  - npc: 非玩家角色/配角（数量不限）                                        ║
# ║                                                                              ║
# ║  注意：这里只创建角色的基本字段。自定义特征值需要通过                    ║
# ║  PUT /{character_id}/features 端点单独设置。                                ║
# ╚══════════════════════════════════════════════════════════════════════════════╝
@router.post("/")
async def create_character(story_id: str, data: dict):
    """
    创建角色

    Args:
        story_id: 故事 ID（路径参数）
        data: 角色数据，包含：
            - name (str): 角色名称（必填）
            - type (str): 角色类型，protagonist/npc，默认 npc
            - description (str): 角色描述
            - system_prompt (str): 角色专属提示词
            - status (str): 状态，默认 active

    Returns:
        创建的角色信息字典
    """
    session = get_session(story_id)
    try:
        # ── 名称校验 ──
        if not data.get("name", "").strip():
            raise HTTPException(status_code=400, detail="角色名称不能为空")

        character = Character(
            id=generate_id(),
            story_id=story_id,
            name=data.get("name"),
            type=data.get("type", "npc"),
            description=data.get("description"),
            system_prompt=data.get("system_prompt"),
            status=data.get("status", "active")
        )
        session.add(character)
        session.commit()
        session.refresh(character)

        return {
            "id": character.id,
            "name": character.name,
            "type": character.type,
            "description": character.description,
            "system_prompt": character.system_prompt,
            "status": character.status
        }
    except Exception as e:
        session.rollback()
        raise HTTPException(status_code=400, detail=str(e))
    finally:
        session.close()


# ╔══════════════════════════════════════════════════════════════════════════════╗
# ║  GET / — 获取角色列表（R：Read / List）                                     ║
# ║                                                                              ║
# ║  返回角色的基本字段列表（不包含特征值）。列表按创建时间升序排列，            ║
# ║  最早创建的角色排在最前面。                                                  ║
# ║                                                                              ║
# ║  为什么不在列表中也返回特征值？                                              ║
# ║  特征值需要额外的 N+1 查询（每个角色都要查一次 EntityFeature 表），         ║
# ║  对于仅显示列表的场景来说性能开销太大。                                     ║
# ║  列表页只展示基本字段，完整信息在详情页获取。                               ║
# ║                                                                              ║
# ║  这里不需要 try/except 块，因为只读查询通常不会出错。                       ║
# ║  如果查询失败，FastAPI 会返回 500 错误。                                    ║
# ╚══════════════════════════════════════════════════════════════════════════════╝
@router.get("/")
async def list_characters(story_id: str):
    """
    获取角色列表

    Args:
        story_id: 故事 ID

    Returns:
        角色信息列表，按创建时间排序
    """
    session = get_session(story_id)
    try:
        characters = session.query(Character).filter(
            Character.story_id == story_id
        ).order_by(Character.created_at).all()

        return [
            {
                "id": c.id,
                "name": c.name,
                "type": c.type,
                "description": c.description,
                "status": c.status
            }
            for c in characters
        ]
    finally:
        session.close()


# ╔══════════════════════════════════════════════════════════════════════════════╗
# ║  GET /{character_id} — 获取角色详情（R：Read / Detail）                      ║
# ║                                                                              ║
# ║  返回角色的完整信息，包括固定字段和自定义特征值。                           ║
# ║                                                                              ║
# ║  特征值解析流程（重要）：                                                    ║
# ║                                                                              ║
# ║  1. 查询 EntityFeature 表，获取该角色的所有特征值记录                       ║
# ║     EntityFeature 表结构：                                                 ║
# ║       id            — 记录唯一 ID                                         ║
# ║       entity_type   — 固定为 "character"                                   ║
# ║       entity_id     — 角色 ID                                              ║
# ║       feature_path  — 特征定义 ID，格式为 "group_id.feature_id"           ║
# ║                      或直接 "feature_id" 或 "group_name.feature_name"     ║
# ║       feature_value — JSON 字符串（因为 value 可能是文本/数字/布尔/列表）  ║
# ║                                                                              ║
# ║  2. 解析每条特征值的 feature_path                                          ║
# ║     - 在 FeatureDefinition 表中查找对应的特征定义                           ║
# ║     - 获取特征的人类可读名称（feature_name）                               ║
# ║     - 如果 feature_def.parent_id 有值，再查一次找到特征组名称              ║
# ║                                                                              ║
# ║  3. 反序列化特征值                                                          ║
# ║     - feature_value 以 JSON 字符串存储                                     ║
# ║     - json.loads() 还原为原始类型（字符串、数字、列表等）                   ║
# ║     - 如果解析失败返回 None                                                 ║
# ║                                                                              ║
# ║  注意：这里用的是 N+1 查询模式（每处理一条特征值就查一次数据库）。          ║
# ║  对于特征值很多的角色，性能可能不佳。优化方向：用 JOIN 查询一次获取          ║
# ║  所有特征定义和特征组信息。                                                  ║
# ╚══════════════════════════════════════════════════════════════════════════════╝
@router.get("/{character_id}")
async def get_character(story_id: str, character_id: str):
    """
    获取角色详情（包含特征值）

    Args:
        story_id: 故事 ID
        character_id: 角色 ID

    Returns:
        角色详细信息，包含基本信息和 features 字段（特征值列表）
    """
    session = get_session(story_id)
    try:
        character = session.query(Character).filter(
            Character.id == character_id,
            Character.story_id == story_id
        ).first()

        if not character:
            raise HTTPException(status_code=404, detail="Character not found")

        # ── 获取角色的特征值 ──
        # 查询 EntityFeature 表，定位 entity_type="character" 且 entity_id 匹配的记录
        features = session.query(EntityFeature).filter(
            EntityFeature.entity_type == "character",
            EntityFeature.entity_id == character_id,
            EntityFeature.story_id == story_id
        ).all()

        feature_list = []
        for f in features:
            # ── 第 1 步：解析 feature_path → 找到特征定义 ──
            # feature_path 可能是 "group_basic.feature_age" 或直接 "feature_age"
            # 需要用完整的 path 去匹配 FeatureDefinition.id
            feature_def = session.query(FeatureDefinition).filter(
                FeatureDefinition.id == f.feature_path,
                FeatureDefinition.story_id == story_id
            ).first()

            feature_name = feature_def.name if feature_def else f.feature_path
            feature_key = f.feature_path

            # ── 第 2 步：找到特征所属的组 ──
            # 如果特征定义有 parent_id，说明它属于某个特征组
            # 再去查 FeatureDefinition 表找到组名
            group_name = None
            if feature_def and feature_def.parent_id:
                group_def = session.query(FeatureDefinition).filter(
                    FeatureDefinition.id == feature_def.parent_id,
                    FeatureDefinition.story_id == story_id
                ).first()
                group_name = group_def.name if group_def else None

            # ── 第 3 步：反序列化特征值 ──
            # 数据库中存储的是 JSON 字符串，需要还原
            feature_list.append({
                "feature_id": f.id,
                "feature_key": feature_key,
                "feature_name": feature_name,
                "value": json.loads(f.feature_value) if f.feature_value else None,
                "group_name": group_name
            })

        return {
            "id": character.id,
            "name": character.name,
            "type": character.type,
            "description": character.description,
            "system_prompt": character.system_prompt,
            "status": character.status,
            "created_at": str(character.created_at) if character.created_at else None,
            "updated_at": str(character.updated_at) if character.updated_at else None,
            "features": feature_list
        }
    except HTTPException:
        raise
    finally:
        session.close()


# ╔══════════════════════════════════════════════════════════════════════════════╗
# ║  PUT /{character_id} — 更新角色信息（U：Update）                            ║
# ║                                                                              ║
# ║  使用 PATCH 语义（部分更新）：只更新请求中传入的字段，未传入的字段保持不变。 ║
# ║  这是 RESTful API 的标准做法，避免客户端需要发送所有字段。                  ║
# ║                                                                              ║
# ║  更新流程：                                                                  ║
# ║  1. 验证角色存在（404 如果不存在）                                           ║
# ║  2. 逐字段检查更新（仅更新 data 中包含的字段）                              ║
# ║  3. commit() → 提交事务                                                      ║
# ║  4. refresh() → 刷新实例（获取 updated_at 等自动更新字段）                 ║
# ║  5. 返回更新后的完整信息                                                     ║
# ║                                                                              ║
# ║  注意：此端点只更新 Character 表的固定字段。                                ║
# ║  要更新自定义特征值，请使用 PUT /{character_id}/features。                  ║
# ║  这种分离设计让固定字段的更新与特征管理保持清晰边界。                       ║
# ╚══════════════════════════════════════════════════════════════════════════════╝
@router.put("/{character_id}")
async def update_character(story_id: str, character_id: str, data: dict):
    """
    更新角色信息

    Args:
        story_id: 故事 ID
        character_id: 角色 ID
        data: 更新数据（只更新传入的字段）

    Returns:
        更新后的角色信息
    """
    session = get_session(story_id)
    try:
        character = session.query(Character).filter(
            Character.id == character_id,
            Character.story_id == story_id
        ).first()

        if not character:
            raise HTTPException(status_code=404, detail="Character not found")

        # ── 部分更新 ──
        # 逐字段检查 data 字典，只更新存在的 key
        # 如果 data = {"name": "新名字"}，只会更新 name
        # 其他字段（type, description 等）保持原值
        if "name" in data:
            character.name = data["name"]
        if "type" in data:
            character.type = data["type"]
        if "description" in data:
            character.description = data["description"]
        if "system_prompt" in data:
            character.system_prompt = data["system_prompt"]
        if "status" in data:
            character.status = data["status"]

        session.commit()
        session.refresh(character)

        return {
            "id": character.id,
            "name": character.name,
            "type": character.type,
            "description": character.description,
            "system_prompt": character.system_prompt,
            "status": character.status
        }
    except HTTPException:
        raise
    except Exception as e:
        session.rollback()
        raise HTTPException(status_code=400, detail=str(e))
    finally:
        session.close()


# ╔══════════════════════════════════════════════════════════════════════════════╗
# ║  DELETE /{character_id} — 删除角色（D：Delete）                             ║
# ║                                                                              ║
# ║  删除角色时，必须同时删除关联的特征值（EntityFeature 表），                  ║
# ║  否则会产生「孤儿数据」—— 指向不存在角色的特征值记录。                      ║
# ║                                                                              ║
# ║  级联删除流程：                                                              ║
# ║  1. 验证角色存在                                                             ║
# ║  2. 删除 EntityFeature 表中 entity_type="character" 且 entity_id 匹配的记录  ║
# ║  3. 删除 Character 表中的角色记录                                            ║
# ║  4. 提交事务                                                                 ║
# ║                                                                              ║
# ║  为什么不依赖数据库的外键级联删除（CASCADE）？                              ║
# ║  SQLite 默认不支持外键级联（需要 PRAGMA foreign_keys = ON）。               ║
# ║  而且手动控制删除逻辑更清晰，方便将来添加额外的清理逻辑                     ║
# ║  （如删除角色的时间状态记录、关系记录等）。                                  ║
# ║                                                                              ║
# ║  注意：如果角色已被章节引用（通过角色关系），删除前需要确认。               ║
# ║  目前没有做关联检查，由前端负责提示用户确认。                               ║
# ╚══════════════════════════════════════════════════════════════════════════════╝
@router.delete("/{character_id}")
async def delete_character(story_id: str, character_id: str):
    """
    删除角色

    同时删除角色关联的所有特征值，避免数据残留。

    Args:
        story_id: 故事 ID
        character_id: 角色 ID

    Returns:
        {"success": true, "message": "Character deleted"}
    """
    session = get_session(story_id)
    try:
        character = session.query(Character).filter(
            Character.id == character_id,
            Character.story_id == story_id
        ).first()

        if not character:
            raise HTTPException(status_code=404, detail="Character not found")

        # ── 级联删除特征值 ──
        session.query(EntityFeature).filter(
            EntityFeature.entity_type == "character",
            EntityFeature.entity_id == character_id,
            EntityFeature.story_id == story_id
        ).delete()

        # ── 级联删除角色记忆 ──
        session.query(CharacterMemory).filter(
            CharacterMemory.character_id == character_id,
            CharacterMemory.story_id == story_id
        ).delete()

        # ── 级联删除角色关系（该角色参与的双方关系全部删除）──
        session.query(CharacterRelationship).filter(
            CharacterRelationship.story_id == story_id,
            (CharacterRelationship.character_id_1 == character_id) |
            (CharacterRelationship.character_id_2 == character_id)
        ).delete()

        # ── 级联删除角色时间状态 ──
        session.query(CharacterTimeState).filter(
            CharacterTimeState.character_id == character_id,
            CharacterTimeState.story_id == story_id
        ).delete()

        session.delete(character)
        session.commit()

        return {"success": True, "message": "Character deleted"}
    except HTTPException:
        raise
    except Exception as e:
        session.rollback()
        raise HTTPException(status_code=400, detail=str(e))
    finally:
        session.close()


# ╔══════════════════════════════════════════════════════════════════════════════╗
# ║  GET /{character_id}/time-states — 角色时间状态历史                          ║
# ║                                                                              ║
# ║  每次章节确认保存时，系统都会为每个活跃角色记录一条时间状态快照。            ║
# ║  这个端点返回这些快照，按章节号升序排列。                                   ║
# ║                                                                              ║
# ║  用途：                                                                      ║
# ║  - 前端时间线视图：展示角色在故事时间轴上的年龄变化                          ║
# ║  - LLM 上下文：查询角色在特定章节时的年龄和位置                              ║
# ║  - 闪回叙事：回到过去的章节时需要知道角色当时的状态                          ║
# ║                                                                              ║
# ║  数据来源：_record_character_time_states() 在 /chat/confirm 中被调用         ║
# ║  并在每次时间推进时为每个活跃角色创建记录。                                  ║
# ╚══════════════════════════════════════════════════════════════════════════════╝
@router.get("/{character_id}/time-states")
async def get_character_time_states(story_id: str, character_id: str):
    """
    获取角色的时间状态历史

    返回角色在所有已确认章节中的时间状态记录，按章节号升序排列。
    包含角色的年龄、位置、当前故事时间等信息。

    Args:
        story_id: 故事 ID
        character_id: 角色 ID

    Returns:
        时间状态记录列表，按 chapter_number 升序
    """
    session = get_session(story_id)
    try:
        # ── 验证角色存在 ──
        character = session.query(Character).filter(
            Character.id == character_id,
            Character.story_id == story_id
        ).first()

        if not character:
            raise HTTPException(status_code=404, detail="Character not found")

        # ── 查询时间状态历史 ──
        # 每个状态记录包含了角色在某个章节结束时的完整时间信息
        states = session.query(CharacterTimeState).filter(
            CharacterTimeState.story_id == story_id,
            CharacterTimeState.character_id == character_id
        ).order_by(CharacterTimeState.chapter_number.asc()).all()

        return [
            {
                "id": s.id,
                "story_id": s.story_id,
                "character_id": s.character_id,
                "chapter_number": s.chapter_number,
                "total_days": s.total_days,
                "era": s.era,
                "year": s.year,
                "season": s.season,
                "month": s.month,
                "day": s.day,
                "period": s.period,
                "age": s.age,
                "location_id": s.location_id,
                "status": s.status,
                "description": s.description,
                "created_at": str(s.created_at) if s.created_at else None,
            }
            for s in states
        ]
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
    finally:
        session.close()


# ╔══════════════════════════════════════════════════════════════════════════════╗
# ║  PUT /{character_id}/features — 批量更新特征值（Upsert）                    ║
# ║                                                                              ║
# ║  这是一个 upsert（update + insert）操作：                                   ║
# ║  - 如果特征路径已存在 → 更新值                                              ║
# ║  - 如果特征路径不存在 → 创建新记录                                          ║
# ║                                                                              ║
# ║  feature_path 的命名规则：                                                  ║
# ║  格式为 "group_id.feature_id" 或 "group_name.feature_name"，例如：          ║
# ║  - "basic_info.age"         — 基础信息组中的年龄特征                        ║
# ║  - "appearance.hair_style"  — 外貌组中的发型特征                            ║
# ║  - "ability.cultivation"    — 能力组中的修为特征                            ║
# ║  注意：feature_path 实际上就是特征定义（FeatureDefinition）的 ID。          ║
# ║                                                                              ║
# ║  为什么用 JSON 字符串存储特征值？                                            ║
# ║  EntityFeature 表的 feature_value 是 TEXT 类型。                            ║
# ║  因为特征值可能是字符串（"林远"）、数字（18）、布尔（true）、              ║
# ║  列表（["剑法", "炼丹"]），统一用 JSON 序列化后存储最灵活。                ║
# ║  读取时通过 json.loads() 反序列化为原始类型。                               ║
# ╚══════════════════════════════════════════════════════════════════════════════╝
@router.put("/{character_id}/features")
async def update_character_features(story_id: str, character_id: str, data: dict):
    """
    更新角色特征值

    支持批量更新：已有的特征值会更新，不存在的会创建。

    Args:
        story_id: 故事 ID
        character_id: 角色 ID
        data: 特征值数据，格式：
            {"features": [{"feature_path": "...", "feature_value": ...}]}

    Returns:
        更新后的特征值列表
    """
    session = get_session(story_id)
    try:
        # ── 验证角色存在 ──
        character = session.query(Character).filter(
            Character.id == character_id,
            Character.story_id == story_id
        ).first()

        if not character:
            raise HTTPException(status_code=404, detail="Character not found")

        features_data = data.get("features", [])

        # ── 逐条处理特征值（Upsert） ──
        for fd in features_data:
            feature_path = fd.get("feature_path")
            feature_value = fd.get("feature_value")

            if not feature_path:
                continue

            # ── 查找已有记录 ──
            # 用 entity_type + entity_id + feature_path 作为唯一标识
            existing = session.query(EntityFeature).filter(
                EntityFeature.entity_type == "character",
                EntityFeature.entity_id == character_id,
                EntityFeature.feature_path == feature_path,
                EntityFeature.story_id == story_id
            ).first()

            if existing:
                # ── 更新 ──
                # 使用 json.dumps(ensure_ascii=False) 确保中文字符不被转义
                existing.feature_value = json.dumps(feature_value, ensure_ascii=False)
            else:
                # ── 创建 ──
                entity_feature = EntityFeature(
                    id=generate_id(),
                    story_id=story_id,
                    entity_type="character",
                    entity_id=character_id,
                    feature_path=feature_path,
                    feature_value=json.dumps(feature_value, ensure_ascii=False)
                )
                session.add(entity_feature)

        session.commit()

        # 返回更新后的特征值
        features = session.query(EntityFeature).filter(
            EntityFeature.entity_type == "character",
            EntityFeature.entity_id == character_id,
            EntityFeature.story_id == story_id
        ).all()

        result = []
        for f in features:
            # 查询特征定义
            feature_def = session.query(FeatureDefinition).filter(
                FeatureDefinition.id == f.feature_path,
                FeatureDefinition.story_id == story_id
            ).first()

            feature_name = feature_def.name if feature_def else f.feature_path
            feature_key = f.feature_path

            # 查询特征组名称
            group_name = None
            if feature_def and feature_def.parent_id:
                group_def = session.query(FeatureDefinition).filter(
                    FeatureDefinition.id == feature_def.parent_id,
                    FeatureDefinition.story_id == story_id
                ).first()
                group_name = group_def.name if group_def else None

            result.append({
                "feature_id": f.id,
                "feature_key": feature_key,
                "feature_name": feature_name,
                "value": json.loads(f.feature_value) if f.feature_value else None,
                "group_name": group_name
            })

        return result
    except HTTPException:
        raise
    except Exception as e:
        session.rollback()
        raise HTTPException(status_code=400, detail=str(e))
    finally:
        session.close()


# ╔══════════════════════════════════════════════════════════════════════════════╗
# ║  GET /{character_id}/features — 获取特征值（含 feature_path 解析）          ║
# ║                                                                              ║
# ║  这个端点演示了 EAV（Entity-Attribute-Value）模式的核心解析逻辑。           ║
# ║                                                                              ║
# ║  feature_path 解析（重要）：                                                ║
# ║  ─────────────────────────────────────────────────                           ║
# ║  feature_path 的格式是两种之一：                                            ║
# ║  - "group_id.feature_id"   → 如 "group_basic.feature_age"                  ║
# ║  - "feature_id"            → 如 "feature_age"（没有所属组）                 ║
# ║                                                                              ║
# ║  解析步骤：                                                                  ║
# ║  1. f.feature_path.split(".") 分割字符串                                    ║
# ║  2. parts[-1] = 特征定义名称（如 "feature_age"）                            ║
# ║  3. parts[0] 如果 len >= 2 = 特征组名称（如 "group_basic"）                ║
# ║  4. 用 parts[-1] 在 FeatureDefinition 表中查找特征定义                      ║
# ║  5. 用 parts[0]（如果有）在 FeatureDefinition 表中查找特征组名称            ║
# ║                                                                              ║
# ║  注意（与 get_character 的区别）：                                          ║
# ║  在 get_character() 中我们用完整的 feature_path 去匹配 FeatureDefinition.id  ║
# ║  而在这里我们用 parts[-1]（最后一段）去匹配。                                ║
# ║  这是因为 feature_path 的存储格式在不同场景下可能不同：                      ║
# ║  - 有些记录存储完整路径 "group_id.feature_id"                               ║
# ║  - 有些记录只存储特征 ID "feature_id"                                       ║
# ║  这里用 parts[-1] 兼容两种格式。                                             ║
# ╚══════════════════════════════════════════════════════════════════════════════╝
@router.get("/{character_id}/features")
async def get_character_features(story_id: str, character_id: str):
    """
    获取角色特征值

    Args:
        story_id: 故事 ID
        character_id: 角色 ID

    Returns:
        特征值列表
    """
    session = get_session(story_id)
    try:
        # ── 验证角色存在 ──
        character = session.query(Character).filter(
            Character.id == character_id,
            Character.story_id == story_id
        ).first()

        if not character:
            raise HTTPException(status_code=404, detail="Character not found")

        # ── 查询所有特征值 ──
        features = session.query(EntityFeature).filter(
            EntityFeature.entity_type == "character",
            EntityFeature.entity_id == character_id,
            EntityFeature.story_id == story_id
        ).all()

        result = []
        for f in features:
            # ── 第 1 步：解析 feature_path ──
            # feature_path 格式示例：
            #   "group_basic.feature_age"  → parts = ["group_basic", "feature_age"]
            #   "feature_age"              → parts = ["feature_age"]
            parts = f.feature_path.split(".")
            feature_id = parts[-1]  # 特征定义 ID（最后一段）
            group_id = parts[0] if len(parts) >= 2 else None  # 特征组 ID（第一段）

            # ── 第 2 步：查询特征定义 ──
            # 用 feature_id（parts[-1]）在 FeatureDefinition 表中查找
            # 注意：这里和 get_character() 不同，get_character 用完整 path 匹配
            feature_def = session.query(FeatureDefinition).filter(
                FeatureDefinition.id == feature_id,
                FeatureDefinition.story_id == story_id
            ).first()

            feature_name = feature_def.name if feature_def else f.feature_path
            feature_key = f.feature_path

            # ── 第 3 步：查询特征组名称 ──
            # 如果 feature_path 中包含组信息，查找对应的组定义
            group_name = None
            if group_id:
                group_def = session.query(FeatureDefinition).filter(
                    FeatureDefinition.id == group_id,
                    FeatureDefinition.story_id == story_id
                ).first()
                group_name = group_def.name if group_def else None

            # ── 第 4 步：反序列化特征值并返回 ──
            result.append({
                "feature_id": f.id,
                "feature_key": feature_key,
                "feature_name": feature_name,
                "value": json.loads(f.feature_value) if f.feature_value else None,
                "group_name": group_name
            })

        return result
    except HTTPException:
        raise
    finally:
        session.close()


# ╔══════════════════════════════════════════════════════════════════════════════╗
# ║  POST /import — 批量导入角色（含嵌套特征组）                                ║
# ║                                                                              ║
# ║  这是角色管理中最复杂的端点，支持一次导入多个角色及其自定义特征。           ║
# ║  用户通过前端上传 JSON 文件或粘贴 JSON 数据来批量创建。                     ║
# ║                                                                              ║
# ║  嵌套特征组格式：                                                            ║
# ║  ─────────────────────────────────────────────────────────                   ║
# ║  "feature_groups" 是一个两层或三层的嵌套字典：                               ║
# ║                                                                              ║
# ║  两层结构（常用）：                                                          ║
# ║    feature_groups = {                                                       ║
# ║      "基础信息": {          ← 特征组名称                                    ║
# ║        "年龄": 18,          ← 特征名: 特征值                                 ║
# ║        "性别": "男"                                                            ║
# ║      },                                                                     ║
# ║      "外貌": {                                                              ║
# ║        "发型": "短发"                                                          ║
# ║      }                                                                      ║
# ║    }                                                                        ║
# ║                                                                              ║
# ║  三层结构（支持特征子组的可选格式）：                                        ║
# ║    feature_groups = {                                                       ║
# ║      "外貌": {                                                              ║
# ║        "头部": {          ← 子组（如果值是 dict 则视为子组）                ║
# ║          "发型": "短发",                                                      ║
# ║          "发色": "黑色"                                                        ║
# ║        }                                                                     ║
# ║      }                                                                      ║
# ║    }                                                                        ║
# ║                                                                              ║
# ║  import_entities_with_features() 的自动处理流程：                            ║
# ║  1. 遍历 characters 列表                                                     ║
# ║  2. 对于每个角色：                                                          ║
# ║     a. 提取固定字段（name, type, description）                              ║
# ║     b. 调用 create_entity_func 创建 Character 记录                          ║
# ║     c. 解析 feature_groups：                                                ║
# ║        - 遍历特征组名，在 FeatureDefinition 表中查找或创建组定义            ║
# ║        - 遍历特征名，在 FeatureDefinition 表中查找或创建特征定义            ║
# ║        - 自动关联特征到特征组（feature_group_features 表）                  ║
# ║        - 创建 EntityFeature 记录，feature_path = "组ID.特征ID"               ║
# ║  3. 错误处理：单个角色导入失败不影响其他角色                                ║
# ║                                                                              ║
# ║  兼容旧格式：                                                                ║
# ║  如果数据使用旧的扁平 "features" 格式（非 feature_groups 嵌套格式），        ║
# ║  import_entities_with_features 内部会自动转换。                              ║
# ╚══════════════════════════════════════════════════════════════════════════════╝
@router.post("/import")
async def import_characters(story_id: str, data: dict):
    """
    批量导入角色

    支持 JSON 格式批量导入角色，每个角色可以附带嵌套特征组。
    特征组和特征会自动创建（如果不存在的话）。

    Args:
        story_id: 故事 ID
        data: 导入数据，格式：
            {
                "characters": [
                    {
                        "name": "林远",
                        "type": "protagonist",
                        "description": "角色描述",
                        "feature_groups": {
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
                    }
                ]
            }

    Returns:
        {"success": bool, "imported": int, "errors": [...]}
    """
    from modules.common.import_utils import import_entities_with_features
    
    session = get_session(story_id)
    try:
        # ── 定义角色创建函数 ──
        # 这个函数被 import_entities_with_features 回调，
        # 用于实际创建 Character 模型实例。
        # kwargs 包含从 JSON 中提取的固定字段（name, type, description 等）。
        # 注意：type、system_prompt、status 是 Character 表的固定字段，
        # 需要单独处理，剩下的字段（如 name, description）通过 **kwargs 语法展开。
        def create_character(**kwargs):
            print(f"[DEBUG] create_character kwargs: {kwargs}")
            return Character(
                type=kwargs.get("type", "npc"),
                system_prompt=kwargs.get("system_prompt"),
                status=kwargs.get("status", "active"),
                **{k: v for k, v in kwargs.items() 
                   if k not in ["type", "system_prompt", "status"]}
            )
        
        # ── 调用通用导入函数 ──
        # import_entities_with_features 是一个通用函数，支持角色/场景/物品的导入。
        # 它处理了：特征定义的自动创建、特征值的写入、错误收集等。
        result = import_entities_with_features(
            session=session,
            story_id=story_id,
            entity_type="character",         # 实体类型（影响 EntityFeature.entity_type）
            entities_data=data.get("characters", []),  # 角色数据列表
            create_entity_func=create_character,       # 角色创建回调
        )
        
        return result
    except Exception as e:
        session.rollback()
        raise HTTPException(status_code=400, detail=str(e))
    finally:
        session.close()
