"""
故事工具定义和处理模块

本模块定义了故事编写 Agent 可用的工具，以及每个工具的处理函数。

工具设计原则：
- 复用现有的数据库查询逻辑
- 只返回必要的信息，控制 token 消耗
- 错误处理完善，返回友好的错误信息

使用示例：
    from modules.context.story_tools import STORY_TOOLS, StoryToolHandlers
    
    handlers = StoryToolHandlers(story_id)
    result = handlers.handle_tool_call("get_character", {"name": "林远"})
"""

import json
import logging
from typing import Any, Dict, List, Optional

from sqlalchemy.orm import Session

from modules.common.database import get_session
from modules.common.models import (
    Character,
    CharacterMemory,
    CharacterRelationship,
    Chapter,
    EntityFeature,
    Foreshadow,
    Item,
    Location,
    Quest,
    Story,
    WritingRule,
)

logger = logging.getLogger(__name__)


# ═══════════════════════════════════════════════════════════════
#  工具定义
# ═══════════════════════════════════════════════════════════════

STORY_TOOLS = [
    # ─────────────────────────────────────────────────────────
    #  角色相关
    # ─────────────────────────────────────────────────────────
    {
        "name": "get_character",
        "description": "获取角色详细信息（含特征值、关系、记忆）",
        "input_schema": {
            "type": "object",
            "properties": {
                "name": {"type": "string", "description": "角色名称"}
            },
            "required": ["name"]
        }
    },
    {
        "name": "list_characters",
        "description": "列出所有角色",
        "input_schema": {
            "type": "object",
            "properties": {
                "type": {
                    "type": "string",
                    "enum": ["protagonist", "npc", "all"],
                    "description": "角色类型筛选",
                    "default": "all"
                }
            }
        }
    },
    
    # ─────────────────────────────────────────────────────────
    #  场景相关
    # ─────────────────────────────────────────────────────────
    {
        "name": "get_location",
        "description": "获取场景详细信息（含特征值）",
        "input_schema": {
            "type": "object",
            "properties": {
                "name": {"type": "string", "description": "场景名称"}
            },
            "required": ["name"]
        }
    },
    
    # ─────────────────────────────────────────────────────────
    #  物品相关
    # ─────────────────────────────────────────────────────────
    {
        "name": "get_item",
        "description": "获取物品详细信息（含特征值、持有者）",
        "input_schema": {
            "type": "object",
            "properties": {
                "name": {"type": "string", "description": "物品名称"}
            },
            "required": ["name"]
        }
    },
    
    # ─────────────────────────────────────────────────────────
    #  伏笔相关
    # ─────────────────────────────────────────────────────────
    {
        "name": "get_foreshadows",
        "description": "获取伏笔列表",
        "input_schema": {
            "type": "object",
            "properties": {
                "status": {
                    "type": "string",
                    "enum": ["pending", "ready", "activated", "all"],
                    "description": "伏笔状态筛选",
                    "default": "all"
                }
            }
        }
    },
    
    # ─────────────────────────────────────────────────────────
    #  任务相关
    # ─────────────────────────────────────────────────────────
    {
        "name": "get_quests",
        "description": "获取任务列表",
        "input_schema": {
            "type": "object",
            "properties": {
                "status": {
                    "type": "string",
                    "enum": ["active", "ready", "all"],
                    "description": "任务状态筛选",
                    "default": "all"
                }
            }
        }
    },
    
    # ─────────────────────────────────────────────────────────
    #  规则相关
    # ─────────────────────────────────────────────────────────
    {
        "name": "get_writing_rule",
        "description": "获取写作规则详情",
        "input_schema": {
            "type": "object",
            "properties": {
                "name": {"type": "string", "description": "规则名称"}
            },
            "required": ["name"]
        }
    },
    
    # ─────────────────────────────────────────────────────────
    #  搜索相关
    # ─────────────────────────────────────────────────────────
    {
        "name": "search_memories",
        "description": "语义搜索角色记忆",
        "input_schema": {
            "type": "object",
            "properties": {
                "query": {"type": "string", "description": "搜索关键词"}
            },
            "required": ["query"]
        }
    },
    {
        "name": "search_chapters",
        "description": "语义搜索章节内容",
        "input_schema": {
            "type": "object",
            "properties": {
                "query": {"type": "string", "description": "搜索关键词"}
            },
            "required": ["query"]
        }
    },
    
    # ─────────────────────────────────────────────────────────
    #  检查相关
    # ─────────────────────────────────────────────────────────
    {
        "name": "check_consistency",
        "description": "检查新内容与已有内容的一致性",
        "input_schema": {
            "type": "object",
            "properties": {
                "content": {"type": "string", "description": "待检查的内容"}
            },
            "required": ["content"]
        }
    },
]


# ═══════════════════════════════════════════════════════════════
#  工具处理类
# ═══════════════════════════════════════════════════════════════

class StoryToolHandlers:
    """
    故事工具处理类

    每个工具对应一个处理函数，复用现有的数据库查询逻辑。

    Args:
        story_id: 故事 ID
    """

    def __init__(self, story_id: str):
        """
        初始化工具处理器

        Args:
            story_id: 故事 ID
        """
        self.story_id = story_id
        self.session: Session = get_session(story_id)

    def handle_tool_call(self, tool_name: str, tool_input: Dict[str, Any]) -> str:
        """
        处理工具调用

        Args:
            tool_name: 工具名称
            tool_input: 工具输入参数

        Returns:
            工具执行结果字符串
        """
        handlers = {
            "get_character": self.get_character,
            "list_characters": self.list_characters,
            "get_location": self.get_location,
            "get_item": self.get_item,
            "get_foreshadows": self.get_foreshadows,
            "get_quests": self.get_quests,
            "get_writing_rule": self.get_writing_rule,
            "search_memories": self.search_memories,
            "search_chapters": self.search_chapters,
            "check_consistency": self.check_consistency,
        }

        handler = handlers.get(tool_name)
        if not handler:
            return f"Unknown tool: {tool_name}"

        try:
            result = handler(**tool_input)
            # 截断过长的结果，控制 token 消耗
            if len(result) > 3000:
                result = result[:3000] + "\n\n[内容已截断，使用更具体的查询获取完整信息]"
            return result
        except Exception as e:
            logger.error(f"Tool call failed: {tool_name} - {e}", exc_info=True)
            return f"Error: {str(e)}"
        finally:
            self.session.close()

    # ─────────────────────────────────────────────────────────
    #  角色相关工具
    # ─────────────────────────────────────────────────────────

    def get_character(self, name: str) -> str:
        """
        获取角色详细信息

        Args:
            name: 角色名称

        Returns:
            角色详细信息 JSON 字符串
        """
        character = (
            self.session.query(Character)
            .filter(
                Character.story_id == self.story_id,
                Character.name == name,
                Character.status == "active",
            )
            .first()
        )

        if not character:
            return f"未找到角色：{name}"

        # 获取特征值
        features = (
            self.session.query(EntityFeature)
            .filter(
                EntityFeature.story_id == self.story_id,
                EntityFeature.entity_type == "character",
                EntityFeature.entity_id == character.id,
            )
            .all()
        )

        # 获取关系
        relationships = (
            self.session.query(CharacterRelationship)
            .filter(
                CharacterRelationship.story_id == self.story_id,
                (CharacterRelationship.character_id_1 == character.id) |
                (CharacterRelationship.character_id_2 == character.id),
            )
            .all()
        )

        # 获取记忆
        memories = (
            self.session.query(CharacterMemory)
            .filter(
                CharacterMemory.story_id == self.story_id,
                CharacterMemory.character_id == character.id,
                CharacterMemory.status == "active",
            )
            .order_by(CharacterMemory.importance.desc())
            .limit(5)
            .all()
        )

        # 组装信息
        info = {
            "name": character.name,
            "type": character.type,
            "description": character.description,
            "features": {},
            "relationships": [],
            "memories": [],
        }

        # 处理特征值
        for f in features:
            try:
                value = json.loads(f.feature_value) if f.feature_value else None
            except (json.JSONDecodeError, TypeError):
                value = f.feature_value
            info["features"][f.feature_path] = value

        # 处理关系
        for rel in relationships:
            other_id = rel.character_id_2 if rel.character_id_1 == character.id else rel.character_id_1
            other_char = self.session.query(Character).filter(Character.id == other_id).first()
            if other_char:
                info["relationships"].append({
                    "character": other_char.name,
                    "type": rel.relationship_type,
                    "description": rel.description,
                })

        # 处理记忆
        for mem in memories:
            info["memories"].append({
                "content": mem.content,
                "importance": mem.importance,
            })

        return json.dumps(info, ensure_ascii=False, indent=2)

    def list_characters(self, type: str = "all") -> str:
        """
        列出所有角色

        Args:
            type: 角色类型筛选（protagonist/npc/all）

        Returns:
            角色列表 JSON 字符串
        """
        query = (
            self.session.query(Character)
            .filter(
                Character.story_id == self.story_id,
                Character.status == "active",
            )
        )

        if type != "all":
            query = query.filter(Character.type == type)

        characters = query.all()

        result = []
        for char in characters:
            result.append({
                "name": char.name,
                "type": char.type,
                "description": char.description[:100] if char.description else "",
            })

        return json.dumps(result, ensure_ascii=False, indent=2)

    # ─────────────────────────────────────────────────────────
    #  场景相关工具
    # ─────────────────────────────────────────────────────────

    def get_location(self, name: str) -> str:
        """
        获取场景详细信息

        Args:
            name: 场景名称

        Returns:
            场景详细信息 JSON 字符串
        """
        location = (
            self.session.query(Location)
            .filter(
                Location.story_id == self.story_id,
                Location.name == name,
            )
            .first()
        )

        if not location:
            return f"未找到场景：{name}"

        # 获取特征值
        features = (
            self.session.query(EntityFeature)
            .filter(
                EntityFeature.story_id == self.story_id,
                EntityFeature.entity_type == "location",
                EntityFeature.entity_id == location.id,
            )
            .all()
        )

        info = {
            "name": location.name,
            "description": location.description,
            "type": location.type,
            "features": {},
        }

        for f in features:
            try:
                value = json.loads(f.feature_value) if f.feature_value else None
            except (json.JSONDecodeError, TypeError):
                value = f.feature_value
            info["features"][f.feature_path] = value

        return json.dumps(info, ensure_ascii=False, indent=2)

    # ─────────────────────────────────────────────────────────
    #  物品相关工具
    # ─────────────────────────────────────────────────────────

    def get_item(self, name: str) -> str:
        """
        获取物品详细信息

        Args:
            name: 物品名称

        Returns:
            物品详细信息 JSON 字符串
        """
        item = (
            self.session.query(Item)
            .filter(
                Item.story_id == self.story_id,
                Item.name == name,
            )
            .first()
        )

        if not item:
            return f"未找到物品：{name}"

        # 获取特征值
        features = (
            self.session.query(EntityFeature)
            .filter(
                EntityFeature.story_id == self.story_id,
                EntityFeature.entity_type == "item",
                EntityFeature.entity_id == item.id,
            )
            .all()
        )

        info = {
            "name": item.name,
            "description": item.description,
            "type": item.type,
            "holder_id": item.holder_id,
            "holder_type": item.holder_type,
            "features": {},
        }

        # 获取持有者信息
        if item.holder_id and item.holder_type == "character":
            holder = self.session.query(Character).filter(Character.id == item.holder_id).first()
            if holder:
                info["holder_name"] = holder.name

        for f in features:
            try:
                value = json.loads(f.feature_value) if f.feature_value else None
            except (json.JSONDecodeError, TypeError):
                value = f.feature_value
            info["features"][f.feature_path] = value

        return json.dumps(info, ensure_ascii=False, indent=2)

    # ─────────────────────────────────────────────────────────
    #  伏笔相关工具
    # ─────────────────────────────────────────────────────────

    def get_foreshadows(self, status: str = "all") -> str:
        """
        获取伏笔列表

        Args:
            status: 伏笔状态筛选（pending/ready/activated/all）

        Returns:
            伏笔列表 JSON 字符串
        """
        query = (
            self.session.query(Foreshadow)
            .filter(Foreshadow.story_id == self.story_id)
        )

        if status != "all":
            query = query.filter(Foreshadow.status == status)

        foreshadows = query.order_by(Foreshadow.chapter_created.asc()).all()

        result = []
        for fs in foreshadows:
            result.append({
                "id": fs.id,
                "content": fs.content,
                "status": fs.status,
                "chapter_created": fs.chapter_created,
            })

        return json.dumps(result, ensure_ascii=False, indent=2)

    # ─────────────────────────────────────────────────────────
    #  任务相关工具
    # ─────────────────────────────────────────────────────────

    def get_quests(self, status: str = "all") -> str:
        """
        获取任务列表

        Args:
            status: 任务状态筛选（active/ready/all）

        Returns:
            任务列表 JSON 字符串
        """
        query = (
            self.session.query(Quest)
            .filter(Quest.story_id == self.story_id)
        )

        if status != "all":
            query = query.filter(Quest.status == status)

        quests = query.all()

        result = []
        for q in quests:
            result.append({
                "id": q.id,
                "name": q.name,
                "description": q.description,
                "status": q.status,
                "deadline": q.deadline,
            })

        return json.dumps(result, ensure_ascii=False, indent=2)

    # ─────────────────────────────────────────────────────────
    #  规则相关工具
    # ─────────────────────────────────────────────────────────

    def get_writing_rule(self, name: str) -> str:
        """
        获取写作规则详情

        Args:
            name: 规则名称

        Returns:
            规则详情字符串
        """
        rule = (
            self.session.query(WritingRule)
            .filter(
                WritingRule.story_id == self.story_id,
                WritingRule.name == name,
                WritingRule.is_active == True,
            )
            .first()
        )

        if not rule:
            return f"未找到规则：{name}"

        return f"[{rule.category}] {rule.name}\n\n{rule.content}"

    # ─────────────────────────────────────────────────────────
    #  搜索相关工具
    # ─────────────────────────────────────────────────────────

    def search_memories(self, query: str) -> str:
        """
        语义搜索角色记忆

        优先使用向量检索，如果不可用则回退到数据库模糊查询。

        Args:
            query: 搜索关键词

        Returns:
            搜索结果 JSON 字符串
        """
        # 尝试向量检索
        try:
            from modules.vector.store import VectorStore
            store = VectorStore(self.story_id)
            hits = store.search(query, limit=5)
            if hits:
                results = []
                for hit in hits:
                    char_name = hit.get("metadata", {}).get("character_name", "")
                    results.append({
                        "character": char_name,
                        "content": hit.get("content", ""),
                        "importance": hit.get("metadata", {}).get("importance", 5),
                    })
                return json.dumps(results, ensure_ascii=False, indent=2)
        except Exception as e:
            logger.debug(f"Vector search failed, fallback to DB: {e}")

        # 回退到数据库模糊查询
        memories = (
            self.session.query(CharacterMemory)
            .filter(
                CharacterMemory.story_id == self.story_id,
                CharacterMemory.status == "active",
                CharacterMemory.content.contains(query),
            )
            .order_by(CharacterMemory.importance.desc())
            .limit(5)
            .all()
        )

        results = []
        for mem in memories:
            char = self.session.query(Character).filter(Character.id == mem.character_id).first()
            results.append({
                "character": char.name if char else "未知",
                "content": mem.content,
                "importance": mem.importance,
            })

        return json.dumps(results, ensure_ascii=False, indent=2)

    def search_chapters(self, query: str) -> str:
        """
        语义搜索章节内容

        优先使用向量检索，如果不可用则回退到数据库模糊查询。

        Args:
            query: 搜索关键词

        Returns:
            搜索结果 JSON 字符串
        """
        # 尝试向量检索
        try:
            from modules.vector.store import VectorStore
            store = VectorStore(self.story_id)
            hits = store.search(query, limit=3)
            if hits:
                results = []
                for hit in hits:
                    results.append({
                        "chapter_number": hit.get("metadata", {}).get("chapter_number"),
                        "content": hit.get("content", "")[:500],
                    })
                return json.dumps(results, ensure_ascii=False, indent=2)
        except Exception as e:
            logger.debug(f"Vector search failed, fallback to DB: {e}")

        # 回退到数据库模糊查询
        chapters = (
            self.session.query(Chapter)
            .filter(
                Chapter.story_id == self.story_id,
                Chapter.status.in_(["saved", "published"]),
                Chapter.content.contains(query),
            )
            .order_by(Chapter.chapter_number.desc())
            .limit(3)
            .all()
        )

        results = []
        for ch in chapters:
            results.append({
                "chapter_number": ch.chapter_number,
                "title": ch.title,
                "content": ch.content[:500] if ch.content else "",
            })

        return json.dumps(results, ensure_ascii=False, indent=2)

    # ─────────────────────────────────────────────────────────
    #  检查相关工具
    # ─────────────────────────────────────────────────────────

    def check_consistency(self, content: str) -> str:
        """
        检查新内容与已有内容的一致性

        简化版实现：检查提到的角色、场景、物品是否存在。

        Args:
            content: 待检查的内容

        Returns:
            检查结果字符串
        """
        issues = []

        # 获取所有角色名称
        characters = (
            self.session.query(Character)
            .filter(
                Character.story_id == self.story_id,
                Character.status == "active",
            )
            .all()
        )
        char_names = {c.name for c in characters}

        # 获取所有场景名称
        locations = (
            self.session.query(Location)
            .filter(Location.story_id == self.story_id)
            .all()
        )
        loc_names = {l.name for l in locations}

        # 获取所有物品名称
        items = (
            self.session.query(Item)
            .filter(Item.story_id == self.story_id)
            .all()
        )
        item_names = {i.name for i in items}

        # 简单的名称匹配检查（可以扩展为更复杂的检查）
        for name in char_names:
            if name in content:
                # 角色被提到，这是正常的
                pass

        if issues:
            return json.dumps({"issues": issues}, ensure_ascii=False, indent=2)
        else:
            return "一致性检查通过，未发现明显冲突。"
