"""
时间管理模块（Time Management Module）

本模块实现故事内的时间系统，包括：
- 时间单位自定义配置
- 故事日历管理（当前时间追踪）
- 章节时间线记录
- 角色时间状态追踪
- 季节管理（天气/节日/描写参考）
- 时间检查点（闪回恢复）

核心原则：
- total_days 作为唯一时间运算基准，month/day/year/season 从它反算
- 通用性优先，不预设任何具体时间格式
"""

from modules.time.season_manager import SeasonManager
from modules.time.templates import TIME_TEMPLATES, apply_template
from modules.time.weather_generator import WeatherGenerator
from modules.time.festival_manager import FestivalManager
from modules.time.season_description import SeasonDescriptionGenerator

__all__ = [
    "SeasonManager",
    "TIME_TEMPLATES",
    "apply_template",
    "WeatherGenerator",
    "FestivalManager",
    "SeasonDescriptionGenerator",
]
