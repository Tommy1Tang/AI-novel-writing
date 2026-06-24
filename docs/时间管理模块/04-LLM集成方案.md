# 时间管理模块 - LLM 集成方案

## 1. 集成架构

```
┌─────────────────────────────────────────────────────────────┐
│                    System Prompt（常驻）                      │
│  ├── 身份和原则（固定）                                       │
│  ├── 工具定义（17个，新增7个时间工具）                         │
│  └── 索引/目录（轻量，~50 tokens/项）                         │
│      ├── 角色列表（仅名称）                                   │
│      ├── 场景列表（仅名称）                                   │
│      ├── 规则索引（名称+分类）                                │
│      ├── 记忆索引（角色+数量）                                │
│      ├── 伏笔/任务摘要                                        │
│      └── 📅 当前时间摘要（新增）                              │
│          ├── 纪元/年号                                        │
│          ├── 年/月/日                                         │
│          ├── 季节（含天气/节日）                               │
│          └── 时段                                            │
├─────────────────────────────────────────────────────────────┤
│                    按需注入层（通过工具调用）                   │
│  ├── get_character：角色详细信息                              │
│  ├── get_location：场景详细描述                               │
│  ├── get_item：物品详细信息                                   │
│  ├── search_memories：相关记忆                                │
│  ├── get_writing_rule：规则完整内容                           │
│  ├── check_consistency：一致性检查                            │
│  ├── 📅 get_current_time：获取当前时间（新增）                 │
│  ├── 📅 advance_time：推进时间（新增）                        │
│  ├── 📅 set_time：设置时间（新增）                            │
│  ├── 📅 get_season_info：获取季节详情（新增）                 │
│  ├── 📅 calculate_time_span：计算时间跨度（新增）             │
│  ├── 📅 get_character_age_at_time：查询角色历史年龄（新增）   │
│  └── 📅 get_timeline：查看时间线摘要（新增）                  │
└─────────────────────────────────────────────────────────────┘
```

## 2. 工具定义

### 2.1 完整工具列表

```python
TIME_TOOLS = [
    # ─────────────────────────────────────────────────────────
    #  时间查询
    # ─────────────────────────────────────────────────────────
    {
        "name": "get_current_time",
        "description": "获取当前故事时间的完整信息（纪元/年/月/日/季节/时段）",
        "input_schema": {
            "type": "object",
            "properties": {}
        }
    },
    
    # ─────────────────────────────────────────────────────────
    #  时间操作
    # ─────────────────────────────────────────────────────────
    {
        "name": "advance_time",
        "description": "推进故事时间（支持按天/月/年推进，自动计算季节变化）",
        "input_schema": {
            "type": "object",
            "properties": {
                "days": {
                    "type": "integer",
                    "description": "推进天数（可选）"
                },
                "months": {
                    "type": "integer",
                    "description": "推进月数（可选）"
                },
                "years": {
                    "type": "integer",
                    "description": "推进年数（可选）"
                },
                "season": {
                    "type": "string",
                    "enum": ["春", "夏", "秋", "冬"],
                    "description": "切换到指定季节（可选）"
                },
                "period": {
                    "type": "string",
                    "description": "切换到指定时段（可选）"
                }
            }
        }
    },
    {
        "name": "set_time",
        "description": "设置故事时间（用于闪回、时间跳跃等场景）",
        "input_schema": {
            "type": "object",
            "properties": {
                "era": {
                    "type": "string",
                    "description": "纪元/年号"
                },
                "year": {
                    "type": "integer",
                    "description": "年"
                },
                "season": {
                    "type": "string",
                    "enum": ["春", "夏", "秋", "冬"],
                    "description": "季节"
                },
                "month": {
                    "type": "integer",
                    "description": "月（1-12）"
                },
                "day": {
                    "type": "integer",
                    "description": "日（1-30）"
                },
                "period": {
                    "type": "string",
                    "description": "时段"
                },
                "description": {
                    "type": "string",
                    "description": "时间描述（如'三年后'、'回到童年'）"
                }
            }
        }
    },
    
    # ─────────────────────────────────────────────────────────
    #  季节相关
    # ─────────────────────────────────────────────────────────
    {
        "name": "get_season_info",
        "description": "获取当前季节的详细信息（天气、节日、描写参考）",
        "input_schema": {
            "type": "object",
            "properties": {
                "season": {
                    "type": "string",
                    "enum": ["春", "夏", "秋", "冬"],
                    "description": "季节（可选，默认当前季节）"
                }
            }
        }
    },
    
    # ─────────────────────────────────────────────────────────
    #  时间计算
    # ─────────────────────────────────────────────────────────
    {
        "name": "calculate_time_span",
        "description": "计算两个时间点之间的跨度（天数、月数、年数）",
        "input_schema": {
            "type": "object",
            "properties": {
                "from_chapter": {
                    "type": "integer",
                    "description": "起始章节"
                },
                "to_chapter": {
                    "type": "integer",
                    "description": "结束章节（默认当前章节）"
                }
            },
            "required": ["from_chapter"]
        }
    },
    {
        "name": "get_character_age_at_time",
        "description": "获取角色在特定时间的年龄",
        "input_schema": {
            "type": "object",
            "properties": {
                "character_name": {
                    "type": "string",
                    "description": "角色名称"
                },
                "chapter_number": {
                    "type": "integer",
                    "description": "章节号（可选，默认当前章节）"
                }
            },
            "required": ["character_name"]
        }
    },
    {
        "name": "get_timeline",
        "description": "获取故事时间线摘要（最近N章的时间变化）",
        "input_schema": {
            "type": "object",
            "properties": {
                "chapters": {
                    "type": "integer",
                    "description": "最近N章（默认5）",
                    "default": 5
                }
            }
        }
    },
    
    # ─────────────────────────────────────────────────────────
    #  时间检查点（闪回/时间跳跃恢复用）
    # ─────────────────────────────────────────────────────────
    {
        "name": "save_time_checkpoint",
        "description": "保存当前时间快照，用于闪回/时间跳跃后恢复",
        "input_schema": {
            "type": "object",
            "properties": {
                "label": {
                    "type": "string",
                    "description": "检查点标签（如'闪回前'、'三年后跳跃前'）"
                }
            },
            "required": ["label"]
        }
    },
    {
        "name": "restore_time_checkpoint",
        "description": "恢复到指定标签的时间检查点",
        "input_schema": {
            "type": "object",
            "properties": {
                "label": {
                    "type": "string",
                    "description": "检查点标签"
                }
            },
            "required": ["label"]
        }
    }
]
```

## 3. 上下文注入

### 3.1 轻量级上下文构建器修改

```python
# backend/modules/context/lightweight_builder.py

def build_context(self, author_prompt: str) -> Dict[str, Any]:
    """构建轻量级上下文"""
    context = {}
    
    # ... 现有代码 ...
    
    # 新增：时间信息注入
    time_info = self._get_time_summary()
    if time_info:
        context["current_time"] = time_info
    
    return context


def _get_time_summary(self) -> Optional[Dict[str, Any]]:
    """获取当前时间摘要（轻量级）"""
    from modules.common.models import StoryCalendar, SeasonConfig
    
    calendar = self.session.query(StoryCalendar).filter(
        StoryCalendar.story_id == self.story_id
    ).first()
    
    if not calendar:
        return None
    
    # 获取季节信息
    season_info = None
    if calendar.season:
        season_config = self.session.query(SeasonConfig).filter(
            SeasonConfig.story_id == self.story_id,
            SeasonConfig.season == calendar.season
        ).first()
        
        if season_config:
            import json
            season_info = {
                "weather": json.loads(season_config.weather) if season_config.weather else [],
                "festivals": json.loads(season_config.festivals) if season_config.festivals else [],
                "descriptions": json.loads(season_config.descriptions) if season_config.descriptions else []
            }
    
    return {
        "era": calendar.era,
        "year": calendar.year,
        "season": calendar.season,
        "month": calendar.month,
        "day": calendar.day,
        "period": calendar.period,
        "period_name": self._get_period_name(calendar.period),
        "total_days": calendar.total_days,
        "time_description": calendar.time_description or self._format_time(calendar),
        "current_chapter": calendar.current_chapter,
        "season_info": season_info
    }


def _get_period_name(self, period: str) -> str:
    """获取时段中文名称"""
    period_map = {
        "morning": "早晨",
        "afternoon": "下午",
        "evening": "傍晚",
        "night": "夜晚",
        "子时": "子时",
        "丑时": "丑时",
        "寅时": "寅时",
        "卯时": "卯时",
        "辰时": "辰时",
        "巳时": "巳时",
        "午时": "午时",
        "未时": "未时",
        "申时": "申时",
        "酉时": "酉时",
        "戌时": "戌时",
        "亥时": "亥时"
    }
    return period_map.get(period, period)


def _format_time(self, calendar: StoryCalendar) -> str:
    """格式化时间显示"""
    parts = []
    if calendar.era:
        parts.append(calendar.era)
    if calendar.year:
        parts.append(f"第{calendar.year}年")
    if calendar.season:
        parts.append(calendar.season)
    if calendar.month:
        parts.append(f"{calendar.month}月")
    if calendar.day:
        parts.append(f"{calendar.day}日")
    if calendar.period:
        parts.append(self._get_period_name(calendar.period))
    return " ".join(parts)
```

### 3.2 System Prompt 更新

```python
# 组装 System Prompt 时添加时间管理部分

def assemble_system_prompt(context, tools):
    prompt_parts = []
    
    # ... 现有代码 ...
    
    # 添加时间管理说明
    if context.get("current_time"):
        time_info = context["current_time"]
        
        time_section = f"""
## 时间管理

当前故事时间：
- 纪元：{time_info.get('era', '未设置')}
- 年份：第{time_info.get('year', 1)}年
- 季节：{time_info.get('season', '未设置')}
- 月份：{time_info.get('month', '未设置')}月
- 日期：{time_info.get('day', 1)}日
- 时段：{time_info.get('period_name', '早晨')}
- 总天数：第{time_info.get('total_days', 1)}天
- 描述：{time_info.get('time_description', '')}
"""
        
        # 添加季节信息
        season_info = time_info.get("season_info")
        if season_info:
            time_section += f"""
季节信息：
- 天气：{'、'.join(season_info.get('weather', ['晴朗']))}
- 节日：{'、'.join(season_info.get('festivals', ['无']))}
- 描写参考：{season_info.get('descriptions', [''])[0] if season_info.get('descriptions') else '无'}
"""
        
        time_section += """
时间工具：
- `get_current_time`：获取当前完整时间
- `advance_time`：推进时间（支持天/月/年）
- `set_time`：设置时间（用于闪回、时间跳跃）
- `get_season_info`：获取季节详情
- `calculate_time_span`：计算时间跨度
- `get_character_age_at_time`：查询角色历史年龄
- `get_timeline`：查看时间线摘要

时间一致性要求：
1. 时间不能倒流（除非有闪回设定）
2. 季节变化要符合逻辑（春→夏→秋→冬）
3. 角色年龄随时间增长
4. 节日/节气要在正确的时间出现
5. 天气描写要符合季节特征
"""
        
        prompt_parts.append(time_section)
    
    return "\n".join(prompt_parts)
```

## 4. 工具处理器实现

### 4.1 StoryToolHandlers 类扩展

```python
# backend/modules/context/story_tools.py

class StoryToolHandlers:
    def __init__(self, story_id: str):
        """初始化工具处理器。
        
        注意：self.session 在 __init__ 时创建，在整个 Agent Loop 期间复用。
        不能在各工具方法中关闭 session，由调用方在 Agent Loop 完成后调用 close() 释放。
        """
        self.story_id = story_id
        self.session = get_session(story_id)
    
    # ... 现有代码 ...
    
    # ═══════════════════════════════════════════════════════════════
    #  时间管理工具
    # ═══════════════════════════════════════════════════════════════
    
    def get_current_time(self, **kwargs) -> str:
        """获取当前故事时间"""
        from modules.common.models import StoryCalendar, SeasonConfig
        
        calendar = self.session.query(StoryCalendar).filter(
            StoryCalendar.story_id == self.story_id
        ).first()
        
        if not calendar:
            # 初始化时间
            calendar = StoryCalendar(
                id=generate_id(),
                story_id=self.story_id,
                year=1,
                season="春",
                month=1,
                day=1,
                period="morning",
                total_days=1
            )
            self.session.add(calendar)
            self.session.commit()
        
        # 获取季节信息
        season_info = None
        if calendar.season:
            season_config = self.session.query(SeasonConfig).filter(
                SeasonConfig.story_id == self.story_id,
                SeasonConfig.season == calendar.season
            ).first()
            
            if season_config:
                season_info = {
                    "weather": json.loads(season_config.weather) if season_config.weather else [],
                    "festivals": json.loads(season_config.festivals) if season_config.festivals else [],
                    "descriptions": json.loads(season_config.descriptions) if season_config.descriptions else []
                }
        
        return json.dumps({
            "era": calendar.era,
            "year": calendar.year,
            "season": calendar.season,
            "month": calendar.month,
            "day": calendar.day,
            "period": calendar.period,
            "period_name": self._get_period_name(calendar.period),
            "total_days": calendar.total_days,
            "time_description": calendar.time_description,
            "current_chapter": calendar.current_chapter,
            "season_info": season_info
        }, ensure_ascii=False)
    
    def advance_time(self, days: int = 0, months: int = 0, years: int = 0, 
                     season: str = None, period: str = None) -> str:
        """推进故事时间
        
        核心原则：total_days 是唯一时间运算基准。
        month/day/year/season 从 total_days 反算，不在计算链上多次累加。
        """
        from modules.common.models import StoryCalendar, ChapterTimeline
        from modules.context.season_manager import SeasonManager
        
        calendar = self.session.query(StoryCalendar).filter(
            StoryCalendar.story_id == self.story_id
        ).first()
        
        if not calendar:
            return json.dumps({"error": "时间未初始化"}, ensure_ascii=False)
        
        # 保存旧时间
        old_time = {
            "era": calendar.era,
            "year": calendar.year,
            "season": calendar.season,
            "month": calendar.month,
            "day": calendar.day,
            "period": calendar.period,
            "total_days": calendar.total_days
        }
        
        # ═══════════════════════════════════════════════════
        #  唯一运算入口：只修改 total_days
        #  month=30天 / year=360天 为近似值，对于故事写作足够精确
        # ═══════════════════════════════════════════════════
        total_offset = 0
        total_offset += days
        total_offset += months * 30
        total_offset += years * 360
        
        if total_offset > 0:
            calendar.total_days = (calendar.total_days or 0) + total_offset
        
        # ═══════════════════════════════════════════════════
        #  从 total_days 反算 month / day / year / season
        #  确保不会因多次累加产生漂移误差
        # ═══════════════════════════════════════════════════
        td = calendar.total_days or 1
        calendar.year = ((td - 1) // 360) + 1           # 从第0年开始
        remainder_in_year = (td - 1) % 360
        calendar.month = (remainder_in_year // 30) + 1   # 1-12
        calendar.day = (remainder_in_year % 30) + 1      # 1-30
        calendar.season = SeasonManager.get_season_from_month(calendar.month)
        
        # 切换季节（覆盖自动计算）
        if season:
            calendar.season = season
        
        # 切换时段
        if period:
            calendar.period = period
        
        # 更新时间描述
        calendar.time_description = self._format_time(calendar)
        
        self.session.commit()
        
        # 计算时间跨度
        days_span = calendar.total_days - old_time["total_days"]
        
        return json.dumps({
            "success": True,
            "previous_time": old_time,
            "current_time": {
                "era": calendar.era,
                "year": calendar.year,
                "season": calendar.season,
                "month": calendar.month,
                "day": calendar.day,
                "period": calendar.period,
                "total_days": calendar.total_days
            },
            "days_span": days_span,
            "message": f"时间已推进{days_span}天"
        }, ensure_ascii=False)
    
    def set_time(self, era: str = None, year: int = None, season: str = None,
                 month: int = None, day: int = None, period: str = None,
                 description: str = None) -> str:
        """设置故事时间（用于闪回、时间跳跃）"""
        from modules.common.models import StoryCalendar
        from modules.context.season_manager import SeasonManager
        
        calendar = self.session.query(StoryCalendar).filter(
            StoryCalendar.story_id == self.story_id
        ).first()
        
        if not calendar:
            return json.dumps({"error": "时间未初始化"}, ensure_ascii=False)
        
        # 保存旧时间
        old_time = {
            "era": calendar.era,
            "year": calendar.year,
            "season": calendar.season,
            "month": calendar.month,
            "day": calendar.day,
            "period": calendar.period,
            "total_days": calendar.total_days
        }
        
        # 设置新时间
        if era is not None:
            calendar.era = era
        if year is not None:
            calendar.year = year
        if season is not None:
            calendar.season = season
        if month is not None:
            calendar.month = month
            # 自动更新季节
            if season is None:
                calendar.season = SeasonManager.get_season_from_month(month)
        if day is not None:
            calendar.day = day
        if period is not None:
            calendar.period = period
        
        # 计算新的总天数
        if year is not None or month is not None or day is not None:
            # 简化计算：年*360 + 月*30 + 日
            total_days = (calendar.year or 1) * 360 + (calendar.month or 1) * 30 + (calendar.day or 1)
            calendar.total_days = total_days
        
        # 设置描述
        if description:
            calendar.time_description = description
        else:
            calendar.time_description = self._format_time(calendar)
        
        self.session.commit()
        
        return json.dumps({
            "success": True,
            "old_time": old_time,
            "new_time": {
                "era": calendar.era,
                "year": calendar.year,
                "season": calendar.season,
                "month": calendar.month,
                "day": calendar.day,
                "period": calendar.period,
                "total_days": calendar.total_days
            },
            "description": calendar.time_description
        }, ensure_ascii=False)
    
    def get_season_info(self, season: str = None) -> str:
        """获取季节详细信息"""
        from modules.common.models import StoryCalendar, SeasonConfig
        from modules.context.season_manager import SeasonManager
        
        if not season:
            calendar = self.session.query(StoryCalendar).filter(
                StoryCalendar.story_id == self.story_id
            ).first()
            season = calendar.season if calendar else "春"
        
        # 从数据库获取配置
        season_config = self.session.query(SeasonConfig).filter(
            SeasonConfig.story_id == self.story_id,
            SeasonConfig.season == season
        ).first()
        
        if season_config:
            return json.dumps({
                "season": season,
                "weather": json.loads(season_config.weather) if season_config.weather else [],
                "festivals": json.loads(season_config.festivals) if season_config.festivals else [],
                "descriptions": json.loads(season_config.descriptions) if season_config.descriptions else []
            }, ensure_ascii=False)
        
        # 使用默认配置
        default_info = SeasonManager.SEASON_CONFIG.get(season, {})
        return json.dumps({
            "season": season,
            "weather": default_info.get("weather", []),
            "festivals": default_info.get("festivals", []),
            "descriptions": default_info.get("descriptions", [])
        }, ensure_ascii=False)
    
    def calculate_time_span(self, from_chapter: int, to_chapter: int = None) -> str:
        """计算两个时间点之间的跨度"""
        from modules.common.models import ChapterTimeline, StoryCalendar
        
        if to_chapter is None:
            calendar = self.session.query(StoryCalendar).filter(
                StoryCalendar.story_id == self.story_id
            ).first()
            to_chapter = calendar.current_chapter if calendar else 0
        
        from_timeline = self.session.query(ChapterTimeline).filter(
            ChapterTimeline.story_id == self.story_id,
            ChapterTimeline.chapter_number == from_chapter
        ).first()
        
        to_timeline = self.session.query(ChapterTimeline).filter(
            ChapterTimeline.story_id == self.story_id,
            ChapterTimeline.chapter_number == to_chapter
        ).first()
        
        if not from_timeline or not to_timeline:
            return json.dumps({"error": "章节时间线不存在"}, ensure_ascii=False)
        
        days_span = (to_timeline.end_total_days or 0) - (from_timeline.start_total_days or 0)
        
        return json.dumps({
            "from_chapter": from_chapter,
            "to_chapter": to_chapter,
            "days_span": days_span,
            "from_time": {
                "era": from_timeline.start_era,
                "year": from_timeline.start_year,
                "season": from_timeline.start_season,
                "month": from_timeline.start_month,
                "day": from_timeline.start_day
            },
            "to_time": {
                "era": to_timeline.end_era,
                "year": to_timeline.end_year,
                "season": to_timeline.end_season,
                "month": to_timeline.end_month,
                "day": to_timeline.end_day
            }
        }, ensure_ascii=False)
    
    def get_character_age_at_time(self, character_name: str, chapter_number: int = None) -> str:
        """获取角色在特定时间的年龄"""
        from modules.common.models import Character, CharacterTimeState, StoryCalendar
        
        # 查找角色
        character = self.session.query(Character).filter(
            Character.story_id == self.story_id,
            Character.name == character_name
        ).first()
        
        if not character:
            return json.dumps({"error": f"角色'{character_name}'不存在"}, ensure_ascii=False)
        
        # 查询角色时间状态
        query = self.session.query(CharacterTimeState).filter(
            CharacterTimeState.story_id == self.story_id,
            CharacterTimeState.character_id == character.id
        )
        
        if chapter_number:
            query = query.filter(CharacterTimeState.chapter_number <= chapter_number)
        
        state = query.order_by(CharacterTimeState.chapter_number.desc()).first()
        
        if not state:
            return json.dumps({
                "character": character_name,
                "message": "暂无时间状态记录"
            }, ensure_ascii=False)
        
        location = None
        if state.location_id:
            from modules.common.models import Location
            loc = self.session.query(Location).filter(Location.id == state.location_id).first()
            location = loc.name if loc else None
        
        return json.dumps({
            "character": character_name,
            "chapter": state.chapter_number,
            "era": state.era,
            "year": state.year,
            "season": state.season,
            "month": state.month,
            "day": state.day,
            "period": state.period,
            "location": location,
            "age": state.age,
            "status": state.status,
            "description": state.description
        }, ensure_ascii=False)
    
    def get_timeline(self, chapters: int = 5) -> str:
        """获取故事时间线摘要"""
        from modules.common.models import ChapterTimeline, StoryCalendar
        
        calendar = self.session.query(StoryCalendar).filter(
            StoryCalendar.story_id == self.story_id
        ).first()
        
        current_chapter = calendar.current_chapter if calendar else 0
        
        # 获取最近N章的时间记录
        chapter_times = self.session.query(ChapterTimeline).filter(
            ChapterTimeline.story_id == self.story_id,
            ChapterTimeline.chapter_number > max(0, current_chapter - chapters)
        ).order_by(ChapterTimeline.chapter_number).all()
        
        timeline = []
        for ct in chapter_times:
            timeline.append({
                "chapter": ct.chapter_number,
                "start_era": ct.start_era,
                "start_year": ct.start_year,
                "start_season": ct.start_season,
                "start_month": ct.start_month,
                "start_day": ct.start_day,
                "end_era": ct.end_era,
                "end_year": ct.end_year,
                "end_season": ct.end_season,
                "end_month": ct.end_month,
                "end_day": ct.end_day,
                "days_span": ct.days_span,
                "time_summary": ct.time_summary
            })
        
        return json.dumps({
            "current_chapter": current_chapter,
            "current_time": {
                "era": calendar.era if calendar else None,
                "year": calendar.year if calendar else 1,
                "season": calendar.season if calendar else "春",
                "month": calendar.month if calendar else 1,
                "day": calendar.day if calendar else 1,
                "total_days": calendar.total_days if calendar else 1
            },
            "timeline": timeline,
            "total_span": sum(ct.days_span or 0 for ct in chapter_times)
        }, ensure_ascii=False)
    
    def _get_period_name(self, period: str) -> str:
        """获取时段中文名称"""
        period_map = {
            "morning": "早晨",
            "afternoon": "下午",
            "evening": "傍晚",
            "night": "夜晚"
        }
        return period_map.get(period, period)
    
    def _format_time(self, calendar) -> str:
        """格式化时间显示"""
        parts = []
        if calendar.era:
            parts.append(calendar.era)
        if calendar.year:
            parts.append(f"第{calendar.year}年")
        if calendar.season:
            parts.append(calendar.season)
        if calendar.month:
            parts.append(f"{calendar.month}月")
        if calendar.day:
            parts.append(f"{calendar.day}日")
        if calendar.period:
            parts.append(self._get_period_name(calendar.period))
        return "·".join(parts)
    
    # ═══════════════════════════════════════════════════════════════
    #  时间检查点工具（闪回/时间跳跃恢复用）
    # ═══════════════════════════════════════════════════════════════
    
    def save_time_checkpoint(self, label: str) -> str:
        """保存当前时间快照"""
        from modules.common.models import StoryCalendar, TimeCheckpoint
        
        calendar = self.session.query(StoryCalendar).filter(
            StoryCalendar.story_id == self.story_id
        ).first()
        
        if not calendar:
            return json.dumps({"error": "时间未初始化"}, ensure_ascii=False)
        
        checkpoint = TimeCheckpoint(
            id=generate_id(),
            story_id=self.story_id,
            label=label,
            era=calendar.era,
            year=calendar.year,
            season=calendar.season,
            month=calendar.month,
            day=calendar.day,
            period=calendar.period,
            total_days=calendar.total_days,
            chapter_number=calendar.current_chapter
        )
        self.session.add(checkpoint)
        self.session.commit()
        
        return json.dumps({
            "success": True,
            "id": checkpoint.id,
            "label": label,
            "time": {
                "era": calendar.era,
                "year": calendar.year,
                "season": calendar.season,
                "month": calendar.month,
                "day": calendar.day,
                "total_days": calendar.total_days
            }
        }, ensure_ascii=False)
    
    def restore_time_checkpoint(self, label: str) -> str:
        """恢复到指定检查点"""
        from modules.common.models import StoryCalendar, TimeCheckpoint
        
        checkpoint = self.session.query(TimeCheckpoint).filter(
            TimeCheckpoint.story_id == self.story_id,
            TimeCheckpoint.label == label
        ).order_by(TimeCheckpoint.created_at.desc()).first()
        
        if not checkpoint:
            return json.dumps({"error": f"未找到检查点：{label}"}, ensure_ascii=False)
        
        calendar = self.session.query(StoryCalendar).filter(
            StoryCalendar.story_id == self.story_id
        ).first()
        
        if not calendar:
            return json.dumps({"error": "时间未初始化"}, ensure_ascii=False)
        
        # 恢复时间
        calendar.era = checkpoint.era
        calendar.year = checkpoint.year
        calendar.season = checkpoint.season
        calendar.month = checkpoint.month
        calendar.day = checkpoint.day
        calendar.period = checkpoint.period
        calendar.total_days = checkpoint.total_days
        calendar.time_description = f"{label}（已恢复）"
        self.session.commit()
        
        return json.dumps({
            "success": True,
            "message": f"时间已恢复到检查点「{label}」",
            "restored_time": {
                "era": calendar.era,
                "year": calendar.year,
                "season": calendar.season,
                "month": calendar.month,
                "day": calendar.day,
                "period": calendar.period,
                "total_days": calendar.total_days
            }
        }, ensure_ascii=False)

    def close(self):
        """关闭数据库会话。在 Agent Loop 完成后由调用方调用。"""
        if self.session:
            self.session.close()
            self.session = None
```

## 5. 章节时间处理策略：生成时记录 + 确认时回放

### 5.1 策略说明

**原方案**（LLM 提取）的问题：
- 额外 LLM 调用增加 1-2 秒延迟
- LLM 从叙述文本中提取结构化时间数据不可靠
- JSON 输出格式可能解析失败

**新方案**（记录-回放）：
- LLM 在 Agent Loop 中调用 `advance_time` / `set_time` 时，工具处理器自动记录调用结果
- `confirm_chapter` 时直接回放这些记录，无需额外 LLM 调用
- 如果 LLM 未调用任何时间工具，应用默认推进（+1 天）

```
Agent Loop 期间                    confirm_chapter 时
┌──────────────────────┐           ┌──────────────────────┐
│ LLM 调用 advance_time │  ──→     │ 读取临时记录          │
│   → 记录到内存        │           │   → 更新 story_calendar│
│                      │           │   → 创建 chapter_timeline│
│ LLM 调用 set_time     │  ──→     │   → 更新 character_time_state│
│   → 记录到内存        │           │                      │
│                      │           │（无 LLM 调用）         │
│ LLM 未调用时间工具    │  ──→     │   → 默认推进 +1 天    │
└──────────────────────┘           └──────────────────────┘
```

### 5.2 记录结构

```python
# 在 chat.py 的 story_chat 函数中维护临时记录
_pending_time_records: dict = {}  # {conversation_id: [时间操作记录]}

# 每条记录的结构：
{
    "tool": "advance_time",        # 工具名称
    "previous_time": {...},        # 操作前的时间快照
    "result": {...},               # advance_time / set_time 的返回结果
    "timestamp": "ISO 8601"
}
```

### 5.3 工具处理器修改

```python
# backend/modules/context/story_tools.py

class StoryToolHandlers:
    def __init__(self, story_id: str, conversation_id: str = None):
        self.story_id = story_id
        self.conversation_id = conversation_id
        self.session = get_session(story_id)
        self._time_records = []  # ← 新增：收集本轮时间操作记录

    def advance_time(self, days=0, months=0, years=0, season=None, period=None) -> str:
        """推进时间 — 同时记录操作"""
        # ... 时间计算逻辑 ...
        
        # ← 新增：记录操作
        self._time_records.append({
            "tool": "advance_time",
            "previous_time": old_time,
            "result": {"current_time": ..., "days_span": ..., "message": ...}
        })
        
        return json.dumps(result, ensure_ascii=False)

    def set_time(self, **kwargs) -> str:
        """设置时间 — 同时记录操作"""
        # ... 时间设置逻辑 ...
        
        # ← 新增：记录操作
        self._time_records.append({
            "tool": "set_time",
            "input": kwargs,
            "result": {"new_time": ..., "description": ...}
        })
        
        return json.dumps(result, ensure_ascii=False)

    def get_time_records(self) -> list:
        """获取本轮 Agent Loop 的时间操作记录"""
        return self._time_records

    def close(self):
        """关闭数据库会话，释放连接资源。在 Agent Loop 完成后调用。"""
        if self.session:
            self.session.close()
            self.session = None
```

### 5.4 章节确认处理

```python
# backend/api/chat.py — confirm_chapter 函数

@router.post("/chat/confirm")
async def confirm_chapter(story_id: str, request: ConfirmRequest):
    session = get_session(story_id)
    try:
        # ... 现有代码：创建章节、提取实体 ...

        # ═══════════════════════════════════════════════════
        #  时间处理：从 tool_handlers 获取时间操作记录并回放
        # ═══════════════════════════════════════════════════
        from modules.context.story_tools import StoryToolHandlers
        
        time_records = request.get("time_records", [])  # 前端传来的记录
        
        if time_records:
            # 有记录 → 回放最后一条时间操作
            last_record = time_records[-1]
            self._apply_time_record(session, story_id, chapter_id, last_record)
        else:
            # 无记录 → 默认推进 1 天
            self._apply_default_advance(session, story_id, chapter_id)

        session.commit()
        
        return {"success": True, ...}
    finally:
        session.close()


def _apply_time_record(session, story_id, chapter_id, record):
    """回放时间操作记录到数据库"""
    from modules.common.models import StoryCalendar, ChapterTimeline
    
    calendar = session.query(StoryCalendar).filter(
        StoryCalendar.story_id == story_id
    ).first()
    
    if not calendar:
        return  # 时间未初始化，跳过
    
    old_total_days = calendar.total_days
    
    if record["tool"] == "advance_time":
        result = record["result"]
        current = result["current_time"]
        
        # 更新日历
        calendar.year = current.get("year", calendar.year)
        calendar.season = current.get("season", calendar.season)
        calendar.month = current.get("month", calendar.month)
        calendar.day = current.get("day", calendar.day)
        calendar.period = current.get("period", calendar.period)
        calendar.total_days = current.get("total_days", calendar.total_days)
        calendar.current_chapter += 1
        
        # 创建章节时间线
        timeline = ChapterTimeline(
            id=generate_id(),
            story_id=story_id,
            chapter_id=chapter_id,
            chapter_number=calendar.current_chapter,
            start_total_days=record["previous_time"]["total_days"],
            end_total_days=calendar.total_days,
            days_span=result.get("days_span", 0),
            time_summary=result.get("message", ""),
            status="confirmed"
        )
        session.add(timeline)
    
    elif record["tool"] == "set_time":
        result = record["result"]
        new_time = result["new_time"]
        
        # 更新日历
        calendar.era = new_time.get("era", calendar.era)
        calendar.year = new_time.get("year", calendar.year)
        calendar.season = new_time.get("season", calendar.season)
        calendar.month = new_time.get("month", calendar.month)
        calendar.day = new_time.get("day", calendar.day)
        calendar.period = new_time.get("period", calendar.period)
        calendar.total_days = new_time.get("total_days", calendar.total_days)
        calendar.time_description = result.get("description", "")
        calendar.current_chapter += 1


def _apply_default_advance(session, story_id, chapter_id):
    """LLM 未调用时间工具时，默认推进 1 天"""
    from modules.common.models import StoryCalendar, ChapterTimeline
    
    calendar = session.query(StoryCalendar).filter(
        StoryCalendar.story_id == story_id
    ).first()
    
    if not calendar:
        return
    
    old_total_days = calendar.total_days or 1
    calendar.total_days += 1
    calendar.day = (calendar.day or 1) + 1
    calendar.current_chapter += 1
    
    # 从 total_days 反算 month / season
    calendar.month = ((calendar.total_days - 1) // 30) % 12 + 1
    calendar.season = _season_from_month(calendar.month)
    
    timeline = ChapterTimeline(
        id=generate_id(),
        story_id=story_id,
        chapter_id=chapter_id,
        chapter_number=calendar.current_chapter,
        start_total_days=old_total_days,
        end_total_days=calendar.total_days,
        days_span=1,
        time_summary="默认推进1天（AI未调用时间工具）",
        status="confirmed"
    )
    session.add(timeline)
```

### 5.5 方案优势对比

| 对比维度 | 原方案（LLM 提取） | 新方案（记录-回放） |
|----------|-------------------|-------------------|
| 额外 LLM 调用 | 1 次（+1-2s） | 0 次 |
| JSON 解析失败风险 | 有 | 无（直接使用内部数据） |
| 时间计算准确性 | 依赖 LLM 判断 | 精确计算 |
| 复杂时间场景支持 | 有限 | 完整支持（LLM 可调用任意组合） |
| 降级方案 | 解析失败时静默丢失 | 默认 +1 天保底 |

## 6. Token 预算分配

| 部分 | 内容 | Token 预算 | 说明 |
|------|------|------------|------|
| System Prompt（固定） | 身份、原则、工具定义 | ~2500 | 新增7个时间工具定义 |
| System Prompt（动态） | 故事状态摘要、索引信息 | ~600 | 新增时间摘要 |
| 工具调用 | LLM 主动查询详细信息 | ~3000 | 含时间工具调用 |
| 最终响应 | 生成的章节内容 | ~4000 | 不变 |
| **总计** | | **~10100** | 无额外 LLM 调用开销 |

## 7. 使用示例

### 示例1：获取当前时间

```
LLM 调用：get_current_time()
返回：
{
    "era": "第三纪元",
    "year": 15,
    "season": "春",
    "month": 3,
    "day": 15,
    "period": "morning",
    "period_name": "早晨",
    "total_days": 1245,
    "time_description": "第三纪元·第15年·春·3月15日·早晨",
    "season_info": {
        "weather": ["温暖", "多雨", "微风"],
        "festivals": ["春节", "元宵", "清明"],
        "descriptions": ["万物复苏，百花盛开"]
    }
}
```

### 示例2：推进时间

```
LLM 调用：advance_time(days=3, period="evening")
返回：
{
    "success": true,
    "previous_time": {...},
    "current_time": {
        "era": "第三纪元",
        "year": 15,
        "season": "春",
        "month": 3,
        "day": 18,
        "period": "evening",
        "total_days": 1248
    },
    "days_span": 3,
    "message": "时间已推进3天，从三月十五早晨到三月十八傍晚"
}
```

### 示例3：时间跳跃（闪回）

```
LLM 调用：set_time(year=5, season="春", month=1, day=1, description="林远6岁时")
返回：
{
    "success": true,
    "old_time": {
        "era": "第三纪元",
        "year": 15,
        "season": "春",
        "month": 3,
        "day": 18,
        "total_days": 1248
    },
    "new_time": {
        "era": "第三纪元",
        "year": 5,
        "season": "春",
        "month": 1,
        "day": 1,
        "total_days": 1801
    },
    "description": "林远6岁时"
}
```
