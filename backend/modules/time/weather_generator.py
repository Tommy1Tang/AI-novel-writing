"""
天气生成器

根据季节和故事类型生成适宜的天气描述：
- 基于 SeasonManager.SEASON_CONFIG 的默认天气列表
- 支持修仙（xianxia）主题的特殊天气
- 提供温度、适宜活动等场景信息
"""

import random
from modules.time.season_manager import SeasonManager


class WeatherGenerator:
    """天气生成器 — 根据季节和故事类型生成天气"""

    # 修仙主题天气映射（普通天气 → 修仙天气）
    XIANXIA_WEATHER_MAP = {
        "春": {
            "温暖": "灵雨绵绵",
            "多雨": "灵雨润物",
            "微风": "仙风拂面",
            "晴朗": "晴空万里，灵气氤氲",
            "阴沉": "云霭沉沉，灵雾弥漫",
            "细雨绵绵": "灵雨绵绵",
            "春风和煦": "仙风和煦",
        },
        "夏": {
            "炎热": "天火炙烤",
            "多雷雨": "天雷滚滚",
            "闷热": "灵雾蒸腾",
            "酷暑": "烈日灼魂",
            "晴朗": "碧空如洗，灵光普照",
            "雷阵雨": "天雷滚滚，雷火交织",
            "暴雨": "灵雨倾盆",
        },
        "秋": {
            "凉爽": "金风送爽，灵气澄澈",
            "干燥": "天干物燥，灵力凝滞",
            "多风": "罡风猎猎",
            "秋高气爽": "天高云淡，灵气充沛",
            "天高云淡": "苍穹如镜，灵韵悠长",
            "秋雨绵绵": "寒雨绵绵，灵雾缭绕",
            "霜降": "霜华凝结，灵气温养",
        },
        "冬": {
            "寒冷": "寒气刺骨，灵力冰封",
            "多雪": "灵雪纷飞",
            "干燥": "天寒地燥，灵力收敛",
            "严寒": "极寒冰封",
            "冰冻": "万物冰封，灵气凝结",
            "大雪纷飞": "灵雪漫天，银装素裹",
            "寒风刺骨": "朔风如刀，灵风凛冽",
        },
    }

    # 温度描述（季节 → 温度文本列表）
    TEMPERATURE_DESCRIPTIONS = {
        "春": ["微凉", "温暖宜人", "和煦", "乍暖还寒"],
        "夏": ["炎热", "酷热难耐", "闷热", "灼热"],
        "秋": ["凉爽", "清凉", "秋凉如水", "微寒"],
        "冬": ["寒冷", "严寒", "刺骨", "冰冷"],
    }

    # 适宜活动（季节 → 活动列表）
    SUITABLE_ACTIVITIES = {
        "春": ["踏青", "赏花", "郊游", "放风筝", "品茶", "吟诗作对"],
        "夏": ["避暑", "泛舟", "赏荷", "夜间纳凉", "品瓜", "林中打坐"],
        "秋": ["登高", "赏菊", "观枫", "望月", "狩猎", "采集果实"],
        "冬": ["围炉夜话", "赏雪", "煮酒", "读书", "闭关修炼", "滑雪"],
    }

    # 修仙主题额外活动
    XIANXIA_ACTIVITIES = {
        "春": ["采集灵草", "吸纳灵气", "祭炼法宝", "悟道参禅"],
        "夏": ["淬炼肉身", "引雷锻体", "丹炉炼药", "灵泉沐浴"],
        "秋": ["炼制丹药", "修炼神识", "汲取月华", "布阵练功"],
        "冬": ["闭关冲击瓶颈", "参悟功法", "炼制灵器", "冰窟淬体"],
    }

    # 修仙主题温度描述
    XIANXIA_TEMPERATURE_MAP = {
        "春": "灵气温和，适宜修炼",
        "夏": "烈日灼魂，灵力躁动",
        "秋": "金风送爽，神识清明",
        "冬": "寒气侵体，灵力凝滞",
    }

    @staticmethod
    def generate_weather(season: str, story_type: str = "normal") -> dict:
        """
        生成天气描述

        Args:
            season: 季节（春/夏/秋/冬）
            story_type: 故事类型（normal/xianxia）

        Returns:
            {
                "weather": str,           # 天气名称
                "description": str,       # 详细描写
                "temperature": str,       # 温度描述
                "suitable_activities": list[str],  # 适宜活动
            }
        """
        # 获取该季节的默认天气列表
        config = SeasonManager.get_default_config(season)
        weather_list = config.get("weather", ["晴朗"])
        descriptions = config.get("descriptions", [])

        # 随机选取基础天气
        base_weather = random.choice(weather_list)

        # 根据故事类型转换天气
        if story_type == "xianxia":
            weather, description = WeatherGenerator._generate_xianxia_weather(
                season, base_weather, descriptions
            )
        else:
            weather = base_weather
            description = random.choice(descriptions) if descriptions else f"{season}天的{base_weather}"

        # 温度描述
        if story_type == "xianxia":
            temperature = WeatherGenerator.XIANXIA_TEMPERATURE_MAP.get(season, "气温适宜")
        else:
            temp_list = WeatherGenerator.TEMPERATURE_DESCRIPTIONS.get(season, ["温度适中"])
            temperature = random.choice(temp_list)

        # 适宜活动
        activities = list(WeatherGenerator.SUITABLE_ACTIVITIES.get(season, []))
        if story_type == "xianxia":
            extra = WeatherGenerator.XIANXIA_ACTIVITIES.get(season, [])
            # 随机选取 1~2 个修仙活动混入
            extra_sample = random.sample(extra, min(random.randint(1, 2), len(extra)))
            activities.extend(extra_sample)
            # 去重
            activities = list(dict.fromkeys(activities))

        return {
            "weather": weather,
            "description": description,
            "temperature": temperature,
            "suitable_activities": activities,
        }

    @staticmethod
    def _generate_xianxia_weather(season: str, base_weather: str, descriptions: list) -> tuple:
        """生成修仙主题天气"""
        season_map = WeatherGenerator.XIANXIA_WEATHER_MAP.get(season, {})
        # 优先用映射，找不到则保留原天气
        weather = season_map.get(base_weather, base_weather)

        # 修仙主题专用描写
        xianxia_descriptions = {
            "春": [
                "天地间灵气氤氲，万物沐浴在灵雨之中，草木吐翠，生机盎然",
                "微风裹挟着淡淡的花香和灵气拂过，令人心旷神怡",
                "春雷乍响，天地灵气翻涌，正是修炼的好时节",
            ],
            "夏": [
                "天雷滚滚，电蛇狂舞，天地间充斥着狂暴的灵气",
                "烈阳高悬，灵雾蒸腾，大地如熔炉般炙热",
                "暴雨倾盆，灵雨如注，冲刷着天地间的浊气",
            ],
            "秋": [
                "秋风萧瑟，落叶纷飞，灵气在天地间缓缓流转",
                "天高云淡，灵气澄澈如洗，正是修士感悟天机之时",
                "霜华凝结于草叶之上，空气中弥漫着清冷的气息",
            ],
            "冬": [
                "大雪纷飞，天地间一片银白，万物蛰伏，灵气深藏于大地",
                "寒风如刀，裹挟着冰雪的凛冽之气，寻常人难以抵挡",
                "冰封千里，万物寂寥，唯有梅香与灵气在寒风中流动",
            ],
        }

        desc_list = xianxia_descriptions.get(season, descriptions)
        description = random.choice(desc_list) if desc_list else f"{season}天，{weather}"

        return weather, description
