# AI 故事编写引擎 - 架构设计文档

## 1. 项目定位

### 1.1 核心理念

**人类主导，AI 辅助** — 人类作者负责创意和质量，AI 负责记忆管理和一致性维护。

```
┌─────────────────────────────────────────────────────────────┐
│                      人类作者（主导）                        │
│                                                             │
│  ✓ 决定剧情走向                                             │
│  ✓ 设计核心场景和伏笔                                       │
│  ✓ 审核修改每一章                                           │
│  ✓ 把控文笔风格和质量                                       │
└──────────────────────────┬──────────────────────────────────┘
                           │
                           ▼
┌─────────────────────────────────────────────────────────────┐
│                    AI 故事引擎（辅助）                       │
│                                                             │
│  ✓ 管理世界观设定、角色状态、物品清单                       │
│  ✓ 追踪伏笔和剧情线                                         │
│  ✓ 维护角色记忆和关系                                       │
│  ✓ 生成章节草稿供作者修改                                   │
│  ✓ 检查新内容与已有内容的一致性                             │
│  ✓ 提供剧情建议和选项                                       │
└─────────────────────────────────────────────────────────────┘
```

### 1.2 使用模式

**一章一章写，逐步积累**：
- 每次只写一章（约 3000-5000 字）
- 系统自动维护全局状态
- 通过向量检索提供相关历史
- 通过规则系统约束一致性

---

## 2. 整体架构

### 2.1 架构图

```
┌─────────────────────────────────────────────────────────────────────────┐
│                              前端层                                      │
│                  Web UI / 桌面应用 / 编辑器插件                          │
└───────────────────────────────────┬─────────────────────────────────────┘
                                    │
                                    ▼
┌─────────────────────────────────────────────────────────────────────────┐
│                              API 层                                      │
│                          FastAPI Server                                  │
│                    REST API + WebSocket 实时流                            │
└───────────────────────────────────┬─────────────────────────────────────┘
                                    │
                    ┌───────────────┼───────────────┐
                    ▼               ▼               ▼
┌──────────────────────┐ ┌──────────────────┐ ┌──────────────────┐
│    章节生成协调器     │ │    状态管理器     │ │    一致性检查器   │
│   (Chapter           │ │   (State         │ │   (Consistency   │
│    Generator)        │ │    Manager)      │ │    Checker)      │
│                      │ │                  │ │                  │
│ - 构建上下文         │ │ - 时间推进       │ │ - 设定冲突检测   │
│ - 调用 LLM          │ │ - 角色状态更新   │ │ - 伏笔追踪       │
│ - 生成草稿           │ │ - 物品增减       │ │ - 关系变化验证   │
│ - 提取章节信息       │ │ - 地点变更       │ │ - 修为境界检查   │
└──────────┬───────────┘ └────────┬─────────┘ └────────┬─────────┘
           │                      │                     │
           └──────────────────────┼─────────────────────┘
                                  │
                                  ▼
┌─────────────────────────────────────────────────────────────────────────┐
│                             数据层                                       │
│                                                                         │
│   ┌─────────────────┐  ┌─────────────────┐  ┌─────────────────┐        │
│   │     SQLite       │  │     ChromaDB    │  │    文件系统      │        │
│   │   (结构化状态)   │  │   (向量记忆)    │  │  (规则/模板)    │        │
│   │                  │  │                  │  │                  │        │
│   │ - 故事元数据     │  │ - 章节内容       │  │ - 写作规则       │        │
│   │ - 角色状态       │  │ - 对话历史       │  │ - 世界观设定     │        │
│   │ - 物品/法宝      │  │ - 事件记录       │  │ - 角色卡         │        │
│   │ - 伏笔/任务      │  │                  │  │ - 场景描述       │        │
│   │ - 章节索引       │  │                  │  │                  │        │
│   └─────────────────┘  └─────────────────┘  └─────────────────┘        │
└─────────────────────────────────────────────────────────────────────────┘
```

### 2.2 核心流程

```
┌─────────────────────────────────────────────────────────────┐
│                    写第 N 章的完整流程                       │
└─────────────────────────────────────────────────────────────┘

  作者输入："写第 N 章，主题是 XXX"
      │
      ▼
┌─────────────────────────────────────────────────────────────┐
│ ① 上下文构建                                                │
│                                                             │
│  [必读] 当前状态                                             │
│  ├── 主角：修为境界、功法、法宝、状态（生命/法力/伤势）    │
│  ├── 当前位置：地点层级、场景描述、开放状态                 │
│  ├── 当前时间：年月日 + 时段                                │
│  └── 场景内 NPC 列表                                        │
│                                                             │
│  [必读] 最近章节                                             │
│  ├── 最近 3 章摘要（约 1500 字）                            │
│  └── 上一章结尾（保持衔接）                                 │
│                                                             │
│  [向量检索] 相关记忆                                         │
│  ├── 与本章主题相关的历史事件                               │
│  ├── 与出场角色相关的过往互动                               │
│  └── 与当前地点相关的已有描写                               │
│                                                             │
│  [按需] 特殊信息                                             │
│  ├── 待收伏笔（与本章相关的）                               │
│  ├── 活跃任务/剧情线                                        │
│  └── 写作规则（当前场景类型需要的）                         │
└──────────────────────────┬──────────────────────────────────┘
                           │
                           ▼
┌─────────────────────────────────────────────────────────────┐
│ ② LLM 生成章节草稿                                          │
│                                                             │
│  - 基于上下文生成                                           │
│  - 保持与前文一致                                           │
│  - 遵循写作规则                                             │
└──────────────────────────┬──────────────────────────────────┘
                           │
                           ▼
┌─────────────────────────────────────────────────────────────┐
│ ③ 作者审核修改                                              │
│                                                             │
│  - 查看草稿                                                 │
│  - 修改不满意的部分                                         │
│  - 确认定稿                                                 │
└──────────────────────────┬──────────────────────────────────┘
                           │
                           ▼
┌─────────────────────────────────────────────────────────────┐
│ ④ 系统提取章节信息                                          │
│                                                             │
│  自动识别并提取：                                            │
│  - 新出现的角色（加入角色库）                               │
│  - 状态变化（修为提升、受伤、获得物品等）                   │
│  - 新的伏笔（记录到伏笔系统）                               │
│  - 地点变化（更新位置）                                     │
│  - 关系变化（更新角色关系）                                 │
│  - 时间流逝（更新时间）                                     │
└──────────────────────────┬──────────────────────────────────┘
                           │
                           ▼
┌─────────────────────────────────────────────────────────────┐
│ ⑤ 一致性检查                                                │
│                                                             │
│  检查本章内容与已有设定的冲突：                              │
│  - 修为境界是否符合设定                                     │
│  - 法宝/功法是否前后一致                                    │
│  - 角色性格是否漂移                                         │
│  - 地理位置是否合理                                         │
│  - 时间线是否矛盾                                           │
│                                                             │
│  如有冲突，提示作者确认                                     │
└──────────────────────────┬──────────────────────────────────┘
                           │
                           ▼
┌─────────────────────────────────────────────────────────────┐
│ ⑥ 保存并准备下一章                                          │
│                                                             │
│  - 保存章节内容到文件系统                                   │
│  - 更新 SQLite 状态数据库                                   │
│  - 向量化章节内容存入 ChromaDB                              │
│  - 生成章节摘要                                             │
│  - 准备下一章的上下文                                       │
└─────────────────────────────────────────────────────────────┘
```

---

### 2.3 上下文装配流水线（Context Assembly Pipeline）

NPCSchedule 系统、Location 开放机制和 StoryCalendar 特殊时段共同构成了一个数据装配管道，
在每次章节生成前自动过滤、注入上下文：

```
┌──────────────────────────────────────────────────────────────────┐
│  NPCSchedule 表     Location 表          StoryCalendar 表        │
│  (NPC日程定义)      (开放时段+解锁条件)   (特殊时段定义)          │
└────────┬───────────────────┬───────────────────┬─────────────────┘
         │                   │                   │
         ▼                   ▼                   ▼
┌──────────────────────────────────────────────────────────────────┐
│  lightweight_builder.py (LightweightContextBuilder.build_context) │
│                                                                   │
│   _get_available_characters()     — 按 current_period 过滤 NPC    │
│   _get_available_scenes()         — 按 is_unlocked + open_periods │
│   _get_active_special_periods()   — 按当前日期匹配特殊时段        │
│                                                                   │
│  输出 context dict 中新增三个 key：                                │
│  ├── "available_characters": ["林远(修炼) @ 后山", ...]          │
│  ├── "available_scenes": ["练功房", "藏经阁", ...]               │
│  └── "active_special_periods": ["中秋赏月", ...]                 │
└──────────────────────────────────┬────────────────────────────────┘
                                   │
                                   ▼
┌──────────────────────────────────────────────────────────────────┐
│  prompt_assembler.py (assemble_system_prompt)                     │
│                                                                   │
│  _build_scene_context_section()   — 将可用场景/特殊时段拼入       │
│  _build_story_state_section()     — 优先展示 available_characters │
│                                                                   │
│  输出 System Prompt 新增两个区块：                                 │
│  ├── ## 当前可用场景（已解锁+当前时段开放）                      │
│  └── ## 当前特殊时段（如节日/活动叙事提示）                      │
└──────────────────────────────────┬────────────────────────────────┘
                                   │
                                   ▼
┌──────────────────────────────────────────────────────────────────┐
│  chat.py (Agent Loop)                                             │
│                                                                   │
│  将组装好的 System Prompt 注入 LLM messages，                     │
│  LLM 可见当前场景中「谁在哪做什么」、哪些场景可去、                │
│  当前是否有特殊时段叙事提示。                                     │
└──────────────────────────────────────────────────────────────────┘
```

这条管道在每次 `LightweightContextBuilder.build_context()` 调用时自动执行，
无需手动触发。LLM 不再需要猜测 NPC 的位置和场景的开放状态，
而是直接从 System Prompt 中获得经过时间+地点双重过滤的信息。

---

## 3. 核心组件设计

### 3.1 章节生成协调器（ChapterGenerator）

```python
class ChapterGenerator:
    """
    章节生成协调器：负责构建上下文、调用 LLM、提取章节信息
    """
    
    def __init__(self, state_manager, vector_store, rule_engine):
        self.state_manager = state_manager
        self.vector_store = vector_store
        self.rule_engine = rule_engine
        self.llm_client = LLMClient()
    
    async def generate_chapter(
        self,
        story_id: str,
        chapter_number: int,
        author_prompt: str,
        outline: str = None
    ) -> ChapterDraft:
        """
        生成章节草稿
        """
        # 1. 构建上下文
        context = await self.build_context(story_id, author_prompt)
        
        # 2. 生成草稿
        draft = await self.llm_client.generate(
            system_prompt=self.get_system_prompt(),
            context=context,
            author_prompt=author_prompt,
            outline=outline
        )
        
        # 3. 提取章节信息
        chapter_info = await self.extract_chapter_info(draft)
        
        return ChapterDraft(
            content=draft,
            extracted_info=chapter_info,
            context_used=context
        )
    
    async def build_context(self, story_id: str, author_prompt: str) -> ChapterContext:
        """
        构建章节生成所需的上下文
        """
        # 必读：当前状态
        current_state = await self.state_manager.get_full_state(story_id)
        
        # 必读：最近章节摘要
        recent_summaries = await self.get_recent_summaries(story_id, count=3)
        last_chapter_ending = await self.get_last_chapter_ending(story_id)
        
        # 向量检索：相关记忆
        relevant_memories = await self.vector_store.search(
            query=author_prompt,
            collection=f"{story_id}_chapters",
            limit=5
        )
        
        # 按需：待收伏笔
        related_foreshadows = await self.state_manager.get_related_foreshadows(
            story_id, 
            author_prompt
        )
        
        # 按需：写作规则
        applicable_rules = await self.rule_engine.get_applicable_rules(
            author_prompt,
            current_state.current_location
        )
        
        return ChapterContext(
            current_state=current_state,
            recent_summaries=recent_summaries,
            last_chapter_ending=last_chapter_ending,
            relevant_memories=relevant_memories,
            related_foreshadows=related_foreshadows,
            applicable_rules=applicable_rules
        )
    
    async def extract_chapter_info(self, chapter_content: str) -> ChapterInfo:
        """
        从章节内容中提取关键信息
        """
        extraction_prompt = f"""
        请从以下章节内容中提取关键信息，以 JSON 格式返回：
        
        1. new_characters: 新出现的角色（姓名、简要描述、阵营）
        2. state_changes: 主角状态变化（修为、法宝、伤势等）
        3. new_foreshadows: 新的伏笔（内容、可能的回收时机）
        4. location_changes: 地点变化
        5. relationship_changes: 角色关系变化
        6. time_passed: 时间流逝（几时辰、几天、几个月）
        7. chapter_summary: 本章摘要（200字以内）
        
        章节内容：
        {chapter_content}
        """
        
        result = await self.llm_client.extract(extraction_prompt)
        return ChapterInfo.parse(result)
```

### 3.2 状态管理器（StateManager）

```python
class StateManager:
    """
    状态管理器：维护故事的所有结构化状态
    """
    
    def __init__(self, db_connection):
        self.db = db_connection
    
    # ========== 故事管理 ==========
    
    async def create_story(self, name: str, template: str = "default") -> Story:
        """创建新故事"""
        story_id = generate_uuid()
        # 从模板复制初始数据
        await self.copy_template(story_id, template)
        return Story(id=story_id, name=name)
    
    async def get_story(self, story_id: str) -> Story:
        """获取故事信息"""
        ...
    
    # ========== 时间管理 ==========
    
    async def advance_time(self, story_id: str, slots: int) -> TimeState:
        """推进时间"""
        current_time = await self.get_current_time(story_id)
        new_time = self.time_calculator.advance(current_time, slots)
        await self.update_time(story_id, new_time)
        return new_time
    
    async def pause_time(self, story_id: str) -> None:
        """暂停时间推进"""
        await self.set_time_paused(story_id, True)
    
    # ========== 角色管理 ==========
    
    async def get_character(self, story_id: str, character_id: str) -> Character:
        """获取角色信息"""
        ...
    
    async def update_character_state(
        self, 
        story_id: str, 
        character_id: str, 
        state_changes: dict
    ) -> None:
        """更新角色状态"""
        ...
    
    async def get_characters_in_scene(self, story_id: str, scene_id: str) -> List[Character]:
        """获取场景内的角色"""
        ...
    
    # ========== 物品管理 ==========
    
    async def add_item(
        self, 
        story_id: str, 
        character_id: str, 
        item: Item,
        source: str  # 来源：任务奖励、购买、拾取等
    ) -> None:
        """添加物品（必须有来源）"""
        ...
    
    async def remove_item(
        self, 
        story_id: str, 
        character_id: str, 
        item_id: str
    ) -> None:
        """移除物品"""
        ...
    
    # ========== 伏笔管理 ==========
    
    async def create_foreshadow(
        self, 
        story_id: str, 
        content: str,
        activation_condition: dict
    ) -> Foreshadow:
        """创建伏笔"""
        ...
    
    async def check_foreshadow_activations(
        self, 
        story_id: str,
        current_context: dict
    ) -> List[Foreshadow]:
        """检查伏笔是否应该激活"""
        ...
    
    async def get_related_foreshadows(
        self, 
        story_id: str, 
        query: str
    ) -> List[Foreshadow]:
        """获取与查询相关的伏笔"""
        ...
    
    # ========== 任务管理 ==========
    
    async def create_quest(
        self, 
        story_id: str, 
        quest_data: dict
    ) -> Quest:
        """创建任务"""
        ...
    
    async def update_quest_status(
        self, 
        story_id: str, 
        quest_id: str, 
        new_status: str
    ) -> None:
        """更新任务状态"""
        ...
    
    async def get_active_quests(self, story_id: str) -> List[Quest]:
        """获取活跃任务"""
        ...
    
    # ========== 状态快照 ==========
    
    async def get_full_state(self, story_id: str) -> FullState:
        """获取完整状态快照"""
        return FullState(
            time=await self.get_current_time(story_id),
            protagonist=await self.get_protagonist(story_id),
            location=await self.get_current_location(story_id),
            npcs_in_scene=await self.get_characters_in_scene(
                story_id, 
                await self.get_current_scene_id(story_id)
            ),
            active_quests=await self.get_active_quests(story_id),
            pending_foreshadows=await self.get_pending_foreshadows(story_id)
        )
```

### 3.3 一致性检查器（ConsistencyChecker）

```python
class ConsistencyChecker:
    """
    一致性检查器：检查新章节与已有内容的冲突
    """
    
    def __init__(self, state_manager, vector_store):
        self.state_manager = state_manager
        self.vector_store = vector_store
        self.llm_client = LLMClient()
    
    async def check_chapter(
        self, 
        story_id: str, 
        chapter_content: str,
        extracted_info: ChapterInfo
    ) -> ConsistencyReport:
        """
        检查章节的一致性
        """
        issues = []
        
        # 1. 检查修为境界一致性
        cultivation_issues = await self.check_cultivation_consistency(
            story_id, extracted_info.state_changes
        )
        issues.extend(cultivation_issues)
        
        # 2. 检查法宝/功法一致性
        item_issues = await self.check_item_consistency(
            story_id, chapter_content
        )
        issues.extend(item_issues)
        
        # 3. 检查角色性格一致性
        character_issues = await self.check_character_consistency(
            story_id, chapter_content
        )
        issues.extend(character_issues)
        
        # 4. 检查地理位置一致性
        location_issues = await self.check_location_consistency(
            story_id, extracted_info.location_changes
        )
        issues.extend(location_issues)
        
        # 5. 检查时间线一致性
        time_issues = await self.check_time_consistency(
            story_id, extracted_info.time_passed
        )
        issues.extend(time_issues)
        
        return ConsistencyReport(
            is_consistent=len(issues) == 0,
            issues=issues,
            suggestions=self.generate_suggestions(issues)
        )
    
    async def check_cultivation_consistency(
        self, 
        story_id: str, 
        state_changes: dict
    ) -> List[ConsistencyIssue]:
        """
        检查修为境界变化是否合理
        """
        issues = []
        
        if "cultivation_level" in state_changes:
            current = await self.state_manager.get_cultivation(story_id)
            new_level = state_changes["cultivation_level"]
            
            # 检查是否跳级
            if not self.is_valid_cultivation_progression(current, new_level):
                issues.append(ConsistencyIssue(
                    type="cultivation_jump",
                    description=f"修为从 {current} 直接跳到 {new_level}，缺少过渡",
                    severity="warning"
                ))
        
        return issues
    
    async def check_item_consistency(
        self, 
        story_id: str, 
        chapter_content: str
    ) -> List[ConsistencyIssue]:
        """
        检查章节中提到的物品是否在角色背包中
        """
        issues = []
        
        # 提取章节中提到的法宝/物品
        mentioned_items = await self.extract_mentioned_items(chapter_content)
        
        # 获取角色实际拥有的物品
        actual_items = await self.state_manager.get_character_items(story_id)
        
        # 检查差异
        for item in mentioned_items:
            if item not in actual_items:
                issues.append(ConsistencyIssue(
                    type="item_not_owned",
                    description=f"章节提到了 {item}，但角色并未拥有",
                    severity="error"
                ))
        
        return issues
```

### 3.4 向量存储管理器（VectorStoreManager）

```python
class VectorStoreManager:
    """
    向量存储管理器：管理 ChromaDB 中的记忆和历史
    """
    
    def __init__(self, chroma_client, embedding_model):
        self.chroma = chroma_client
        self.embedding = embedding_model
    
    async def index_chapter(
        self, 
        story_id: str, 
        chapter_number: int,
        chapter_content: str,
        chapter_summary: str
    ) -> None:
        """
        索引章节内容
        """
        collection = self.chroma.get_or_create_collection(
            name=f"{story_id}_chapters"
        )
        
        # 分块存储（每块约 500 字）
        chunks = self.split_into_chunks(chapter_content, chunk_size=500)
        
        for i, chunk in enumerate(chunks):
            embedding = await self.embedding.encode(chunk)
            collection.add(
                embeddings=[embedding],
                documents=[chunk],
                metadatas=[{
                    "chapter": chapter_number,
                    "chunk_index": i,
                    "summary": chapter_summary
                }],
                ids=[f"ch{chapter_number}_chunk{i}"]
            )
    
    async def search(
        self, 
        query: str, 
        collection: str,
        limit: int = 5,
        filter_dict: dict = None
    ) -> List[MemoryResult]:
        """
        语义搜索相关记忆
        """
        coll = self.chroma.get_collection(name=collection)
        query_embedding = await self.embedding.encode(query)
        
        results = coll.query(
            query_embeddings=[query_embedding],
            n_results=limit,
            where=filter_dict
        )
        
        return [
            MemoryResult(
                content=doc,
                metadata=meta,
                distance=dist
            )
            for doc, meta, dist in zip(
                results["documents"][0],
                results["metadatas"][0],
                results["distances"][0]
            )
        ]
```

---

### 3.5 NPC 日程系统（NPCSchedule）

**用途**：定义 NPC 在特定时段的所在位置和行为，使 AI 在生成章节时能正确判断「谁在哪、在做什么」。

**核心数据模型**（`npc_schedules` 表）：

| 字段 | 类型 | 说明 |
|------|------|------|
| `id` | TEXT PK | 日程唯一标识 |
| `story_id` | TEXT FK | 所属故事 |
| `character_id` | TEXT FK | NPC 角色 ID |
| `location_id` | TEXT FK | 所在场景 ID |
| `time_period` | TEXT | 时段（早上/中午/下午/晚上/深夜） |
| `activity` | TEXT | 活动描述（如「在后山修炼」「在集市摆摊」） |
| `unlock_condition` | TEXT | 前置解锁条件（满足后此日程条目激活） |
| `day_type` | TEXT | 日期类型（daily=每日, weekend=周末, specific=特定日） |

**三条注入通道**：

```
┌─ 通道一：System Prompt「当前可用角色」──────────────────────┐
│  lightweight_builder._get_available_characters()             │
│  → 按 current_period + 当前场景层级过滤 NPC 日程             │
│  → 输出格式："林远(修炼) @ 后山"                            │
└──────────────────────────────────────────────────────────────┘

┌─ 通道二：get_character 工具返回 daily_schedule ──────────────┐
│  story_tools.get_character()                                  │
│  → 返回该 NPC 所有时段的日程（time_period → activity）        │
└──────────────────────────────────────────────────────────────┘

┌─ 通道三：get_location 工具返回 typical_characters ───────────┐
│  story_tools.get_location()                                   │
│  → 返回在该场景有日程的 NPC 列表（含时段+活动）              │
└──────────────────────────────────────────────────────────────┘
```

**时间+地点双重过滤逻辑**（`_get_available_characters`）：

```python
# 1. 查询 StoryCalendar 获取 current_period
# 2. 查询当前 Location，通过 parent_id 递归收集所有子场景 ID
# 3. 在 npc_schedules 中匹配 time_period == current_period
#    AND location_id IN (子场景列表)
# 4. 返回匹配的 NPC 列表（含活动描述和具体位置）
```

此系统使 NPC 的行为具有时间维度的可预测性。LLM 在生成章节时可以
准确描述一个 NPC 在特定时间应该在何处、做什么事情，
从而提升故事的真实感和一致性。

---

## 4. 数据库设计

### 4.1 SQLite 表结构

```sql
-- ========== 故事表 ==========
CREATE TABLE stories (
    id TEXT PRIMARY KEY,
    name TEXT NOT NULL,
    description TEXT,
    template_id TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    status TEXT DEFAULT 'active'  -- active, archived, deleted
);

-- ========== 章节表 ==========
CREATE TABLE chapters (
    id TEXT PRIMARY KEY,
    story_id TEXT NOT NULL,
    chapter_number INTEGER NOT NULL,
    title TEXT,
    content TEXT,  -- 章节正文
    summary TEXT,  -- 章节摘要
    outline TEXT,  -- 章节大纲
    status TEXT DEFAULT 'draft',  -- draft, confirmed, published
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (story_id) REFERENCES stories(id)
);

-- ========== 角色表 ==========
CREATE TABLE characters (
    id TEXT PRIMARY KEY,
    story_id TEXT NOT NULL,
    name TEXT NOT NULL,
    type TEXT NOT NULL,  -- protagonist, npc
    description TEXT,  -- 外貌描述
    personality TEXT,  -- 性格标签
    system_prompt TEXT,  -- 角色的 system prompt
    status TEXT DEFAULT 'active',  -- active, inactive, departed
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (story_id) REFERENCES stories(id)
);

-- ========== 主角状态表 ==========
CREATE TABLE protagonist_state (
    id TEXT PRIMARY KEY,
    story_id TEXT NOT NULL,
    character_id TEXT NOT NULL,
    -- 基础属性
    health INTEGER DEFAULT 100,
    mana INTEGER DEFAULT 100,
    stamina INTEGER DEFAULT 100,
    mood TEXT DEFAULT 'neutral',  -- 情绪状态
    -- 修仙相关（可根据故事类型调整）
    cultivation_level TEXT,  -- 修为境界
    cultivation_progress REAL DEFAULT 0,  -- 修为进度
    -- 经济
    currency INTEGER DEFAULT 0,
    -- 位置
    current_location_id TEXT,
    current_scene_id TEXT,
    -- 时间
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (story_id) REFERENCES stories(id),
    FOREIGN KEY (character_id) REFERENCES characters(id),
    FOREIGN KEY (current_location_id) REFERENCES locations(id)
);

-- ========== 地点表 ==========
CREATE TABLE locations (
    id TEXT PRIMARY KEY,
    story_id TEXT NOT NULL,
    name TEXT NOT NULL,
    description TEXT,
    parent_id TEXT,  -- 父场景（实现层级结构）
    type TEXT,  -- city, district, building, room
    open_hours TEXT,  -- 开放时段 JSON（旧字段，兼容用）
    open_periods TEXT,  -- 开放时段 JSON 数组（如 ["晚上","深夜"]），场景过滤用
    unlock_condition TEXT,  -- 解锁条件描述（如 "完成第三章后自动解锁"）
    is_unlocked BOOLEAN DEFAULT true,  -- 是否已解锁（初始场景默认解锁）
    atmosphere TEXT,  -- 氛围描述
    social_norms TEXT,  -- 社交规范
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (story_id) REFERENCES stories(id),
    FOREIGN KEY (parent_id) REFERENCES locations(id)
);

-- ========== 场景连通性表 ==========
CREATE TABLE location_connections (
    id TEXT PRIMARY KEY,
    story_id TEXT NOT NULL,
    from_location_id TEXT NOT NULL,
    to_location_id TEXT NOT NULL,
    travel_time_slots INTEGER DEFAULT 1,  -- 移动消耗的时段数
    conditions TEXT,  -- 通行条件 JSON
    FOREIGN KEY (story_id) REFERENCES stories(id),
    FOREIGN KEY (from_location_id) REFERENCES locations(id),
    FOREIGN KEY (to_location_id) REFERENCES locations(id)
);

-- ========== 物品表 ==========
CREATE TABLE items (
    id TEXT PRIMARY KEY,
    story_id TEXT NOT NULL,
    name TEXT NOT NULL,
    description TEXT,
    type TEXT,  -- weapon, armor, pill, material, quest_item, etc.
    rarity TEXT,  -- common, uncommon, rare, legendary
    properties TEXT,  -- 属性 JSON
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (story_id) REFERENCES stories(id)
);

-- ========== 角色物品表（背包） ==========
CREATE TABLE character_items (
    id TEXT PRIMARY KEY,
    story_id TEXT NOT NULL,
    character_id TEXT NOT NULL,
    item_id TEXT NOT NULL,
    quantity INTEGER DEFAULT 1,
    source TEXT NOT NULL,  -- 来源：任务奖励、购买、拾取等
    acquired_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (story_id) REFERENCES stories(id),
    FOREIGN KEY (character_id) REFERENCES characters(id),
    FOREIGN KEY (item_id) REFERENCES items(id)
);

-- ========== 角色关系表 ==========
CREATE TABLE character_relationships (
    id TEXT PRIMARY KEY,
    story_id TEXT NOT NULL,
    character_id_1 TEXT NOT NULL,
    character_id_2 TEXT NOT NULL,
    relationship_type TEXT,  -- friend, enemy, neutral, lover, etc.
    affinity INTEGER DEFAULT 0,  -- 好感度 (-100 到 100)
    notes TEXT,  -- 关系备注
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (story_id) REFERENCES stories(id),
    FOREIGN KEY (character_id_1) REFERENCES characters(id),
    FOREIGN KEY (character_id_2) REFERENCES characters(id)
);

-- ========== 事件表 ==========
CREATE TABLE events (
    id TEXT PRIMARY KEY,
    story_id TEXT NOT NULL,
    name TEXT NOT NULL,
    description TEXT,
    type TEXT,  -- main_quest, side_quest, random, scheduled
    status TEXT DEFAULT 'pending',  -- pending, active, resolved, abandoned
    -- 触发条件
    trigger_time TEXT,  -- 触发时间
    trigger_location_id TEXT,  -- 触发地点
    trigger_conditions TEXT,  -- 其他触发条件 JSON
    -- 可见性
    visibility TEXT DEFAULT 'public',  -- public, restricted
    -- 关联
    related_characters TEXT,  -- 相关角色 JSON
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (story_id) REFERENCES stories(id),
    FOREIGN KEY (trigger_location_id) REFERENCES locations(id)
);

-- ========== 任务表 ==========
CREATE TABLE quests (
    id TEXT PRIMARY KEY,
    story_id TEXT NOT NULL,
    name TEXT NOT NULL,
    description TEXT,
    status TEXT DEFAULT 'locked',  -- locked, ready, active, completed, failed
    -- 前置条件
    prerequisite_quests TEXT,  -- 前置任务 JSON
    prerequisite_events TEXT,  -- 前置事件 JSON
    -- 时间限制
    start_time TEXT,  -- 最早开始时间
    deadline TEXT,  -- 截止时间
    -- 关联
    related_location_id TEXT,
    related_characters TEXT,  -- 相关角色 JSON
    -- 奖励
    rewards TEXT,  -- 奖励 JSON
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (story_id) REFERENCES stories(id),
    FOREIGN KEY (related_location_id) REFERENCES locations(id)
);

-- ========== 伏笔表 ==========
CREATE TABLE foreshadows (
    id TEXT PRIMARY KEY,
    story_id TEXT NOT NULL,
    chapter_created INTEGER NOT NULL,  -- 创建于第几章
    content TEXT NOT NULL,  -- 伏笔内容
    status TEXT DEFAULT 'pending',  -- pending, ready, activated
    -- 激活条件
    activation_conditions TEXT,  -- 激活条件 JSON
    activation_chapter INTEGER,  -- 预计激活章节
    -- 关联
    related_characters TEXT,  -- 相关角色 JSON
    related_locations TEXT,  -- 相关地点 JSON
    -- 结果
    result_quest_id TEXT,  -- 激活后生成的任务
    result_event_id TEXT,  -- 激活后生成的事件
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (story_id) REFERENCES stories(id),
    FOREIGN KEY (result_quest_id) REFERENCES quests(id),
    FOREIGN KEY (result_event_id) REFERENCES events(id)
);

-- ========== NPC 日程表 ==========
-- 用于 Context Assembly Pipeline 的三个注入通道
CREATE TABLE npc_schedules (
    id TEXT PRIMARY KEY,
    story_id TEXT NOT NULL,
    character_id TEXT NOT NULL,
    location_id TEXT,  -- 所在场景 ID（nullable：某些活动不绑定具体场景）
    time_period TEXT NOT NULL,  -- 时段：早上/中午/下午/晚上/深夜
    activity TEXT,  -- 活动描述（如「在集市摆摊」「在后山修炼」）
    unlock_condition TEXT,  -- 解锁条件（满足后此日程条目激活）
    day_type TEXT DEFAULT 'daily',  -- daily=每日, weekend=周末, specific=特定日
    FOREIGN KEY (story_id) REFERENCES stories(id),
    FOREIGN KEY (character_id) REFERENCES characters(id),
    FOREIGN KEY (location_id) REFERENCES locations(id)
);

-- StoryCalendar 表新增字段（已存在但补充说明）：
-- special_periods TEXT  -- 特殊时段定义 JSON 数组，每项含：
--   { "name": "中秋", "start_month": 8, "start_day": 15,
--     "end_month": 8, "end_day": 15, "narrative_hint": "赏月、吃月饼" }
-- 由 _get_active_special_periods() 根据当前日期自动匹配并注入 System Prompt

-- ========== 角色记忆表（私人记忆） ==========
CREATE TABLE character_memories (
    id TEXT PRIMARY KEY,
    story_id TEXT NOT NULL,
    character_id TEXT NOT NULL,
    content TEXT NOT NULL,  -- 记忆内容
    tags TEXT,  -- 标签 JSON
    importance INTEGER DEFAULT 5,  -- 重要性 1-10
    status TEXT DEFAULT 'active',  -- active, faded, forgotten
    created_chapter INTEGER,  -- 创建于第几章
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (story_id) REFERENCES stories(id),
    FOREIGN KEY (character_id) REFERENCES characters(id)
);

-- ========== 写作规则表 ==========
CREATE TABLE writing_rules (
    id TEXT PRIMARY KEY,
    story_id TEXT NOT NULL,
    category TEXT NOT NULL,  -- 规则类别
    name TEXT NOT NULL,
    description TEXT,
    content TEXT NOT NULL,  -- 规则内容（Markdown）
    is_active BOOLEAN DEFAULT true,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (story_id) REFERENCES stories(id)
);
```

### 4.2 ChromaDB 集合设计

```python
# ChromaDB 集合
collections = {
    # 章节内容向量
    "{story_id}_chapters": {
        "metadata": {
            "chapter_number": int,
            "chunk_index": int,
            "summary": str
        }
    },
    
    # 角色记忆向量
    "{story_id}_memories": {
        "metadata": {
            "character_id": str,
            "importance": int,
            "tags": str  # JSON
        }
    },
    
    # 事件历史向量
    "{story_id}_events": {
        "metadata": {
            "event_type": str,
            "status": str,
            "chapter": int
        }
    }
}
```

---

## 5. 工具定义

### 5.1 上下文获取工具

```python
@tool
async def get_writing_context(
    story_id: str,
    chapter_topic: str,
    include_memories: bool = True,
    include_foreshadows: bool = True,
    memory_limit: int = 5
) -> dict:
    """
    获取章节写作所需的上下文信息。
    
    此工具在每次生成章节前 MUST 调用，用于获取：
    - 当前世界状态（时间、地点、角色状态）
    - 最近章节摘要
    - 相关历史记忆（向量检索）
    - 待收伏笔
    
    Args:
        story_id: 故事 ID
        chapter_topic: 本章主题/关键词，用于检索相关记忆
        include_memories: 是否包含向量检索的历史记忆
        include_foreshadows: 是否包含待收伏笔
        memory_limit: 检索的记忆数量上限
    
    Returns:
        包含完整上下文的字典
    """
    ...
```

### 5.2 章节保存工具

```python
@tool
async def save_chapter(
    story_id: str,
    chapter_number: int,
    title: str,
    content: str,
    outline: str = None
) -> dict:
    """
    保存章节内容并自动提取关键信息。
    
    此工具在作者确认章节后调用，会：
    - 保存章节正文
    - 自动生成章节摘要
    - 提取并更新角色状态
    - 提取并记录伏笔
    - 更新时间流逝
    - 索引章节内容到向量数据库
    
    Args:
        story_id: 故事 ID
        chapter_number: 章节编号
        title: 章节标题
        content: 章节正文
        outline: 章节大纲（可选）
    
    Returns:
        保存结果和提取的信息摘要
    """
    ...
```

### 5.3 一致性检查工具

```python
@tool
async def check_consistency(
    story_id: str,
    chapter_content: str
) -> dict:
    """
    检查章节内容与已有设定的一致性。
    
    检查项目：
    - 修为境界变化是否合理
    - 提到的物品是否在背包中
    - 角色性格是否漂移
    - 地理位置是否正确
    - 时间线是否矛盾
    
    Args:
        story_id: 故事 ID
        chapter_content: 待检查的章节内容
    
    Returns:
        一致性检查报告，包含问题列表和建议
    """
    ...
```

### 5.4 角色状态查询工具

```python
@tool
async def get_character_status(
    story_id: str,
    character_name: str = None,
    character_id: str = None
) -> dict:
    """
    获取角色的详细状态信息。
    
    返回信息包括：
    - 基础属性（生命、法力、情绪等）
    - 修为境界和进度
    - 携带物品清单
    - 当前位置
    - 与其他角色的关系
    - 日常日程（daily_schedule — 按 time_period 分段的 NPC 活动表）
    
    Args:
        story_id: 故事 ID
        character_name: 角色名称（可选）
        character_id: 角色 ID（可选）
    
    Returns:
        角色完整状态信息

    注意：
    - 特征值（features）按特征组名分组返回，格式为
      { "基础信息": {"姓名": "林远", "年龄": 18}, "外貌": {"发型": "黑色短发"} }
    - 如果角色是 NPC，返回 daily_schedule 字段，包含各时段的活动和位置
    """
    ...
```

### 5.5 场景详细查询工具

```python
@tool
async def get_location(
    story_id: str,
    name: str
) -> dict:
    """
    获取场景的详细状态信息。
    
    返回信息包括：
    - 场景描述（description、type）
    - 特征值（按特征组名分组）
    - 开放时段（open_periods — JSON 数组，如 ["晚上","深夜"]）
    - 解锁状态（is_unlocked + unlock_condition 条件描述）
    - 常驻角色（typical_characters — 在该场景有 NPC 日程的角色列表，
      包含 time_period 和 activity）
    
    Args:
        story_id: 故事 ID
        name: 场景名称
    
    Returns:
        场景完整信息
    """
    ...
```

### 5.6 世界观查询工具

```python
@tool
async def query_world_lore(
    story_id: str,
    query: str,
    category: str = None
) -> dict:
    """
    查询世界观设定信息。
    
    可查询内容：
    - 修仙体系（境界划分、突破条件等）
    - 门派势力（名称、特点、势力范围）
    - 地理信息（地名、特点、距离）
    - 功法法宝（名称、效果、来历）
    
    Args:
        story_id: 故事 ID
        query: 查询关键词
        category: 查询类别（可选）
    
    Returns:
        相关的世界观设定信息
    """
    ...
```

---

## 6. 上下文构建策略

### 6.1 Token 预算分配

```
总预算：约 8000 tokens（输入）

┌─────────────────────────────────────────────────────────────┐
│  必读部分（约 3500 tokens）                                  │
│                                                             │
│  - 系统提示词：500 tokens                                   │
│  - 当前状态：500 tokens（主角属性、位置、时间）             │
│  - 当前可用角色+场景+特殊时段：300 tokens                   │
│    （由 NPCSchedule 管道自动过滤，替代旧的 npcs_in_scene）  │
│  - 最近 3 章摘要：1500 tokens                               │
│  - 上一章结尾：500 tokens                                   │
│  - 时间信息：200 tokens（故事日历、季节天气）               │
└─────────────────────────────────────────────────────────────┘

┌─────────────────────────────────────────────────────────────┐
│  向量检索部分（约 2000 tokens）                              │
│                                                             │
│  - 相关历史记忆：5 条 × 300 tokens = 1500 tokens           │
│  - 相关角色信息：1-2 个角色 × 250 tokens = 500 tokens      │
└─────────────────────────────────────────────────────────────┘

┌─────────────────────────────────────────────────────────────┐
│  按需部分（约 2000 tokens）                                  │
│                                                             │
│  - 待收伏笔：1-3 条 × 200 tokens = 600 tokens              │
│  - 活跃任务：1-2 个 × 200 tokens = 400 tokens              │
│  - 写作规则：1-2 条 × 500 tokens = 1000 tokens             │
└─────────────────────────────────────────────────────────────┘

┌─────────────────────────────────────────────────────────────┐
│  作者输入（约 1000 tokens）                                  │
│                                                             │
│  - 章节主题/要求：500 tokens                                │
│  - 大纲（如有）：500 tokens                                 │
└─────────────────────────────────────────────────────────────┘
```

### 6.2 上下文构建流程

```python
async def build_chapter_context(
    story_id: str,
    chapter_topic: str,
    token_budget: int = 8000
) -> ChapterContext:
    """
    构建章节生成所需的上下文
    """
    context = ChapterContext()
    used_tokens = 0
    
    # ===== 必读部分 =====
    
    # 1. 当前状态（必须包含）
    current_state = await state_manager.get_full_state(story_id)
    context.current_state = current_state
    used_tokens += count_tokens(current_state)
    
    # 2. 最近章节摘要（必须包含）
    recent_summaries = await get_recent_summaries(story_id, count=3)
    context.recent_summaries = recent_summaries
    used_tokens += count_tokens(recent_summaries)
    
    # 3. 上一章结尾（必须包含）
    last_ending = await get_last_chapter_ending(story_id)
    context.last_chapter_ending = last_ending
    used_tokens += count_tokens(last_ending)
    
    # ===== 向量检索部分 =====
    
    remaining_budget = token_budget - used_tokens
    
    # 4. 相关历史记忆
    if remaining_budget > 1000:
        memories = await vector_store.search(
            query=chapter_topic,
            collection=f"{story_id}_chapters",
            limit=5
        )
        context.relevant_memories = fit_to_budget(memories, remaining_budget // 2)
        used_tokens += count_tokens(context.relevant_memories)
    
    # ===== 按需部分 =====
    
    remaining_budget = token_budget - used_tokens
    
    # 5. 待收伏笔
    if remaining_budget > 500:
        foreshadows = await state_manager.get_related_foreshadows(
            story_id, chapter_topic
        )
        context.foreshadows = fit_to_budget(foreshadows, 500)
        used_tokens += count_tokens(context.foreshadows)
    
    # 6. 写作规则
    if remaining_budget > 500:
        rules = await rule_engine.get_applicable_rules(
            chapter_topic, current_state.location
        )
        context.rules = fit_to_budget(rules, 500)
    
    return context
```

---

## 7. 目录结构

```
ai-story-engine/
├── backend/                          # 后端代码
│   ├── main.py                       # FastAPI 入口
│   ├── config.py                     # 配置管理
│   │
│   ├── core/                         # 核心引擎
│   │   ├── __init__.py
│   │   ├── chapter_generator.py      # 章节生成协调器
│   │   ├── state_manager.py          # 状态管理器
│   │   ├── consistency_checker.py    # 一致性检查器
│   │   ├── context_builder.py        # 上下文构建器
│   │   └── llm_client.py            # LLM 客户端
│   │
│   ├── tools/                        # 工具定义
│   │   ├── __init__.py
│   │   ├── registry.py               # 工具注册表
│   │   ├── context_tools.py          # 上下文获取工具
│   │   ├── chapter_tools.py          # 章节操作工具
│   │   ├── character_tools.py        # 角色查询工具
│   │   └── world_tools.py            # 世界观查询工具
│   │
│   ├── systems/                      # 子系统
│   │   ├── __init__.py
│   │   ├── time_system.py            # 时间系统
│   │   ├── location_system.py        # 地点系统
│   │   ├── character_system.py       # 角色系统
│   │   ├── item_system.py            # 物品系统
│   │   ├── event_system.py           # 事件系统
│   │   ├── quest_system.py           # 任务系统
│   │   ├── foreshadow_system.py      # 伏笔系统
│   │   ├── memory_system.py          # 记忆系统
│   │   └── rule_system.py            # 规则系统
│   │
│   ├── models/                       # 数据模型
│   │   ├── __init__.py
│   │   ├── story.py
│   │   ├── chapter.py
│   │   ├── character.py
│   │   ├── location.py
│   │   ├── item.py
│   │   ├── event.py
│   │   ├── quest.py
│   │   ├── foreshadow.py
│   │   └── memory.py
│   │
│   ├── database/                     # 数据库
│   │   ├── __init__.py
│   │   ├── connection.py             # SQLite 连接管理
│   │   ├── migrations.py             # 数据库迁移
│   │   └── repositories/             # 数据仓库
│   │       ├── story_repo.py
│   │       ├── chapter_repo.py
│   │       ├── character_repo.py
│   │       ├── location_repo.py
│   │       └── ...
│   │
│   ├── vector_store/                 # 向量存储
│   │   ├── __init__.py
│   │   ├── chroma_client.py          # ChromaDB 客户端
│   │   ├── embeddings.py             # 嵌入生成
│   │   └── index_manager.py          # 索引管理
│   │
│   ├── extractors/                   # 信息提取器
│   │   ├── __init__.py
│   │   ├── chapter_extractor.py      # 章节信息提取
│   │   ├── character_extractor.py    # 角色信息提取
│   │   └── state_extractor.py        # 状态变化提取
│   │
│   └── api/                          # API 路由
│       ├── __init__.py
│       ├── stories.py                # 故事管理 API
│       ├── chapters.py               # 章节操作 API
│       ├── characters.py             # 角色管理 API
│       ├── world.py                  # 世界观 API
│       └── websocket.py              # WebSocket 实时流
│
├── frontend/                         # 前端代码（可选）
│   ├── src/
│   │   ├── components/
│   │   ├── pages/
│   │   ├── stores/
│   │   └── utils/
│   ├── public/
│   ├── index.html
│   ├── package.json
│   └── vite.config.ts
│
├── data/                             # 数据目录
│   ├── stories/                      # 故事数据
│   │   └── {story_id}/
│   │       ├── story.db              # SQLite 数据库
│   │       ├── vectors/              # ChromaDB 数据
│   │       ├── chapters/             # 章节文件
│   │       └── rules/                # 写作规则
│   │
│   └── templates/                    # 默认模板
│       ├── xianxia/                  # 仙侠模板
│       │   ├── world_settings.json
│       │   ├── cultivation_levels.json
│       │   └── default_rules/
│       ├── wuxia/                    # 武侠模板
│       └── modern/                   # 现代模板
│
├── prompts/                          # 提示词模板
│   ├── system/
│   │   ├── chapter_generator.txt     # 章节生成系统提示
│   │   ├── info_extractor.txt        # 信息提取系统提示
│   │   └── consistency_checker.txt   # 一致性检查系统提示
│   ├── tools/                        # 工具描述
│   │   └── tool_descriptions.py
│   └── templates/                    # 场景模板
│       ├── action_scene.txt
│       ├── dialogue_scene.txt
│       └── description_scene.txt
│
├── tests/                            # 测试
│   ├── unit/
│   │   ├── test_state_manager.py
│   │   ├── test_consistency_checker.py
│   │   └── ...
│   ├── integration/
│   │   ├── test_chapter_generation.py
│   │   └── ...
│   └── fixtures/                     # 测试数据
│
├── scripts/                          # 脚本
│   ├── init_story.py                 # 初始化故事
│   ├── export_story.py               # 导出故事
│   └── import_template.py            # 导入模板
│
├── pyproject.toml                    # 项目配置
├── requirements.txt                  # 依赖
├── .env.example                      # 环境变量示例
└── README.md
```

---

## 8. 功能清单

### Phase 1：核心框架（MVP）

**目标**：能跑通"创建故事 → 写第一章 → 查看状态"的基本流程

| 模块 | 功能 | 优先级 |
|------|------|--------|
| 故事管理 | 创建故事（从模板） | P0 |
| 故事管理 | 获取故事列表 | P0 |
| 章节管理 | 生成章节草稿 | P0 |
| 章节管理 | 保存章节 | P0 |
| 章节管理 | 获取章节列表 | P0 |
| 角色管理 | 创建主角 | P0 |
| 角色管理 | 更新主角状态 | P0 |
| 角色管理 | 查询角色信息 | P0 |
| 地点系统 | 创建场景 | P0 |
| 地点系统 | 场景层级结构 | P0 |
| 地点系统 | 场景连通性 | P0 |
| 时间系统 | 基础时间推进 | P0 |
| 时间系统 | 时段管理 | P0 |
| 向量存储 | 章节索引 | P0 |
| 向量存储 | 语义搜索 | P0 |
| 上下文构建 | 构建写作上下文 | P0 |
| LLM 集成 | 调用 LLM 生成 | P0 |

### Phase 2：状态管理

**目标**：完整追踪角色状态、物品、关系

| 模块 | 功能 | 优先级 |
|------|------|--------|
| 物品系统 | 物品定义 | P1 |
| 物品系统 | 背包管理 | P1 |
| 物品系统 | 物品来源追踪 | P1 |
| 关系系统 | 角色关系定义 | P1 |
| 关系系统 | 好感度管理 | P1 |
| 信息提取 | 自动提取状态变化 | P1 |
| 信息提取 | 自动提取新角色 | P1 |
| 信息提取 | 自动提取物品变化 | P1 |
| 一致性检查 | 修为境界检查 | P1 |
| 一致性检查 | 物品一致性检查 | P1 |
| 一致性检查 | 角色性格检查 | P1 |

### Phase 3：叙事系统

**目标**：支持伏笔、任务、事件等叙事元素

| 模块 | 功能 | 优先级 |
|------|------|--------|
| 伏笔系统 | 创建伏笔 | P2 |
| 伏笔系统 | 伏笔激活检查 | P2 |
| 伏笔系统 | 伏笔状态管理 | P2 |
| 任务系统 | 创建任务 | P2 |
| 任务系统 | 任务状态机 | P2 |
| 任务系统 | 任务前置条件 | P2 |
| 事件系统 | 创建事件 | P2 |
| 事件系统 | 事件触发检查 | P2 |
| NPC 日程 | NPC 日程定义 | P2 |
| NPC 日程 | 自动位置更新 | P2 |

### Phase 4：高级功能

**目标**：完善的写作辅助功能

| 模块 | 功能 | 优先级 |
|------|------|--------|
| 大纲管理 | 章节大纲编辑 | P3 |
| 大纲管理 | 大纲转章节 | P3 |
| 版本控制 | 章节版本历史 | P3 |
| 版本控制 | 版本对比 | P3 |
| 导出功能 | 导出为 TXT/DOCX | P3 |
| 导出功能 | 导出为 EPUB | P3 |
| 模板系统 | 自定义模板 | P3 |
| 模板系统 | 模板导入导出 | P3 |
| 写作规则 | 规则编辑器 | P3 |
| 写作规则 | 规则分类管理 | P3 |

---

## 9. 技术栈

| 层 | 技术 | 版本 | 说明 |
|----|------|------|------|
| 后端框架 | FastAPI | 0.100+ | 异步支持、类型提示、自动文档 |
| 数据库 | SQLite | 3.35+ | 轻量、单文件、每个故事独立 |
| 向量存储 | ChromaDB | 0.4+ | 本地部署、Python 原生 |
| 嵌入模型 | sentence-transformers | - | 本地运行、支持中英文 |
| LLM SDK | openai | 1.0+ | 兼容多种 API |
| 数据验证 | Pydantic | 2.0+ | 类型安全、数据验证 |
| 异步支持 | asyncio | - | Python 原生异步 |
| 前端（可选） | React + TypeScript | 18+ | 现代前端框架 |
| 前端构建 | Vite | 5+ | 快速构建工具 |
| UI 组件（可选） | Ant Design | 5+ | 企业级 UI 组件库 |

### 依赖列表

```txt
# requirements.txt

# Web 框架
fastapi>=0.100.0
uvicorn>=0.23.0
python-multipart>=0.0.6

# 数据库
aiosqlite>=0.19.0

# 向量存储
chromadb>=0.4.0

# 嵌入模型
sentence-transformers>=2.2.0

# LLM 集成
openai>=1.0.0
httpx>=0.24.0

# 数据验证
pydantic>=2.0.0

# 工具
python-dotenv>=1.0.0
rich>=13.0.0  # 终端美化输出

# 测试
pytest>=7.4.0
pytest-asyncio>=0.21.0
```

---

## 10. API 设计

### 10.1 故事管理

```
POST   /api/stories                    # 创建故事
GET    /api/stories                    # 获取故事列表
GET    /api/stories/{story_id}         # 获取故事详情
DELETE /api/stories/{story_id}         # 删除故事
```

### 10.2 章节管理

```
POST   /api/stories/{story_id}/chapters/generate    # 生成章节草稿
POST   /api/stories/{story_id}/chapters              # 保存章节
GET    /api/stories/{story_id}/chapters              # 获取章节列表
GET    /api/stories/{story_id}/chapters/{number}     # 获取章节详情
PUT    /api/stories/{story_id}/chapters/{number}     # 更新章节
DELETE /api/stories/{story_id}/chapters/{number}     # 删除章节
```

### 10.3 角色管理

```
POST   /api/stories/{story_id}/characters            # 创建角色
GET    /api/stories/{story_id}/characters            # 获取角色列表
GET    /api/stories/{story_id}/characters/{id}       # 获取角色详情
PUT    /api/stories/{story_id}/characters/{id}       # 更新角色
```

### 10.4 状态查询

```
GET    /api/stories/{story_id}/state                 # 获取当前状态
GET    /api/stories/{story_id}/state/foreshadows     # 获取伏笔列表
GET    /api/stories/{story_id}/state/quests          # 获取任务列表
```

### 10.5 一致性检查

```
POST   /api/stories/{story_id}/check/consistency     # 检查一致性
```

### 10.6 WebSocket 实时流

```
WS     /api/stories/{story_id}/ws                    # WebSocket 连接
```

---

## 11. 配置示例

```python
# config.py

from pydantic import BaseSettings

class Settings(BaseSettings):
    # 应用配置
    APP_NAME: str = "AI Story Engine"
    APP_VERSION: str = "0.1.0"
    DEBUG: bool = False
    
    # 数据目录
    DATA_DIR: str = "./data"
    
    # LLM 配置
    LLM_PROVIDER: str = "openai"  # openai, anthropic, local
    LLM_API_KEY: str = ""
    LLM_MODEL: str = "gpt-4"
    LLM_BASE_URL: str = None  # 自定义 API 地址
    
    # 嵌入模型配置
    EMBEDDING_MODEL: str = "all-MiniLM-L6-v2"  # 或 "BAAI/bge-small-zh-v1.5"
    EMBEDDING_DEVICE: str = "cpu"  # cpu, cuda
    
    # ChromaDB 配置
    CHROMA_PERSIST_DIR: str = "./data/chroma"
    
    # 章节生成配置
    CHAPTER_TOKEN_BUDGET: int = 8000
    MAX_RECENT_SUMMARIES: int = 3
    MAX_MEMORY_RESULTS: int = 5
    
    class Config:
        env_file = ".env"
```

---

## 12. 部署方案

### 12.1 本地部署（推荐）

```bash
# 安装依赖
pip install -r requirements.txt

# 初始化数据目录
python scripts/init_data_dir.py

# 启动服务
uvicorn backend.main:app --reload --host 0.0.0.0 --port 8000
```

### 12.2 Docker 部署

```dockerfile
FROM python:3.11-slim

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

EXPOSE 8000

CMD ["uvicorn", "backend.main:app", "--host", "0.0.0.0", "--port", "8000"]
```

---

## 附录：与原始需求的对应关系

| 原始需求 | 架构对应 | 实现阶段 |
|----------|----------|----------|
| 1.1 引擎与故事解耦 | stories 表 + 独立数据库 | Phase 1 |
| 1.2 故事创建/切换/删除 | 故事管理 API | Phase 1 |
| 1.3 独立数据库/知识库/规则集 | 独立 SQLite + ChromaDB + 规则目录 | Phase 1 |
| 3.1-3.7 时间系统 | time_system.py | Phase 1 |
| 4.1-4.8 地点系统 | location_system.py | Phase 1 |
| 5.1-5.5 主角管理 | character_system.py + protagonist_state 表 | Phase 1 |
| 6.1-6.5 NPC 管理 | character_system.py + npc_schedules 表 | Phase 2 |
| 7.1-7.5 事件系统 | event_system.py + events 表 | Phase 3 |
| 8.1-8.4 伏笔系统 | foreshadow_system.py + foreshadows 表 | Phase 3 |
| 9.1-9.7 任务系统 | quest_system.py + quests 表 | Phase 3 |
| 10.1-10.4 私人记忆 | memory_system.py + character_memories 表 | Phase 2 |
| 11.1-11.5 写作规则 | rule_system.py + writing_rules 表 | Phase 2 |
| 12.1-12.5 可行性校验 | consistency_checker.py | Phase 2 |
| 13.1-13.4 长途旅行 | location_connections 表 + 时间消耗 | Phase 3 |
| 14.1-14.4 存档与迁移 | 导出脚本 + 数据库迁移 | Phase 4 |
