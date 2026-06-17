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
    Chapter, Character, Location, Item,
    EntityFeature, FeatureDefinition, WritingRule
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


class RegenerateRequest(BaseModel):
    """
    重新生成请求

    Attributes:
        conversation_id: 对话 ID，用于获取原始编写指令
    """
    conversation_id: str = Field(..., description="对话ID")


# ==================== 上下文构建 ====================

async def build_writing_context(story_id: str, conversation_id: Optional[str] = None) -> dict:
    """
    构建写作上下文

    从故事数据库加载章节、角色、场景、物品、特征定义等信息，
    作为 LLM 生成章节内容的上下文。

    Args:
        story_id: 故事 ID
        conversation_id: 对话 ID（可选，用于获取对话历史）

    Returns:
        上下文字典，包含：
        - story_id: 故事 ID
        - chapters: 最近 5 章摘要
        - characters: 角色列表（含特征值）
        - locations: 场景列表
        - items: 物品列表
        - feature_definitions: 特征定义列表
        - conversation_history: 对话历史
    """
    session = get_session(story_id)
    try:
        # 获取已有章节（按章节号排序）
        chapters = session.query(Chapter).filter(
            Chapter.story_id == story_id
        ).order_by(Chapter.chapter_number).all()

        # 获取活跃角色列表
        characters = session.query(Character).filter(
            Character.story_id == story_id,
            Character.status == "active"
        ).all()

        # 获取场景列表
        locations = session.query(Location).filter(
            Location.story_id == story_id
        ).all()

        # 获取物品列表
        items = session.query(Item).filter(
            Item.story_id == story_id
        ).all()

        # 获取特征定义
        feature_defs = session.query(FeatureDefinition).filter(
            FeatureDefinition.story_id == story_id
        ).all()

        # 获取每个角色的特征值
        character_features = {}
        for char in characters:
            features = session.query(EntityFeature).filter(
                EntityFeature.entity_type == "character",
                EntityFeature.entity_id == char.id,
                EntityFeature.story_id == story_id
            ).all()
            character_features[char.id] = [
                {
                    "feature_path": f.feature_path,
                    "feature_value": json.loads(f.feature_value) if f.feature_value else None
                }
                for f in features
            ]

        # 构建最近 5 章的摘要
        chapter_summaries = []
        for ch in chapters[-5:]:
            chapter_summaries.append({
                "chapter_number": ch.chapter_number,
                "title": ch.title,
                "summary": ch.summary or ch.content[:200] if ch.content else ""
            })

        return {
            "story_id": story_id,
            "chapters": chapter_summaries,
            "characters": [
                {
                    "id": c.id,
                    "name": c.name,
                    "type": c.type,
                    "description": c.description,
                    "features": character_features.get(c.id, [])
                }
                for c in characters
            ],
            "locations": [
                {
                    "id": l.id,
                    "name": l.name,
                    "description": l.description,
                    "type": l.type
                }
                for l in locations
            ],
            "items": [
                {
                    "id": i.id,
                    "name": i.name,
                    "description": i.description,
                    "type": i.type
                }
                for i in items
            ],
            "feature_definitions": [
                {
                    "id": fd.id,
                    "name": fd.name,
                    "applies_to": json.loads(fd.applies_to) if fd.applies_to else []
                }
                for fd in feature_defs
            ],
            "conversation_history": _conversation_contexts.get(conversation_id, [])
        }
    finally:
        session.close()


def build_system_prompt(context: dict) -> str:
    """
    构建系统提示词

    将故事上下文信息组装为 LLM 的系统提示词，
    指导 LLM 按照故事设定生成章节内容。

    系统提示词由以下部分组成：
    1. 系统 Prompt（用户配置，定义 AI 角色）
    2. 故事上下文（角色、场景、物品、章节历史）
    3. 写作模板（故事级别，用户可添加多个）
    4. 章节生成 Prompt（代码固定，定义输出格式）

    Args:
        context: build_writing_context 返回的上下文字典

    Returns:
        系统提示词字符串
    """
    story_id = context["story_id"]
    characters = context["characters"]
    locations = context["locations"]
    items = context["items"]
    chapters = context["chapters"]

    # 读取系统 Prompt（用户配置）
    saved_settings = load_settings()
    user_system_prompt = saved_settings.get("system_prompt") or "你是一位专业的故事写作助手。"

    # 格式化角色信息
    char_info = ""
    if characters:
        char_info = "\n".join([
            f"- {c['name']} ({c['type']}): {c['description'] or '无描述'}"
            for c in characters
        ])

    # 格式化场景信息
    loc_info = ""
    if locations:
        loc_info = "\n".join([
            f"- {l['name']}: {l['description'] or '无描述'}"
            for l in locations
        ])

    # 格式化物品信息
    item_info = ""
    if items:
        item_info = "\n".join([
            f"- {i['name']}: {i['description'] or '无描述'}"
            for i in items
        ])

    # 格式化章节历史
    chapter_info = ""
    if chapters:
        chapter_info = "\n".join([
            f"第{c['chapter_number']}章 {c['title']}: {c['summary']}"
            for c in chapters
        ])

    # 读取写作模板（故事级别）
    template_info = ""
    session = get_session(story_id)
    try:
        templates = session.query(WritingRule).filter(
            WritingRule.story_id == story_id,
            WritingRule.is_active == True
        ).all()
        if templates:
            template_info = "\n".join([
                f"### {t.name}（{t.category}）\n{t.content}"
                for t in templates
            ])
        
        # 读取角色记忆（活跃状态，按重要性排序）
        memory_info = ""
        if characters:
            character_ids = [c['id'] for c in characters]
            memories = session.query(CharacterMemory).filter(
                CharacterMemory.story_id == story_id,
                CharacterMemory.character_id.in_(character_ids),
                CharacterMemory.status == "active"
            ).order_by(CharacterMemory.importance.desc()).all()
            
            if memories:
                # 按角色分组
                memories_by_char = {}
                for m in memories:
                    char_name = next((c['name'] for c in characters if c['id'] == m.character_id), '未知')
                    if char_name not in memories_by_char:
                        memories_by_char[char_name] = []
                    memories_by_char[char_name].append(m)
                
                memory_lines = []
                for char_name, char_memories in memories_by_char.items():
                    memory_lines.append(f"### {char_name}")
                    for m in char_memories[:5]:  # 每个角色最多 5 条记忆
                        tags_str = f"（标签：{', '.join(json.loads(m.tags))}）" if m.tags else ""
                        memory_lines.append(f"- {m.content}（重要性：{m.importance}）{tags_str}")
                
                memory_info = "\n".join(memory_lines)
    finally:
        session.close()

    # 组装系统提示词
    prompt_parts = [user_system_prompt]

    prompt_parts.append("""
## 当前故事状态

### 已有角色
{char_info or '暂无角色'}

### 已有场景
{loc_info or '暂无场景'}

### 已有物品
{item_info or '暂无物品'}

### 章节历史
{chapter_info or '暂无章节'}""".format(
        char_info=char_info,
        loc_info=loc_info,
        item_info=item_info,
        chapter_info=chapter_info
    ))

    if template_info:
        prompt_parts.append("""
## 写作参考模板
{template_info}""".format(template_info=template_info))

    if memory_info:
        prompt_parts.append("""
## 角色记忆
以下是角色的重要记忆，请在生成内容时保持与这些记忆的一致性：

{memory_info}""".format(memory_info=memory_info))

    prompt_parts.append("""
## 章节生成要求
1. 根据用户的指令生成故事内容
2. 保持与已有角色、场景、物品的一致性
3. 如果引入新角色、场景或物品，请在内容中明确描述
4. 生成的内容应该是完整的章节，包含标题
5. 使用生动的描写和对话
6. 控制章节长度在 1000-3000 字

## 输出格式
请按以下格式输出：

# 章节标题

（正文内容）

---
章节摘要：（简要总结本章发生的事情）""")

    return "\n".join(prompt_parts)


# ==================== LLM 调用 ====================

async def generate_chapter_stream(
    system_prompt: str,
    user_message: str,
    conversation_history: list
) -> AsyncGenerator[dict, None]:
    """
    流式生成章节内容

    调用 LLM 的流式接口，逐 token 返回生成内容。

    Args:
        system_prompt: 系统提示词
        user_message: 用户编写指令
        conversation_history: 对话历史

    Yields:
        流式事件字典：
        - {"type": "content", "content": "文本片段"}
        - {"type": "done"} - 生成完成
        - {"type": "error", "message": "错误信息"} - 生成失败
    """
    messages = [{"role": "system", "content": system_prompt}]

    # 添加对话历史
    for msg in conversation_history:
        messages.append(msg)

    messages.append({"role": "user", "content": user_message})

    try:
        async for chunk in llm_client.chat_stream(messages=messages):
            if chunk["type"] == "content":
                yield {"type": "content", "content": chunk["content"]}
            elif chunk["type"] == "done":
                yield {"type": "done"}
    except Exception as e:
        logger.error(f"LLM call failed: {e}")
        yield {"type": "error", "message": str(e)}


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
        """SSE 事件生成器（Agent Loop）"""
        full_content = ""
        tool_call_count = 0

        try:
            # 组装初始 messages
            messages = [{"role": "system", "content": system_prompt}]

            # 添加对话历史（压缩后）
            history = _conversation_contexts[conversation_id]
            history = _compact_history(history, max_messages=20)
            messages.extend(history)

            # 添加用户指令
            messages.append({"role": "user", "content": request.message})

            # ═══════════════════════════════════════════════
            #  Agent Loop
            # ═══════════════════════════════════════════════
            while True:
                # 调用 LLM（支持工具调用）
                response = await llm_client.chat(
                    messages=messages,
                    tools=STORY_TOOLS,
                    tool_choice="auto",
                    temperature=0.7,
                    max_tokens=4096,
                )

                # 检查是否有工具调用
                tool_calls = response.get("tool_calls")
                if tool_calls:
                    # 检查工具调用次数限制
                    tool_call_count += len(tool_calls)
                    if tool_call_count > MAX_TOOL_CALLS:
                        # 超过限制，强制返回
                        yield f"data: {json.dumps({'type': 'warning', 'message': f'已达到工具调用次数上限（{MAX_TOOL_CALLS}次），基于已有信息生成内容。'})}\n\n"
                        # 重新调用 LLM，不使用工具
                        response = await llm_client.chat(
                            messages=messages,
                            tools=None,
                            temperature=0.7,
                            max_tokens=4096,
                        )
                        # 处理最终响应
                        if response.get("content"):
                            full_content = response["content"]
                            yield f"data: {json.dumps({'type': 'content', 'content': full_content})}\n\n"
                        break

                    # 添加 assistant 消息（包含工具调用）
                    assistant_message = {
                        "role": "assistant",
                        "content": response.get("content", ""),
                        "tool_calls": tool_calls,
                    }
                    messages.append(assistant_message)

                    # 如果有文本内容，也输出
                    if response.get("content"):
                        yield f"data: {json.dumps({'type': 'content', 'content': response['content']})}\n\n"

                    # 执行工具调用
                    for tool_call in tool_calls:
                        tool_name = tool_call["function"]["name"]
                        tool_input = json.loads(tool_call["function"]["arguments"])

                        # 通知前端工具调用
                        yield f"data: {json.dumps({'type': 'tool_call', 'name': tool_name, 'input': tool_input})}\n\n"

                        # 执行工具
                        tool_result = tool_handlers.handle_tool_call(tool_name, tool_input)

                        # 通知前端工具结果
                        yield f"data: {json.dumps({'type': 'tool_result', 'name': tool_name, 'result': tool_result[:500]})}\n\n"

                        # 添加工具结果到 messages
                        tool_result_message = {
                            "role": "tool",
                            "tool_call_id": tool_call["id"],
                            "content": tool_result,
                        }
                        messages.append(tool_result_message)

                    # 继续循环，让 LLM 处理工具结果
                    continue

                # 没有工具调用，处理最终响应
                if response.get("content"):
                    full_content = response["content"]
                    yield f"data: {json.dumps({'type': 'content', 'content': full_content})}\n\n"

                # 退出循环
                break

            # ═══════════════════════════════════════════════
            #  更新对话历史
            # ═══════════════════════════════════════════════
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
        context = await build_writing_context(story_id)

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

        return {
            "success": True,
            "chapter_id": chapter.id,
            "chapter_number": chapter.chapter_number,
            "title": chapter.title,
            "word_count": chapter.word_count,
            "created_entities": created_entities,
            "character_changes": extraction_result.get("character_changes", []),
            "chapter_summary": chapter.summary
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

    # 构建上下文
    context = await build_writing_context(story_id, conversation_id)
    system_prompt = build_system_prompt(context)

    async def event_generator() -> AsyncGenerator[str, None]:
        """SSE 事件生成器"""
        full_content = ""

        try:
            # 流式生成内容（使用重新生成的指令）
            async for chunk in generate_chapter_stream(
                system_prompt,
                f"请重新生成上一章的内容，保持相同的情节走向但使用不同的表达方式。原始指令：{last_user_message}",
                history
            ):
                if chunk["type"] == "content":
                    full_content += chunk["content"]
                    yield f"data: {json.dumps({'type': 'content', 'content': chunk['content']})}\n\n"
                elif chunk["type"] == "error":
                    yield f"data: {json.dumps({'type': 'error', 'message': chunk['message']})}\n\n"
                    return

            # 更新对话历史
            history.append({"role": "user", "content": last_user_message})
            history.append({"role": "assistant", "content": full_content})

            # 发送完成事件（不创建章节，等待用户确认）
            yield f"data: {json.dumps({'type': 'done', 'word_count': len(full_content), 'conversation_id': conversation_id})}\n\n"

        except Exception as e:
            logger.error(f"Regeneration failed: {e}")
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
