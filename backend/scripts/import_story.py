"""
少年阿哲的征服之路 - 故事数据导入脚本

从 .md 文件和 JSON 中解析故事数据，导入到 AI 故事编写引擎数据库。
用法: python scripts/import_story.py
"""

import os
import sys
import json
import re
import uuid
from typing import Dict, List, Optional, Any, Tuple

# ── 添加后端路径 ──────────────────────────────────────────────────
BACKEND_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if BACKEND_DIR not in sys.path:
    sys.path.insert(0, BACKEND_DIR)

os.chdir(BACKEND_DIR)

# ── 导入后端模型和工具 ────────────────────────────────────────────
from modules.common.models import (
    Story, Character, Location, Item, FeatureDefinition, EntityFeature,
    CharacterRelationship, WritingRule, Foreshadow, Quest, Event,
    NPCSchedule, StoryCalendar, TimeUnit, SeasonConfig,
    FeatureGroupFeature, LocationConnection
)
from modules.common.database import get_session, init_story_db, Base
from modules.common.utils import generate_id
from modules.story.repository import StoryRepository
from config import settings

# ── 路径配置 ──────────────────────────────────────────────────────
STORY_DATA_DIR = r"D:\迅雷下载\故事\故事\少年阿哲的征服之路"
CHARACTERS_DIR = os.path.join(STORY_DATA_DIR, "角色")
SCENES_DIR = os.path.join(STORY_DATA_DIR, "场景")
DATA_DIR = os.path.join(STORY_DATA_DIR, "数据")
JSON_PATH = os.path.join(STORY_DATA_DIR, "少年阿哲的征服之路_导入.json")
TIME_TABLE_PATH = os.path.join(DATA_DIR, "时间维度总表.md")
FAMILY_TABLE_PATH = os.path.join(DATA_DIR, "家庭关系总表.md")

STORY_NAME = "少年阿哲的征服之路"
STORY_DESC = (
    "十二岁少年阿哲从杏花新村六楼502室开始，通过收集每个女人的把柄和"
    "远超成年男人的巨根逐步征服小区、学校、花街、医院、超市、广场——"
    "最终在冬三月深夜完成家族闭环。半年，从废物到皇帝。"
)


# ── 工具函数 ──────────────────────────────────────────────────────

def print_step(msg: str):
    """打印带格式的步骤信息"""
    print(f"\n{'='*60}")
    print(f"  [STEP] {msg}")
    print(f"{'='*60}")


def print_progress(msg: str):
    """打印进度信息"""
    print(f"  [OK] {msg}")


def print_warning(msg: str):
    """打印警告信息"""
    print(f"  [WARN] {msg}")


def parse_md_bullets(text: str, section_title: str) -> Dict[str, str]:
    """
    从 Markdown 文本的指定标题下提取键值对。
    匹配格式: - **键**：值  或  - **键**: 值
    返回: {键: 值}
    """
    result = {}
    # 找到章节内容
    pattern = rf"##\s*{re.escape(section_title)}\s*\n(.*?)(?:\n##\s|\Z)"
    match = re.search(pattern, text, re.DOTALL)
    if not match:
        return result
    section_text = match.group(1)
    # 匹配 - **键**：值 或 - **键**: 值
    for line in section_text.split('\n'):
        m = re.match(r'-\s*\*\*(.+?)\*\*\s*[：:]\s*(.*)', line.strip())
        if m:
            key = m.group(1).strip()
            value = m.group(2).strip()
            result[key] = value
    return result


def parse_md_table(text: str, section_title: str) -> List[Dict[str, str]]:
    """
    从 Markdown 文本的指定标题下解析表格。
    返回: [{列名: 值, ...}]
    """
    pattern = rf"##\s*{re.escape(section_title)}\s*\n(.*?)(?:\n##\s|\Z)"
    match = re.search(pattern, text, re.DOTALL)
    if not match:
        return []
    section_text = match.group(1)
    return parse_table(section_text)


def parse_table(text: str) -> List[Dict[str, str]]:
    """解析 Markdown 表格文本"""
    lines = text.strip().split('\n')
    rows = []
    headers = []
    in_table = False
    for line in lines:
        if line.startswith('|'):
            cells = [c.strip() for c in line.split('|')[1:-1]]
            if not headers:
                headers = cells
                in_table = True
            elif line.replace('|', '').replace('-', '').replace(':', '').strip() == '':
                continue
            elif in_table and len(cells) == len(headers):
                rows.append(dict(zip(headers, cells)))
        else:
            in_table = False
    return rows


def safe_read_md(filepath: str) -> Optional[str]:
    """安全读取 .md 文件，返回文本或 None"""
    if not os.path.exists(filepath):
        print_warning(f"文件不存在: {filepath}")
        return None
    try:
        with open(filepath, 'r', encoding='utf-8') as f:
            return f.read()
    except Exception as e:
        print_warning(f"读取失败 {filepath}: {e}")
        return None


def normalize_feature_value(value: str) -> Any:
    """规范化特征值：尝试转数字，否则返回字符串"""
    v = value.strip()
    # 尝试转整数
    try:
        return int(v.replace('岁', '').replace('cm', '').replace('斤', '').replace('kg', ''))
    except ValueError:
        pass
    # 尝试转浮点
    try:
        return float(v.replace('cm', '').replace('斤', '').replace('kg', ''))
    except ValueError:
        pass
    # 去掉多余空白
    return v


# ── 特征定义 (按任务书要求) ──────────────────────────────────────

FEATURE_DEFINITIONS = [
    # Group 1: 基本信息
    {"name": "基本信息", "definition_type": "group", "parent_id": None, "applies_to": ["character"], "sort_order": 1},
    {"name": "年龄", "definition_type": "feature", "parent_id": "group_basic", "applies_to": ["character"], "data_type": "text", "sort_order": 1},
    {"name": "性别", "definition_type": "feature", "parent_id": "group_basic", "applies_to": ["character"], "data_type": "text", "sort_order": 2},
    {"name": "身份", "definition_type": "feature", "parent_id": "group_basic", "applies_to": ["character"], "data_type": "text", "sort_order": 3},
    {"name": "身高", "definition_type": "feature", "parent_id": "group_basic", "applies_to": ["character"], "data_type": "text", "sort_order": 4},
    {"name": "体重", "definition_type": "feature", "parent_id": "group_basic", "applies_to": ["character"], "data_type": "text", "sort_order": 5},
    {"name": "体型", "definition_type": "feature", "parent_id": "group_basic", "applies_to": ["character"], "data_type": "text", "sort_order": 6},
    {"name": "皮肤", "definition_type": "feature", "parent_id": "group_basic", "applies_to": ["character"], "data_type": "text", "sort_order": 7},
    {"name": "婚姻状况", "definition_type": "feature", "parent_id": "group_basic", "applies_to": ["character"], "data_type": "text", "sort_order": 8},
    {"name": "外貌", "definition_type": "feature", "parent_id": "group_basic", "applies_to": ["character"], "data_type": "text", "sort_order": 9},
    {"name": "三围", "definition_type": "feature", "parent_id": "group_basic", "applies_to": ["character"], "data_type": "text", "sort_order": 10},

    # Group 2: 身体数据
    {"name": "身体数据", "definition_type": "group", "parent_id": None, "applies_to": ["character"], "sort_order": 2},
    {"name": "罩杯", "definition_type": "feature", "parent_id": "group_body", "applies_to": ["character"], "data_type": "text", "sort_order": 1},
    {"name": "胸围", "definition_type": "feature", "parent_id": "group_body", "applies_to": ["character"], "data_type": "text", "sort_order": 2},
    {"name": "腰围", "definition_type": "feature", "parent_id": "group_body", "applies_to": ["character"], "data_type": "text", "sort_order": 3},
    {"name": "臀围", "definition_type": "feature", "parent_id": "group_body", "applies_to": ["character"], "data_type": "text", "sort_order": 4},

    # Group 3: 特殊部位颜色
    {"name": "特殊部位颜色", "definition_type": "group", "parent_id": None, "applies_to": ["character"], "sort_order": 3},
    {"name": "乳头", "definition_type": "feature", "parent_id": "group_color", "applies_to": ["character"], "data_type": "text", "sort_order": 1},
    {"name": "阴唇", "definition_type": "feature", "parent_id": "group_color", "applies_to": ["character"], "data_type": "text", "sort_order": 2},
    {"name": "阴蒂", "definition_type": "feature", "parent_id": "group_color", "applies_to": ["character"], "data_type": "text", "sort_order": 3},
    {"name": "肛门", "definition_type": "feature", "parent_id": "group_color", "applies_to": ["character"], "data_type": "text", "sort_order": 4},
    {"name": "腋窝", "definition_type": "feature", "parent_id": "group_color", "applies_to": ["character"], "data_type": "text", "sort_order": 5},
    {"name": "阴毛", "definition_type": "feature", "parent_id": "group_color", "applies_to": ["character"], "data_type": "text", "sort_order": 6},

    # Group 4: 体味地图
    {"name": "体味地图", "definition_type": "group", "parent_id": None, "applies_to": ["character"], "sort_order": 4},
    {"name": "头发", "definition_type": "feature", "parent_id": "group_scent", "applies_to": ["character"], "data_type": "text", "sort_order": 1},
    {"name": "腋窝(味)", "definition_type": "feature", "parent_id": "group_scent", "applies_to": ["character"], "data_type": "text", "sort_order": 2},
    {"name": "阴部", "definition_type": "feature", "parent_id": "group_scent", "applies_to": ["character"], "data_type": "text", "sort_order": 3},
    {"name": "脚部", "definition_type": "feature", "parent_id": "group_scent", "applies_to": ["character"], "data_type": "text", "sort_order": 4},
    {"name": "口腔", "definition_type": "feature", "parent_id": "group_scent", "applies_to": ["character"], "data_type": "text", "sort_order": 5},
    {"name": "肛周", "definition_type": "feature", "parent_id": "group_scent", "applies_to": ["character"], "data_type": "text", "sort_order": 6},
    {"name": "全身", "definition_type": "feature", "parent_id": "group_scent", "applies_to": ["character"], "data_type": "text", "sort_order": 7},

    # Group 5: 核心人设
    {"name": "核心人设", "definition_type": "group", "parent_id": None, "applies_to": ["character"], "sort_order": 5},
    {"name": "性格", "definition_type": "feature", "parent_id": "group_persona", "applies_to": ["character"], "data_type": "text", "sort_order": 1},
    {"name": "癖好", "definition_type": "feature", "parent_id": "group_persona", "applies_to": ["character"], "data_type": "text", "sort_order": 2},
    {"name": "禁忌", "definition_type": "feature", "parent_id": "group_persona", "applies_to": ["character"], "data_type": "text", "sort_order": 3},
    {"name": "背景故事", "definition_type": "feature", "parent_id": "group_persona", "applies_to": ["character"], "data_type": "text", "sort_order": 4},
    {"name": "说话风格", "definition_type": "feature", "parent_id": "group_persona", "applies_to": ["character"], "data_type": "text", "sort_order": 5},
    {"name": "人格标签", "definition_type": "feature", "parent_id": "group_persona", "applies_to": ["character"], "data_type": "text", "sort_order": 6},
    {"name": "外观描述", "definition_type": "feature", "parent_id": "group_persona", "applies_to": ["character"], "data_type": "text", "sort_order": 7},

    # Group 6: 攻略信息
    {"name": "攻略信息", "definition_type": "group", "parent_id": None, "applies_to": ["character"], "sort_order": 6},
    {"name": "攻略阶段", "definition_type": "feature", "parent_id": "group_quest", "applies_to": ["character"], "data_type": "text", "sort_order": 1},
    {"name": "好感度", "definition_type": "feature", "parent_id": "group_quest", "applies_to": ["character"], "data_type": "number", "sort_order": 2},
    {"name": "解锁状态", "definition_type": "feature", "parent_id": "group_quest", "applies_to": ["character"], "data_type": "text", "sort_order": 3},
    {"name": "弱点", "definition_type": "feature", "parent_id": "group_quest", "applies_to": ["character"], "data_type": "text", "sort_order": 4},
    {"name": "恋物关联物", "definition_type": "feature", "parent_id": "group_quest", "applies_to": ["character"], "data_type": "text", "sort_order": 5},
    {"name": "首次出场天", "definition_type": "feature", "parent_id": "group_quest", "applies_to": ["character"], "data_type": "number", "sort_order": 6},
]

# 组ID映射
GROUP_IDS = {
    "group_basic": "基本信息",
    "group_body": "身体数据",
    "group_color": "特殊部位颜色",
    "group_scent": "体味地图",
    "group_persona": "核心人设",
    "group_quest": "攻略信息",
}

# 特征名称到组parent_id的映射
FEATURE_GROUP_MAP = {}
for fd in FEATURE_DEFINITIONS:
    if fd["definition_type"] == "feature":
        FEATURE_GROUP_MAP[fd["name"]] = fd["parent_id"]

# 组的名称到其预定义 parent_id 的映射
# 在脚本中我们直接用 group_xxx 作为 ID 前缀


# ── 主导入类 ──────────────────────────────────────────────────────

class StoryImporter:
    """故事数据导入器"""

    def __init__(self):
        self.story_id = None
        self.session = None
        # ID 映射表
        self.feature_def_ids: Dict[str, str] = {}       # 特征名 → FeatureDefinition.id
        self.group_def_ids: Dict[str, str] = {}          # 组名 → FeatureDefinition.id
        self.character_ids: Dict[str, str] = {}          # 角色名 → Character.id
        self.location_ids: Dict[str, str] = {}           # 场景名 → Location.id
        self.item_ids: Dict[str, str] = {}               # 物品名 → Item.id

    def run(self):
        """主流程"""
        try:
            self._step_create_story()
            self._step_create_feature_definitions()
            self._step_import_characters()
            self.session.commit()
            self._step_import_locations()
            self.session.commit()
            self._step_import_npc_schedules()
            self.session.commit()
            self._step_import_relationships()
            self.session.commit()
            self._step_import_writing_rules()
            self.session.commit()
            self._step_import_inventory()
            self.session.commit()
            self._step_import_events()
            self.session.commit()
            self._step_import_quests()
            self.session.commit()
            self._step_import_foreshadows()
            self.session.commit()
            self._step_configure_time_system()
            self.session.commit()
            self._step_set_special_periods()
            self.session.commit()
            print_step("全部导入完成！")
        except Exception as e:
            print(f"\n[ERROR] 导入失败: {e}")
            import traceback
            traceback.print_exc()
            if self.session:
                self.session.rollback()
            raise
        finally:
            if self.session:
                self.session.close()

    # ── 第1步：创建故事 ──────────────────────────────────────────

    def _step_create_story(self):
        print_step("第1步：创建故事")
        # 临时关闭 DEBUG SQL 日志
        import logging
        logging.getLogger('sqlalchemy.engine').setLevel(logging.WARNING)
        repo = StoryRepository()
        story = repo.create(name=STORY_NAME, description=STORY_DESC)
        self.story_id = story.id
        print_progress(f"故事已创建: ID={story.id}, 名称={STORY_NAME}")

        # 打开故事数据库会话
        self.session = get_session(self.story_id)
        print_progress("故事数据库会话已打开")

    # ── 第2步：创建特征定义 ──────────────────────────────────────

    def _step_create_feature_definitions(self):
        print_step("第2步：创建特征定义 (6个组, 40+个特征)")

        # 先创建组
        group_map = {}
        for fd in FEATURE_DEFINITIONS:
            if fd["definition_type"] == "group":
                def_id = generate_id()
                group_map[fd["name"]] = def_id
                feature_def = FeatureDefinition(
                    id=def_id,
                    story_id=self.story_id,
                    definition_type="group",
                    parent_id=None,
                    name=fd["name"],
                    description=None,
                    applies_to=json.dumps(fd.get("applies_to", ["character"]), ensure_ascii=False),
                    data_type=None,
                    config=None,
                    sort_order=fd.get("sort_order", 0),
                )
                self.session.add(feature_def)
                self.group_def_ids[fd["name"]] = def_id
                print_progress(f"  组: {fd['name']}")

        self.session.flush()

        # 再创建特征
        for fd in FEATURE_DEFINITIONS:
            if fd["definition_type"] == "feature":
                def_id = generate_id()
                parent_name_key = fd["parent_id"]  # e.g. "group_basic"
                parent_id = None
                if parent_name_key and parent_name_key in GROUP_IDS:
                    parent_name = GROUP_IDS[parent_name_key]
                    parent_id = self.group_def_ids.get(parent_name)
                feature_def = FeatureDefinition(
                    id=def_id,
                    story_id=self.story_id,
                    definition_type="feature",
                    parent_id=parent_id,
                    name=fd["name"],
                    description=None,
                    applies_to=json.dumps(fd.get("applies_to", ["character"]), ensure_ascii=False),
                    data_type=fd.get("data_type", "text"),
                    config=None,
                    sort_order=fd.get("sort_order", 0),
                )
                self.session.add(feature_def)
                self.feature_def_ids[fd["name"]] = def_id

                # 创建组-特征关联
                if parent_id:
                    assoc = FeatureGroupFeature(
                        id=generate_id(),
                        story_id=self.story_id,
                        group_id=parent_id,
                        feature_id=def_id,
                        sort_order=fd.get("sort_order", 0),
                    )
                    self.session.add(assoc)

        self.session.flush()
        print_progress(f"共创建 {len(self.group_def_ids)} 个特征组 + {len(self.feature_def_ids)} 个特征定义")

    def _set_entity_feature(self, entity_id: str, entity_type: str,
                            feature_name: str, value: Any):
        """设置实体特征值"""
        feat_id = self.feature_def_ids.get(feature_name)
        if not feat_id:
            print_warning(f"  特征定义不存在: {feature_name}")
            return

        # 转换值为 JSON 字符串
        if isinstance(value, (dict, list)):
            json_value = json.dumps(value, ensure_ascii=False)
        elif isinstance(value, bool):
            json_value = json.dumps(value)
        elif isinstance(value, (int, float)):
            json_value = json.dumps(value)
        elif value is None:
            json_value = json.dumps("")
        else:
            json_value = json.dumps(str(value), ensure_ascii=False)

        try:
            ef = EntityFeature(
                id=generate_id(),
                story_id=self.story_id,
                entity_type=entity_type,
                entity_id=entity_id,
                feature_path=feat_id,
                feature_value=json_value,
            )
            self.session.add(ef)
        except Exception as e:
            print_warning(f"  设置特征失败 {feature_name}={value}: {e}")

    # ── 第3步：导入角色 ──────────────────────────────────────────

    def _step_import_characters(self):
        print_step("第3步：导入角色")

        # 读取 JSON
        json_data = self._load_json()
        json_chars = json_data.get("characters", [])
        json_features = json_data.get("features", {})

        # 收集所有 .md 文件
        md_files = {}
        if os.path.isdir(CHARACTERS_DIR):
            for fname in os.listdir(CHARACTERS_DIR):
                if fname.endswith('.md'):
                    name = fname[:-3]
                    filepath = os.path.join(CHARACTERS_DIR, fname)
                    content = safe_read_md(filepath)
                    if content:
                        md_files[name] = content

        print_progress(f"JSON 角色: {len(json_chars)} 个, .md 文件: {len(md_files)} 个")

        # 导入每个角色
        imported_count = 0
        for jc in json_chars:
            char_name = jc.get("name", "")
            if not char_name:
                continue

            try:
                # 创建 Character 记录
                is_player = jc.get("is_player", False)
                char_type = "protagonist" if is_player else "npc"
                system_prompt = jc.get("system_prompt", "")
                appearance = jc.get("appearance", "")
                background = jc.get("background_story", "")
                traits = jc.get("traits", "")
                speaking_style = jc.get("speaking_style", "")
                personality_tags = jc.get("personality_tags", [])
                first_appearance_day = jc.get("first_appearance_day", 1)

                char_id = generate_id()
                character = Character(
                    id=char_id,
                    story_id=self.story_id,
                    name=char_name,
                    type=char_type,
                    description=appearance,
                    system_prompt=system_prompt or None,
                    status="active",
                )
                self.session.add(character)
                self.character_ids[char_name] = char_id

                # 从 JSON 设置特征值 (feature_groups 格式)
                self._set_entity_feature(char_id, "character", "年龄", "")
                self._set_entity_feature(char_id, "character", "性别", "")
                self._set_entity_feature(char_id, "character", "身份", jc.get("display_name", ""))
                self._set_entity_feature(char_id, "character", "体型", "")
                self._set_entity_feature(char_id, "character", "皮肤", "")
                self._set_entity_feature(char_id, "character", "婚姻状况", "")
                self._set_entity_feature(char_id, "character", "外貌", appearance)
                self._set_entity_feature(char_id, "character", "三围", "")
                self._set_entity_feature(char_id, "character", "背景故事", background)
                self._set_entity_feature(char_id, "character", "性格", traits)
                self._set_entity_feature(char_id, "character", "说话风格", speaking_style)
                self._set_entity_feature(char_id, "character", "人格标签",
                                         ", ".join(personality_tags) if personality_tags else "")
                self._set_entity_feature(char_id, "character", "外观描述", appearance)
                self._set_entity_feature(char_id, "character", "首次出场天", first_appearance_day)

                # 从 JSON features 设置特征值
                char_feats = json_features.get(char_name, {})
                if char_feats:
                    for feat_name, feat_value in char_feats.items():
                        # 映射到我们的特征定义
                        mapped_name = self._map_feature_name(feat_name)
                        if mapped_name:
                            self._set_entity_feature(char_id, "character", mapped_name, feat_value)

                # 从 .md 文件补充特征值
                md_content = md_files.get(char_name)
                if md_content:
                    self._parse_character_md(char_id, char_name, md_content)

                imported_count += 1
                if imported_count % 10 == 0:
                    self.session.flush()
                    print_progress(f"  已导入 {imported_count} 个角色...")

            except Exception as e:
                print_warning(f"  导入角色失败 [{char_name}]: {e}")
                import traceback
                traceback.print_exc()

        self.session.flush()
        print_progress(f"角色导入完成: {imported_count} 个")

    def _map_feature_name(self, name: str) -> Optional[str]:
        """将 JSON/源特征名映射到标准特征定义名称"""
        mapping = {
            "年龄": "年龄",
            "性别": "性别",
            "身份": "身份",
            "体型": "体型",
            "三围": "三围",
            "皮肤": "皮肤",
            "婚姻状况": "婚姻状况",
            "身高": "身高",
            "体重": "体重",
            "罩杯": "罩杯",
            "胸围": "胸围",
            "腰围": "腰围",
            "臀围": "臀围",
            "外貌": "外貌",
            "外观": "外观描述",
            "性格": "性格",
            "癖好": "癖好",
            "禁忌": "禁忌",
            "背景": "背景故事",
            "背景故事": "背景故事",
            "说话风格": "说话风格",
            "人格标签": "人格标签",
            "外观描述": "外观描述",
            "首次出场天": "首次出场天",
            "攻略阶段": "攻略阶段",
            "好感度": "好感度",
            "解锁状态": "解锁状态",
            "弱点": "弱点",
            "恋物关联物": "恋物关联物",
        }
        return mapping.get(name)

    def _parse_character_md(self, char_id: str, char_name: str, content: str):
        """从 .md 文件解析并设置特征值"""
        # 基本信息
        basics = parse_md_bullets(content, "基本信息")
        for key, value in basics.items():
            mapped = self._map_feature_name(key)
            if mapped:
                self._set_entity_feature(char_id, "character", mapped, value)
            else:
                # 存储到特征值
                self._set_entity_feature(char_id, "character", key, value)

        # 特殊部位颜色
        colors = parse_md_bullets(content, "特殊部位颜色")
        for key, value in colors.items():
            mapped = self._map_feature_name(key)
            if mapped:
                self._set_entity_feature(char_id, "character", mapped, value)

        # 体味地图（表格）
        scents = parse_md_table(content, "体味地图")
        for row in scents:
            part = row.get("部位", "").strip()
            odor = row.get("气味", "").strip()
            if part and odor:
                scent_mapping = {
                    "头发": "头发",
                    "腋窝": "腋窝(味)",
                    "阴部": "阴部",
                    "脚部": "脚部",
                    "口腔": "口腔",
                    "肛周": "肛周",
                    "全身": "全身",
                }
                mapped = scent_mapping.get(part)
                if mapped:
                    self._set_entity_feature(char_id, "character", mapped, odor)

        # 性格段落 (从 ## 性格 标题)
        pattern = r"##\s*性格\s*\n(.*?)(?:\n##\s|\Z)"
        match = re.search(pattern, content, re.DOTALL)
        if match:
            personality_text = match.group(1).strip()
            if personality_text:
                self._set_entity_feature(char_id, "character", "性格", personality_text)

        # 恋物关联物
        fetish_items = parse_md_bullets(content, "恋物关联物")
        if fetish_items:
            # 或者提取 - 开头的列表项
            fetish_list = []
            pattern_fetish = r"##\s*恋物关联物\s*\n(.*?)(?:\n##\s|\Z)"
            m = re.search(pattern_fetish, content, re.DOTALL)
            if m:
                fetish_section = m.group(1)
                for line in fetish_section.split('\n'):
                    line = line.strip()
                    if line.startswith('- '):
                        fetish_list.append(line[2:])
            if fetish_list:
                self._set_entity_feature(char_id, "character", "恋物关联物",
                                         "\n".join(fetish_list))

        # 解锁层级（表格）
        unlock_rows = parse_md_table(content, "解锁状态")
        if unlock_rows:
            unlock_info = []
            for row in unlock_rows:
                level = row.get("层级", "")
                status = row.get("状态", "")
                condition = row.get("解锁条件", "")
                unlock_info.append(f"{level}: {status} — {condition}")
            self._set_entity_feature(char_id, "character", "解锁状态",
                                     "\n".join(unlock_info))

        # 把柄/弱点
        weakness_section = re.search(r"##\s*把柄.*?\n(.*?)(?:\n##\s|\Z)", content, re.DOTALL)
        if weakness_section:
            weaknesses = []
            for line in weakness_section.group(1).split('\n'):
                line = line.strip()
                if line.startswith('- '):
                    weaknesses.append(line[2:])
            if weaknesses:
                self._set_entity_feature(char_id, "character", "弱点",
                                         "\n".join(weaknesses))

    # ── 第4步：导入场景 ──────────────────────────────────────────

    def _step_import_locations(self):
        print_step("第4步：导入场景")

        json_data = self._load_json()
        json_scenes = json_data.get("scenes", [])

        # 收集 .md 场景文件
        scene_md_contents = {}
        if os.path.isdir(SCENES_DIR):
            for fname in os.listdir(SCENES_DIR):
                if fname.endswith('.md'):
                    filepath = os.path.join(SCENES_DIR, fname)
                    content = safe_read_md(filepath)
                    if content:
                        # 去掉 .md 后缀作为场景名
                        scene_name = fname[:-3]
                        scene_md_contents[scene_name] = content

        print_progress(f"JSON 场景: {len(json_scenes)} 个")
        print_progress(f".md 场景文件: {len(scene_md_contents)} 个")

        # 先创建顶级父场景
        parent_scenes = set()
        for s in json_scenes:
            ps = s.get("parent_scene_name")
            if ps:
                parent_scenes.add(ps)

        for ps_name in parent_scenes:
            if ps_name not in self.location_ids:
                loc_id = generate_id()
                location = Location(
                    id=loc_id,
                    story_id=self.story_id,
                    name=ps_name,
                    parent_id=None,
                    description=ps_name,
                    type="area",
                    is_unlocked=True,
                )
                self.session.add(location)
                self.location_ids[ps_name] = loc_id
                print_progress(f"  父场景: {ps_name}")

        self.session.flush()

        # 导入子场景
        imported_count = 0
        for s in json_scenes:
            scene_name = s.get("name", "")
            if not scene_name:
                continue

            try:
                parent_name = s.get("parent_scene_name")
                parent_id = self.location_ids.get(parent_name) if parent_name else None
                scene_type = s.get("scene_type", "room")
                desc = s.get("description", "")
                unlock_day = s.get("unlock_day", 1)
                open_periods = s.get("open_periods", [])

                # 确定是否初始解锁
                is_unlocked = unlock_day <= 1

                # 构建解锁条件描述
                unlock_condition = None
                if not is_unlocked:
                    unlock_condition = f"第{unlock_day}天后解锁"

                loc_id = generate_id()
                location = Location(
                    id=loc_id,
                    story_id=self.story_id,
                    name=scene_name,
                    parent_id=parent_id,
                    description=desc[:500] if desc else "",
                    type=scene_type,
                    open_periods=json.dumps(open_periods, ensure_ascii=False) if open_periods else None,
                    unlock_condition=unlock_condition,
                    is_unlocked=is_unlocked,
                )
                self.session.add(location)
                self.location_ids[scene_name] = loc_id
                imported_count += 1

            except Exception as e:
                print_warning(f"  导入场景失败 [{scene_name}]: {e}")

        self.session.flush()
        print_progress(f"场景导入完成: {imported_count} 个 (含 {len(parent_scenes)} 个父场景)")

    # ── 第5步：导入 NPC 日程 ─────────────────────────────────────

    def _step_import_npc_schedules(self):
        print_step("第5步：导入 NPC 日程")

        content = safe_read_md(TIME_TABLE_PATH)
        if not content:
            print_warning("时间维度总表.md 未找到，跳过 NPC 日程导入")
            return

        # 解析"三、角色出场时间表"部分的表格
        # 找到各个线(家族线/学校线/小区线等)的表格
        lines_pattern = r"###\s*(.+?)\s*\n(.*?)(?=\n###\s|\Z)"
        sections = re.findall(lines_pattern, content, re.DOTALL)

        periods_order = ["早上", "中午", "下午", "晚上", "深夜"]
        imported_count = 0

        for section_title, section_text in sections:
            # 跳过非角色时间段落的标题
            if "线" not in section_title and "出场" not in section_title and "角色" not in section_title:
                continue

            # 解析表格
            rows = parse_table(section_text)
            for row in rows:
                # 角色名在 "角色" 列或第一个非时段列
                char_name = None
                if "角色" in row:
                    char_name = row["角色"].strip()
                else:
                    # 找到第一个不是时段名的列
                    first_key = list(row.keys())[0]
                    if first_key not in periods_order:
                        char_name = row[first_key].strip()

                if not char_name or char_name in ["角色"]:
                    continue

                # 清理角色名（去掉括号内容、数字等）
                char_name_clean = char_name
                # 去掉星级标记等
                char_name_clean = re.sub(r'^\*+\s*', '', char_name_clean)
                # 如果包含多个角色名，用/分隔
                if '/' in char_name_clean:
                    char_parts = [p.strip() for p in char_name_clean.split('/')]
                else:
                    char_parts = [char_name_clean]

                for cp in char_parts:
                    # 获取角色 ID
                    char_id = self.character_ids.get(cp)
                    if not char_id:
                        char_id = self._resolve_character_name(cp)
                    if not char_id:
                        continue

                    # 获取出场条件/解锁条件
                    unlock_condition = ""
                    for col_name in row:
                        if col_name in ["出场条件", "前置条件"]:
                            cond = row[col_name].strip()
                            if cond and cond != "—" and cond != "初始":
                                unlock_condition = cond[:200] if len(cond) > 200 else cond

                    # 解析每个时段的活动
                    for period in periods_order:
                        activity = row.get(period, "").strip()
                        if activity and activity != "—" and activity != "✅":
                            location_id = self._guess_location_from_activity(activity)

                            try:
                                schedule = NPCSchedule(
                                    id=generate_id(),
                                    story_id=self.story_id,
                                    character_id=char_id,
                                    location_id=location_id,
                                    time_period=period,
                                    activity=activity[:200] if len(activity) > 200 else activity,
                                    unlock_condition=unlock_condition if unlock_condition else None,
                                    day_type="daily",
                                )
                                self.session.add(schedule)
                                imported_count += 1
                            except Exception as e:
                                print_warning(f"  创建日程失败 {cp}@{period}: {e}")

        self.session.flush()
        print_progress(f"NPC 日程导入完成: {imported_count} 条")

    def _resolve_character_name(self, name: str) -> Optional[str]:
        """模糊匹配角色名到角色 ID"""
        name = name.strip()
        # 直接匹配
        if name in self.character_ids:
            return self.character_ids[name]
        # 去掉特殊字符后匹配
        clean = name.replace("（", "(").replace("）", ")").replace(" ", "")
        for kn, kid in self.character_ids.items():
            if clean in kn or kn in clean:
                return kid
        # 尝试去掉括号内容
        base = re.sub(r'[（(].*?[）)]', '', name).strip()
        if base and base in self.character_ids:
            return self.character_ids[base]
        # 尝试匹配去掉"—"等
        for kn, kid in self.character_ids.items():
            if base in kn or kn in base:
                return kid
        print_warning(f"  未找到角色: {name}")
        return None

    def _guess_location_from_activity(self, activity: str) -> Optional[str]:
        """从活动描述中猜测位置"""
        location_keywords = [
            "502室", "教室", "办公室", "校长室", "食堂", "操场", "器材室",
            "保安室", "保洁室", "岗亭", "小卖部", "烧烤摊", "广场",
            "物业", "维修站", "网吧", "美甲", "瑜伽", "花街", "KTV",
            "按摩", "棋牌室", "盒饭店", "理发店", "公交", "停车场",
            "回收站", "废品", "医院", "急诊", "护理", "护士站",
            "早餐", "奶茶", "美容", "出租屋", "巷口",
        ]
        for kw in location_keywords:
            if kw in activity:
                for loc_name, loc_id in self.location_ids.items():
                    if kw in loc_name:
                        return loc_id
        return None

    # ── 第6步：导入关系 ──────────────────────────────────────────

    def _step_import_relationships(self):
        print_step("第6步：导入角色关系")

        # 从 JSON 导入
        json_data = self._load_json()
        json_rels = json_data.get("relationships", [])

        imported_count = 0

        player_id = self.character_ids.get("阿哲")

        for rel in json_rels:
            char_a_name = rel.get("char_a", "").strip()
            char_b_raw = rel.get("char_b")
            rel_type = rel.get("relation_type", "").strip()
            desc = rel.get("description", "").strip()

            if not char_a_name or not rel_type:
                continue

            # char_b 可能是好感度数字（如"20"/"15"）或角色名
            char_b_name = None
            affinity = None
            is_numeric = False

            if isinstance(char_b_raw, str) and char_b_raw.strip():
                # 检查是不是纯数字字符串
                if char_b_raw.strip().isdigit():
                    affinity = int(char_b_raw.strip())
                    is_numeric = True
                else:
                    char_b_name = char_b_raw.strip()
            elif isinstance(char_b_raw, (int, float)):
                affinity = int(char_b_raw)
                is_numeric = True

            # 查找角色 ID
            char_a_id = self.character_ids.get(char_a_name)
            if not char_a_id:
                char_a_id = self._resolve_character_name(char_a_name)
                if not char_a_id:
                    print_warning(f"  关系: 未找到角色 [{char_a_name}]")
                    continue

            if char_b_name and not is_numeric:
                char_b_id = self._resolve_character_name(char_b_name)
                if not char_b_id:
                    char_b_id = self.character_ids.get(char_b_name)
                if not char_b_id:
                    print_warning(f"  关系: 未找到目标角色 [{char_b_name}]")
                    continue
            else:
                # 数字好感度，关联到阿哲（玩家）
                if not player_id:
                    print_warning(f"  关系: 未找到阿哲，跳过 {char_a_name}")
                    continue
                char_b_id = player_id

            try:
                relationship = CharacterRelationship(
                    id=generate_id(),
                    story_id=self.story_id,
                    character_id_1=char_a_id,
                    character_id_2=char_b_id,
                    relationship_type=rel_type,
                    description=desc if desc and desc != "—" else None,
                )
                self.session.add(relationship)
                imported_count += 1
            except Exception as e:
                print_warning(f"  创建关系失败 {char_a_name}-{char_b_name}: {e}")

        # 从家庭关系总表.md 补充
        family_content = safe_read_md(FAMILY_TABLE_PATH)
        if family_content:
            # 解析各个线的表格
            sections = re.findall(r"##\s*(.+?)\n(.*?)(?=\n##\s|\Z)", family_content, re.DOTALL)
            for section_title, section_text in sections:
                rows = parse_table(section_text)
                for row in rows:
                    char_name = row.get("角色", "").strip()
                    if not char_name or char_name in ["角色"]:
                        continue

                    char_id = self.character_ids.get(char_name)
                    if not char_id:
                        continue

                    # 解析家庭关系
                    spouse = row.get("丈夫", "").strip()
                    children = row.get("子女", "").strip()
                    others = row.get("其他家人", "").strip()

                    if spouse and spouse not in ["无", "—", ""]:
                        spouse_id = self._resolve_character_name(spouse)
                        if spouse_id:
                            try:
                                rel = CharacterRelationship(
                                    id=generate_id(), story_id=self.story_id,
                                    character_id_1=char_id, character_id_2=spouse_id,
                                    relationship_type="夫妻",
                                )
                                self.session.add(rel)
                                imported_count += 1
                            except Exception:
                                pass

                    if children and children not in ["无", "—", ""]:
                        # 可能有多个子女，用/分隔
                        for child in re.split(r'[/、,]', children):
                            child = child.strip()
                            child_id = self._resolve_character_name(child)
                            if child_id:
                                try:
                                    rel = CharacterRelationship(
                                        id=generate_id(), story_id=self.story_id,
                                        character_id_1=char_id, character_id_2=child_id,
                                        relationship_type="母子" if "母" in section_title or "女" in section_title else "母女",
                                        description=f"{char_name}的{child}",
                                    )
                                    self.session.add(rel)
                                    imported_count += 1
                                except Exception:
                                    pass

        self.session.flush()
        print_progress(f"关系导入完成: {imported_count} 条")

    # ── 第7步：导入写作规则 ──────────────────────────────────────

    def _step_import_writing_rules(self):
        print_step("第7步：导入写作规则")

        json_data = self._load_json()
        wr = json_data.get("writing_rules", {})
        if not wr:
            print_warning("JSON 中未找到 writing_rules")
            return

        categories = {
            "scene_writing": "world",
            "character_writing": "character",
            "behavior_rules": "style",
        }

        imported_count = 0
        for key, content in wr.items():
            if isinstance(content, str) and len(content) > 10:
                category = categories.get(key, "general")
                rule_name = {
                    "scene_writing": "角色出场与身体描写",
                    "character_writing": "性爱描写",
                    "behavior_rules": "性瘾行为刻画",
                }.get(key, key)

                try:
                    rule = WritingRule(
                        id=generate_id(),
                        story_id=self.story_id,
                        category=category,
                        name=rule_name,
                        description=f"写作规则: {rule_name}",
                        content=content,
                        is_active=True,
                    )
                    self.session.add(rule)
                    imported_count += 1
                except Exception as e:
                    print_warning(f"  创建写作规则失败 {key}: {e}")

        self.session.flush()
        print_progress(f"写作规则导入完成: {imported_count} 条")

    # ── 第8步：导入物品 ──────────────────────────────────────────

    def _step_import_inventory(self):
        print_step("第8步：导入物品")

        json_data = self._load_json()
        items = json_data.get("inventory", [])
        if not items:
            print_warning("JSON 中未找到 inventory")
            return

        imported_count = 0
        for item in items:
            item_name = item.get("item_name", "").strip()
            if not item_name:
                continue

            try:
                desc = item.get("description", "")
                scene_name = item.get("scene", "").strip()
                qty = item.get("quantity", 1)
                price = item.get("price", 0)

                # 确定持有者
                holder_id = None
                holder_type = None
                if scene_name and scene_name in self.location_ids:
                    holder_id = self.location_ids[scene_name]
                    holder_type = "location"

                item_id = generate_id()
                inv_item = Item(
                    id=item_id,
                    story_id=self.story_id,
                    name=item_name[:200] if len(item_name) > 200 else item_name,
                    description=desc if desc else None,
                    type="misc",
                    holder_id=holder_id,
                    holder_type=holder_type,
                )
                self.session.add(inv_item)
                self.item_ids[item_name] = item_id
                imported_count += 1
            except Exception as e:
                print_warning(f"  导入物品失败 [{item_name}]: {e}")

        self.session.flush()
        print_progress(f"物品导入完成: {imported_count} 个")

    # ── 第9步：导入事件 ──────────────────────────────────────────

    def _step_import_events(self):
        print_step("第9步：导入事件")

        json_data = self._load_json()
        events = json_data.get("events", [])
        if not events:
            print_warning("JSON 中未找到 events")
            return

        imported_count = 0
        for ev in events:
            event_name = ev.get("event_name", "").strip()
            if not event_name:
                continue

            try:
                desc = ev.get("description", "")
                trigger_conditions = ev.get("trigger_conditions", {})
                effects = ev.get("effects", {})
                narrative = ev.get("narrative_template", "")
                cooldown = ev.get("cooldown_days", 0)

                # 提取最小触发天数
                trigger_day = None
                if isinstance(trigger_conditions, dict):
                    trigger_day = trigger_conditions.get("min_day")

                event = Event(
                    id=generate_id(),
                    story_id=self.story_id,
                    name=event_name,
                    description=desc,
                    type="plot",
                    status="pending",
                    trigger_time=f"第{trigger_day}天" if trigger_day else None,
                    trigger_total_days=trigger_day,
                    trigger_conditions=json.dumps(trigger_conditions, ensure_ascii=False) if trigger_conditions else None,
                    related_characters=None,
                )
                self.session.add(event)
                imported_count += 1
            except Exception as e:
                print_warning(f"  导入事件失败 [{event_name}]: {e}")

        self.session.flush()
        print_progress(f"事件导入完成: {imported_count} 个")

    # ── 第10步：导入任务 ─────────────────────────────────────────

    def _step_import_quests(self):
        print_step("第10步：导入任务")

        json_data = self._load_json()
        tasks = json_data.get("tasks", [])
        if not tasks:
            print_warning("JSON 中未找到 tasks")
            return

        imported_count = 0
        for t in tasks:
            title = t.get("title", "").strip()
            if not title:
                continue

            try:
                desc = t.get("description", "")
                giver = t.get("giver_character", "").strip()
                target_scene = t.get("target_scene_name", "").strip()
                deadline_day = t.get("deadline_day")
                required_event_tags = t.get("required_event_tags", [])
                rewards = t.get("rewards", "")
                init_status = t.get("initial_status", "active")

                # 关联场景
                related_location_id = None
                if target_scene and target_scene in self.location_ids:
                    related_location_id = self.location_ids[target_scene]

                # 关联角色
                related_chars = None
                if giver:
                    giver_id = self.character_ids.get(giver)
                    if giver_id:
                        related_chars = json.dumps([giver_id], ensure_ascii=False)

                quest = Quest(
                    id=generate_id(),
                    story_id=self.story_id,
                    name=title,
                    description=desc,
                    type="main",
                    status=init_status if init_status else "active",
                    start_total_days=1,
                    deadline=f"第{deadline_day}天" if deadline_day else None,
                    related_location_id=related_location_id,
                    related_characters=related_chars,
                    rewards=json.dumps(rewards, ensure_ascii=False) if rewards else None,
                )
                self.session.add(quest)
                imported_count += 1
            except Exception as e:
                print_warning(f"  导入任务失败 [{title}]: {e}")

        self.session.flush()
        print_progress(f"任务导入完成: {imported_count} 个")

    # ── 第11步：导入伏笔 ─────────────────────────────────────────

    def _step_import_foreshadows(self):
        print_step("第11步：导入伏笔")

        json_data = self._load_json()
        hooks = json_data.get("plot_hooks", [])
        if not hooks:
            print_warning("JSON 中未找到 plot_hooks")
            return

        imported_count = 0
        for h in hooks:
            hook_text = h.get("hook_text", "").strip()
            if not hook_text:
                continue

            try:
                activate_type = h.get("activate_condition_type", "time")
                activate_day = h.get("activate_day")

                foreshadow = Foreshadow(
                    id=generate_id(),
                    story_id=self.story_id,
                    chapter_created=1,
                    content=hook_text,
                    status="pending",
                    activation_conditions=json.dumps({
                        "type": activate_type,
                        "day": activate_day,
                    }, ensure_ascii=False),
                )
                self.session.add(foreshadow)
                imported_count += 1
            except Exception as e:
                print_warning(f"  导入伏笔失败: {e}")

        self.session.flush()
        print_progress(f"伏笔导入完成: {imported_count} 个")

    # ── 第12步：配置时间系统 ─────────────────────────────────────

    def _step_configure_time_system(self):
        print_step("第12步：配置时间系统")

        json_data = self._load_json()
        cal_config = json_data.get("calendar_config", {})

        months = cal_config.get("months", [])
        day_periods = cal_config.get("day_periods", ["早上", "中午", "下午", "晚上", "深夜"])

        # 创建 StoryCalendar
        calendar = StoryCalendar(
            id=generate_id(),
            story_id=self.story_id,
            era="现代",
            year=1,
            season="summer",
            month=6,
            day=1,
            period="早上",
            total_days=1,
            time_description="夏末，故事开始的第一天",
            current_chapter=0,
        )
        self.session.add(calendar)
        print_progress("故事日历已创建")

        # 创建 TimeUnit: 月
        for i, m in enumerate(months):
            month_name = m.get("name", f"月{i+1}")
            season = m.get("season", "spring")
            tu = TimeUnit(
                id=generate_id(),
                story_id=self.story_id,
                name=month_name,
                type="month",
                description=f"{season}季 - {month_name}",
                parent_id=None,
                order_index=i + 1,
                conversion_factor=30,
                values=json.dumps({"season": season, "days": 30}, ensure_ascii=False),
                is_required=True,
            )
            self.session.add(tu)

        print_progress(f"已创建 {len(months)} 个月份时间单位")

        # 创建 TimeUnit: 时段
        for i, p in enumerate(day_periods):
            tu = TimeUnit(
                id=generate_id(),
                story_id=self.story_id,
                name=p,
                type="period",
                description=f"时段: {p}",
                parent_id=None,
                order_index=i + 1,
                conversion_factor=1,
                is_required=True,
            )
            self.session.add(tu)

        print_progress(f"已创建 {len(day_periods)} 个时段时间单位")

        # 创建 SeasonConfig
        season_configs = [
            {"season": "spring", "weather": ["温暖", "小雨", "多风"], "festivals": [], "descriptions": ["春天的气息弥漫在空气中"]},
            {"season": "summer", "weather": ["炎热", "雷阵雨", "闷热"], "festivals": [], "descriptions": ["夏天的闷热让汗水浸透衣衫"]},
            {"season": "autumn", "weather": ["凉爽", "多云", "秋雨"], "festivals": [], "descriptions": ["秋天的凉意让人精神一振"]},
            {"season": "winter", "weather": ["寒冷", "小雪", "阴天"], "festivals": [], "descriptions": ["冬天的冷风刺骨"]},
        ]
        for sc in season_configs:
            season = SeasonConfig(
                id=generate_id(),
                story_id=self.story_id,
                season=sc["season"],
                order_index=["spring", "summer", "autumn", "winter"].index(sc["season"]),
                weather=json.dumps(sc["weather"], ensure_ascii=False),
                festivals=json.dumps(sc["festivals"], ensure_ascii=False),
                descriptions=json.dumps(sc["descriptions"], ensure_ascii=False),
            )
            self.session.add(season)

        self.session.flush()
        print_progress("季节配置已创建")

    # ── 第13步：配置特殊时段 ─────────────────────────────────────

    def _step_set_special_periods(self):
        print_step("第13步：配置特殊时段")

        json_data = self._load_json()
        cal_config = json_data.get("calendar_config", {})
        special_periods = cal_config.get("special_periods", [])

        if not special_periods:
            print_warning("JSON 中未找到 special_periods")
            return

        # 更新 StoryCalendar 的 special_periods 字段
        calendar = self.session.query(StoryCalendar).filter(
            StoryCalendar.story_id == self.story_id
        ).first()

        if calendar:
            calendar.special_periods = json.dumps(special_periods, ensure_ascii=False)
            print_progress(f"已设置 {len(special_periods)} 个特殊时段")

        self.session.flush()

    # ── 工具方法 ──────────────────────────────────────────────────

    def _load_json(self) -> dict:
        """加载 JSON 文件（带缓存）"""
        if hasattr(self, '_json_cache'):
            return self._json_cache
        try:
            with open(JSON_PATH, 'r', encoding='utf-8') as f:
                self._json_cache = json.load(f)
            print_progress(f"JSON 已加载: {len(self._json_cache)} 个顶级键")
            return self._json_cache
        except Exception as e:
            print_warning(f"JSON 加载失败: {e}")
            return {}


# ── 入口 ──────────────────────────────────────────────────────────

if __name__ == "__main__":
    print("=" * 60)
    print("  故事数据导入脚本")
    print(f"  故事: {STORY_NAME}")
    print(f"  JSON: {JSON_PATH}")
    print("=" * 60)

    importer = StoryImporter()
    importer.run()
