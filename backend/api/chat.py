"""
故事编写对话 API — AI 故事编写引擎的核心交互层
===============================================

本模块是系统的核心，实现了 AI 故事编写的完整对话流程。
用户通过与 AI 对话来创作故事内容，AI 可以主动查询角色、
场景、记忆等数据来保证生成内容的一致性。

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
一、两阶段生成架构
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

本系统采用「先生成，后确认」的两阶段流程，而非一次性生成并保存：

阶段一（生成）：POST /chat  →  流式输出章节内容  →  前端展示给用户
阶段二（确认）：POST /chat/confirm  →  保存到数据库  →  提取实体

为什么要两阶段？
1. 用户有机会预览和修改 AI 生成的内容
2. 「重新生成」功能可以在确认前随时使用
3. 实体提取（新角色/场景/物品）在确认阶段才进行，避免白费 token
4. 时间管理系统在确认阶段才回放时间操作，保证一致性

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
二、Agent Loop 模式
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

传统 LLM 调用是「一次提问，一次回答」。Agent Loop 让 LLM 可以主动查询信息：

  User: "写一章关于林远和师父的对话"
    ↓
  LLM: "我需要了解林远的角色信息"  ← 返回 tool_call
    ↓
  系统: 查询数据库，返回林远的角色数据  ← 执行工具
    ↓
  LLM: "还需要了解师父的信息"  ← 再次返回 tool_call
    ↓
  系统: 查询数据库，返回师父数据  ← 再次执行工具
    ↓
  LLM: "好的，开始写章节..."  ← 最终返回 content
    ↓
  User: 看到生成的章节内容

这种模式的好处：
- 上下文按需加载，不需要把所有数据一次性塞进 prompt
- LLM 自主决定需要哪些信息，不需要人工干预
- 大幅度节省 token（只加载真正需要的信息）

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
三、工具循环次数限制
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

LLM 可能无限调用工具（bug、prompt 注入、或模型本身的幻觉），
设置 MAX_TOOL_CALLS = 5 作为安全阀。超过限制后，移除所有工具定义，
强制 LLM 只用已有信息生成。

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
四、SSE 流式输出协议
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

前端通过 SSE（Server-Sent Events）接收流式数据，格式如下：

  data: {"type": "content", "content": "文本片段"}          ← 生成内容
  data: {"type": "tool_call", "name": "get_character", ...}  ← 工具调用
  data: {"type": "tool_result", "name": "get_character", ...} ← 工具结果
  data: {"type": "warning", "message": "超出工具调用限制"}   ← 警告信息
  data: {"type": "done", "word_count": N, ...}               ← 完成事件
  data: {"type": "error", "message": "..."}                  ← 错误事件

前端根据 type 字段分别处理：content 追加到编辑器，tool_call 显示通知等。

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
五、对话上下文管理
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

对话上下文存储在内存字典 _conversation_contexts 中。
结构：{conversation_id: [{"role": "user/assistant", "content": "..."}]}
每次 /chat 请求会追加 user 和 assistant 消息到对应对话。

注意：内存存储重启后丢失。生产环境应迁移到 Redis 等外部存储。

当对话历史超过 20 条时，通过 _compact_history() 压缩：
保留前 3 条（初始上下文）和后 17 条（当前工作），中间生成摘要。

API 端点：
- POST /chat:             故事编写对话（流式输出，支持工具调用）
- POST /chat/confirm:     确认保存章节（实体提取 + 时间回放）
- POST /chat/regenerate:  重新生成章节（保留上下文）
"""

import json
import logging
import asyncio
from typing import Optional, AsyncGenerator, List, Dict, Any
from fastapi import APIRouter, HTTPException
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, Field

from modules.common.database import get_session
from modules.common.models import (
    Chapter, Character, Location, Item
)
from modules.common.utils import generate_id
from modules.llm import llm_client
from modules.context.lightweight_builder import LightweightContextBuilder
from modules.context.prompt_assembler import assemble_system_prompt
from modules.context.story_tools import STORY_TOOLS, StoryToolHandlers
import os

logger = logging.getLogger(__name__)

router = APIRouter()

# 对话上下文临时存储（生产环境应使用 Redis 替代）
# 结构：{conversation_id: [{"role": "user/assistant", "content": "..."}]}
MAX_CONVERSATIONS = 50
_conversation_contexts = {}
_conversation_order = []  # LRU 追踪列表，最近使用的在末尾


def _touch_lru(conversation_id: str):
    """将对话标记为最近使用（移到 LRU 列表末尾）"""
    if conversation_id in _conversation_order:
        _conversation_order.remove(conversation_id)
    _conversation_order.append(conversation_id)


def _cleanup_conversations():
    """超过 MAX_CONVERSATIONS 时移除最旧的对话（保留 30 个）"""
    if len(_conversation_contexts) > MAX_CONVERSATIONS:
        excess = len(_conversation_contexts) - 30
        old_ones = _conversation_order[:excess]
        _conversation_order[:] = _conversation_order[excess:]
        for cid in old_ones:
            del _conversation_contexts[cid]


def load_settings() -> dict:
    """从 settings.json 加载配置"""
    settings_path = os.path.join(os.path.dirname(__file__), '..', 'data', 'settings.json')
    if os.path.exists(settings_path):
        with open(settings_path, 'r', encoding='utf-8') as f:
            return json.load(f)
    return {}


# ==================== 请求模型 ====================

class ChatRequest(BaseModel):
    """
    故事编写对话请求

    Attributes:
        message: 编写指令（如「写一个开篇章节，主角是一个山村少年」）
        conversation_id: 对话 ID，用于延续对话；不传则创建新对话
    """
    message: str = Field(..., description="编写指令")
    conversation_id: Optional[str] = Field(None, description="对话ID，用于延续对话")


class ConfirmRequest(BaseModel):
    """
    确认保存请求

    用户确认保存章节时，可以选择是否创建从章节中提取的新实体。

    Attributes:
        content: 章节内容
        confirm_characters: 是否确认创建新角色
        confirm_locations: 是否确认创建新场景
        confirm_items: 是否确认创建新物品
    """
    content: str = Field(..., description="章节内容")
    confirm_characters: bool = Field(True, description="确认创建新角色")
    confirm_locations: bool = Field(True, description="确认创建新场景")
    confirm_items: bool = Field(True, description="确认创建新物品")
    time_records: Optional[List[Dict[str, Any]]] = Field(None, description="Agent Loop 中的时间操作记录")


class RegenerateRequest(BaseModel):
    """
    重新生成请求

    Attributes:
        conversation_id: 对话 ID，用于获取原始编写指令
    """
    conversation_id: str = Field(..., description="对话ID")


async def extract_entities(content: str, context: dict) -> dict:
    """
    从章节内容中提取实体信息

    调用 LLM 分析章节内容，自动识别新出现的角色、场景、物品，
    以及已有角色的特征变化。

    Args:
        content: 章节内容
        context: 故事上下文

    Returns:
        提取结果字典：
        - new_characters: 新角色列表
        - new_locations: 新场景列表
        - new_items: 新物品列表
        - character_changes: 角色变化列表
        - chapter_summary: 章节摘要
    """
    characters = context["characters"]
    locations = context["locations"]
    items = context["items"]

    existing_chars = [c["name"] for c in characters]
    existing_locs = [l["name"] for l in locations]
    existing_items = [i["name"] for i in items]

    prompt = f"""请分析以下故事章节内容，提取其中出现的新角色、新场景、新物品，以及已有角色的特征变化。

## 已有角色
{', '.join(existing_chars) if existing_chars else '无'}

## 已有场景
{', '.join(existing_locs) if existing_locs else '无'}

## 已有物品
{', '.join(existing_items) if existing_items else '无'}

## 章节内容
{content}

## 输出要求
请以 JSON 格式输出，包含以下字段：
{{
    "new_characters": [
        {{
            "name": "角色名",
            "type": "protagonist 或 npc",
            "description": "角色描述"
        }}
    ],
    "new_locations": [
        {{
            "name": "场景名",
            "description": "场景描述",
            "type": "场景类型（如 city, dungeon, forest 等）"
        }}
    ],
    "new_items": [
        {{
            "name": "物品名",
            "description": "物品描述",
            "type": "物品类型（如 weapon, armor, potion 等）"
        }}
    ],
    "character_changes": [
        {{
            "name": "角色名",
            "changes": "特征变化描述"
        }}
    ],
    "chapter_summary": "章节摘要（50-100字）"
}}

请只输出 JSON，不要有其他内容。"""

    try:
        response = await llm_client.chat(
            messages=[{"role": "user", "content": prompt}],
            temperature=0.3,
            max_tokens=2000
        )

        content = response.get("content", "")
        # 处理可能的 markdown 代码块包裹
        if "```json" in content:
            content = content.split("```json")[1].split("```")[0]
        elif "```" in content:
            content = content.split("```")[1].split("```")[0]

        return json.loads(content.strip())
    except Exception as e:
        logger.error(f"Entity extraction failed: {e}")
        return {
            "new_characters": [],
            "new_locations": [],
            "new_items": [],
            "character_changes": [],
            "chapter_summary": ""
        }


# ==================== 实体创建 ====================

def create_characters(session, story_id: str, characters_data: list) -> list:
    """
    批量创建新角色

    Args:
        session: 数据库会话
        story_id: 故事 ID
        characters_data: 角色数据列表

    Returns:
        创建的角色信息列表
    """
    created = []
    for char_data in characters_data:
        character = Character(
            id=generate_id(),
            story_id=story_id,
            name=char_data.get("name"),
            type=char_data.get("type", "npc"),
            description=char_data.get("description"),
            status="active"
        )
        session.add(character)
        created.append({
            "id": character.id,
            "name": character.name,
            "type": character.type
        })
    return created


def create_locations(session, story_id: str, locations_data: list) -> list:
    """
    批量创建新场景

    Args:
        session: 数据库会话
        story_id: 故事 ID
        locations_data: 场景数据列表

    Returns:
        创建的场景信息列表
    """
    created = []
    for loc_data in locations_data:
        location = Location(
            id=generate_id(),
            story_id=story_id,
            name=loc_data.get("name"),
            description=loc_data.get("description"),
            type=loc_data.get("type")
        )
        session.add(location)
        created.append({
            "id": location.id,
            "name": location.name
        })
    return created


def create_items(session, story_id: str, items_data: list) -> list:
    """
    批量创建新物品

    Args:
        session: 数据库会话
        story_id: 故事 ID
        items_data: 物品数据列表

    Returns:
        创建的物品信息列表
    """
    created = []
    for item_data in items_data:
        item = Item(
            id=generate_id(),
            story_id=story_id,
            name=item_data.get("name"),
            description=item_data.get("description"),
            type=item_data.get("type")
        )
        session.add(item)
        created.append({
            "id": item.id,
            "name": item.name
        })
    return created


def get_next_chapter_number(session, story_id: str) -> int:
    """
    获取下一个章节号

    查询当前最大的章节号并加 1，如果是新故事则从 1 开始。

    Args:
        session: 数据库会话
        story_id: 故事 ID

    Returns:
        下一个章节号
    """
    last_chapter = session.query(Chapter).filter(
        Chapter.story_id == story_id
    ).order_by(Chapter.chapter_number.desc()).first()

    return (last_chapter.chapter_number + 1) if last_chapter else 1


# ==================== 时间记录回放 ====================

# ╔══════════════════════════════════════════════════════════════════════════════╗
# ║  时间记录回放 _apply_time_records()                                         ║
# ║                                                                              ║
# ║  在 Agent Loop 中，LLM 可能会调用时间管理工具（advance_time、set_time 等）  ║
# ║  来推进故事时间。但这些操作只是发生在 LLM 的「思维」中，还没有写入数据库。 ║
# ║  这个函数的作用就是把这些「思维中的时间操作」真正回放到数据库里。           ║
# ║                                                                              ║
# ║  核心策略：                                                                  ║
# ║  取 time_records 列表中的最后一条操作记录回放。为什么取最后一条？            ║
# ║  因为 LLM 可能多次推进时间（先推进 3 天，再推进 7 天），我们只需要          ║
# ║  最终的时间状态，不需要中间状态的过渡。                                      ║
# ║                                                                              ║
# ║  无记录时的兜底策略：                                                        ║
# ║  如果 LLM 在整个生成过程中没有调用任何时间工具，默认推进 1 天。             ║
# ║  这是为了确保时间线持续前进，故事不会永远停留在同一天。                     ║
# ║                                                                              ║
# ║  额外操作：                                                                  ║
# ║  1. 从 total_days 反算具体的年月日季节（通过 SeasonManager）                 ║
# ║  2. 创建 ChapterTimeline 记录（章节在时间线上的位置）                        ║
# ║  3. 记录每个角色的时间状态快照（年龄、位置等）                               ║
# ╚══════════════════════════════════════════════════════════════════════════════╝
def _apply_time_records(session, story_id: str, chapter_id: str, chapter_number: int, time_records: list) -> dict:
    """
    回放 Agent Loop 中的时间操作记录到数据库

    策略：取最后一条时间操作记录回放；无记录则默认推进 1 天

    Args:
        session: 数据库会话
        story_id: 故事 ID
        chapter_id: 当前章节 ID
        chapter_number: 当前章节号
        time_records: Agent Loop 中记录的时间操作列表
            [{tool: "advance_time", result: {current_time: {...}, days_span: N, message: "..."}}, ...]

    Returns:
        {"days_span": int, "time_summary": str, "total_days": int}
    """
    from modules.common.models import StoryCalendar, ChapterTimeline
    from modules.time.season_manager import SeasonManager

    # ── 获取或初始化故事日历 ──
    # 故事日历是故事的时间基准，记录当前 total_days
    # 新故事最初没有日历记录，需要初始化
    cal = session.query(StoryCalendar).filter(
        StoryCalendar.story_id == story_id
    ).first()

    if not cal:
        # 初始化时间：故事从第 1 天开始，春季早晨
        cal = StoryCalendar(
            id=generate_id(), story_id=story_id,
            year=1, season="春", month=1, day=1,
            period="morning", total_days=1,
        )
        session.add(cal)

    old_total_days = cal.total_days or 1
    days_span = 0
    time_summary = ""

    if time_records:
        # ── 有时间操作记录：取最后一条 ──
        # LLM 可能调用多次时间工具，但只有最终的生效
        # 这避免了多次推进时的中间状态干扰
        last = time_records[-1]
        result = last.get("result", {})

        if last.get("tool") == "advance_time":
            # advance_time 工具：按指定天数推进
            current = result.get("current_time", {})
            cal.year = current.get("year", cal.year)
            cal.season = current.get("season", cal.season)
            cal.month = current.get("month", cal.month)
            cal.day = current.get("day", cal.day)
            cal.period = current.get("period", cal.period)
            cal.total_days = current.get("total_days", cal.total_days)
            days_span = result.get("days_span", 0)
            time_summary = result.get("message", "")

        elif last.get("tool") == "set_time":
            # set_time 工具：直接设置到指定时间点（可用于闪回或时间跳跃）
            new_time = result.get("new_time", {})
            cal.era = new_time.get("era", cal.era)
            cal.year = new_time.get("year", cal.year)
            cal.season = new_time.get("season", cal.season)
            cal.month = new_time.get("month", cal.month)
            cal.day = new_time.get("day", cal.day)
            cal.period = new_time.get("period", cal.period)
            cal.total_days = new_time.get("total_days", cal.total_days)
            cal.time_description = result.get("description", "")
            days_span = cal.total_days - old_total_days
    else:
        # ── 无时间操作记录：默认推进 1 天 ──
        # 兜底策略：如果 AI 没有主动管理时间，时间仍会自然流逝
        cal.total_days += 1
        cal.day = (cal.day or 1) + 1
        days_span = 1
        time_summary = "默认推进1天（AI未调用时间工具）"

    # ── 从 total_days 反算年月日季节 ──
    # 故事时间的唯一基准是 total_days（总天数），年月日季节都是由此反算的。
    # 这种设计的优点是简单可靠，不需要复杂的日历计算。
    #
    # 换算规则：
    # - 1 年 = 360 天（简化为 12 个月 × 30 天）
    # - 1 季 = 3 个月
    # - 月份 → 季节通过 SeasonManager
    #
    # 为什么用 360 天制？
    # 故事世界不需要与真实世界的公历完全对齐。360 天制计算简单，
    # 适合大多数幻想/历史题材。如果故事需要精确的日历系统，
    # 可以在 SeasonManager 中自定义。
    td = cal.total_days or 1
    cal.year = ((td - 1) // 360) + 1
    cal.month = ((td - 1) % 360) // 30 + 1
    cal.day = (td - 1) % 30 + 1
    cal.season = SeasonManager.get_season_from_month(cal.month)
    cal.current_chapter = chapter_number

    # ── 创建章节时间线 ──
    # ChapterTimeline 记录了每一章在时间线上的位置，包括：
    # - start_total_days: 章节开始时的故事时间
    # - end_total_days: 章节结束时的故事时间
    # - days_span: 时间跨度（这章推进了多少天）
    # 这些数据用于前端的时间线可视化展示
    timeline = ChapterTimeline(
        id=generate_id(), story_id=story_id,
        chapter_id=chapter_id, chapter_number=chapter_number,
        start_total_days=old_total_days,
        end_total_days=cal.total_days,
        days_span=days_span,
        time_summary=time_summary,
        status="confirmed",
    )
    session.add(timeline)

    # ── 记录角色时间状态 ──
    # 每个角色在每章结束时的年龄、位置等状态快照都被记录下来。
    # 这为未来的「闪回」「时间跳跃」「角色年龄追踪」等功能提供数据支持。
    # 仅当时间有实际变化时才记录，避免无意义的重复数据。
    if days_span > 0:
        _record_character_time_states(session, story_id, chapter_number, cal, days_span)

    # ── 统一提交 ──
    # 一次性提交所有变更（日历 + 时间线 + 角色状态），保持事务原子性
    session.commit()

    return {
        "days_span": days_span,
        "time_summary": time_summary,
        "total_days": cal.total_days,
    }


# ╔══════════════════════════════════════════════════════════════════════════════╗
# ║  角色时间状态记录 _record_character_time_states()                            ║
# ║                                                                              ║
# ║  每次时间推进后，为每个活跃角色创建一条时间状态快照。                       ║
# ║                                                                              ║
# ║  为什么需要这个功能？                                                        ║
# ║  1. 角色年龄追踪 —— 跨越多年的故事中，角色年龄会变化                        ║
# ║  2. 闪回支持 —— 回到过去的章节时，需要知道角色当时的状态                    ║
# ║  3. 时间线可视化 —— 展示每个角色在故事时间轴上的位置变化                    ║
# ║                                                                              ║
# ║  年龄计算策略：                                                              ║
# ║  从角色的 EntityFeature 中查找包含 "age" 或 "年龄" 的特征定义。              ║
# ║  这是因为年龄是自定义特征（在特征管理页面定义），而非固定字段。              ║
# ║  如果找到数字类型的年龄值，按 360 天 = 1 年的换算比例增量。                  ║
# ╚══════════════════════════════════════════════════════════════════════════════╝
def _record_character_time_states(session, story_id: str, chapter_number: int, cal, days_span: int):
    """
    记录所有活跃角色在指定时间点的状态快照

    遍历故事中所有 active 角色，查询其年龄特征值，
    并为每个角色创建一条 CharacterTimeState 记录。

    Args:
        session: 数据库会话
        story_id: 故事 ID
        chapter_number: 当前章节号
        cal: StoryCalendar 对象（已更新）
        days_span: 时间跨度（天）
    """
    from modules.common.models import Character, CharacterTimeState, EntityFeature
    from modules.common.utils import generate_id

    characters = session.query(Character).filter(
        Character.story_id == story_id,
        Character.status == "active"
    ).all()

    for character in characters:
        # ── 第一步：从 EntityFeature 中查找年龄特征 ──
        # 年龄不是 Character 表的固定字段，而是特征系统中的一个自定义特征。
        # 我们遍历角色的所有特征值，查找 feature_path 包含 "age" 或 "年龄" 的特征。
        age = None
        age_features = session.query(EntityFeature).filter(
            EntityFeature.story_id == story_id,
            EntityFeature.entity_type == "character",
            EntityFeature.entity_id == character.id,
        ).all()

        for af in age_features:
            # 特征路径的命名惯例：通常为 "group_id.feature_id"
            # 检查是否包含年龄相关关键词（支持中英文）
            path_lower = (af.feature_path or "").lower()
            if "age" in path_lower or "年龄" in path_lower:
                try:
                    # 特征值以 JSON 字符串存储，需要反序列化
                    fv = json.loads(af.feature_value) if af.feature_value else None
                except (json.JSONDecodeError, TypeError):
                    fv = af.feature_value

                # 年龄值可能是数字或字符串数字
                if isinstance(fv, (int, float)):
                    age = int(fv)
                    break
                elif isinstance(fv, str) and fv.strip().lstrip('-').isdigit():
                    age = int(fv.strip())
                    break

        # ── 第二步：增量年龄计算 ──
        # 如果时间推进跨越了完整的年份（360 天），年龄相应增加
        # 注意：这里只计算整年增量，不满一年的部分忽略
        if age is not None and days_span > 0:
            years_passed = days_span // 360
            if years_passed > 0:
                age += years_passed

        # ── 第三步：构建人类可读的描述文本 ──
        # 用于前端展示和 LLM 上下文注入
        time_parts = []
        if cal.era:
            time_parts.append(str(cal.era))
        if cal.year:
            time_parts.append(f"第{cal.year}年")
        if cal.season:
            time_parts.append(cal.season)
        if cal.month:
            time_parts.append(f"{cal.month}月")
        if cal.day:
            time_parts.append(f"{cal.day}日")
        if cal.period:
            time_parts.append(cal.period)

        time_str = " ".join(time_parts) if time_parts else f"第{cal.total_days}天"
        age_str = f"，年龄约{age}" if age is not None else ""
        description = f"第{chapter_number}章时{character.name}{age_str}，故事时间：{time_str}"

        # ── 第四步：尝试从角色关系中推断当前场景 ──
        # 如果角色有 "at" / "位于" / "在" / "located_in" 类型的关系，
        # 可以推断出角色当前所在的场景。
        # 注意：这是一个近似推断，不保证准确。
        location_id = None
        try:
            from modules.common.models import CharacterRelationship
            rel = session.query(CharacterRelationship).filter(
                CharacterRelationship.story_id == story_id,
                (CharacterRelationship.character_id_1 == character.id) |
                (CharacterRelationship.character_id_2 == character.id),
                CharacterRelationship.relationship_type.in_(["at", "位于", "在", "located_in"])
            ).first()
            if rel:
                location_id = rel.character_id_2 if rel.character_id_1 == character.id else rel.character_id_1
        except Exception:
            pass  # 异常时保持 location_id = None

        # ── 第五步：创建时间状态记录 ──
        state = CharacterTimeState(
            id=generate_id(),
            story_id=story_id,
            character_id=character.id,
            chapter_number=chapter_number,
            total_days=cal.total_days,
            era=cal.era,
            year=cal.year,
            season=cal.season,
            month=cal.month,
            day=cal.day,
            period=cal.period,
            location_id=location_id,
            age=age,
            status="active",
            description=description,
        )
        session.add(state)


# ==================== 上下文压缩 ====================

# ╔══════════════════════════════════════════════════════════════════════════════╗
# ║  对话历史压缩 _compact_history()                                            ║
# ║                                                                              ║
# ║  为什么需要压缩？                                                            ║
# ║  每次 Agent Loop 调用 LLM 时，都需要把整个对话历史传给 API。随着对话进行，  ║
# ║  历史消息越积越多，token 消耗越来越大。当超过限制时，需要压缩。             ║
# ║                                                                              ║
# ║  压缩策略：「掐头去尾，中间摘要」                                            ║
# ║  - 保留头部（前 3 条）：包含初始的 system prompt 和最早的对话上下文         ║
# ║  - 保留尾部（后 17 条）：最近的工作消息，包含最新的用户指令和 AI 回复       ║
# ║  - 中间部分（被裁掉的消息）：用一条简短的摘要消息替代                      ║
# ║                                                                              ║
# ║  为什么不直接丢弃？                                                          ║
# ║  LLM 的注意力机制对位置敏感。直接丢弃中间消息会导致 LLM 丢失对之前讨论      ║
# ║  内容的感知。一条摘要消息虽然信息量有限，但至少告诉 LLM 「这里有些内容      ║
# ║  被省略了」，避免它产生困惑。                                                ║
# ║                                                                              ║
# ║  为什么用 20 条作为限制？                                                    ║
# ║  这是一个经验值。对于故事编写场景，一次对话通常 5-10 轮（用户编写 →         ║
# ║  AI 生成 → 用户修改 → ...）。20 条足够覆盖大部分场景。                     ║
# ║                                                                              ║
# ║  可能的改进方向：                                                            ║
# ║  1. 使用 LLM 对中间消息做真正的语义摘要（而非简单的计数报告）               ║
# ║  2. 基于 token 数而非消息数做压缩触发                                       ║
# ║  3. 给早期消息分配更低的注意力权重                                          ║
# ╚══════════════════════════════════════════════════════════════════════════════╝
def _compact_history(history: List[Dict[str, Any]], max_messages: int = 20) -> List[Dict[str, Any]]:
    """
    简化版上下文压缩

    策略：保留头部（初始上下文）和尾部（当前工作），中间裁掉

    注意：这是简化实现。完整的实现应该用 LLM 对中间部分做语义摘要，
    而不是简单计算消息条数。

    Args:
        history: 对话历史列表
        max_messages: 最大消息数

    Returns:
        压缩后的对话历史
    """
    if len(history) <= max_messages:
        return history

    keep_head, keep_tail = 3, max_messages - 3
    head = history[:keep_head]
    tail = history[-keep_tail:]

    # 中间部分生成摘要
    middle = history[keep_head:-keep_tail]
    summary = f"[已省略 {len(middle)} 条消息]"

    return head + [{"role": "user", "content": summary}] + tail


# ==================== Agent Loop 配置 ====================

# 工具调用次数限制（防止无限循环）
MAX_TOOL_CALLS = 5


# ==================== Agent Loop 共享逻辑 ====================

# ╔══════════════════════════════════════════════════════════════════════════════╗
# ║  █████╗  ██████╗ ███████╗███╗   ██╗████████╗    ██╗      ██████╗  ██████╗ ██████╗  ║
# ║  ██╔══██╗██╔════╝ ██╔════╝████╗  ██║╚══██╔══╝    ██║     ██╔═══██╗██╔═══██╗██╔══██╗ ║
# ║  ███████║██║  ███╗█████╗  ██╔██╗ ██║   ██║       ██║     ██║   ██║██║   ██║██████╔╝ ║
# ║  ██╔══██║██║   ██║██╔══╝  ██║╚██╗██║   ██║       ██║     ██║   ██║██║   ██║██╔═══╝  ║
# ║  ██║  ██║╚██████╔╝███████╗██║ ╚████║   ██║       ███████╗╚██████╔╝╚██████╔╝██║      ║
# ║  ╚═╝  ╚═╝ ╚═════╝ ╚══════╝╚═╝  ╚═══╝   ╚═╝       ╚══════╝ ╚═════╝  ╚═════╝ ╚═╝      ║
# ║                                                                              ║
# ║  这是整个系统的核心引擎！它实现了一个完整的 Agent Loop（智能体循环），       ║
# ║  让 LLM 可以像人类作者一样主动查询参考资料，而不是被动地等待指令。           ║
# ║                                                                              ║
# ║  被 /chat 和 /regenerate 两个端点共用，避免代码重复。                        ║
# ╚══════════════════════════════════════════════════════════════════════════════╝
# ╔══════════════════════════════════════════════════════════════════════════════╗
# ║  Agent Loop 完整数据流                                                      ║
# ║                                                                              ║
# ║  开始                                                                        ║
# ║    │                                                                         ║
# ║    ▼                                                                         ║
# ║  ┌──────────────────────────────────────┐                                  ║
# ║  │  消息组合                              │                                  ║
# ║  │  [system prompt]                      │                                  ║
# ║  │  + [压缩后的对话历史]                   │                                  ║
# ║  │  + [用户最新消息]                      │                                  ║
# ║  └────────────┬─────────────────────────┘                                  ║
# ║               │                                                              ║
# ║               ▼                                                              ║
# ║  ┌──────────────────────────────────────┐                                  ║
# ║  │  调用 LLM (chat)                      │                                  ║
# ║  │  tools=STORY_TOOLS (10个可用工具)     │                                  ║
# ║  │  tool_choice="auto" (LLM自主选择)     │                                  ║
# ║  └────────────┬─────────────────────────┘                                  ║
# ║               │                                                              ║
# ║               ▼                                                              ║
# ║  ┌──────────────────────────────────────┐                                  ║
# ║  │  检查响应                              │                                  ║
# ║  │  ┌─────────────┐   ┌──────────────┐   │                                  ║
# ║  │  │ 有 tool_calls│   │ 无 tool_calls│   │                                  ║
# ║  │  │  → 执行工具  │   │  → 最终内容  │   │                                  ║
# ║  │  └──────┬──────┘   └──────┬───────┘   │                                  ║
# ║  └─────────┼─────────────────┼───────────┘                                  ║
# ║            │                 │                                                ║
# ║            ▼                 ▼                                                ║
# ║  ┌──────────────────┐  ┌─────────────┐                                     ║
# ║  │ 是否超过 5 次？   │  │ yield content│                                     ║
# ║  │ 是 → 移除工具重试 │  │ yield done    │                                     ║
# ║  │ 否 → 继续循环    │  └─────────────┘                                     ║
# ║  └──────────────────┘                                                        ║
# ║            │                                                                  ║
# ║            ▼                                                                  ║
# ║  ┌──────────────────────────────────────┐                                  ║
# ║  │  执行工具调用                          │                                  ║
# ║  │  1. yield tool_call (通知前端)        │                                  ║
# ║  │  2. tool_handlers.handle_tool_call()  │                                  ║
# ║  │  3. yield tool_result (返回结果)      │                                  ║
# ║  │  4. 追加 tool 消息到 messages         │                                  ║
# ║  └────────────┬─────────────────────────┘                                  ║
# ║               │                                                              ║
# ║               └──→ 回到「调用 LLM」步骤（继续循环）                         ║
# ║                                                                              ║
# ╚══════════════════════════════════════════════════════════════════════════════╝
async def _agent_loop_generate(
    system_prompt: str,
    user_message: str,
    history: List[Dict[str, Any]],
    tool_handlers: StoryToolHandlers,
) -> AsyncGenerator[dict, None]:
    """
    共享的 Agent Loop 生成器 — 被 /chat 和 /regenerate 共用

    这是一个 async generator，通过 yield 逐步输出 SSE 事件。
    调用方（FastAPI 端点）将这些事件包装为 SSE 响应流发送给前端。

    内部处理：
    - 消息组合（system + history + user）
    - LLM 调用（带工具定义）
    - 工具调用循环（最多 5 次迭代）
    - 响应内容收集
    - SSE 事件通知

    参数说明：
    - system_prompt: 系统提示词，由 prompt_assembler 组装，包含身份设定、工具定义和上下文索引
    - user_message: 用户的编写指令
    - history: 该对话的历史消息列表（可能已被 _compact_history 压缩）
    - tool_handlers: 故事工具处理器实例，负责执行所有故事相关的工具调用

    Yields 的 SSE 事件类型：
    ┌──────────────┬──────────────────────────────────────────────────────────┐
    │ type         │ 说明                                                     │
    ├──────────────┼──────────────────────────────────────────────────────────┤
    │ content      │ LLM 生成的文本片段，逐段输出                              │
    │ tool_call    │ LLM 请求调用某个工具（含工具名和参数）                    │
    │ tool_result  │ 工具执行后的返回结果                                     │
    │ warning      │ 警告信息（如工具调用次数超限）                           │
    │ done         │ 生成完成（含完整内容，供后续使用）                       │
    └──────────────┴──────────────────────────────────────────────────────────┘
    """
    # ═══════════════════════════════════════════════════════════════════════
    #  第一步：消息组合
    # ═══════════════════════════════════════════════════════════════════════
    # 最终发送给 LLM 的消息列表结构：
    #
    #   [0] {"role": "system",  "content": system_prompt}
    #      └── 系统提示词：身份设定 + 写作规则 + 故事状态摘要 + 工具定义
    #          （通常在 2000-3000 tokens 之间，随故事进行会增加）
    #
    #   [1..N] {"role": "user", "content": "..."}
    #          {"role": "assistant", "content": "..."}
    #      └── 压缩后的对话历史（已被 _compact_history 处理）
    #          保留前 3 条和后 17 条，中间用摘要替代
    #
    #   [N+1] {"role": "user", "content": user_message}
    #      └── 用户最新的编写指令
    #
    messages = [{"role": "system", "content": system_prompt}]

    # 压缩并添加对话历史
    compressed = _compact_history(history, max_messages=20)
    messages.extend(compressed)
    messages.append({"role": "user", "content": user_message})

    # ═══════════════════════════════════════════════════════════════════════
    #  工具调用计数器
    # ═══════════════════════════════════════════════════════════════════════
    # 追踪本轮循环中 LLM 一共发起了多少次工具调用。
    # 注意：每次 LLM 响应可能包含多个 tool_calls（并行调用），
    # 这里按总调用次数统计，而非循环轮数。
    tool_call_count = 0

    # 累积最终生成的内容文本
    full_content = ""

    # ═══════════════════════════════════════════════════════════════════════
    #  主循环：Agent Loop
    # ═══════════════════════════════════════════════════════════════════════
    # 循环条件：LLM 返回 tool_calls 就继续，否则结束。
    # 每次循环的流程：
    #   1. 调用 llm_client.chat()（非流式！）
    #   2. 检查响应中是否有 tool_calls
    #   3. 有 → 执行工具 → 追加结果到 messages → 继续循环
    #   4. 无 → 输出最终内容 → 结束循环
    #
    # 为什么 Agent Loop 中用 chat() 而非 chat_stream()？
    # 工具调用循环中，我们需要等待 LLM 的完整响应来判断是否有 tool_calls。
    # 流式 API 虽然能提前看到内容，但 tool_calls 需要累积完才知道。
    # 所以循环内用同步 chat()，只有最终内容才通过 stream 发给前端。
    while True:
        # ──────────────────────────────────────────────────────────────
        #  LLM 调用
        # ──────────────────────────────────────────────────────────────
        response = await llm_client.chat(
            messages=messages,
            tools=STORY_TOOLS,      # 10 个故事相关工具（get_character, search_memories 等）
            tool_choice="auto",      # "auto" = LLM 自主决定是否调用工具
            temperature=0.7,         # 中等温度，兼顾创意和一致性
            max_tokens=4096,         # 单次响应的最大 token 数
        )

        tool_calls = response.get("tool_calls")

        # ──────────────────────────────────────────────────────────────
        #  情况 A：LLM 请求调用工具
        # ──────────────────────────────────────────────────────────────
        if tool_calls:
            tool_call_count += len(tool_calls)

            # ── 安全检查：工具调用次数限制 ──
            # 防止 LLM 进入无限工具调用循环（这确实会发生，尤其是复杂 prompt 下）
            if tool_call_count > MAX_TOOL_CALLS:
                yield {
                    "type": "warning",
                    "message": f"已达到工具调用次数上限（{MAX_TOOL_CALLS}次），基于已有信息生成内容。"
                }
                # 移除所有工具定义，强制 LLM 只用已有信息生成
                response = await llm_client.chat(
                    messages=messages,
                    tools=None,       # ← 关键：不再提供工具
                    temperature=0.7,
                    max_tokens=4096,
                )
                if response.get("content"):
                    full_content = response["content"]
                    yield {"type": "content", "content": full_content}
                break

            # ── 将 LLM 的 tool_calls 响应追加到消息列表 ──
            # 这是 OpenAI API 的要求：下一次调用时需要包含上一次的 tool_calls
            # 否则 LLM 会不知道之前请求过什么工具
            messages.append({
                "role": "assistant",
                "content": response.get("content", ""),
                "tool_calls": tool_calls,
            })

            # LLM 可能在返回 tool_calls 的同时也返回了文本内容
            # （例如 "让我查一下角色的信息..." 然后调用工具）
            if response.get("content"):
                yield {"type": "content", "content": response["content"]}

            # ── 执行每一个工具调用 ──
            for tc in tool_calls:
                tool_name = tc["function"]["name"]
                tool_input = json.loads(tc["function"]["arguments"])

                # 通知前端：LLM 正在调用 X 工具
                yield {"type": "tool_call", "name": tool_name, "input": tool_input}

                # 实际执行工具（同步方法，但内部可能涉及数据库查询）
                tool_result = tool_handlers.handle_tool_call(tool_name, tool_input)

                # 通知前端：工具返回结果
                # 结果截断到 500 字符：避免 SSE 消息过大，前端只需要知道大概结果
                yield {"type": "tool_result", "name": tool_name, "result": tool_result[:500]}

                # 将工具结果以 "tool" 角色追加到消息列表
                # 这是 Agent Loop 的核心：LLM 看到工具结果后，可以继续推理
                messages.append({
                    "role": "tool",
                    "tool_call_id": tc["id"],
                    "content": tool_result,
                })

            # 继续循环，让 LLM 基于工具结果做下一步判断
            continue

        # ──────────────────────────────────────────────────────────────
        #  情况 B：LLM 直接返回内容（无工具调用）
        # ──────────────────────────────────────────────────────────────
        # 这是最理想的情况：LLM 已经收集了足够的信息，可以生成最终内容了
        if response.get("content"):
            full_content = response["content"]
            yield {"type": "content", "content": full_content}

        # 结束 Agent Loop
        break

    # ═══════════════════════════════════════════════════════════════════════
    #  生成完成
    # ═══════════════════════════════════════════════════════════════════════
    # 发送完成事件，包含完整内容供调用方使用（如保存到对话历史）
    # 注意：此时还不保存到数据库，要等用户点击「确认保存」按钮
    yield {"type": "done", "full_content": full_content}


# ==================== API 端点 ====================

# ╔══════════════════════════════════════════════════════════════════════════════╗
# ║  POST /chat — 故事编写对话入口                                              ║
# ║                                                                              ║
# ║  这是系统最核心的 API 端点。用户在这里输入编写指令，通过 Agent Loop          ║
# ║  生成故事章节内容，通过 SSE 流式返回给前端。                                ║
# ║                                                                              ║
# ║  处理流程（从请求到响应）：                                                  ║
# ║                                                                              ║
# ║  1. 对话管理                                                                ║
# ║     - 创建或获取 conversation_id（用于多轮对话）                             ║
# ║     - 从 _conversation_contexts 中获取历史消息                              ║
# ║                                                                              ║
# ║  2. 上下文构建（LightweightContextBuilder）                                  ║
# ║     - 查询故事中的角色列表（仅名称和类型，~50 tokens）                      ║
# ║     - 查询场景列表（仅名称）                                                ║
# ║     - 查询规则索引（仅名称和分类）                                          ║
# ║     - 查询记忆索引（每个角色最近 3 条）                                     ║
# ║     - 查询伏笔/任务摘要                                                     ║
# ║     - 查询当前可用角色（NPCSchedule 按时段+场景过滤）                       ║
# ║     输出：轻量级上下文字典（约 500 tokens）                                 ║
# ║                                                                              ║
# ║  3. System Prompt 组装（assemble_system_prompt）                             ║
# ║     - 身份设定：你是一个故事编写助手                                        ║
# ║     - 写作原则：保持一致性、渐进式揭示                                      ║
# ║     - 故事状态：当前进度、已创建的角色/场景/物品                            ║
# ║     - 上下文索引：角色列表、场景列表、规则索引、记忆索引                    ║
# ║     - 工具定义：10 个可用工具的 JSON Schema                                 ║
# ║     输出：完整的 system prompt 字符串（约 2500 tokens）                     ║
# ║                                                                              ║
# ║  4. Agent Loop（_agent_loop_generate）                                       ║
# ║     - LLM 自主决定是否调用工具获取详细信息                                  ║
# ║     - 最多 5 次工具调用                                                    ║
# ║     - 通过 yield 逐步输出 SSE 事件                                          ║
# ║                                                                              ║
# ║  5. SSE 响应流                                                              ║
# ║     - 每个事件以 "data: {json}\n\n" 格式发送                                ║
# ║     - 前端通过 EventSource 或 fetch+ReadableStream 解析                      ║
# ║                                                                              ║
# ║  6. 对话历史更新                                                            ║
# ║     - 将用户消息和 AI 回复追加到对话上下文                                  ║
# ║     - 为可能的「重新生成」请求保留上下文                                    ║
# ║                                                                              ║
# ║  注意：此时不创建章节！章节在用户点击「确认保存」后才创建（/chat/confirm）  ║
# ╚══════════════════════════════════════════════════════════════════════════════╝
@router.post("/chat")
async def story_chat(story_id: str, request: ChatRequest):
    """
    故事编写对话（流式输出，支持工具调用）

    接收用户的编写指令，通过 Agent Loop 生成章节内容。
    LLM 可以主动调用工具获取角色、场景、记忆等详细信息。

    流式输出格式（SSE）：
    - data: {"type": "content", "content": "..."}  -- 文本片段
    - data: {"type": "tool_call", "name": "...", "input": {...}}  -- 工具调用
    - data: {"type": "tool_result", "name": "...", "result": "..."}  -- 工具结果
    - data: {"type": "done", "word_count": N, "conversation_id": "..."}  -- 完成
    - data: {"type": "error", "message": "..."}  -- 错误

    Args:
        story_id: 故事 ID（路径参数）
        request: 对话请求体

    Returns:
        StreamingResponse（SSE 流）
    """
    # ── 第一步：对话管理 ──
    # 如果用户提供了 conversation_id，续接已有对话
    # 否则创建新对话
    conversation_id = request.conversation_id or generate_id()
    if conversation_id not in _conversation_contexts:
        _conversation_contexts[conversation_id] = []
        _touch_lru(conversation_id)
        _cleanup_conversations()

    # ── 第二步：构建轻量级上下文 ──
    # LightweightContextBuilder 负责收集当前故事的摘要信息，
    # 包括角色列表、场景列表、规则索引、记忆索引等。
    # 这些都是轻量级数据（~500 tokens），用于注入 System Prompt。
    builder = LightweightContextBuilder(story_id)
    context = builder.build_context(request.message)

    # ── 第三步：组装 System Prompt ──
    # prompt_assembler 将上下文信息 + 工具定义 + 身份设定
    # 组装成一个完整的 System Prompt 字符串。
    system_prompt = assemble_system_prompt(context, tools=STORY_TOOLS)

    # ── 第四步：初始化工具处理器 ──
    # StoryToolHandlers 封装了所有工具的执行逻辑，
    # 内部包含数据库查询、向量搜索、一致性检查等功能。
    tool_handlers = StoryToolHandlers(story_id)

    # ── 第五步：构建 SSE 事件生成器 ──
    async def event_generator() -> AsyncGenerator[str, None]:
        """SSE 事件生成器（使用共享 Agent Loop）"""
        history = _conversation_contexts[conversation_id]
        _touch_lru(conversation_id)
        full_content = ""

        try:
            # 进入 Agent Loop，逐事件处理
            async for event in _agent_loop_generate(
                system_prompt=system_prompt,
                user_message=request.message,
                history=history,
                tool_handlers=tool_handlers,
            ):
                if event["type"] == "done":
                    # done 事件存下 full_content，但不立即发送
                    # 等后续处理完对话历史后再发送最终 done 事件
                    full_content = event["full_content"]
                elif event["type"] == "warning":
                    # 警告事件单独处理（也是 SSE 格式）
                    yield f"data: {json.dumps(event)}\n\n"
                else:
                    # 其他事件（content/tool_call/tool_result）直接转发
                    yield f"data: {json.dumps(event)}\n\n"

            tool_handlers.close()

            # ── 第六步：更新对话历史 ──
            # 保存用户消息和 AI 回复，为后续对话和「重新生成」保留上下文
            _conversation_contexts[conversation_id].append({
                "role": "user",
                "content": request.message,
            })
            _conversation_contexts[conversation_id].append({
                "role": "assistant",
                "content": full_content,
            })

            # ── 发送完成事件 ──
            # 包含 word_count（用于前端统计）和 conversation_id（用于后续操作）
            yield f"data: {json.dumps({'type': 'done', 'word_count': len(full_content), 'conversation_id': conversation_id})}\n\n"

        except Exception as e:
            logger.error(f"Chat generation failed: {e}", exc_info=True)
            tool_handlers.close()
            yield f"data: {json.dumps({'type': 'error', 'message': str(e)})}\n\n"

    # ── 返回 SSE 流式响应 ──
    # 关键响应头：
    # - media_type: "text/event-stream" — 告知浏览器这是一个 SSE 流
    # - Cache-Control: "no-cache" — 禁止浏览器缓存，防止中断
    # - Connection: "keep-alive" — 保持长连接
    # - X-Accel-Buffering: "no" — 禁用 Nginx 缓冲（如果有反向代理）
    return StreamingResponse(
        event_generator(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no",
        },
    )


# ╔══════════════════════════════════════════════════════════════════════════════╗
# ║  POST /chat/confirm — 确认保存章节（两阶段架构的第二阶段）                    ║
# ║                                                                              ║
# ║  用户阅读完 AI 生成的内容后，点击「确认保存」按钮触发此端点。              ║
# ║  这是两阶段架构的「确认」阶段，负责：                                      ║
# ║                                                                              ║
# ║  1. 章节持久化                                                              ║
# ║     - 从内容中解析标题（# 开头的第一行为标题）                             ║
# ║     - 计算章节号（自增）                                                   ║
# ║     - 保存到 chapters 表，状态为 "saved"                                   ║
# ║                                                                              ║
# ║  2. 实体提取（关键步骤！）                                                  ║
# ║     - 调用 LLM 分析章节内容                                               ║
# ║     - 提取新出现的角色、场景、物品                                         ║
# ║     - 检测已有角色的特征变化                                               ║
# ║     - 生成章节摘要（50-100 字）                                            ║
# ║     - 根据用户的确认选项（confirm_characters/locations/items）创建实体      ║
# ║                                                                              ║
# ║  3. 时间回放                                                                ║
# ║     - 接收前端传来的 time_records（Agent Loop 中的时间操作记录）            ║
# ║     - 回放时间操作到 StoryCalendar                                          ║
# ║     - 创建 ChapterTimeline（章节在时间线上的位置）                          ║
# ║     - 记录角色时间状态快照                                                  ║
# ║                                                                              ║
# ║  4. 事件/任务触发检查                                                       ║
# ║     - 时间推进后，检查是否有到期的事件或任务                                ║
# ║     - 自动将到期的 events 从 "pending" 变为 "active"                        ║
# ║     - 自动将到期的 quests 从 "locked" 变为 "ready"                          ║
# ║                                                                              ║
# ║  为什么不在生成阶段就做这些？                                                ║
# ║  - 用户可能对生成的内容不满意，点击「重新生成」                            ║
# ║  - 实体提取消耗 tokens，确认前做是浪费                                     ║
# ║  - 让用户有机会选择是否创建提取出的新实体                                  ║
# ╚══════════════════════════════════════════════════════════════════════════════╝
@router.post("/chat/confirm")
async def confirm_chapter(story_id: str, request: ConfirmRequest):
    """
    确认保存章节

    处理流程：
    1. 创建章节（解析标题、计算章节号）
    2. 调用 LLM 从章节内容中提取新实体（角色、场景、物品）
    3. 根据用户确认创建新实体
    4. 更新章节摘要和状态为「已保存」
    5. 回放时间操作记录

    Args:
        story_id: 故事 ID
        request: 确认请求体

    Returns:
        保存结果，包含创建的实体信息
    """
    session = get_session(story_id)
    try:
        # ═══════════════════════════════════════════════════════════════════
        #  步骤 1：创建章节
        # ═══════════════════════════════════════════════════════════════════
        # 解析标题：支持 Markdown 格式的 # 标题
        # 如果内容以 "# " 开头，取第一行为标题，剩余部分为正文
        content = request.content
        next_chapter_number = get_next_chapter_number(session, story_id)
        title = f"第{next_chapter_number}章"
        if content.startswith("# "):
            lines = content.split("\n", 1)
            title = lines[0].replace("# ", "").strip()
            content = lines[1].strip() if len(lines) > 1 else ""

        # 创建章节记录
        chapter = Chapter(
            id=generate_id(),
            story_id=story_id,
            chapter_number=next_chapter_number,
            title=title,
            content=content,
            status="saved",
            word_count=len(content)
        )
        session.add(chapter)
        session.commit()

        # ═══════════════════════════════════════════════════════════════════
        #  步骤 2：构建实体提取上下文
        # ═══════════════════════════════════════════════════════════════════
        # 收集已有的角色、场景、物品列表，告诉 LLM 哪些是已经存在的
        # 这样 LLM 就不会把已有角色误判为新角色
        context = {
            "characters": [
                {"name": c.name}
                for c in session.query(Character).filter(
                    Character.story_id == story_id,
                    Character.status == "active"
                ).all()
            ],
            "locations": [
                {"name": l.name}
                for l in session.query(Location).filter(
                    Location.story_id == story_id
                ).all()
            ],
            "items": [
                {"name": i.name}
                for i in session.query(Item).filter(
                    Item.story_id == story_id
                ).all()
            ],
        }

        # ═══════════════════════════════════════════════════════════════════
        #  步骤 3：调用 LLM 提取实体
        # ═══════════════════════════════════════════════════════════════════
        # 使用专门的提取 prompt，temperature=0.3（低温度，确保准确性）
        # 提取结果包含：新角色、新场景、新物品、角色变化、章节摘要
        extraction_result = await extract_entities(chapter.content, context)

        # ═══════════════════════════════════════════════════════════════════
        #  步骤 4：根据用户确认创建实体
        # ═══════════════════════════════════════════════════════════════════
        # 用户可以在前端选择是否创建新实体
        # 有些提取结果用户可能不想创建（如误提取的实体）
        created_entities = {
            "characters": [],
            "locations": [],
            "items": []
        }

        if request.confirm_characters and extraction_result.get("new_characters"):
            created_entities["characters"] = create_characters(
                session, story_id, extraction_result["new_characters"]
            )

        if request.confirm_locations and extraction_result.get("new_locations"):
            created_entities["locations"] = create_locations(
                session, story_id, extraction_result["new_locations"]
            )

        if request.confirm_items and extraction_result.get("new_items"):
            created_entities["items"] = create_items(
                session, story_id, extraction_result["new_items"]
            )

        # 更新章节摘要
        if extraction_result.get("chapter_summary"):
            chapter.summary = extraction_result["chapter_summary"]
            session.commit()

        # ═══════════════════════════════════════════════════════════════════
        #  步骤 5：时间处理 — 回放 Agent Loop 中的时间操作
        # ═══════════════════════════════════════════════════════════════════
        # 在 Agent Loop 中，LLM 可能调用了 advance_time 或 set_time 工具
        # 但这些操作只是发生在 LLM 的返回值中，还没有写入数据库
        # 前端在 confirm 时通过 request.time_records 把这些记录传回来
        #
        # time_records 的结构：
        # [{"tool": "advance_time", "result": {"current_time": {...}, "days_span": 3, ...}}, ...]
        time_records = request.time_records or []
        time_info = _apply_time_records(session, story_id, chapter.id, chapter.chapter_number, time_records)

        # ═══════════════════════════════════════════════════════════════════
        #  步骤 6：触发检查（待实现）
        # ═══════════════════════════════════════════════════════════════════
        # TODO: 时间推进后检查是否有到期的事件/任务
        # 例如：故事设置第 5 天触发「神秘人出现」事件，
        # 当前时间推进到第 5 天后，该事件应自动激活。
        # 查询 events 表中 trigger_total_days <= 当前 total_days
        # 且 status == "pending" 的记录，将其 status 改为 "active"。
        # 类似地，检查 quests 表中的 start_total_days。

        return {
            "success": True,
            "chapter_id": chapter.id,
            "chapter_number": chapter.chapter_number,
            "title": chapter.title,
            "word_count": chapter.word_count,
            "created_entities": created_entities,
            "character_changes": extraction_result.get("character_changes", []),
            "chapter_summary": chapter.summary,
            "time_info": time_info,
        }

    except HTTPException:
        raise
    except Exception as e:
        session.rollback()
        logger.error(f"Chapter confirm failed: {e}")
        raise HTTPException(status_code=500, detail=str(e))
    finally:
        session.close()


# ╔══════════════════════════════════════════════════════════════════════════════╗
# ║  POST /chat/regenerate — 重新生成章节                                       ║
# ║                                                                              ║
# ║  当用户对 AI 生成的内容不满意时，可以点击「重新生成」按钮。                ║
# ║  此端点使用相同的对话上下文 + 原始编写指令，让 LLM 重新生成一次。          ║
# ║                                                                              ║
# ║  与 /chat 的区别：                                                          ║
# ║  1. 必须提供 conversation_id（需要知道原始上下文）                          ║
# ║  2. 自动移除上一轮助手回复（保留用户消息）                                  ║
# ║  3. 使用特殊的重新生成指令（提示 LLM 用不同的表达方式）                     ║
# ║                                                                              ║
# ║  注意：此时不创建章节！同样要等用户确认后才保存。                           ║
# ╚══════════════════════════════════════════════════════════════════════════════╝
@router.post("/chat/regenerate")
async def regenerate_chapter(story_id: str, request: RegenerateRequest):
    """
    重新生成章节（流式输出）

    使用相同的对话上下文重新生成章节内容。
    会移除上一轮的助手回复，然后用「重新生成」的指令再次调用 LLM。

    Args:
        story_id: 故事 ID
        request: 重新生成请求体

    Returns:
        StreamingResponse（SSE 流）
    """
    # ── 获取对话历史 ──
    conversation_id = request.conversation_id
    if conversation_id not in _conversation_contexts:
        raise HTTPException(status_code=404, detail="Conversation not found")

    history = _conversation_contexts[conversation_id]
    _touch_lru(conversation_id)
    if not history:
        raise HTTPException(status_code=400, detail="No conversation history")

    # ── 找到最后一条用户消息 ──
    # 这就是原始的编写指令，需要用来重新生成
    last_user_message = None
    for msg in reversed(history):
        if msg["role"] == "user":
            last_user_message = msg["content"]
            break

    if not last_user_message:
        raise HTTPException(status_code=400, detail="No user message found")

    # ── 移除上一轮助手回复 ──
    # 只移除 assistant 角色的消息，保留用户消息
    # 这样 LLM 在看到历史时不会混淆（不会同时看到旧回复和新生成的回复）
    while history and history[-1]["role"] == "assistant":
        history.pop()

    # ── 构建上下文（与 /chat 相同流程） ──
    builder = LightweightContextBuilder(story_id)
    context = builder.build_context(last_user_message)

    # 组装 System Prompt
    system_prompt = assemble_system_prompt(context, tools=STORY_TOOLS)

    # 初始化工具处理器
    tool_handlers = StoryToolHandlers(story_id)

    # ── 重新生成指令 ──
    # 提示 LLM 保持相同的故事情节走向，但使用不同的表达方式
    # 这样不会产生完全不同的内容，而是同一故事的另一种写法
    regenerate_message = f"请重新生成上一章的内容，保持相同的情节走向但使用不同的表达方式。原始指令：{last_user_message}"

    async def event_generator() -> AsyncGenerator[str, None]:
        """SSE 事件生成器（使用共享 Agent Loop）"""
        full_content = ""

        try:
            async for event in _agent_loop_generate(
                system_prompt=system_prompt,
                user_message=regenerate_message,
                history=history,
                tool_handlers=tool_handlers,
            ):
                if event["type"] == "done":
                    full_content = event["full_content"]
                elif event["type"] == "warning":
                    yield f"data: {json.dumps(event)}\n\n"
                else:
                    yield f"data: {json.dumps(event)}\n\n"

            tool_handlers.close()

            # ── 更新对话历史 ──
            history.append({"role": "user", "content": regenerate_message})
            history.append({"role": "assistant", "content": full_content})

            # 发送完成事件（不创建章节，等待用户确认）
            yield f"data: {json.dumps({'type': 'done', 'word_count': len(full_content), 'conversation_id': conversation_id})}\n\n"

        except Exception as e:
            logger.error(f"Regeneration failed: {e}")
            tool_handlers.close()
            yield f"data: {json.dumps({'type': 'error', 'message': str(e)})}\n\n"

    return StreamingResponse(
        event_generator(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no"
        }
    )
