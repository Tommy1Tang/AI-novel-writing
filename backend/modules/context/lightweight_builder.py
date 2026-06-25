"""
轻量级上下文构建模块 — Skill Loading 策略的核心实现

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# 核心架构决策：Skill Loading vs Full Context Injection

## 问题背景

传统的故事生成系统在每次 LLM 调用时，会将所有数据（角色完整信息、场景描述、
记忆、规则等）一股脑塞进 System Prompt。这在故事规模小的时候可行，但一旦
角色超过 5 个、章节超过 10 章，Prompt 就会迅速膨胀到 20k+ tokens，导致:

  1. Token 费用爆炸 — 每轮对话都带着完整数据，大部分 LLM 根本用不上
  2. 注意力稀释 — LLM 在处理超长 Prompt 时对关键信息的敏感度下降
  3. 响应变慢 — 首 token 延迟随输入长度线性增长

## 解决方案：Skill Loading（按需加载）

我们借鉴了"技能书"思想——把常用的工具放在手边（System Prompt），把详细内容
放在书架（数据库）上，需要用的时候再查阅。

### 索引/目录 → 常驻 System Prompt（轻量，~50 tokens/项）
  只存"有什么"——角色名、规则分类、记忆数量、伏笔统计等。
  让 LLM 知道数据存在，但不知道具体内容。

### 完整内容 → 通过工具按需加载（重量，~300-500 tokens/次）
  LLM 在生成过程中如果发现"这个角色需要详细描写"或"这个场景要展开描述"，
  就主动调用 get_character/get_location/search_memories 等工具去获取。

### Agent Loop 工作模式
  System Prompt（常驻）           工具调用（按需）
  ┌──────────────────┐           ┌──────────────────┐
  │ 身份 + 原则       │           │ LLM: 我需要了解   │
  │ 工具定义          │   ───→   │      林远的性格    │
  │ 角色索引(仅名称)   │           │ ┌──────────────┐ │
  │ 规则索引(分类)     │   ←───   │ │ get_character │ │
  │ 可用角色/场景      │           │ │ 林远          │ │
  └──────────────────┘           │ └──────────────┘ │
                                  │ 好，现在我可以写了 │
                                  └──────────────────┘

## Token 预算哲学

总预算 ~10000 tokens，按优先级分配：

  | 部分                     | 预算    | 说明                         |
  |-------------------------|--------|-----------------------------|
  | System Prompt（固定）    | ~2000  | 身份、原则、工具定义，每轮都带     |
  | System Prompt（动态摘要） | ~500   | 故事状态、角色索引、可用场景等     |
  | 工具调用（LLM 主动查询）   | ~3000  | 每个角色约 500 tokens，每轮 2-3 个 |
  | 最终响应（章节内容）       | ~4500  | 生成的章节正文                  |

  为什么给工具调用留 3000 tokens？
  因为生成 1500 字的中文章节大约只需要 2000-3000 tokens 输出空间，
  剩下的 tokens 用于 LLM 在写作过程中"查资料"。如果工具调用和最终
  响应共用同一个 token 窗口（如 DeepSeek），这个预算分配就至关重要。

## 本模块的角色

LightweightContextBuilder 是 Skill Loading 策略的"采集器"——
它负责从数据库中提取轻量摘要，供 prompt_assembler 组装成 System Prompt。

  build_context() 产出 14 个上下文项:
    1-2:  故事基本信息（名称+描述）
    3:    主角摘要（含核心身份锚定）
    4:    当前场景（最近更新的 Location）
    5:    活跃角色列表（名称索引，最多10个）
    6:    最近章节摘要（按 token 预算截断）
    7:    规则索引（名称+分类目录）
    8:    记忆索引（角色名+记忆数量）
    9-11: 伏笔/任务/物品摘要（仅数量统计）
    12:   时间摘要（StoryCalendar + SeasonConfig）
    13:   当前可用角色（NPCSchedule 按时段+地点自动过滤） ← 核心新增
    14:   可用场景列表（已解锁 + 当前时段开放）          ← 核心新增
    15:   活跃特殊时段叙事提示（节日/剧情时段）           ← 核心新增

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

使用示例：
    builder = LightweightContextBuilder("story-123")
    context = builder.build_context("写一个开篇章节")
    # context 包含所有摘要信息，用于 prompt_assembler 组装 System Prompt
    # 详细信息通过 story_tools.py 中的工具按需获取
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

        这是整个上下文系统的"总生产线"，逐项采集 14 项摘要信息。
        每个采集项都遵循"轻量"原则——只返回能在 50-200 tokens 内
        描述完的摘要，完整数据通过工具链按需获取。

        Args:
            author_prompt: 作者输入的编写指令（当前未使用，保留以兼容接口）

        Returns:
            上下文字典，包含 14 项摘要信息，供 prompt_assembler 使用

        ── 项目编号说明 ──
        前 10 项是 Phase 1-4 的基础信息，后 4 项是 Phase 5 新增的
        NPC 日程 + 场景管理 + 特殊时段联动系统。新增内容围绕一个核心
        问题展开："在当前时间点，故事世界中谁在哪里？什么可用？"
        """
        context = {}

        try:
            # ═══════════════════════════════════════════════════════════════
            # 项目 1: 故事基本信息（必读，~10 tokens）
            # ═══════════════════════════════════════════════════════════════
            # 为什么要带？LLM 需要知道自己在写哪个故事（多故事场景下）。
            # 为什么只取 name + description？更详细的信息（设定、世界观）
            # 应该由作者在 System Prompt 或写作规则中定义，不在此加载。
            story = self.session.query(Story).filter(Story.id == self.story_id).first()
            if story:
                context["story_name"] = story.name or ""
                context["story_description"] = story.description or ""

            # ═══════════════════════════════════════════════════════════════
            # 项目 2: 主角摘要（必读，~100 tokens）
            # ═══════════════════════════════════════════════════════════════
            # 主角是故事的灵魂，LLM 必须知道主角是谁、核心特征是什么。
            # 这里不仅返回名称和描述，还通过 key_features 返回主角的
            # "核心身份锚定"（年龄、性别、身份等），这些信息被标记为
            # "绝对不能违背"——因为这是读者记忆最牢固的角色标签。
            # 详见 _get_protagonist_summary() 中的 EAV 特征查询。
            protagonist = self._get_protagonist_summary()
            if protagonist:
                context["protagonist"] = protagonist

            # ═══════════════════════════════════════════════════════════════
            # 项目 3: 当前场景摘要（必读，~5 tokens）
            # ═══════════════════════════════════════════════════════════════
            # "主角现在在哪"是续写时最关键的上下文。
            # 取最近更新（updated_at desc）的 Location 作为"当前场景"。
            # 这是一种简化的推断——更好的方式是通过故事日历的 current_location，
            # 但 Phase 1 选择了低成本的实现方式。
            current_location = self._get_current_location_summary()
            if current_location:
                context["current_location"] = current_location

            # ═══════════════════════════════════════════════════════════════
            # 项目 4: 活跃角色列表（必读，~50 tokens，上限 10 个）
            # ═══════════════════════════════════════════════════════════════
            # 只返回"这些角色存在"的索引信息，具体信息由 LLM 调用工具获取。
            # 限制 10 个是为了防止 Token 溢出——一个故事可能有 50 个角色，
            # 但 LLM 每轮写作只需要关注其中的一小部分。
            # 注意：这个列表和下面的 available_characters（项目 12）不同，
            # 它不经过时间+地点过滤，是纯"故事中所有活跃角色"的清单。
            context["active_characters"] = self._get_active_characters_summary()

            # ═══════════════════════════════════════════════════════════════
            # 项目 5: 最近章节摘要（必读，受 token 预算控制）
            # ═══════════════════════════════════════════════════════════════
            # 续写的核心参考——LLM 需要知道上一章发生了什么。
            # token 预算从总预算中分配 30%，逐章累积直到超限。
            # 最后一章还附带结尾段落（ending_paragraph），帮助 LLM
            # 无缝衔接续写。这是"保持故事连贯性"最关键的数据源。
            context["recent_chapters"] = self._get_recent_chapters_summary()

            # ═══════════════════════════════════════════════════════════════
            # 项目 6: 规则索引（按需，~20 tokens）
            # ═══════════════════════════════════════════════════════════════
            # 写作规则（如"文风要求"、"世界观设定"）通常内容较长，
            # 不适合全量注入。这里只返回"规则名称 + 分类"的目录，
            # LLM 判断需要某条规则时，通过 get_writing_rule 工具获取完整内容。
            context["rules_index"] = self._get_rules_index()

            # ═══════════════════════════════════════════════════════════════
            # 项目 7: 记忆索引（按需，~30 tokens）
            # ═══════════════════════════════════════════════════════════════
            # "林远（5条记忆）"——让 LLM 知道哪些角色有记忆可以挖掘。
            # 只有当 LLM 想写某个角色的回忆时，才需要通过 search_memories
            # 工具去搜索。Token 保存的关键在于：不把记忆内容本身放进 Prompt。
            context["memory_index"] = self._get_memory_index()

            # ═══════════════════════════════════════════════════════════════
            # 项目 8-10: 伏笔/任务/物品摘要（按需，~10 tokens 合计）
            # ═══════════════════════════════════════════════════════════════
            # 仅返回数量统计，不返回具体内容。
            # 为什么只要数量？让 LLM "感知到"这些东西存在就够了——
            # 如果 LLM 想激活一个伏笔或查询一个物品，它会主动调用工具。
            # 如果连数量都不给，LLM 可能完全忽略伏笔系统，导致伏笔功能白做。
            # 这是"最小必要信息"原则的体现。
            context["foreshadows_summary"] = self._get_foreshadows_summary()
            context["quests_summary"] = self._get_quests_summary()
            context["items_summary"] = self._get_items_summary()

            # ═══════════════════════════════════════════════════════════════
            # 项目 11: 时间摘要（Phase 5 新增 — 时间管理模块）
            # ═══════════════════════════════════════════════════════════════
            # 故事时间系统是 Phase 5 的核心能力。LLM 需要知道当前时间
            # 才能写出符合季节、时段、年月的描写。此摘要包含:
            #   - 纪元/年/月/日/时段（StoryCalendar 的核心字段）
            #   - 季节信息（天气列表、节日列表，来自 SeasonConfig）
            #   - total_days（运算基准，用于时间触发器判定）
            # 注意：LLM 还有 9 个时间工具可用（advance_time / set_time 等），
            # 这里只提供读索引，时间操作通过工具进行。
            context["time_summary"] = self._get_time_summary()

            # ═══════════════════════════════════════════════════════════════
            # 项目 12: 当前可用角色（Phase 5 核心新增 — NPC 日程联动）
            # ═══════════════════════════════════════════════════════════════
            # 根据当前 StoryCalendar.period（如"上午""黄昏"）和当前位置
            # （最近更新的 Location），从 NPCSchedule 表中自动筛选出
            # "此时此地有哪些 NPC、在做什么活动"。这是故事世界"活起来"的关键。
            #
            # 格式如：["林远(修炼)@练功房", "清虚道人(讲道)@讲经堂"]
            # LLM 直接就知道谁在哪、在干嘛，不需要额外查询。
            context["available_characters"] = self._get_available_characters()

            # ═══════════════════════════════════════════════════════════════
            # 项目 13: 可用场景列表（Phase 5 新增 — 场景解锁系统）
            # ═══════════════════════════════════════════════════════════════
            # 哪些场景是"已解锁且当前时段开放"的？LLM 需要知道主角能去哪。
            # 如果某个场景 is_unlocked=False，说明还没被探索。
            # 如果某个场景有 open_periods（如["上午","下午"]），
            # 但当前是"夜晚"，该场景就不会出现在列表中。
            context["available_scenes"] = self._get_available_scenes()

            # ═══════════════════════════════════════════════════════════════
            # 项目 14: 活跃特殊时段叙事提示（Phase 5 新增 — 节日/剧情时段）
            # ═══════════════════════════════════════════════════════════════
            # 特殊时段（如"中秋节""宗门大比"）是故事世界中有叙事意义的时间段。
            # 每个特殊时段可以配置 narrative_hint（如"月圆之夜，思乡之情涌上心头"），
            # 这些提示会被直接注入 System Prompt，引导 LLM 写出符合时令的剧情。
            # 支持跨年时间段（如 12/25 → 1/5 的年节时期），详见实现逻辑。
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
            主角摘要字典，包含 id, name, description, key_features

        ── 关于 key_features（核心身份锚定）──

        为什么需要 key_features？因为 LLM 在长故事中经常"忘记"角色的
        核心属性。比如一个 18 岁少年主角，写了 20 章后 LLM 可能写他
        "捋胡须"（少年哪来的胡子？）或"回忆五十年前的往事"（他才 18 岁）。

        key_features 的作用就是在 System Prompt 中放置一条"绝对不能违背"
        的身份锚定——每次生成前 LLM 都会看到"年龄=18，性别=男，身份=弟子"，
        从根本上避免基础设定错误。

        实现原理（EAV 特征系统）：
          1. 查询主角的 EntityFeature 记录（特征值表）
          2. 通过 FeatureDefinition 将 feature_path 中的 ID 转为人类可读的名称
             feature_path 格式为 "group_id.feature_id"，如 "g001.f005"
             → 解析后 group_name=f005→fd_map→"年龄"
          3. 只取 5 种核心身份特征（年龄、性别、身份、职业、年级）
             不取外貌、能力、背景等"非身份"特征——那些应该在角色详情页查看

        为什么只取这 5 种？
          因为"XXX 是一个 18 岁男弟子"是读者对角色最稳定的认知，
          而"身高 175cm"或"擅长剑法"等特征可以随剧情变化。
          锚定的是不变的 identity，不是可变的 attribute。

        Token 成本：key_features 通常只有 2-5 条，约 20-50 tokens。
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
            # 查询主角的所有特征值
            # EntityFeature 表使用 EAV（Entity-Attribute-Value）模式：
            #   entity_type + entity_id → 哪个实体的特征
            #   feature_path → 特征的定义路径（group_id.feature_id）
            #   feature_value → JSON 格式的特征值
            efs = self.session.query(EntityFeature).filter(
                EntityFeature.story_id == self.story_id,
                EntityFeature.entity_type == "character",
                EntityFeature.entity_id == protagonist.id,
            ).all()
            # 加载特征定义名称映射
            # 为什么需要 fd_map？因为 feature_path 存的是 ID 不是名称。
            # 例如 "group_basic.feat_age" → 需要映射到 "基础信息.年龄"
            # 这样生成的 key_features 才是人类可读的。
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
        """
        获取当前时段在当前位置可用的角色列表（按日程过滤）

        ── NPCSchedule 过滤机制 ──

        这是故事世界"活起来"的核心机制。通过 NPC 日程表，LLM 在生成
        章节时自动知道"此时此地谁在做什么"，不再需要盲目猜测。

        工作流程：
          1. 取当前时段（从 StoryCalendar.period 获取，如"上午""黄昏"）
          2. 取当前位置（从最近更新的 Location 推断）
          3. 通过 DFS 递归展开当前位置的所有子场景
             （如"青石村"包含"练功房""后山"等子场景）
          4. 查询 NPCSchedule 表，筛选 time_period + location_id 匹配的记录

        为什么需要子场景展开（DFS）？
          NPCSchedule 可能为子场景建立日程（如"林远在练功房修炼"），
          如果只查当前场景"青石村"就查不到这条记录。
          通过 DFS 把当前位置的所有后代位置全部纳入查询范围。

        为什么格式是 "角色名(活动) @ 场景名"？
          System Prompt 中直接用自然语言展示了角色动态，
          LLM 不需要额外解析。如 "林远(修炼)@练功房" 一目了然。

        ── 三通道注入设计 ──

        NPCSchedule 的信息通过三个通道注入到 LLM 的认知中：

          通道 1（System Prompt 常驻）→ _get_available_characters()
            最轻量：格式化的字符串列表，"谁在哪做什么"
            位置：build_context 项目 12 → prompt_assembler 故事状态段

          通道 2（角色工具）→ story_tools.py get_character()
            详细信息：角色的完整日程表（所有时段 + 所有地点）
            触发：LLM 调用 get_character('林远')

          通道 3（场景工具）→ story_tools.py get_location()
            场景全局：在该场景中出现的所有 NPC 及其时段活动
            触发：LLM 调用 get_location('练功房')

        三个通道互相补充，适应 LLM 不同的信息获取习惯。
        通道 1 解决"LLM 不知道有什么可以查"的问题（目录索引），
        通道 2 和 3 解决"LLM 需要详细信息"的问题（完整内容）。
        """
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

        # 获取当前位置（最近更新的 Location，作为"主角当前所在场景"的推断）
        loc = self.session.query(Location).filter(
            Location.story_id == self.story_id
        ).order_by(Location.updated_at.desc()).first()
        if not loc:
            return []

        # 批量加载所有 Location，构建 parent_id → children 映射
        # 为什么要在 Python 内存中做递归，而不是用 SQL 递归？
        # SQLite 不支持 WITH RECURSIVE（或支持有限），且一次加载
        # 所有 Location 到内存对几百条级别的数据来说非常快。
        # 这是"用内存换可维护性"的典型 trade-off。
        all_locs = self.session.query(Location).filter(
            Location.story_id == self.story_id
        ).all()
        child_map = {}
        for l in all_locs:
            if l.parent_id:
                child_map.setdefault(l.parent_id, []).append(l.id)

        # DFS 递归收集所有子场景 ID
        def _collect(pid: str) -> List[str]:
            ids = [pid]
            for cid in child_map.get(pid, []):
                ids.extend(_collect(cid))
            return ids

        location_ids = _collect(loc.id)

        # 查询符合条件的日程：period 匹配 + location 在当前场景范围内
        schedules = self.session.query(NPCSchedule).filter(
            NPCSchedule.story_id == self.story_id,
            NPCSchedule.time_period == current_period,
            NPCSchedule.location_id.in_(location_ids)
        ).all()
        if not schedules:
            return []

        # 构建场景名称和角色名称的查找字典
        loc_names = {l.id: l.name for l in all_locs}
        char_ids = list({s.character_id for s in schedules})
        chars = self.session.query(Character).filter(Character.id.in_(char_ids)).all()
        char_names = {c.id: c.name for c in chars}

        # 返回格式化字符串
        return [
            f"{char_names.get(s.character_id, '?')}({s.activity or '活动'}) @ {loc_names.get(s.location_id, '?')}"
            for s in schedules
        ]

    def _get_available_scenes(self) -> List[str]:
        """
        获取已解锁且当前时段开放的场景列表

        ── 场景可用性判定逻辑 ──

        一个场景是否"可用"取决于两个条件（AND 关系）：
          1. is_unlocked == True — 场景已被探索/解锁
             作者手动标记或通过事件触发解锁。未解锁的场景对 LLM 来说不可见，
             防止 LLM 写出角色去了"还不知道该怎么去的地方"。
          2. 当前时段在 open_periods 中 — 场景在此时段开放
             如"藏经阁"只在"上午""下午"开放，"禁地"只在"午夜"开放。

        如果 open_periods 为空或未设置 → 场景始终可用（全天开放）。

        为什么不在 System Prompt 说"已解锁"和"未解锁"的区分？
        因为只给 LLM 已解锁的场景即可——LLM 不需要知道那些不能去的场景。
        信息过滤原则：不给 LLM 无法操作的选择。

        Token 成本：每个场景名约 5-10 tokens，推荐上限 10 个。
        （prompt_assembler 会截断超过 10 个的场景列表）
        """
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
            # 无时段限制 → 始终可用
            if not scene.open_periods:
                result.append(scene.name)
                continue
            try:
                periods = json.loads(scene.open_periods)
                # open_periods 格式: ["上午", "下午", "黄昏"]
                if isinstance(periods, list) and current_period in periods:
                    result.append(scene.name)
            except (json.JSONDecodeError, TypeError):
                # JSON 解析失败时保守处理：允许访问
                result.append(scene.name)

        return result

    def _get_active_special_periods(self) -> List[str]:
        """
        获取当前日期所在的特殊时段叙事提示

        ── 特殊时段机制 ──

        特殊时段是故事世界中有叙事意义的时间段，比如"中秋节""宗门大比"
        "雨季""丰收节"等。每个特殊时段有：
          - 起止日期（月/日 — 月/日），支持跨年
          - 叙事提示（narrative_hint）— 一段简短的描写引导

        这个机制解决了什么问题？
          在没有时间系统时，LLM 写故事往往"无论什么时间都同一副面貌"。
          有了特殊时段，当故事时间是中秋节时，LLM 会自动收到"月圆之夜，
          桂花飘香，思乡之情涌上心头"的提示——章节立刻有了时令感。

        ── 日期匹配算法 ──

        使用 month*100 + day 将日期转换为整数（如 9 月 15 日 → 915），
        然后按两种区间类型判断：

          1. 正常区间（start <= end）：
             如 6月1日 → 6月30日（601 ≤ current ≤ 630）
             直接比较：start <= current <= end

          2. 跨年区间（start > end）：
             如 12月25日 → 1月5日（1225 > 105）
             跨年区间需要特殊处理：current 在 [start, 1231] 或 [101, end]
             合并判断：(current >= start or current <= end)

        为什么不直接用日期对象？
          因为故事世界的时间是虚构的，不一定使用公历。month 和 day
          只是"第几月第几日"的抽象概念，用整数运算更通用。

        为什么 narrative_hint 直接在 System Prompt 中展示？
          因为这些提示本身就是为"增强 LLM 的时令感"而设计的。
          不需要 LLM 额外调用工具，直接注入 Prompt 是最有效的方式。
        """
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
            # 区间判定：正常区间或跨年区间
            # (start > end) 意味着这是一个跨年时段，如 12/25 → 1/5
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
