"""
System Prompt 组装模块

本模块实现了分段组装 System Prompt 的策略。

核心理念：
- 固定部分（身份、原则、工具定义）每次都带
- 动态部分（故事状态、索引信息）根据上下文按需加载
- 明确指导 LLM 何时调用什么工具

使用示例：
    from modules.context.prompt_assembler import assemble_system_prompt
    
    context = lightweight_builder.build_context("写一个开篇章节")
    system_prompt = assemble_system_prompt(context)
"""

import json
import logging
import os
from typing import Any, Dict, List, Optional

logger = logging.getLogger(__name__)

# 配置文件路径
SETTINGS_FILE = os.path.join(os.path.dirname(__file__), '..', '..', 'data', 'settings.json')


def _load_user_settings() -> dict:
    """
    从 settings.json 加载用户配置

    Returns:
        配置字典，文件不存在时返回空字典
    """
    if os.path.exists(SETTINGS_FILE):
        try:
            with open(SETTINGS_FILE, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception as e:
            logger.warning(f"Failed to load settings: {e}")
    return {}


def assemble_system_prompt(context: Dict[str, Any], tools: List[Dict[str, Any]] = None) -> str:
    """
    组装 System Prompt

    采用分段组装策略：
    1. 固定部分：身份、原则、工具定义
    2. 动态部分：故事状态摘要、索引信息

    Args:
        context: 轻量级上下文构建器输出的上下文字典
        tools: 工具定义列表（可选，用于生成工具说明）

    Returns:
        组装好的 System Prompt 字符串
    """
    sections = []

    # ═══════════════════════════════════════════════════════
    #  1. 身份和原则（固定部分）
    # ═══════════════════════════════════════════════════════
    sections.append(_build_identity_section())

    # ═══════════════════════════════════════════════════════
    #  2. 工具说明（固定部分）
    # ═══════════════════════════════════════════════════════
    sections.append(_build_tools_section(tools))

    # ═══════════════════════════════════════════════════════
    #  3. 故事状态摘要（动态部分）
    # ═══════════════════════════════════════════════════════
    story_state = _build_story_state_section(context)
    if story_state:
        sections.append(story_state)

    # ═══════════════════════════════════════════════════════
    #  4. 最近章节摘要（动态部分）
    # ═══════════════════════════════════════════════════════
    recent_chapters = _build_recent_chapters_section(context)
    if recent_chapters:
        sections.append(recent_chapters)

    # ═══════════════════════════════════════════════════════
    #  4.5. 时间信息（动态部分 — 时间管理模块新增）
    # ═══════════════════════════════════════════════════════
    time_section = _build_time_section(context)
    if time_section:
        sections.append(time_section)

    # ═══════════════════════════════════════════════════════
    #  4.6. 可用场景与特殊时段（动态部分 — NPCSchedule 新增）
    # ═══════════════════════════════════════════════════════
    scene_section = _build_scene_context_section(context)
    if scene_section:
        sections.append(scene_section)

    # ═══════════════════════════════════════════════════════
    #  5. 索引信息（动态部分）
    # ═══════════════════════════════════════════════════════
    indexes = _build_indexes_section(context)
    if indexes:
        sections.append(indexes)

    # ═══════════════════════════════════════════════════════
    #  6. 输出格式（固定部分）
    # ═══════════════════════════════════════════════════════
    sections.append(_build_output_format_section())

    return "\n\n".join(sections)


def _build_identity_section() -> str:
    """
    构建身份和原则部分

    融入用户配置的 system_prompt

    Returns:
        身份和原则字符串
    """
    # 读取用户配置的 system_prompt
    user_settings = _load_user_settings()
    user_system_prompt = user_settings.get("system_prompt") or "你是一位专业的故事写作助手。"

    return f"""
{user_system_prompt}

## 创作原则

- 保持与已有角色、场景、物品的一致性
- 如果引入新角色、场景或物品，请在内容中明确描述
- 生成的内容应该是完整的章节，包含标题
- 使用生动的描写和对话
- 控制章节长度在 1000-3000 字
""".strip()


def _build_tools_section(tools: List[Dict[str, Any]] = None) -> str:
    """
    构建工具说明部分

    明确指导 LLM 何时调用什么工具

    Args:
        tools: 工具定义列表

    Returns:
        工具说明字符串
    """
    return """
## 可用工具

⚠️ 重要：你不需要在写作前批量查询角色。上下文中的「当前可用角色」列表已经告诉你谁在当前场景中。只查你确定要写的 1-2 个角色。

### 写角色时

- **写某个角色时**：调用 `get_character` 获取详细设定。⚠️ 只查当前场景中要写的角色，不要批量查询所有角色。
- **提到某个场景时**：调用 `get_location` 获取场景的详细描述
- **提到某个物品时**：调用 `get_item` 获取物品的详细信息
- **需要回忆过去事件时**：调用 `search_memories` 搜索相关记忆
- **检查一致性时**：调用 `check_consistency` 检查新内容是否与已有设定冲突
- **需要验证时间逻辑时**：调用 `check_time_consistency` 检查时间是否倒流、季节是否合理、角色年龄是否正确

### 可选调用的场景

- **需要了解伏笔状态时**：调用 `get_foreshadows` 获取伏笔列表
- **需要了解任务进度时**：调用 `get_quests` 获取任务列表
- **需要参考写作风格时**：调用 `get_writing_rule` 获取写作规则

### 工具列表

- `get_character(name)` - 获取角色详细信息（含特征值、关系、记忆）
- `list_characters(type)` - 列出所有角色（type: protagonist/npc/all）
- `get_location(name)` - 获取场景详细信息（含特征值）
- `get_item(name)` - 获取物品详细信息（含特征值、持有者）
- `get_foreshadows(status)` - 获取伏笔列表（status: pending/ready/activated/all）
- `get_quests(status)` - 获取任务列表（status: active/ready/all）
- `get_writing_rule(name)` - 获取写作规则详情
- `search_memories(query)` - 语义搜索角色记忆
- `search_chapters(query)` - 语义搜索章节内容
- `check_consistency(content)` - 检查新内容与已有内容的一致性
- `check_time_consistency(content)` - 检查新内容的时间一致性（时间倒流、季节、角色年龄）
""".strip()


def _build_story_state_section(context: Dict[str, Any]) -> Optional[str]:
    """
    构建故事状态摘要部分

    Args:
        context: 上下文字典

    Returns:
        故事状态摘要字符串，无数据时返回 None
    """
    parts = []

    # 故事名称
    if context.get("story_name"):
        parts.append(f"# 当前故事：{context['story_name']}")

    # 主角
    if context.get("protagonist"):
        prot = context["protagonist"]
        parts.append(f"\n## 主角：{prot['name']}")
        if prot.get("description"):
            parts.append(prot["description"])
        parts.append(f"使用 `get_character('{prot['name']}')` 获取详细信息")

    # 当前场景
    if context.get("current_location"):
        loc = context["current_location"]
        parts.append(f"\n## 当前场景：{loc['name']}")
        parts.append(f"使用 `get_location('{loc['name']}')` 获取详细信息")

    # 当前可用角色（优先使用日程过滤后的列表）
    available = context.get("available_characters")
    active = context.get("active_characters")
    if available:
        parts.append("\n## 当前可用角色（按时间+场景过滤）")
        for ch in available[:15]:
            parts.append(f"- {ch}")
        parts.append("使用 `get_character('角色名')` 获取详细信息")
    elif active:
        parts.append("\n## 场景中的人物")
        for ch in active[:5]:
            parts.append(f"- {ch['name']}")
        parts.append("使用 `get_character('角色名')` 获取详细信息")

    return "\n".join(parts) if parts else None


def _build_recent_chapters_section(context: Dict[str, Any]) -> Optional[str]:
    """
    构建最近章节摘要部分

    Args:
        context: 上下文字典

    Returns:
        最近章节摘要字符串，无数据时返回 None
    """
    if not context.get("recent_chapters"):
        return None

    parts = ["\n## 最近章节摘要"]

    for ch in context["recent_chapters"]:
        parts.append(f"\n### 第{ch['chapter_number']}章 {ch['title']}")
        if ch.get("summary"):
            parts.append(ch["summary"])
        if ch.get("ending_paragraph"):
            parts.append(f"\n上一章结尾：\n{ch['ending_paragraph']}")

    return "\n".join(parts)


def _build_indexes_section(context: Dict[str, Any]) -> Optional[str]:
    """
    构建索引信息部分

    包括：规则索引、记忆索引、伏笔摘要、任务摘要、物品摘要

    Args:
        context: 上下文字典

    Returns:
        索引信息字符串，无数据时返回 None
    """
    parts = []

    # 规则索引
    if context.get("rules_index"):
        parts.append(f"""
## 可用写作规则
{context['rules_index']}
使用 `get_writing_rule('规则名')` 获取完整内容
""".strip())

    # 记忆索引
    if context.get("memory_index"):
        parts.append(f"""
## 角色记忆索引
{context['memory_index']}
使用 `search_memories('关键词')` 搜索相关记忆
""".strip())

    # 伏笔摘要
    if context.get("foreshadows_summary"):
        fs = context["foreshadows_summary"]
        if fs.get("total", 0) > 0:
            parts.append(f"""
## 伏笔状态
- 待激活：{fs.get('pending', 0)}个
- 已就绪：{fs.get('ready', 0)}个
- 已激活：{fs.get('activated', 0)}个
使用 `get_foreshadows('status')` 获取详细列表
""".strip())

    # 任务摘要
    if context.get("quests_summary"):
        qs = context["quests_summary"]
        if qs.get("total", 0) > 0:
            parts.append(f"""
## 任务状态
- 进行中：{qs.get('active', 0)}个
- 已就绪：{qs.get('ready', 0)}个
使用 `get_quests('status')` 获取详细列表
""".strip())

    # 物品摘要
    if context.get("items_summary"):
        items = context["items_summary"]
        if items.get("total", 0) > 0:
            parts.append(f"""
## 物品数量
共 {items['total']} 个物品
使用 `get_item('物品名')` 获取详细信息
""".strip())

    return "\n\n".join(parts) if parts else None


def _build_scene_context_section(context: Dict[str, Any]) -> Optional[str]:
    """构建可用场景与特殊时段部分"""
    parts = []

    scenes = context.get("available_scenes")
    if scenes:
        parts.append("## 当前可用场景")
        for s in scenes[:10]:
            parts.append(f"- {s}")
        if len(scenes) > 10:
            parts.append(f"（共 {len(scenes)} 个场景，仅列出前10个）")

    specials = context.get("active_special_periods")
    if specials:
        if not parts:
            parts.append("## 当前特殊时段")
        else:
            parts.append("")
        for sp in specials:
            parts.append(f"> {sp}")

    return "\n".join(parts) if parts else None


def _build_output_format_section() -> str:
    """
    构建输出格式部分

    Returns:
        输出格式字符串
    """
    return """
## 输出格式

请按以下格式输出：

# 章节标题

（正文内容）

---

章节摘要：（简要总结本章发生的事情，50-100字）
""".strip()


def _build_time_section(context: Dict[str, Any]) -> Optional[str]:
    """构建时间信息部分（时间管理模块新增）"""
    time_info = context.get("time_summary")
    if not time_info:
        return None

    parts = []
    parts.append("## 当前时间")

    time_str = time_info.get("time_description", "")
    if not time_str:
        parts_list = []
        if time_info.get("era"): parts_list.append(time_info["era"])
        if time_info.get("year"): parts_list.append(f"第{time_info['year']}年")
        if time_info.get("season"): parts_list.append(time_info["season"])
        if time_info.get("month"): parts_list.append(f"{time_info['month']}月")
        if time_info.get("day"): parts_list.append(f"{time_info['day']}日")
        time_str = " ".join(parts_list)

    parts.append(f"- 时间：{time_str or '未设置'}")
    parts.append(f"- 总天数：第{time_info.get('total_days', 1)}天")
    parts.append(f"- 当前章节：第{time_info.get('current_chapter', 0)}章")

    season_info = time_info.get("season_info")
    if season_info:
        weather = season_info.get("weather", [])
        festivals = season_info.get("festivals", [])
        if weather or festivals:
            parts.append(f"- 天气：{'、'.join(weather) if weather else '晴朗'}")
            if festivals:
                parts.append(f"- 临近节日：{'、'.join(festivals)}")

    parts.append("""
时间工具：
- `get_current_time` — 获取当前完整时间
- `advance_time` — 推进时间（支持天/月/年）
- `set_time` — 设置时间（用于闪回、时间跳跃）
- `get_season_info` — 获取季节详情（天气/节日/描写参考）
- `calculate_time_span` — 计算章节间时间跨度
- `get_timeline` — 查看时间线摘要
- `save_time_checkpoint` / `restore_time_checkpoint` — 保存/恢复时间快照（闪回用）

时间一致性要求：
1. 时间不能倒流（除非有闪回设定，闪回前请用 save_time_checkpoint 保存快照）
2. 季节变化要符合逻辑（春→夏→秋→冬）
3. 天气描写要符合当前季节特征
4. 如果章节跨越了时间，请在生成完内容后调用 advance_time 推进时间
""")

    return "\n".join(parts)
