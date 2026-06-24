"""
节日管理器

管理故事中的传统节日信息：
- 节日与季节、日期的对应关系
- 按季节查询节日
- 按具体日期查询当前节日
"""

from typing import Optional, List


class FestivalManager:
    """节日管理器 — 提供节日查询功能"""

    # 节日定义：名称 → { season, month, day, description, customs }
    FESTIVALS = {
        "春节": {
            "season": "春",
            "month": 1,
            "day": 1,
            "description": "岁首之日，万象更新，家家户户张灯结彩，辞旧迎新",
            "customs": ["贴春联", "放鞭炮", "守岁", "拜年", "吃年夜饭", "发红包"],
        },
        "元宵": {
            "season": "春",
            "month": 1,
            "day": 15,
            "description": "上元佳节，花灯如昼，游人如织，赏灯猜谜",
            "customs": ["赏花灯", "猜灯谜", "吃元宵", "舞龙灯"],
        },
        "清明": {
            "season": "春",
            "month": 3,
            "day": 5,
            "description": "清明时节雨纷纷，扫墓祭祖，踏青郊游",
            "customs": ["扫墓祭祖", "踏青", "插柳", "放风筝"],
        },
        "端午": {
            "season": "夏",
            "month": 5,
            "day": 5,
            "description": "端阳佳节，龙舟竞渡，粽叶飘香，驱邪避瘟",
            "customs": ["赛龙舟", "吃粽子", "挂艾草", "饮雄黄酒", "佩香囊"],
        },
        "中秋": {
            "season": "秋",
            "month": 8,
            "day": 15,
            "description": "中秋月圆，阖家团圆，赏月吃饼，桂香满园",
            "customs": ["赏月", "吃月饼", "赏桂花", "饮桂花酒", "团圆宴"],
        },
        "重阳": {
            "season": "秋",
            "month": 9,
            "day": 9,
            "description": "重阳佳节，登高望远，遍插茱萸，敬老祈福",
            "customs": ["登高", "赏菊", "插茱萸", "饮菊花酒", "吃重阳糕"],
        },
        "冬至": {
            "season": "冬",
            "month": 12,
            "day": 22,
            "description": "冬至大如年，阴极阳生，数九寒天，围炉取暖",
            "customs": ["吃饺子", "吃汤圆", "数九", "祭祖"],
        },
        "除夕": {
            "season": "冬",
            "month": 12,
            "day": 30,
            "description": "一年之末，辞旧迎新，阖家团聚，守岁待春",
            "customs": ["贴年红", "吃团圆饭", "守岁", "放爆竹", "祭祖"],
        },
    }

    @staticmethod
    def get_festivals_for_season(season: str) -> list:
        """
        获取指定季节的所有节日

        Args:
            season: 季节名称（春/夏/秋/冬）

        Returns:
            list[dict]: 每个元素包含 name/season/month/day/description/customs
        """
        result = []
        for name, info in FestivalManager.FESTIVALS.items():
            if info["season"] == season:
                result.append({
                    "name": name,
                    **info,
                })
        # 按月份和日期排序
        result.sort(key=lambda x: (x["month"], x["day"]))
        return result

    @staticmethod
    def get_current_festival(month: int, day: int) -> Optional[dict]:
        """
        获取当前日期对应的节日

        Args:
            month: 月份（1-12）
            day: 日期（1-31）

        Returns:
            如果该日期是某个节日，返回节日信息 dict（含 name/season/month/day/description/customs）
            否则返回 None
        """
        for name, info in FestivalManager.FESTIVALS.items():
            if info["month"] == month and info["day"] == day:
                return {
                    "name": name,
                    **info,
                }
        return None

    @staticmethod
    def get_all_festivals() -> list:
        """
        获取所有节日列表（按日期顺序）

        Returns:
            list[dict]: 按月份和日期排序的完整节日列表
        """
        result = []
        for name, info in FestivalManager.FESTIVALS.items():
            result.append({
                "name": name,
                **info,
            })
        result.sort(key=lambda x: (x["month"], x["day"]))
        return result

    @staticmethod
    def get_next_festival(month: int, day: int) -> Optional[dict]:
        """
        获取给定日期之后的下一个节日

        Args:
            month: 当前月份（1-12）
            day: 当前日期（1-31）

        Returns:
            下一个节日信息，如果年内已无节日则返回 None
        """
        all_festivals = FestivalManager.get_all_festivals()
        for fest in all_festivals:
            if fest["month"] > month or (fest["month"] == month and fest["day"] >= day):
                return fest
        return None

    @staticmethod
    def get_season_by_festival(festival_name: str) -> Optional[str]:
        """
        获取指定节日所在的季节

        Args:
            festival_name: 节日名称（如"春节"）

        Returns:
            季节名称（春/夏/秋/冬），如果节日不存在则返回 None
        """
        info = FestivalManager.FESTIVALS.get(festival_name)
        return info["season"] if info else None
