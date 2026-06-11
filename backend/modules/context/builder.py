"""
上下文构建模块

本模块负责构建章节写作所需的完整上下文，是连接「数据层」和「LLM 层」的核心桥梁。

上下文分层架构（总预算约 8000 tokens）：
┌─────────────────────────────────────────────────┐
│  必读层（~3000 tokens）                          │
│  ├── 当前状态：主角信息、场景、活跃角色、特征值    │
│  └── 最近章节摘要：最近 3 章的摘要 + 上章结尾     │
├─────────────────────────────────────────────────┤
│  检索层（~2000 tokens）                          │
│  └── 向量检索的相关记忆和章节片段                  │
├─────────────────────────────────────────────────┤
│  按需层（~2000 tokens）                          │
│  ├── 待收伏笔                                    │
│  ├── 活跃任务                                    │
│  └── 写作规则                                    │
├─────────────────────────────────────────────────┤
│  作者输入（~1000 tokens）                        │
│  └── 编写指令 + 对话历史                         │
└─────────────────────────────────────────────────┘

使用示例：
    builder = ContextBuilder("story-123")
    context = builder.build_context("写一个开篇章节")
    messages = builder.format_for_llm(context)
    # 将 messages 传给 LLM 生成章节
"""

import json
import logging
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional

from sqlalchemy.orm import Session

from config import settings
from modules.common.database import get_session
from modules.common.models import (
    Character,
    CharacterMemory,
    Chapter,
    EntityFeature,
    Foreshadow,
    Location,
    Quest,
    Story,
    WritingRule,
)

logger = logging.getLogger(__name__)


# ---------------------------------------------------------------------------
# Token 估算工具
# ---------------------------------------------------------------------------

def estimate_tokens(text: str) -> int:
    """
    估算文本的 token 数量

    使用简化的估算规则：
    - 中文字符：1 字 ≈ 2 tokens
    - 其他字符（英文、标点等）：4 字符 ≈ 1 token

    注意：这是粗略估算，实际 token 数取决于具体的 tokenizer。

    Args:
        text: 待估算的文本

    Returns:
        估算的 token 数量
    """
    if not text:
        return 0
    cn_chars = sum(1 for c in text if "\u4e00" <= c <= "\u9fff")  # 统计中文字符
    other_chars = len(text) - cn_chars
    return cn_chars * 2 + max(1, other_chars // 4)


# ---------------------------------------------------------------------------
# 数据容器（使用 dataclass 定义结构化数据）
# ---------------------------------------------------------------------------

@dataclass
class CurrentState:
    """
    故事当前状态快照

    包含构建上下文所需的核心状态信息：故事基本信息、主角、当前场景、活跃角色等。
    """
    story_name: str = ""                               # 故事名称
    story_description: str = ""                        # 故事简介
    protagonist: Optional[Dict[str, Any]] = None       # 主角信息
    current_location: Optional[Dict[str, Any]] = None  # 当前场景信息
    active_characters: List[Dict[str, Any]] = field(default_factory=list)  # 活跃角色列表
    features: Dict[str, Any] = field(default_factory=dict)  # 特征值字典


@dataclass
class RecentChapter:
    """
    最近章节摘要

    存储最近几章的摘要信息，用于保持剧情连贯性。
    最后一章还会包含结尾段落，便于续写。
    """
    chapter_number: int = 0    # 章节号
    title: str = ""            # 章节标题
    summary: str = ""          # 章节摘要
    ending_paragraph: str = "" # 结尾段落（仅最后一章）


@dataclass
class RelevantMemory:
    """
    检索到的相关记忆

    通过向量检索找到的与当前编写指令相关的记忆片段。
    """
    character_name: str = ""   # 角色名称
    content: str = ""          # 记忆内容
    importance: int = 5        # 重要性（1-10）
    chapter: Optional[int] = None  # 产生的章节号


@dataclass
class ForeshadowInfo:
    """
    伏笔信息

    存储待回收的伏笔信息，提醒 LLM 在合适时机回收伏笔。
    """
    content: str = ""                  # 伏笔内容
    status: str = "pending"            # 状态：pending, ready
    chapter_created: Optional[int] = None  # 埋设章节号


@dataclass
class QuestInfo:
    """
    任务信息

    存储活跃任务信息，帮助 LLM 在章节中推进任务剧情。
    """
    name: str = ""             # 任务名称
    description: str = ""      # 任务描述
    status: str = "active"     # 状态：active, ready
    deadline: Optional[str] = None  # 截止时间


@dataclass
class ContextResult:
    """
    上下文构建结果

    包含构建完成的所有上下文内容和 token 统计信息。
    """
    # 各部分内容
    current_state: CurrentState = field(default_factory=CurrentState)
    recent_chapters: List[RecentChapter] = field(default_factory=list)
    relevant_memories: List[RelevantMemory] = field(default_factory=list)
    foreshadows: List[ForeshadowInfo] = field(default_factory=list)
    active_quests: List[QuestInfo] = field(default_factory=list)
    writing_rules: List[str] = field(default_factory=list)

    # Token 统计（用于监控和调试）
    token_usage: Dict[str, int] = field(default_factory=dict)  # 各部分的 token 用量
    total_tokens: int = 0  # 总 token 数

    # 原始输入（传递给 format_for_llm 使用）
    author_prompt: str = ""  # 作者编写指令
    conversation_history: Optional[List[Dict[str, str]]] = None  # 对话历史


# ---------------------------------------------------------------------------
# 核心构建器
# ---------------------------------------------------------------------------

class ContextBuilder:
    """
    上下文构建器

    负责从数据库加载故事状态、检索相关记忆、加载伏笔任务等，
    并将这些信息组装成 LLM 可理解的消息格式。

    上下文分层策略：
    - 必读层（37.5%）：当前状态 + 最近章节摘要
    - 检索层（25%）：向量检索的相关记忆
    - 按需层（25%）：伏笔、任务、写作规则
    - 作者输入（12.5%）：编写指令 + 对话历史

    Args:
        story_id: 故事 ID
    """

    # 各层 token 预算比例
    BUDGET_RATIO_MUST_READ = 0.375   # 必读层 37.5%
    BUDGET_RATIO_RETRIEVAL = 0.25    # 检索层 25%
    BUDGET_RATIO_OPTIONAL = 0.25     # 按需层 25%
    BUDGET_RATIO_AUTHOR = 0.125      # 作者输入 12.5%

    def __init__(self, story_id: str):
        """
        初始化上下文构建器

        Args:
            story_id: 故事 ID
        """
        self.story_id = story_id
        self.session: Session = get_session(story_id)
        self.token_budget: int = settings.CHAPTER_TOKEN_BUDGET  # 总 token 预算
        self.max_recent_summaries: int = settings.MAX_RECENT_SUMMARIES  # 最近章节数
        self.max_memory_results: int = settings.MAX_MEMORY_RESULTS  # 最大记忆检索数

    # ------------------------------------------------------------------
    # 公共 API
    # ------------------------------------------------------------------

    def build_context(
        self,
        author_prompt: str,
        conversation_history: Optional[List[Dict[str, str]]] = None,
    ) -> ContextResult:
        """
        构建完整的写作上下文

        按照分层策略加载各类信息，每层严格控制 token 用量。

        Args:
            author_prompt: 作者输入的编写指令
            conversation_history: 对话历史（可选）

        Returns:
            ContextResult 包含完整上下文和 token 统计
        """
        result = ContextResult(
            author_prompt=author_prompt,
            conversation_history=conversation_history,
        )

        # 计算各层 token 预算
        must_read_budget = int(self.token_budget * self.BUDGET_RATIO_MUST_READ)
        retrieval_budget = int(self.token_budget * self.BUDGET_RATIO_RETRIEVAL)
        optional_budget = int(self.token_budget * self.BUDGET_RATIO_OPTIONAL)

        try:
            # 1. 必读层：加载当前状态
            state = self._load_current_state()
            state_tokens = estimate_tokens(json.dumps(
                state.__dict__, ensure_ascii=False, default=str
            ))
            result.current_state = state
            result.token_usage["current_state"] = state_tokens

            # 2. 必读层：加载最近章节摘要
            remaining_must_read = must_read_budget - state_tokens
            chapters = self._load_recent_chapters(remaining_must_read)
            chapters_tokens = sum(
                estimate_tokens(c.summary + c.ending_paragraph)
                for c in chapters
            )
            result.recent_chapters = chapters
            result.token_usage["recent_chapters"] = chapters_tokens

            # 3. 检索层：向量检索相关记忆
            memories = self._search_relevant_memories(author_prompt, retrieval_budget)
            memories_tokens = sum(estimate_tokens(m.content) for m in memories)
            result.relevant_memories = memories
            result.token_usage["relevant_memories"] = memories_tokens

            # 4. 按需层：加载伏笔和任务（各占一半预算）
            half_optional = optional_budget // 2
            foreshadows = self._load_foreshadows(half_optional)
            quests = self._load_active_quests(half_optional)
            result.foreshadows = foreshadows
            result.active_quests = quests
            result.token_usage["foreshadows"] = sum(
                estimate_tokens(f.content) for f in foreshadows
            )
            result.token_usage["active_quests"] = sum(
                estimate_tokens(q.name + q.description) for q in quests
            )

            # 5. 按需层：加载写作规则（使用剩余预算）
            used_optional = result.token_usage["foreshadows"] + result.token_usage["active_quests"]
            remaining_optional = optional_budget - used_optional
            rules = self._load_writing_rules(remaining_optional)
            result.writing_rules = rules
            result.token_usage["writing_rules"] = sum(
                estimate_tokens(r) for r in rules
            )

            # 作者输入 token 统计
            author_tokens = estimate_tokens(author_prompt)
            if conversation_history:
                for msg in conversation_history:
                    author_tokens += estimate_tokens(msg.get("content", ""))
            result.token_usage["author_input"] = author_tokens

            # 总 token 数
            result.total_tokens = sum(result.token_usage.values())

        except Exception as e:
            logger.error(f"构建上下文失败: {e}", exc_info=True)
            raise

        finally:
            self.session.close()

        return result

    def format_for_llm(self, context: ContextResult) -> List[Dict[str, str]]:
        """
        将上下文格式化为 LLM 消息格式

        将 ContextResult 转换为 OpenAI API 的 messages 数组格式。
        消息结构：
        1. system 消息：写作规则 + 角色设定
        2. assistant 消息：上下文摘要（故事状态、场景、章节等）
        3. user 消息：作者编写指令

        Args:
            context: build_context 返回的 ContextResult

        Returns:
            messages 数组，可直接传给 LLM client
        """
        messages: List[Dict[str, str]] = []

        # --- system 消息：写作规则 + 角色设定 ---
        system_parts: List[str] = []
        system_parts.append("你是一位专业的小说写作助手，负责根据上下文续写章节内容。")

        if context.writing_rules:
            system_parts.append("\n## 写作规则\n")
            for rule in context.writing_rules:
                system_parts.append(f"- {rule}")

        if context.current_state.protagonist:
            prot = context.current_state.protagonist
            system_parts.append(f"\n## 主角设定\n姓名：{prot.get('name', '未知')}")
            if prot.get("description"):
                system_parts.append(f"描述：{prot['description']}")

        messages.append({"role": "system", "content": "\n".join(system_parts)})

        # --- assistant 消息：上下文摘要 ---
        context_parts: List[str] = []

        # 故事信息
        ctx = context.current_state
        context_parts.append(f"# 故事：{ctx.story_name}")
        if ctx.story_description:
            context_parts.append(f"简介：{ctx.story_description}")

        # 当前场景
        if ctx.current_location:
            loc = ctx.current_location
            context_parts.append(f"\n## 当前场景：{loc.get('name', '未知')}")
            if loc.get("description"):
                context_parts.append(loc["description"])

        # 主角特征
        if ctx.features:
            context_parts.append("\n## 主角当前状态")
            for path, value in ctx.features.items():
                context_parts.append(f"- {path}: {value}")

        # 活跃角色
        if ctx.active_characters:
            context_parts.append("\n## 场景中的人物")
            for ch in ctx.active_characters:
                context_parts.append(f"- {ch.get('name', '未知')}: {ch.get('description', '')}")

        # 最近章节
        if context.recent_chapters:
            context_parts.append("\n## 最近章节摘要")
            for ch in context.recent_chapters:
                context_parts.append(f"\n### 第{ch.chapter_number}章 {ch.title}")
                if ch.summary:
                    context_parts.append(ch.summary)
                if ch.ending_paragraph:
                    context_parts.append(f"\n上一章结尾：\n{ch.ending_paragraph}")

        # 相关记忆
        if context.relevant_memories:
            context_parts.append("\n## 相关记忆")
            for mem in context.relevant_memories:
                prefix = f"[{mem.character_name}] " if mem.character_name else ""
                context_parts.append(f"- {prefix}{mem.content}")

        # 伏笔
        if context.foreshadows:
            context_parts.append("\n## 待收伏笔")
            for fs in context.foreshadows:
                context_parts.append(f"- [{fs.status}] {fs.content}")

        # 活跃任务
        if context.active_quests:
            context_parts.append("\n## 活跃任务")
            for q in context.active_quests:
                deadline = f"（截止：{q.deadline}）" if q.deadline else ""
                context_parts.append(f"- {q.name}{deadline}: {q.description}")

        messages.append({"role": "assistant", "content": "\n".join(context_parts)})

        # --- user 消息：作者指令 ---
        user_content = context.author_prompt
        if context.conversation_history:
            # 将对话历史追加到用户消息前面
            history_text = "\n".join(
                f"[{m.get('role', 'user')}]: {m.get('content', '')}"
                for m in context.conversation_history
            )
            user_content = f"对话历史：\n{history_text}\n\n当前指令：\n{user_content}"

        messages.append({"role": "user", "content": user_content})

        return messages

    # ------------------------------------------------------------------
    # 内部方法：加载当前状态
    # ------------------------------------------------------------------

    def _load_current_state(self) -> CurrentState:
        """
        加载故事当前状态

        从数据库加载：故事基本信息、主角、当前场景、活跃角色、特征值。
        """
        state = CurrentState()

        # 故事基本信息
        story = self.session.query(Story).filter(Story.id == self.story_id).first()
        if story:
            state.story_name = story.name or ""
            state.story_description = story.description or ""

        # 主角（第一个 protagonist 类型的角色）
        protagonist = (
            self.session.query(Character)
            .filter(
                Character.story_id == self.story_id,
                Character.type == "protagonist",
                Character.status == "active",
            )
            .first()
        )

        if protagonist:
            state.protagonist = {
                "id": protagonist.id,
                "name": protagonist.name,
                "description": protagonist.description or "",
                "system_prompt": protagonist.system_prompt or "",
            }

            # 加载主角的特征值
            features = (
                self.session.query(EntityFeature)
                .filter(
                    EntityFeature.story_id == self.story_id,
                    EntityFeature.entity_type == "character",
                    EntityFeature.entity_id == protagonist.id,
                )
                .all()
            )
            for f in features:
                try:
                    state.features[f.feature_path] = json.loads(f.feature_value)
                except (json.JSONDecodeError, TypeError):
                    state.features[f.feature_path] = f.feature_value

        # 当前场景（最新更新的场景）
        location = (
            self.session.query(Location)
            .filter(Location.story_id == self.story_id)
            .order_by(Location.updated_at.desc())
            .first()
        )

        if location:
            state.current_location = {
                "id": location.id,
                "name": location.name,
                "description": location.description or "",
                "type": location.type or "",
            }

            # 加载场景的特征值
            loc_features = (
                self.session.query(EntityFeature)
                .filter(
                    EntityFeature.story_id == self.story_id,
                    EntityFeature.entity_type == "location",
                    EntityFeature.entity_id == location.id,
                )
                .all()
            )
            for f in loc_features:
                try:
                    state.features[f.feature_path] = json.loads(f.feature_value)
                except (json.JSONDecodeError, TypeError):
                    state.features[f.feature_path] = f.feature_value

        # 活跃角色列表（最多 10 个，排除主角）
        active_characters = (
            self.session.query(Character)
            .filter(
                Character.story_id == self.story_id,
                Character.status == "active",
                Character.type != "protagonist",
            )
            .limit(10)
            .all()
        )
        state.active_characters = [
            {"id": c.id, "name": c.name, "description": c.description or ""}
            for c in active_characters
        ]

        return state

    # ------------------------------------------------------------------
    # 内部方法：加载最近章节
    # ------------------------------------------------------------------

    def _load_recent_chapters(self, token_budget: int) -> List[RecentChapter]:
        """
        加载最近 N 章的摘要和上一章结尾段落

        Args:
            token_budget: token 预算上限

        Returns:
            最近章节列表（按章节号正序排列）
        """
        chapters = (
            self.session.query(Chapter)
            .filter(
                Chapter.story_id == self.story_id,
                Chapter.status.in_(["saved", "published"]),
            )
            .order_by(Chapter.chapter_number.desc())
            .limit(self.max_recent_summaries)
            .all()
        )

        result: List[RecentChapter] = []
        used_tokens = 0

        for ch in chapters:
            summary = ch.summary or ""
            ending = ""

            # 最后一章提取结尾段落，用于续写衔接
            if ch.content and ch == chapters[0]:
                ending = self._extract_ending_paragraph(ch.content)

            item_tokens = estimate_tokens(summary + ending)
            if used_tokens + item_tokens > token_budget:
                break

            result.append(
                RecentChapter(
                    chapter_number=ch.chapter_number,
                    title=ch.title or f"第{ch.chapter_number}章",
                    summary=summary,
                    ending_paragraph=ending,
                )
            )
            used_tokens += item_tokens

        # 按章节号正序排列
        result.sort(key=lambda c: c.chapter_number)
        return result

    def _extract_ending_paragraph(self, content: str, max_chars: int = 500) -> str:
        """
        提取章节结尾段落

        从章节内容中提取最后一个非空段落，截断到指定长度。

        Args:
            content: 章节内容
            max_chars: 最大字符数

        Returns:
            结尾段落文本
        """
        if not content:
            return ""
        paragraphs = [p.strip() for p in content.split("\n") if p.strip()]
        if not paragraphs:
            return ""
        ending = paragraphs[-1]
        if len(ending) > max_chars:
            ending = ending[-max_chars:]  # 截取末尾部分
        return ending

    # ------------------------------------------------------------------
    # 内部方法：向量检索相关记忆
    # ------------------------------------------------------------------

    def _search_relevant_memories(
        self, query: str, token_budget: int
    ) -> List[RelevantMemory]:
        """
        检索与编写指令相关的记忆

        优先使用向量语义检索；若向量模块未初始化则回退到数据库查询。

        Args:
            query: 查询文本（编写指令）
            token_budget: token 预算上限

        Returns:
            相关记忆列表
        """
        results: List[RelevantMemory] = []
        used_tokens = 0

        # 尝试向量检索
        vector_results = self._vector_search(query)
        if vector_results:
            for item in vector_results:
                content = item.get("content", "")
                item_tokens = estimate_tokens(content)
                if used_tokens + item_tokens > token_budget:
                    break
                results.append(
                    RelevantMemory(
                        character_name=item.get("character_name", ""),
                        content=content,
                        importance=item.get("importance", 5),
                        chapter=item.get("chapter"),
                    )
                )
                used_tokens += item_tokens
            return results

        # 回退：从角色记忆表查询高重要性记忆
        memories = (
            self.session.query(CharacterMemory)
            .filter(
                CharacterMemory.story_id == self.story_id,
                CharacterMemory.status == "active",
            )
            .order_by(CharacterMemory.importance.desc())
            .limit(self.max_memory_results)
            .all()
        )

        for mem in memories:
            content = mem.content or ""
            item_tokens = estimate_tokens(content)
            if used_tokens + item_tokens > token_budget:
                break

            # 获取角色名称
            char_name = ""
            char = (
                self.session.query(Character)
                .filter(Character.id == mem.character_id)
                .first()
            )
            if char:
                char_name = char.name

            results.append(
                RelevantMemory(
                    character_name=char_name,
                    content=content,
                    importance=mem.importance,
                    chapter=mem.created_chapter,
                )
            )
            used_tokens += item_tokens

        return results

    def _vector_search(self, query: str) -> List[Dict[str, Any]]:
        """
        调用向量存储进行语义检索

        向量模块未初始化时返回空列表，由调用方决定回退策略。

        Args:
            query: 查询文本

        Returns:
            检索结果列表，每项包含 content, character_name, importance, chapter
        """
        try:
            from modules.vector import get_vector_store  # type: ignore

            store = get_vector_store(self.story_id)
            if store is None:
                return []

            hits = store.search(query, limit=self.max_memory_results)
            return [
                {
                    "content": h.get("content", ""),
                    "character_name": h.get("metadata", {}).get("character_name", ""),
                    "importance": h.get("metadata", {}).get("importance", 5),
                    "chapter": h.get("metadata", {}).get("chapter"),
                }
                for h in hits
            ]
        except (ImportError, AttributeError):
            # 向量模块尚未实现，静默降级
            logger.debug("向量模块未初始化，跳过语义检索")
            return []
        except Exception as e:
            logger.warning(f"向量检索失败，回退到数据库查询: {e}")
            return []

    # ------------------------------------------------------------------
    # 内部方法：加载伏笔和任务
    # ------------------------------------------------------------------

    def _load_foreshadows(self, token_budget: int) -> List[ForeshadowInfo]:
        """
        加载待回收的伏笔

        Args:
            token_budget: token 预算上限

        Returns:
            待回收伏笔列表
        """
        foreshadows = (
            self.session.query(Foreshadow)
            .filter(
                Foreshadow.story_id == self.story_id,
                Foreshadow.status.in_(["pending", "ready"]),
            )
            .order_by(Foreshadow.chapter_created.asc())
            .all()
        )

        result: List[ForeshadowInfo] = []
        used_tokens = 0

        for fs in foreshadows:
            content = fs.content or ""
            item_tokens = estimate_tokens(content)
            if used_tokens + item_tokens > token_budget:
                break
            result.append(
                ForeshadowInfo(
                    content=content,
                    status=fs.status,
                    chapter_created=fs.chapter_created,
                )
            )
            used_tokens += item_tokens

        return result

    def _load_active_quests(self, token_budget: int) -> List[QuestInfo]:
        """
        加载活跃任务

        Args:
            token_budget: token 预算上限

        Returns:
            活跃任务列表
        """
        quests = (
            self.session.query(Quest)
            .filter(
                Quest.story_id == self.story_id,
                Quest.status.in_(["active", "ready"]),
            )
            .order_by(Quest.created_at.asc())
            .all()
        )

        result: List[QuestInfo] = []
        used_tokens = 0

        for q in quests:
            text = (q.name or "") + (q.description or "")
            item_tokens = estimate_tokens(text)
            if used_tokens + item_tokens > token_budget:
                break
            result.append(
                QuestInfo(
                    name=q.name or "",
                    description=q.description or "",
                    status=q.status,
                    deadline=q.deadline,
                )
            )
            used_tokens += item_tokens

        return result

    # ------------------------------------------------------------------
    # 内部方法：加载写作规则
    # ------------------------------------------------------------------

    def _load_writing_rules(self, token_budget: int) -> List[str]:
        """
        加载活跃的写作规则

        Args:
            token_budget: token 预算上限

        Returns:
            写作规则字符串列表
        """
        rules = (
            self.session.query(WritingRule)
            .filter(
                WritingRule.story_id == self.story_id,
                WritingRule.is_active == True,
            )
            .order_by(WritingRule.category.asc())
            .all()
        )

        result: List[str] = []
        used_tokens = 0

        for rule in rules:
            text = f"[{rule.category}] {rule.name}: {rule.content}"
            item_tokens = estimate_tokens(text)
            if used_tokens + item_tokens > token_budget:
                break
            result.append(text)
            used_tokens += item_tokens

        return result
