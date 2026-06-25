"""
System Prompt 组装模块 — 分段装配工厂

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# 核心架构：分段装配策略（Segmented Assembly Strategy）

## 为什么需要分段装配？

一个 System Prompt 的本质是 LLM 的"工作记忆"。如果所有内容不分轻重地
混合在一起，LLM 会难以区分"这是原则"和"这是当前状态"。分段装配让每
个部分有独立的语义边界，并通过空行分隔强化段落间的切换。

## 固定 vs 动态

我们按"是否随故事状态变化"将 System Prompt 分成两类：

### 固定部分（每轮都带，内容不变）
  - 身份和原则段：告诉 LLM 它是谁、怎么写作
  - 工具说明段：告诉 LLM 有哪些工具可用（实际定义通过 API 参数传递）
  - 输出格式段：告诉 LLM 输出应该长什么样

### 动态部分（每轮变化，视上下文而定）
  - 故事状态段：当前故事是什么、主角是谁、谁在场景中
  - 最近章节段：上一章发生了什么
  - 时间信息段：当前时间、季节、可用时间工具
  - 可用场景段：此时 LLM 能去哪些场景
  - 索引信息段：角色/规则/记忆/伏笔/任务的目录

### 为什么输出格式是固定的？
  因为我们的章节生成始终要求输出"标题+正文+摘要"的固定格式。
  这和故事状态无关，所以归入固定部分。

## System Prompt 最终结构

  assemble_system_prompt() 生成的字符串由以下 7 个 section 组成，
  用 "\n\n"（双换行）拼接：

  1. _build_identity_section()     身份和原则（固定）
  2. _build_tools_section()        工具说明（固定）
  3. _build_story_state_section()  故事状态（动态）
  4. _build_recent_chapters_section() 最近章节（动态）
  5. _build_time_section()         时间信息（动态）
  6. _build_scene_context_section() 可用场景与特殊时段（动态）
  7. _build_indexes_section()      索引信息（动态）
  8. _build_output_format_section() 输出格式（固定）

  注意 section 4.5 和 4.6（在代码中编号如此）位于 section 4 和 5 之间。
  这是因为时间信息（4.5）和场景信息（4.6）是 Phase 5 新增的，在逻辑上
  跟在"最近章节"之后、"索引信息"之前，作为 LLM 写作时需要参考的
  "当前状态"补充。

## 与 lightweight_builder 的关系

  lightweight_builder.build_context() → 产出 14 项原始数据（Dict）
             ↓
  prompt_assembler.assemble_system_prompt() → 消费这些数据，组装成字符串
             ↓
  生成的字符串作为 FastAPI Chat 接口的 system_prompt 参数发送给 LLM

  这种"数据采集 → 文本组装"的两阶段分离设计，让采集逻辑和排版逻辑
  可以独立修改。如果将来需要改成 Jinja2 模板或其他格式，只需改组装器。

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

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

    采用"分段装配"策略：每个 section 是一个独立的文本块，
    通过 "\n\n" 拼接。空行在 LLM 的 token 表示中是一个清晰的分隔符，
    帮助 LLM 区分不同逻辑段。

    装配顺序（由上到下）:
      1. 身份和原则（固定）— LLM 知道"我是谁"
      2. 工具说明（固定）— LLM 知道"我能用什么"
      3. 故事状态（动态）— LLM 知道"当前故事什么样"
      4. 最近章节（动态）— LLM 知道"刚才发生了什么"
      5. 时间信息（动态）— LLM 知道"现在是什么时间"
      6. 可用场景（动态）— LLM 知道"我能去哪"
      7. 索引信息（动态）— LLM 知道"有什么资料可查"
      8. 输出格式（固定）— LLM 知道"我怎么输出"

    为什么固定部分在两头（1,2,8），动态部分在中间（3-7）？
      因为 LLM 的注意力机制对开头和结尾的内容记得最牢（primacy +
      recency effect）。原则和工具定义放在开头，LLM 不会忘记；
      输出格式放在结尾，LLM 输出前刚读到。中间部分用于动态情境信息。

    为什么 section 4.5 和 4.6 编号如此？
      这是 Phase 5 新增的 section，为了避免重排原有编号，
      插在 4 和 5 之间。时间信息放在"最近章节"之后是因为：
      LLM 读完上一章摘要后接着读当前时间，逻辑上连贯。

    Args:
        context: lightweight_builder.build_context() 产出的字典
        tools: 工具定义列表（通过 API 参数传递，此参数仅用于
               生成工具说明的文字描述）

    Returns:
        组装好的 System Prompt 字符串（UTF-8，纯文本）
    """
    sections = []

    # ═══════════════════════════════════════════════════════
    #  1. 身份和原则（固定部分）
    # ═══════════════════════════════════════════════════════
    # 从用户配置的 settings.json 中读取 system_prompt 作为核心身份
    sections.append(_build_identity_section())

    # ═══════════════════════════════════════════════════════
    #  2. 工具说明（固定部分）
    # ═══════════════════════════════════════════════════════
    # 只说明"有什么工具"和"怎么用"，不列工具签名
    # 实际工具定义通过 API 的 tools 参数传递（原生 function calling）
    sections.append(_build_tools_section(tools))

    # ═══════════════════════════════════════════════════════
    #  3. 故事状态摘要（动态部分）
    # ═══════════════════════════════════════════════════════
    # 包含: 故事名称、主角（含核心锚定）、当前场景、可用角色
    # 这是 LLM 写作时最重要的"当前情境"信息
    story_state = _build_story_state_section(context)
    if story_state:
        sections.append(story_state)

    # ═══════════════════════════════════════════════════════
    #  4. 最近章节摘要（动态部分）
    # ═══════════════════════════════════════════════════════
    # 包括每章的 summary 和最新一章的 ending_paragraph
    # 这是"续写"任务最关键的上下文
    recent_chapters = _build_recent_chapters_section(context)
    if recent_chapters:
        sections.append(recent_chapters)

    # ═══════════════════════════════════════════════════════
    #  4.5. 时间信息（动态部分 — 时间管理模块新增，Phase 5）
    # ═══════════════════════════════════════════════════════
    # 当前纪元/年/月/日/时段 + 季节天气 + 时间工具列表
    # 放在最近章节之后，因为时间通常在上章结尾后推进
    time_section = _build_time_section(context)
    if time_section:
        sections.append(time_section)

    # ═══════════════════════════════════════════════════════
    #  4.6. 可用场景与特殊时段（动态部分 — NPCSchedule 新增，Phase 5）
    # ═══════════════════════════════════════════════════════
    # LLM 读完时间信息后立刻知道"在这个时间点，哪些场景开放、
    # 哪些特殊时段生效"，逻辑上跟在时间信息之后
    scene_section = _build_scene_context_section(context)
    if scene_section:
        sections.append(scene_section)

    # ═══════════════════════════════════════════════════════
    #  5. 索引信息（动态部分）
    # ═══════════════════════════════════════════════════════
    # 规则索引 + 记忆索引 + 伏笔/任务/物品摘要
    # 这部分和写作情境关系较弱，更适合作为"参考资料目录"放在靠后位置。
    indexes = _build_indexes_section(context)
    if indexes:
        sections.append(indexes)

    # ═══════════════════════════════════════════════════════
    #  6. 输出格式（固定部分）
    # ═══════════════════════════════════════════════════════
    # 放在最后是因为 LLM 在生成文本前刚读完输出格式，
    # 更容易遵循格式要求（recency effect）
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

    为什么工具签名不在此列出？
      这是一个关键的设计决策。工具定义已经通过 FastAPI Chat 接口的
      tools 参数以原生 function calling 格式传递给 LLM（即 API 层面的
      JSON Schema 定义）。如果在 System Prompt 的文本中也列出工具签名：

        1. 浪费 token — OpenAI 格式的 tool definition 通常 200-500 tokens
        2. 可能混淆 LLM — LLM 可能误以为应该在文本中输出工具调用
           （如 "function: get_character(name='林远')"），而不是通过
           API 的 tool_use 机制调用

      所以我们只在 System Prompt 中提供"使用指引"，告诉 LLM：
        - 有哪些工具（目录）
        - 什么时候该用什么工具
        - 不要批量查全部数据（控制 token 消耗）

    Args:
        tools: 工具定义列表（当前未使用，保留以兼容未来扩展）

    Returns:
        工具说明字符串
    """
    return """
## 可用工具

⚠️ 重要：不需要在写作前批量查询角色。「当前可用角色」列表已足够。只查要写的 1-2 个角色。

可用工具包括：get_character、get_location、get_item、search_memories、search_chapters、
get_foreshadows、get_quests、get_writing_rule、check_consistency、check_time_consistency。

工具已通过 API 原生 function calling 提供，直接使用即可。""".strip()


def _build_story_state_section(context: Dict[str, Any]) -> Optional[str]:
    """
    构建故事状态摘要部分

    这是整个 System Prompt 中最重要的动态段——它告诉 LLM "当下是什么情况"。
    包含 4 层信息，按重要性降序排列：

      1. 故事名称：让 LLM 知道它在写哪个故事
      2. 主角信息：名称 + 核心身份锚定（绝对不能违背）+ 简短描述
      3. 当前场景：主角现在在哪
      4. 当前可用角色：谁在场景中

    ── available_characters vs active_characters 优先级规则 ──

    这是 Phase 5 设计的一个关键细节。当 NPC 日程系统启用时，
    available_characters（按时间+地点过滤后的"此时此地"角色）优先
    显示。只有当 NPCSchedule 为空时才退回到普通的 active_characters
    （故事中所有活跃角色的完整列表）。

    为什么优先显示过滤后的列表？
      因为 LLM 的注意力有限。如果给 LLM 一个 30 个角色的完整列表，
      LLM 可能记不住谁在哪。但给"当前在练功房的有林远"这样的精确信息，
      LLM 直接可以用。

    为什么保留 active_characters 作为 fallback？
      因为不是所有故事都配置了 NPCSchedule。对于那些没有日程的简单故事，
      active_characters 提供了基本的角色索引。

    Args:
        context: lightweight_builder.build_context() 产出的字典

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
        # 核心身份锚定 — MUST NOT 违背
        # 这里的 key_features 是从 _get_protagonist_summary() 的 EAV 特征查询中
        # 提取的"年龄、性别、身份、职业、年级"等核心标签。
        # 在 System Prompt 中标记为"绝对不能违背"可以显著减少 LLM
        # 在长故事中"遗忘"角色基础属性的错误。
        kf = prot.get("key_features", {})
        if kf:
            anchor_parts = []
            for k, v in kf.items():
                anchor_parts.append(f"{k}={v}")
            parts.append(f"⚠️ 核心身份锚定（绝对不能违背）：{'，'.join(anchor_parts)}")
        if prot.get("description"):
            parts.append(prot["description"])
        parts.append(f"使用 `get_character('{prot['name']}')` 获取详细信息")

    # 当前场景
    if context.get("current_location"):
        loc = context["current_location"]
        parts.append(f"\n## 当前场景：{loc['name']}")
        parts.append(f"使用 `get_location('{loc['name']}')` 获取详细信息")

    # 当前可用角色（优先使用日程过滤后的列表）
    # Phase 5 新增的 available_characters 来自 NPCSchedule 过滤，
    # 比全量角色列表更精确、更有用。
    available = context.get("available_characters")
    active = context.get("active_characters")
    if available:
        parts.append("\n## 当前可用角色（按时间+场景过滤）")
        for ch in available[:15]:
            parts.append(f"- {ch}")
        parts.append("使用 `get_character('角色名')` 获取详细信息")
    elif active:
        # 降级方案：没有 NPCSchedule 时，使用全量角色列表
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
    """
    构建可用场景与特殊时段部分（Phase 5 新增）

    这个 section 告诉 LLM 两件事：
      1. 哪些场景现在可用（已解锁 + 当前时段开放）
      2. 当前有哪些特殊时段生效（节日/剧情时段）

    为什么把这部分放在时间信息之后？
      因为场景可用性和特殊时段都依赖于"当前时间"——LLM 先知道现在是
      "秋季某日下午"，再看"哪些场景在这个时间开放"，逻辑上更通顺。

    ── 可用场景的作用 ──
      告诉 LLM 主角可以去哪些场景。如果 LLM 不知道"藏经阁现在开放"，
      它可能在剧情需要时让主角去藏经阁，结果发现数据库里的 open_periods
      配置说藏经阁只在上午开放，导致前后矛盾。

    ── 特殊时段的作用 ──
      以 Blockquote 格式（> 开头）展示 narrative_hint，
      如 "> 月圆之夜，桂花飘香，思乡之情涌上心头"。
      这种视觉上突出的格式让 LLM 更容易注意到这些提示。

    Args:
        context: lightweight_builder.build_context() 产出的字典

    Returns:
        可用场景与特殊时段字符串，无数据时返回 None
    """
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
    """
    构建时间信息部分（时间管理模块，Phase 5 新增）

    这个 section 是 LLM 的"时间锚"。它包含：
      1. 当前时间描述（纪元/年/月/日/季节/时段）
      2. 天气和节日信息（来自 SeasonConfig）
      3. 时间工具的说明和指引
      4. 时间一致性要求

    ── 为什么时间信息这么重要？ ──
      在 Phase 5 之前，LLM 生成章节时完全没有时间概念——它不知道现在
      是春天还是秋天、早晨还是黄昏。这导致季节描写混乱（前一句"秋叶飘落"
      后一句"春暖花开"）。时间系统从根本上解决了这个问题。

    ── 时间工具的放置策略 ──
      时间工具（advance_time / set_time 等）的说明放在这里而不是
      通用工具段（_build_tools_section），因为这些工具只和时间相关，
      放在时间段中可以让 LLM 在获取时间信息时一并看到能做什么操作。
      这是"上下文联想"设计——相关的内容放在一起。

    ── 一致性要求的用意 ──
      四点要求中最重要的可能是第 4 条："如果章节跨越了时间，请在生成
      完内容后调用 advance_time 推进时间"。这确保 LLM 在生成"三天后"
      之类的时间跳跃后，实际更新故事日历。否则会出现故事说"三天后"
      但 StoryCalendar.total_days 没有增加的问题。

    Args:
        context: lightweight_builder.build_context() 产出的字典

    Returns:
        时间信息字符串，无时间数据时返回 None
    """
    time_info = context.get("time_summary")
    if not time_info:
        return None

    parts = []
    parts.append("## 当前时间")

    # 优先使用 time_description（用户自定义的时间描述字符串）
    # 如 "玄黄纪元 三年春 三月十五 巳时"
    # 如果没有设置，则从各字段拼接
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
