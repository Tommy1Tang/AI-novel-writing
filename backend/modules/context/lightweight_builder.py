"""
轻量级上下文构建模块

本模块实现了按需加载的上下文构建策略，是 ContextBuilder 的轻量级版本。

核心理念：
- 索引/目录常驻 System Prompt（轻量）
- 完整内容通过工具按需加载（重量）

与 ContextBuilder 的区别：
- ContextBuilder：全量加载所有信息，一次性注入
- LightweightContextBuilder：只加载摘要，详细信息通过工具按需获取

使用示例：
    builder = LightweightContextBuilder("story-123")
    context = builder.build_context("写一个开篇章节")
    # context 包含摘要信息，用于组装 System Prompt
    # 详细信息通过工具按需获取
"""

import json
import logging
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
    Item,
    Quest,
    Story,
    WritingRule,
)

logger = logging.getLogger(__name__)


class LightweightContextBuilder:
    """
    轻量级上下文构建器

    复用 ContextBuilder 的数据加载逻辑，
    但只输出摘要，详细信息通过工具按需获取。

    Args:
        story_id: 故事 ID
    """

    def __init__(self, story_id: str):
        """
        初始化轻量级上下文构建器

        Args:
            story_id: 故事 ID
        """
        self.story_id = story_id
        self.session: Session = get_session(story_id)
        self.token_budget: int = settings.CHAPTER_TOKEN_BUDGET
        self.max_recent_summaries: int = settings.MAX_RECENT_SUMMARIES

    def build_context(self, author_prompt: str) -> Dict[str, Any]:
        """
        构建轻量级上下文

        只返回摘要信息，用于组装 System Prompt。
        详细信息通过工具按需获取。

        Args:
            author_prompt: 作者输入的编写指令

        Returns:
            上下文字典，包含摘要信息
        """
        context = {}

        try:
            # 1. 故事基本信息（必读）
            story = self.session.query(Story).filter(Story.id == self.story_id).first()
            if story:
                context["story_name"] = story.name or ""
                context["story_description"] = story.description or ""

            # 2. 主角摘要（必读，只取名称和简短描述）
            protagonist = self._get_protagonist_summary()
            if protagonist:
                context["protagonist"] = protagonist

            # 3. 当前场景摘要（必读，只取名称）
            current_location = self._get_current_location_summary()
            if current_location:
                context["current_location"] = current_location

            # 4. 活跃角色列表（必读，只取名称，最多10个）
            context["active_characters"] = self._get_active_characters_summary()

            # 5. 最近章节摘要（必读，控制在 token 预算内）
            context["recent_chapters"] = self._get_recent_chapters_summary()

            # 6. 规则索引（按需，只取名称和分类）
            context["rules_index"] = self._get_rules_index()

            # 7. 记忆索引（按需，角色名 + 记忆数量）
            context["memory_index"] = self._get_memory_index()

            # 8. 伏笔摘要（按需，只取数量统计）
            context["foreshadows_summary"] = self._get_foreshadows_summary()

            # 9. 任务摘要（按需，只取数量统计）
            context["quests_summary"] = self._get_quests_summary()

            # 10. 物品摘要（按需，只取数量）
            context["items_summary"] = self._get_items_summary()

            # 11. 时间摘要（新增 — 时间管理模块）
            context["time_summary"] = self._get_time_summary()

            # 12. 当前可用角色（按时段+场景过滤 NPC 日程）
            context["available_characters"] = self._get_available_characters()

            # 13. 可用场景列表（已解锁且当前时段开放）
            context["available_scenes"] = self._get_available_scenes()

            # 14. 活跃特殊时段叙事提示
            context["active_special_periods"] = self._get_active_special_periods()

        except Exception as e:
            logger.error(f"构建轻量级上下文失败: {e}", exc_info=True)
            raise

        finally:
            self.session.close()

        return context

    # ------------------------------------------------------------------
    # 内部方法：获取摘要信息
    # ------------------------------------------------------------------

    def _get_protagonist_summary(self) -> Optional[Dict[str, Any]]:
        """
        获取主角摘要（只取名称和简短描述）

        Returns:
            主角摘要字典，包含 id, name, description
        """
        protagonist = (
            self.session.query(Character)
            .filter(
                Character.story_id == self.story_id,
                Character.type == "protagonist",
                Character.status == "active",
            )
            .first()
        )

        if not protagonist:
            return None

        # 获取主角的关键特征（年龄、性别、身份等）用于 System Prompt 锚定
        key_features = {}
        try:
            from modules.common.models import EntityFeature, FeatureDefinition
            efs = self.session.query(EntityFeature).filter(
                EntityFeature.story_id == self.story_id,
                EntityFeature.entity_type == "character",
                EntityFeature.entity_id == protagonist.id,
            ).all()
            # 加载特征定义名称映射
            fd_map = {}
            fds = self.session.query(FeatureDefinition).filter(
                FeatureDefinition.story_id == self.story_id,
            ).all()
            for fd in fds:
                fd_map[fd.id] = fd.name
            for ef in efs:
                parts = ef.feature_path.split(".")
                if len(parts) == 2:
                    feat_name = fd_map.get(parts[1], parts[1])
                    # 只取核心身份特征
                    if feat_name in ("年龄", "性别", "身份", "职业", "年级"):
                        try:
                            val = json.loads(ef.feature_value) if ef.feature_value else None
                        except (json.JSONDecodeError, TypeError):
                            val = ef.feature_value
                        if val:
                            key_features[feat_name] = val
        except Exception:
            pass

        return {
            "id": protagonist.id,
            "name": protagonist.name,
            "description": protagonist.description[:100] if protagonist.description else "",
            "key_features": key_features,
        }

    def _get_current_location_summary(self) -> Optional[Dict[str, Any]]:
        """
        获取当前场景摘要（只取名称）

        Returns:
            场景摘要字典，包含 id, name
        """
        location = (
            self.session.query(Location)
            .filter(Location.story_id == self.story_id)
            .order_by(Location.updated_at.desc())
            .first()
        )

        if not location:
            return None

        return {
            "id": location.id,
            "name": location.name,
        }

    def _get_active_characters_summary(self) -> List[Dict[str, Any]]:
        """
        获取活跃角色列表（只取名称，最多10个）

        Returns:
            角色摘要列表，每项包含 id, name
        """
        characters = (
            self.session.query(Character)
            .filter(
                Character.story_id == self.story_id,
                Character.status == "active",
                Character.type != "protagonist",
            )
            .limit(10)
            .all()
        )

        return [{"id": c.id, "name": c.name} for c in characters]

    def _get_recent_chapters_summary(self) -> List[Dict[str, Any]]:
        """
        获取最近章节摘要（控制在 token 预算内）

        Returns:
            章节摘要列表，按章节号正序排列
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

        result = []
        token_budget = int(self.token_budget * 0.3)  # 30% 给最近章节
        used_tokens = 0

        for ch in chapters:
            summary = ch.summary or ""
            ending = ""

            # 最后一章提取结尾段落
            if ch.content and ch == chapters[0]:
                ending = self._extract_ending_paragraph(ch.content)

            item_tokens = self._estimate_tokens(summary + ending)
            if used_tokens + item_tokens > token_budget:
                break

            result.append(
                {
                    "chapter_number": ch.chapter_number,
                    "title": ch.title or f"第{ch.chapter_number}章",
                    "summary": summary,
                    "ending_paragraph": ending,
                }
            )
            used_tokens += item_tokens

        # 按章节号正序排列
        result.sort(key=lambda c: c["chapter_number"])
        return result

    def _get_available_characters(self) -> List[str]:
        """获取当前时段在当前位置可用的角色列表（按日程过滤）"""
        try:
            from modules.common.models import NPCSchedule, StoryCalendar
        except ImportError:
            return []

        cal = self.session.query(StoryCalendar).filter(
            StoryCalendar.story_id == self.story_id
        ).first()
        if not cal or not cal.period:
            return []

        current_period = cal.period

        # Find current location (most recently updated)
        loc = self.session.query(Location).filter(
            Location.story_id == self.story_id
        ).order_by(Location.updated_at.desc()).first()
        if not loc:
            return []

        # Batch load all locations, build parent_id→children map (Python-side recursion)
        all_locs = self.session.query(Location).filter(
            Location.story_id == self.story_id
        ).all()
        child_map = {}
        for l in all_locs:
            if l.parent_id:
                child_map.setdefault(l.parent_id, []).append(l.id)

        def _collect(pid: str) -> List[str]:
            ids = [pid]
            for cid in child_map.get(pid, []):
                ids.extend(_collect(cid))
            return ids

        location_ids = _collect(loc.id)

        # Query schedules matching current period + location scope
        schedules = self.session.query(NPCSchedule).filter(
            NPCSchedule.story_id == self.story_id,
            NPCSchedule.time_period == current_period,
            NPCSchedule.location_id.in_(location_ids)
        ).all()
        if not schedules:
            return []

        # Build lookup dicts for location name and character name
        loc_names = {l.id: l.name for l in all_locs}
        char_ids = list({s.character_id for s in schedules})
        chars = self.session.query(Character).filter(Character.id.in_(char_ids)).all()
        char_names = {c.id: c.name for c in chars}

        return [
            f"{char_names.get(s.character_id, '?')}({s.activity or '活动'}) @ {loc_names.get(s.location_id, '?')}"
            for s in schedules
        ]

    def _get_available_scenes(self) -> List[str]:
        """获取已解锁且当前时段开放的场景列表"""
        try:
            from modules.common.models import StoryCalendar
        except ImportError:
            return []

        cal = self.session.query(StoryCalendar).filter(
            StoryCalendar.story_id == self.story_id
        ).first()
        if not cal or not cal.period:
            return []

        current_period = cal.period
        scenes = self.session.query(Location).filter(
            Location.story_id == self.story_id,
            Location.is_unlocked == True
        ).all()

        result = []
        for scene in scenes:
            if not scene.open_periods:
                result.append(scene.name)
                continue
            try:
                periods = json.loads(scene.open_periods)
                if isinstance(periods, list) and current_period in periods:
                    result.append(scene.name)
            except (json.JSONDecodeError, TypeError):
                result.append(scene.name)

        return result

    def _get_active_special_periods(self) -> List[str]:
        """获取当前日期所在的特殊时段叙事提示"""
        try:
            from modules.common.models import StoryCalendar
        except ImportError:
            return []

        cal = self.session.query(StoryCalendar).filter(
            StoryCalendar.story_id == self.story_id
        ).first()
        if not cal or not cal.special_periods or not cal.month or not cal.day:
            return []

        try:
            periods = json.loads(cal.special_periods)
        except (json.JSONDecodeError, TypeError):
            return []

        current = cal.month * 100 + cal.day
        result = []
        for p in periods:
            if not isinstance(p, dict):
                continue
            sm, sd = p.get("start_month"), p.get("start_day")
            em, ed = p.get("end_month"), p.get("end_day")
            hint = p.get("narrative_hint", p.get("name", ""))
            if not (sm and sd and em and ed and hint):
                continue
            start = sm * 100 + sd
            end = em * 100 + ed
            # Single-year range or year-crossing range check
            if (start <= end and start <= current <= end) or \
               (start > end and (current >= start or current <= end)):
                result.append(hint)

        return result

    def _extract_ending_paragraph(self, content: str, max_chars: int = 500) -> str:
        """
        提取章节结尾段落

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
            ending = ending[-max_chars:]
        return ending

    def _estimate_tokens(self, text: str) -> int:
        """
        估算文本的 token 数量

        使用简化的估算规则：
        - 中文字符：1 字 ≈ 2 tokens
        - 其他字符（英文、标点等）：4 字符 ≈ 1 token
        """
        if not text:
            return 0
        cn_chars = sum(1 for c in text if "\u4e00" <= c <= "\u9fff")
        other_chars = len(text) - cn_chars
        return cn_chars * 2 + max(1, other_chars // 4)

    def _get_rules_index(self) -> str:
        """
        获取规则索引（只取名称和分类）

        Returns:
            规则索引字符串，格式如：
            - [style] 文风要求
            - [world] 修仙体系
        """
        rules = (
            self.session.query(WritingRule)
            .filter(
                WritingRule.story_id == self.story_id,
                WritingRule.is_active == True,
            )
            .all()
        )

        if not rules:
            return ""

        index_lines = []
        for rule in rules:
            index_lines.append(f"- [{rule.category}] {rule.name}")

        return "\n".join(index_lines)

    def _get_memory_index(self) -> str:
        """
        获取记忆索引（角色名 + 记忆数量）

        Returns:
            记忆索引字符串，格式如：
            - 林远（5条记忆）
            - 清虚道人（3条记忆）
        """
        characters = (
            self.session.query(Character)
            .filter(
                Character.story_id == self.story_id,
                Character.status == "active",
            )
            .all()
        )

        if not characters:
            return ""

        index_lines = []
        for char in characters:
            memory_count = (
                self.session.query(CharacterMemory)
                .filter(
                    CharacterMemory.story_id == self.story_id,
                    CharacterMemory.character_id == char.id,
                    CharacterMemory.status == "active",
                )
                .count()
            )
            if memory_count > 0:
                index_lines.append(f"- {char.name}（{memory_count}条记忆）")

        return "\n".join(index_lines) if index_lines else ""

    def _get_foreshadows_summary(self) -> Dict[str, int]:
        """
        获取伏笔摘要（只取数量统计）

        Returns:
            伏笔摘要字典，包含 pending, ready, activated, total
        """
        pending = (
            self.session.query(Foreshadow)
            .filter(
                Foreshadow.story_id == self.story_id,
                Foreshadow.status == "pending",
            )
            .count()
        )
        ready = (
            self.session.query(Foreshadow)
            .filter(
                Foreshadow.story_id == self.story_id,
                Foreshadow.status == "ready",
            )
            .count()
        )
        activated = (
            self.session.query(Foreshadow)
            .filter(
                Foreshadow.story_id == self.story_id,
                Foreshadow.status == "activated",
            )
            .count()
        )

        return {
            "pending": pending,
            "ready": ready,
            "activated": activated,
            "total": pending + ready + activated,
        }

    def _get_quests_summary(self) -> Dict[str, int]:
        """
        获取任务摘要（只取数量统计）

        Returns:
            任务摘要字典，包含 active, ready, total
        """
        active = (
            self.session.query(Quest)
            .filter(
                Quest.story_id == self.story_id,
                Quest.status == "active",
            )
            .count()
        )
        ready = (
            self.session.query(Quest)
            .filter(
                Quest.story_id == self.story_id,
                Quest.status == "ready",
            )
            .count()
        )

        return {
            "active": active,
            "ready": ready,
            "total": active + ready,
        }

    def _get_items_summary(self) -> Dict[str, int]:
        """
        获取物品摘要（只取数量）

        Returns:
            物品摘要字典，包含 total
        """
        total = (
            self.session.query(Item)
            .filter(Item.story_id == self.story_id)
            .count()
        )

        return {
            "total": total,
        }

    def _get_time_summary(self) -> Optional[Dict[str, Any]]:
        """获取当前时间摘要（时间管理模块）"""
        try:
            from modules.common.models import StoryCalendar, SeasonConfig
        except ImportError:
            return None

        cal = self.session.query(StoryCalendar).filter(
            StoryCalendar.story_id == self.story_id
        ).first()
        if not cal:
            return None

        season_info = None
        if cal.season:
            import json
            sc = self.session.query(SeasonConfig).filter(
                SeasonConfig.story_id == self.story_id,
                SeasonConfig.season == cal.season
            ).first()
            if sc:
                season_info = {
                    "weather": json.loads(sc.weather) if sc.weather else [],
                    "festivals": json.loads(sc.festivals) if sc.festivals else [],
                }

        return {
            "era": cal.era,
            "year": cal.year,
            "season": cal.season,
            "month": cal.month,
            "day": cal.day,
            "period": cal.period,
            "total_days": cal.total_days,
            "current_chapter": cal.current_chapter,
            "time_description": cal.time_description,
            "season_info": season_info,
        }
