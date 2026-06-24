"""
季节管理器

负责季节相关的计算逻辑：
- 根据月份推算季节
- 季节转换规则
- 默认季节配置（天气/节日/描写参考）
"""


class SeasonManager:
    """季节管理器 — 提供季节计算和配置查询"""

    # 月份→季节映射（1-3=春, 4-6=夏, 7-9=秋, 10-12=冬）
    MONTH_TO_SEASON = {
        1: "春", 2: "春", 3: "春",
        4: "夏", 5: "夏", 6: "夏",
        7: "秋", 8: "秋", 9: "秋",
        10: "冬", 11: "冬", 12: "冬",
    }

    SEASON_ORDER = ["春", "夏", "秋", "冬"]

    # 默认季节配置 — 天气/节日/描写参考
    SEASON_CONFIG = {
        "春": {
            "weather": ["温暖", "多雨", "微风", "晴朗", "阴沉", "细雨绵绵", "春风和煦"],
            "festivals": ["春节", "元宵", "清明", "春分", "龙抬头"],
            "descriptions": [
                "万物复苏，百花盛开", "春风拂面，柳絮飘飘",
                "细雨绵绵，春意盎然", "桃花灼灼，杏花微雨",
                "草长莺飞，春光明媚"
            ],
        },
        "夏": {
            "weather": ["炎热", "多雷雨", "闷热", "酷暑", "晴朗", "雷阵雨", "暴雨"],
            "festivals": ["端午", "夏至", "小暑", "大暑"],
            "descriptions": [
                "烈日炎炎，蝉鸣阵阵", "雷雨交加，酷暑难耐",
                "绿树成荫，荷花盛开", "骄阳似火，热浪滚滚",
                "蛙声一片，萤火点点"
            ],
        },
        "秋": {
            "weather": ["凉爽", "干燥", "多风", "秋高气爽", "天高云淡", "秋雨绵绵", "霜降"],
            "festivals": ["中秋", "重阳", "寒露", "霜降", "秋分"],
            "descriptions": [
                "秋高气爽，天高云淡", "金风送爽，丹桂飘香",
                "落叶纷飞，秋意渐浓", "层林尽染，万山红遍",
                "硕果累累，丰收在望", "枫叶如火，菊花盛开"
            ],
        },
        "冬": {
            "weather": ["寒冷", "多雪", "干燥", "严寒", "冰冻", "大雪纷飞", "寒风刺骨"],
            "festivals": ["冬至", "除夕", "腊八", "小寒", "大寒"],
            "descriptions": [
                "银装素裹，寒风刺骨", "白雪皑皑，冰天雪地",
                "天寒地冻，万物蛰伏", "千里冰封，万里雪飘",
                "梅花傲雪，暗香浮动", "围炉夜话，温暖如春"
            ],
        },
    }

    @staticmethod
    def get_season_from_month(month: int) -> str:
        """根据月份获取季节（1-3=春, 4-6=夏, 7-9=秋, 10-12=冬）"""
        return SeasonManager.MONTH_TO_SEASON.get(month, "春")

    @staticmethod
    def get_next_season(season: str) -> str:
        """获取下一个季节"""
        idx = SeasonManager.SEASON_ORDER.index(season) if season in SeasonManager.SEASON_ORDER else 0
        return SeasonManager.SEASON_ORDER[(idx + 1) % 4]

    @staticmethod
    def get_previous_season(season: str) -> str:
        """获取上一个季节"""
        idx = SeasonManager.SEASON_ORDER.index(season) if season in SeasonManager.SEASON_ORDER else 0
        return SeasonManager.SEASON_ORDER[(idx - 1) % 4]

    @staticmethod
    def is_cross_season(start_month: int, end_month: int) -> bool:
        """判断两个月份之间是否跨越季节"""
        return SeasonManager.get_season_from_month(start_month) != SeasonManager.get_season_from_month(end_month)

    @staticmethod
    def get_default_config(season: str) -> dict:
        """获取季节的默认配置（天气/节日/描写）"""
        return SeasonManager.SEASON_CONFIG.get(season, SeasonManager.SEASON_CONFIG["春"])
