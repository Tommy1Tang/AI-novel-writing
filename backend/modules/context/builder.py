# 上下文构建模块 - 构建章节写作所需的上下文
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
    """估算 token 数量（中文 1 字 ≈ 2 tokens，英文 1 词 ≈ 1.3 tokens）"""
    if not text:
        return 0
    cn_chars = sum(1 for c in text if "\u4e00" <= c <= "\u9fff")
    other_chars = len(text) - cn_chars
    return cn_chars * 2 + max(1, other_chars // 4)


# ---------------------------------------------------------------------------
# 数据容器
# ---------------------------------------------------------------------------

@dataclass
class CurrentState:
    """当前状态快照"""
    story_name: str = ""
    story_description: str = ""
    protagonist: Optional[Dict[str, Any]] = None
    current_location: Optional[Dict[str, Any]] = None
    active_characters: List[Dict[str, Any]] = field(default_factory=list)
    features: Dict[str, Any] = field(default_factory=dict)


@dataclass
class RecentChapter:
    """最近章节摘要"""
    chapter_number: int = 0
    title: str = ""
    summary: str = ""
    ending_paragraph: str = ""


@dataclass
class RelevantMemory:
    """检索到的相关记忆"""
    character_name: str = ""
    content: str = ""
    importance: int = 5
    chapter: Optional[int] = None


@dataclass
class ForeshadowInfo:
    """伏笔信息"""
    content: str = ""
    status: str = "pending"
    chapter_created: Optional[int] = None


@dataclass
class QuestInfo:
    """任务信息"""
    name: str = ""
    description: str = ""
    status: str = "active"
    deadline: Optional[str] = None


@dataclass
class ContextResult:
    """上下文构建结果"""
    # 各部分内容
    current_state: CurrentState = field(default_factory=CurrentState)
    recent_chapters: List[RecentChapter] = field(default_factory=list)
    relevant_memories: List[RelevantMemory] = field(default_factory=list)
    foreshadows: List[ForeshadowInfo] = field(default_factory=list)
    active_quests: List[QuestInfo] = field(default_factory=list)
    writing_rules: List[str] = field(default_factory=list)

    # Token 统计
    token_usage: Dict[str, int] = field(default_factory=dict)
    total_tokens: int = 0

    # 原始输入
    author_prompt: str = ""
    conversation_history: Optional[List[Dict[str, str]]] = None


# ---------------------------------------------------------------------------
# 核心构建器
# ---------------------------------------------------------------------------

class ContextBuilder:
    """构建章节写作所需的上下文

    上下文分层：
    - 必读层（~3000 tokens）：当前状态 + 最近章节摘要
    - 检索层（~2000 tokens）：向量检索的相关记忆
    - 按需层（~2000 tokens）：伏笔、任务、写作规则
    - 作者输入（~1000 tokens）：author_prompt + conversation_history
    """

    # 各层 token 预算比例
    BUDGET_RATIO_MUST_READ = 0.375   # 3000 / 8000
    BUDGET_RATIO_RETRIEVAL = 0.25    # 2000 / 8000
    BUDGET_RATIO_OPTIONAL = 0.25     # 2000 / 8000
    BUDGET_RATIO_AUTHOR = 0.125      # 1000 / 8000

    def __init__(self, story_id: str):
        self.story_id = story_id
        self.session: Session = get_session(story_id)
        self.token_budget: int = settings.CHAPTER_TOKEN_BUDGET
        self.max_recent_summaries: int = settings.MAX_RECENT_SUMMARIES
        self.max_memory_results: int = settings.MAX_MEMORY_RESULTS

    # ------------------------------------------------------------------
    # 公共 API
    # ------------------------------------------------------------------

    def build_context(
        self,
        author_prompt: str,
        conversation_history: Optional[List[Dict[str, str]]] = None,
    ) -> ContextResult:
        """构建完整上下文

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

        # 计算各层预算
        must_read_budget = int(self.token_budget * self.BUDGET_RATIO_MUST_READ)
        retrieval_budget = int(self.token_budget * self.BUDGET_RATIO_RETRIEVAL)
        optional_budget = int(self.token_budget * self.BUDGET_RATIO_OPTIONAL)

        try:
            # 1. 必读：当前状态
            state = self._load_current_state()
            state_tokens = estimate_tokens(json.dumps(
                state.__dict__, ensure_ascii=False, default=str
            ))
            result.current_state = state
            result.token_usage["current_state"] = state_tokens

            # 2. 必读：最近章节摘要
            remaining_must_read = must_read_budget - state_tokens
            chapters = self._load_recent_chapters(remaining_must_read)
            chapters_tokens = sum(
                estimate_tokens(c.summary + c.ending_paragraph)
                for c in chapters
            )
            result.recent_chapters = chapters
            result.token_usage["recent_chapters"] = chapters_tokens

            # 3. 检索：向量检索相关记忆
            memories = self._search_relevant_memories(author_prompt, retrieval_budget)
            memories_tokens = sum(estimate_tokens(m.content) for m in memories)
            result.relevant_memories = memories
            result.token_usage["relevant_memories"] = memories_tokens

            # 4. 按需：伏笔和任务（各占一半预算）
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

            # 5. 按需：写作规则（使用剩余预算）
            used_optional = result.token_usage["foreshadows"] + result.token_usage["active_quests"]
            remaining_optional = optional_budget - used_optional
            rules = self._load_writing_rules(remaining_optional)
            result.writing_rules = rules
            result.token_usage["writing_rules"] = sum(
                estimate_tokens(r) for r in rules
            )

            # 作者输入 token
            author_tokens = estimate_tokens(author_prompt)
            if conversation_history:
                for msg in conversation_history:
                    author_tokens += estimate_tokens(msg.get("content", ""))
            result.token_usage["author_input"] = author_tokens

            # 总计
            result.total_tokens = sum(result.token_usage.values())

        except Exception as e:
            logger.error(f"构建上下文失败: {e}", exc_info=True)
            raise

        finally:
            self.session.close()

        return result

    def format_for_llm(self, context: ContextResult) -> List[Dict[str, str]]:
        """将上下文格式化为 LLM 消息格式

        Args:
            context: build_context 返回的 ContextResult

        Returns:
            messages 数组，包含 system / context / user 消息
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
        """加载故事当前状态（主角、场景、活跃角色、特征值）"""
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

            # 主角特征值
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

            # 场景特征值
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

        # 活跃角色列表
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
        """加载最近 N 章的摘要和上一章结尾段落"""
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

            # 提取上一章结尾段落（最后一章取最后一段）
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
        """提取结尾段落"""
        if not content:
            return ""
        paragraphs = [p.strip() for p in content.split("\n") if p.strip()]
        if not paragraphs:
            return ""
        # 取最后一个非空段落，截断到 max_chars
        ending = paragraphs[-1]
        if len(ending) > max_chars:
            ending = ending[-max_chars:]
        return ending

    # ------------------------------------------------------------------
    # 内部方法：向量检索相关记忆
    # ------------------------------------------------------------------

    def _search_relevant_memories(
        self, query: str, token_budget: int
    ) -> List[RelevantMemory]:
        """根据 author_prompt 检索相关章节内容和角色记忆

        优先使用向量检索；若向量模块未初始化则回退到关键词匹配。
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
        """调用向量存储进行语义检索

        向量模块未初始化时返回空列表，由调用方决定回退策略。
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
        """加载待收伏笔"""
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
        """加载活跃任务"""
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
        """加载活跃的写作规则"""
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
