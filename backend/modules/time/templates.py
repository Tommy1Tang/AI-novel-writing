"""
时间预设模板

提供 5 种预设时间系统模板，用户可一键应用：
- simple: 简单模式（天+时段）
- standard: 标准模式（年/月/日+时段）
- historical: 历史模式（年号/年/季/月/日+时辰）
- xianxia: 修仙模式（纪元/年/季/月/日+时辰）
- scifi: 科幻模式（星历/年/日+时段）
"""

import json
from typing import Dict, List, Any
from modules.common.database import get_session
from modules.common.models import TimeUnit, SeasonConfig
from modules.common.utils import generate_id


# ═══════════════════════════════════════════════════════════════
#  预设模板定义
# ═══════════════════════════════════════════════════════════════

TIME_TEMPLATES = {
    "simple": {
        "name": "简单模式",
        "description": "只使用天数和时段，适合短篇故事",
        "units": [
            {"name": "天", "type": "day", "is_required": True},
            {"name": "时段", "type": "period", "values": ["早晨", "上午", "中午", "下午", "傍晚", "夜晚"]},
        ],
    },
    "standard": {
        "name": "标准模式",
        "description": "年/月/日/时段，适合现代都市故事",
        "units": [
            {"name": "年", "type": "year", "is_required": True},
            {"name": "月", "type": "month", "parent_name": "年", "conversion_factor": 12, "is_required": True},
            {"name": "日", "type": "day", "parent_name": "月", "conversion_factor": 30, "is_required": True},
            {"name": "时段", "type": "period", "parent_name": "日", "values": ["早晨", "上午", "中午", "下午", "傍晚", "夜晚"]},
        ],
        "seasons": False,
    },
    "historical": {
        "name": "历史模式",
        "description": "年号/年/季/月/日/时辰，适合历史架空故事",
        "units": [
            {"name": "年号", "type": "era", "is_required": True, "values": ["永乐", "宣德", "正统"]},
            {"name": "年", "type": "year", "parent_name": "年号", "is_required": True},
            {"name": "季", "type": "season", "parent_name": "年", "values": ["春", "夏", "秋", "冬"]},
            {"name": "月", "type": "month", "parent_name": "季", "conversion_factor": 3, "is_required": True},
            {"name": "日", "type": "day", "parent_name": "月", "conversion_factor": 30, "is_required": True},
            {"name": "时辰", "type": "period", "parent_name": "日", "values": ["子时", "丑时", "寅时", "卯时", "辰时", "巳时", "午时", "未时", "申时", "酉时", "戌时", "亥时"]},
        ],
        "seasons": True,
    },
    "xianxia": {
        "name": "修仙模式",
        "description": "纪元/年/季/月/日/时辰，适合修仙玄幻故事",
        "units": [
            {"name": "纪元", "type": "era", "is_required": True, "values": ["第一纪元", "第二纪元", "第三纪元"]},
            {"name": "年", "type": "year", "parent_name": "纪元", "is_required": True},
            {"name": "季", "type": "season", "parent_name": "年", "values": ["春", "夏", "秋", "冬"]},
            {"name": "月", "type": "month", "parent_name": "季", "conversion_factor": 3, "is_required": True},
            {"name": "日", "type": "day", "parent_name": "月", "conversion_factor": 30, "is_required": True},
            {"name": "时辰", "type": "period", "parent_name": "日", "values": ["子时", "丑时", "寅时", "卯时", "辰时", "巳时", "午时", "未时", "申时", "酉时", "戌时", "亥时"]},
        ],
        "seasons": True,
    },
    "scifi": {
        "name": "科幻模式",
        "description": "星历/年/日/时段，适合科幻未来故事",
        "units": [
            {"name": "星历", "type": "era", "is_required": True},
            {"name": "年", "type": "year", "parent_name": "星历", "is_required": True},
            {"name": "日", "type": "day", "parent_name": "年", "is_required": True},
            {"name": "时段", "type": "period", "parent_name": "日", "values": ["早班", "中班", "晚班", "夜班"]},
        ],
        "seasons": False,
    },
}

# 默认四季配置
DEFAULT_SEASONS = [
    {"season": "春", "order_index": 0, "weather": ["温暖", "多雨", "微风", "晴朗"], "festivals": ["春节", "元宵", "清明"], "descriptions": ["万物复苏，百花盛开", "春风拂面，柳絮飘飘"]},
    {"season": "夏", "order_index": 1, "weather": ["炎热", "多雷雨", "闷热", "晴朗"], "festivals": ["端午", "夏至"], "descriptions": ["烈日炎炎，蝉鸣阵阵", "绿树成荫，荷花盛开"]},
    {"season": "秋", "order_index": 2, "weather": ["凉爽", "干燥", "多风", "秋高气爽"], "festivals": ["中秋", "重阳"], "descriptions": ["秋高气爽，天高云淡", "金风送爽，丹桂飘香"]},
    {"season": "冬", "order_index": 3, "weather": ["寒冷", "多雪", "干燥", "严寒"], "festivals": ["冬至", "除夕"], "descriptions": ["银装素裹，寒风刺骨", "白雪皑皑，冰天雪地"]},
]


def apply_template(story_id: str, template_id: str) -> dict:
    """
    应用预设时间模板

    步骤：
    1. 根据模板创建 TimeUnit 记录（按层级顺序）
    2. 如果模板包含季节，创建默认 SeasonConfig 记录
    3. 初始化 StoryCalendar

    Args:
        story_id: 故事 ID
        template_id: 模板 ID（simple/standard/historical/xianxia/scifi）

    Returns:
        {"success": True, "created_units": N, "created_seasons": M}
    """
    if template_id not in TIME_TEMPLATES:
        return {"success": False, "error": f"未知模板：{template_id}"}

    template = TIME_TEMPLATES[template_id]
    session = get_session(story_id)
    created_unit_count = 0
    created_season_count = 0

    try:
        # 创建时间单位（按顺序保证 parent_id 可用）
        unit_map = {}  # name → id 映射

        for unit_data in template["units"]:
            parent_name = unit_data.get("parent_name")
            parent_id = unit_map.get(parent_name) if parent_name else None

            time_unit = TimeUnit(
                id=generate_id(),
                story_id=story_id,
                name=unit_data["name"],
                type=unit_data["type"],
                parent_id=parent_id,
                values=json.dumps(unit_data["values"], ensure_ascii=False) if "values" in unit_data else None,
                conversion_factor=unit_data.get("conversion_factor"),
                is_required=unit_data.get("is_required", False),
            )
            session.add(time_unit)
            unit_map[unit_data["name"]] = time_unit.id
            created_unit_count += 1

        # 创建默认季节配置
        if template.get("seasons", False):
            for season_data in DEFAULT_SEASONS:
                season_config = SeasonConfig(
                    id=generate_id(),
                    story_id=story_id,
                    season=season_data["season"],
                    order_index=season_data["order_index"],
                    weather=json.dumps(season_data["weather"], ensure_ascii=False),
                    festivals=json.dumps(season_data["festivals"], ensure_ascii=False),
                    descriptions=json.dumps(season_data["descriptions"], ensure_ascii=False),
                )
                session.add(season_config)
                created_season_count += 1

        session.commit()
        return {
            "success": True,
            "created_units": created_unit_count,
            "created_seasons": created_season_count,
        }

    except Exception as e:
        session.rollback()
        return {"success": False, "error": str(e)}
    finally:
        session.close()
