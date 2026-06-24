"""
故事编写对话 API

本模块实现了 AI 故事编写的核心对话功能，是系统最重要的 API 模块。

核心流程：
1. 用户发送编写指令
2. 系统构建轻量级上下文（摘要信息）
3. 组装 System Prompt（分段组装 + 工具定义）
4. Agent Loop：LLM 可主动调用工具获取详细信息
5. 生成章节内容（流式输出）
6. 保存章节为草稿状态
7. 用户确认后，提取新实体（角色、场景、物品）并保存

API 端点：
- POST /chat: 故事编写对话（流式输出，支持工具调用）
- POST /chat/confirm: 确认保存章节（提取实体）
- POST /chat/regenerate: 重新生成章节

技术细节：
- 使用 SSE（Server-Sent Events）实现流式输出
- 支持 Agent Loop（LLM 可主动调用工具）
- 工具调用次数限制（防止无限循环）
- 对话上下文存储在内存中（生产环境应使用 Redis）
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
_conversation_contexts = {}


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

def _apply_time_records(session, story_id: str, chapter_id: str, chapter_number: int, time_records: list) -> dict:
    """
    回放 Agent Loop 中的时间操作记录到数据库

    策略：取最后一条时间操作记录回放；无记录则默认推进 1 天
    """
    from modules.common.models import StoryCalendar, ChapterTimeline
    from modules.time.season_manager import SeasonManager

    cal = session.query(StoryCalendar).filter(
        StoryCalendar.story_id == story_id
    ).first()

    if not cal:
        # 初始化时间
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
        # 有记录：取最后一条回放
        last = time_records[-1]
        result = last.get("result", {})

        if last.get("tool") == "advance_time":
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
        # 无记录：默认推进 1 天
        cal.total_days += 1
        cal.day = (cal.day or 1) + 1
        days_span = 1
        time_summary = "默认推进1天（AI未调用时间工具）"

    # 从 total_days 反算 month/day/year/season
    td = cal.total_days or 1
    cal.year = ((td - 1) // 360) + 1
    cal.month = ((td - 1) % 360) // 30 + 1
    cal.day = (td - 1) % 30 + 1
    cal.season = SeasonManager.get_season_from_month(cal.month)
    cal.current_chapter = chapter_number

    # 创建章节时间线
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

    # ═══════════════════════════════════════════════════════════
    #  记录角色时间状态（仅当时间实际变化时）
    # ═══════════════════════════════════════════════════════════
    if days_span > 0:
        _record_character_time_states(session, story_id, chapter_number, cal, days_span)

    session.commit()

    return {
        "days_span": days_span,
        "time_summary": time_summary,
        "total_days": cal.total_days,
    }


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
        # ── 从 EntityFeature 中查找年龄特征 ──
        age = None
        age_features = session.query(EntityFeature).filter(
            EntityFeature.story_id == story_id,
            EntityFeature.entity_type == "character",
            EntityFeature.entity_id == character.id,
        ).all()

        for af in age_features:
            # 检查 feature_path（特征定义 ID）是否包含 age/年龄 关键词
            path_lower = (af.feature_path or "").lower()
            if "age" in path_lower or "年龄" in path_lower:
                try:
                    fv = json.loads(af.feature_value) if af.feature_value else None
                except (json.JSONDecodeError, TypeError):
                    fv = af.feature_value

                if isinstance(fv, (int, float)):
                    age = int(fv)
                    break
                elif isinstance(fv, str) and fv.strip().lstrip('-').isdigit():
                    age = int(fv.strip())
                    break

        # ── 增量年龄：如果时间有推进，年龄相应增加 ──
        if age is not None and days_span > 0:
            years_passed = days_span // 360
            if years_passed > 0:
                age += years_passed

        # ── 构建描述文本 ──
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

        # ── 尝试从角色关系中推断当前场景 ──
        location_id = None
        try:
            from modules.common.models import CharacterRelationship
            # 查询是否有最近的场景关联关系
            rel = session.query(CharacterRelationship).filter(
                CharacterRelationship.story_id == story_id,
                (CharacterRelationship.character_id_1 == character.id) |
                (CharacterRelationship.character_id_2 == character.id),
                CharacterRelationship.relationship_type.in_(["at", "位于", "在", "located_in"])
            ).first()
            if rel:
                location_id = rel.character_id_2 if rel.character_id_1 == character.id else rel.character_id_1
        except Exception:
            pass  # location_id 保持 None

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

def _compact_history(history: List[Dict[str, Any]], max_messages: int = 20) -> List[Dict[str, Any]]:
    """
    简化版上下文压缩

    策略：保留头部（初始上下文）和尾部（当前工作），中间裁掉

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

async def _agent_loop_generate(
    system_prompt: str,
    user_message: str,
    history: List[Dict[str, Any]],
    tool_handlers: StoryToolHandlers,
) -> AsyncGenerator[dict, None]:
    """
    共享的 Agent Loop 生成器 — 被 /chat 和 /regenerate 共用

    内部处理：LLM 调用、工具调用循环、次数限制、流式输出事件

    Yields:
        dict: {"type": "content"|"tool_call"|"tool_result"|"warning"|"done", ...}
    """
    messages = [{"role": "system", "content": system_prompt}]

    # 压缩并添加对话历史
    compressed = _compact_history(history, max_messages=20)
    messages.extend(compressed)
    messages.append({"role": "user", "content": user_message})

    tool_call_count = 0
    full_content = ""

    while True:
        response = await llm_client.chat(
            messages=messages,
            tools=STORY_TOOLS,
            tool_choice="auto",
            temperature=0.7,
            max_tokens=4096,
        )

        tool_calls = response.get("tool_calls")
        if tool_calls:
            tool_call_count += len(tool_calls)
            if tool_call_count > MAX_TOOL_CALLS:
                yield {
                    "type": "warning",
                    "message": f"已达到工具调用次数上限（{MAX_TOOL_CALLS}次），基于已有信息生成内容。"
                }
                response = await llm_client.chat(
                    messages=messages,
                    tools=None,
                    temperature=0.7,
                    max_tokens=4096,
                )
                if response.get("content"):
                    full_content = response["content"]
                    yield {"type": "content", "content": full_content}
                break

            # 添加 assistant 消息（含工具调用）
            messages.append({
                "role": "assistant",
                "content": response.get("content", ""),
                "tool_calls": tool_calls,
            })

            if response.get("content"):
                yield {"type": "content", "content": response["content"]}

            # 执行工具调用
            for tc in tool_calls:
                tool_name = tc["function"]["name"]
                tool_input = json.loads(tc["function"]["arguments"])

                yield {"type": "tool_call", "name": tool_name, "input": tool_input}

                tool_result = tool_handlers.handle_tool_call(tool_name, tool_input)

                yield {"type": "tool_result", "name": tool_name, "result": tool_result[:500]}

                messages.append({
                    "role": "tool",
                    "tool_call_id": tc["id"],
                    "content": tool_result,
                })

            continue

        # 无工具调用 — 最终响应
        if response.get("content"):
            full_content = response["content"]
            yield {"type": "content", "content": full_content}

        break

    yield {"type": "done", "full_content": full_content}


# ==================== API 端点 ====================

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
    # 获取或创建对话 ID
    conversation_id = request.conversation_id or generate_id()
    if conversation_id not in _conversation_contexts:
        _conversation_contexts[conversation_id] = []

    # 构建轻量级上下文
    builder = LightweightContextBuilder(story_id)
    context = builder.build_context(request.message)

    # 组装 System Prompt（包含工具定义）
    system_prompt = assemble_system_prompt(context, tools=STORY_TOOLS)

    # 初始化工具处理器
    tool_handlers = StoryToolHandlers(story_id)

    async def event_generator() -> AsyncGenerator[str, None]:
        """SSE 事件生成器（使用共享 Agent Loop）"""
        history = _conversation_contexts[conversation_id]
        full_content = ""

        try:
            async for event in _agent_loop_generate(
                system_prompt=system_prompt,
                user_message=request.message,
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

            # 更新对话历史
            _conversation_contexts[conversation_id].append({
                "role": "user",
                "content": request.message,
            })
            _conversation_contexts[conversation_id].append({
                "role": "assistant",
                "content": full_content,
            })

            # 发送完成事件（不创建章节，等待用户确认）
            yield f"data: {json.dumps({'type': 'done', 'word_count': len(full_content), 'conversation_id': conversation_id})}\n\n"

        except Exception as e:
            logger.error(f"Chat generation failed: {e}", exc_info=True)
            tool_handlers.close()
            yield f"data: {json.dumps({'type': 'error', 'message': str(e)})}\n\n"

    return StreamingResponse(
        event_generator(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no",
        },
    )


@router.post("/chat/confirm")
async def confirm_chapter(story_id: str, request: ConfirmRequest):
    """
    确认保存章节

    处理流程：
    1. 创建章节
    2. 调用 LLM 从章节内容中提取新实体
    3. 根据用户确认创建新角色、场景、物品
    4. 更新章节摘要和状态为「已保存」

    Args:
        story_id: 故事 ID
        request: 确认请求体

    Returns:
        保存结果，包含创建的实体信息
    """
    session = get_session(story_id)
    try:
        # 从内容中解析标题
        content = request.content
        title = f"第{get_next_chapter_number(session, story_id)}章"
        if content.startswith("# "):
            lines = content.split("\n", 1)
            title = lines[0].replace("# ", "").strip()
            content = lines[1].strip() if len(lines) > 1 else ""

        # 创建章节
        chapter = Chapter(
            id=generate_id(),
            story_id=story_id,
            chapter_number=get_next_chapter_number(session, story_id),
            title=title,
            content=content,
            status="saved",
            word_count=len(content)
        )
        session.add(chapter)
        session.commit()

        # 构建上下文用于实体提取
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

        # 调用 LLM 提取实体
        extraction_result = await extract_entities(chapter.content, context)

        created_entities = {
            "characters": [],
            "locations": [],
            "items": []
        }

        # 根据用户确认创建实体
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

        # ═══════════════════════════════════════════════════
        #  时间处理：从请求中获取时间操作记录并回放
        #  前端在 confirm 时将 tool_handlers.get_time_records() 的结果传入
        # ═══════════════════════════════════════════════════
        time_records = request.time_records or []
        time_info = _apply_time_records(session, story_id, chapter.id, chapter.chapter_number, time_records)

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


@router.post("/chat/regenerate")
async def regenerate_chapter(story_id: str, request: RegenerateRequest):
    """
    重新生成章节（流式输出）

    使用相同的对话上下文重新生成章节内容。
    会移除上一轮的对话，然后用「重新生成」的指令再次调用 LLM。

    Args:
        story_id: 故事 ID
        request: 重新生成请求体

    Returns:
        StreamingResponse（SSE 流）
    """
    # 获取对话历史
    conversation_id = request.conversation_id
    if conversation_id not in _conversation_contexts:
        raise HTTPException(status_code=404, detail="Conversation not found")

    history = _conversation_contexts[conversation_id]
    if not history:
        raise HTTPException(status_code=400, detail="No conversation history")

    # 找到最后一条用户消息
    last_user_message = None
    for msg in reversed(history):
        if msg["role"] == "user":
            last_user_message = msg["content"]
            break

    if not last_user_message:
        raise HTTPException(status_code=400, detail="No user message found")

    # 只移除助手回复，保留用户消息
    while history and history[-1]["role"] == "assistant":
        history.pop()

    # 构建上下文（统一使用轻量级构建器）
    builder = LightweightContextBuilder(story_id)
    context = builder.build_context(last_user_message)

    # 组装 System Prompt（包含工具定义）
    system_prompt = assemble_system_prompt(context, tools=STORY_TOOLS)

    # 初始化工具处理器
    tool_handlers = StoryToolHandlers(story_id)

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

            # 更新对话历史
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
