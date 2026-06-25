"""
通用故事数据导入引擎

用法:
    python import_engine.py --config <config.json> --data <故事文件夹路径>

配置文件模板见 references/config_template.json
数据格式指南见 references/md_format_guide.md
"""

import os, sys, json, re, glob, argparse
from datetime import datetime
from typing import Dict, List, Optional, Any

# 添加 backend 到 Python 路径
BACKEND_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, BACKEND_DIR)

from modules.story.repository import StoryRepository
from modules.story.schemas import StoryCreate
from modules.common.database import get_session, init_story_db
from modules.common.models import (
    Character, Location, Item, FeatureDefinition, EntityFeature,
    CharacterRelationship, WritingRule, Foreshadow, Quest, Event,
    NPCSchedule, StoryCalendar, TimeUnit, SeasonConfig, FeatureGroupFeature,
)
from modules.common.utils import generate_id


class StoryImporter:
    """通用故事导入器 — 基于配置文件驱动的批量导入引擎"""

    def __init__(self, config_path: str, data_dir: str):
        with open(config_path, "r", encoding="utf-8") as f:
            self.config = json.load(f)
        self.data_dir = data_dir
        self.repo = StoryRepository()
        self.story_id = None
        self.session = None

        # 名称→ID 映射表
        self.char_ids: Dict[str, str] = {}
        self.loc_ids: Dict[str, str] = {}
        self.feat_ids: Dict[str, str] = {}  # feature_name → feature_id

    def run(self):
        """执行全部导入步骤"""
        steps = [
            ("创建故事", self.step_create_story),
            ("创建特征定义", self.step_create_features),
            ("导入角色", self.step_import_characters),
            ("导入场景", self.step_import_scenes),
            ("导入 NPC 日程", self.step_import_schedules),
            ("导入角色关系", self.step_import_relationships),
            ("导入写作规则", self.step_import_writing_rules),
            ("导入物品", self.step_import_items),
            ("导入事件", self.step_import_events),
            ("导入任务", self.step_import_quests),
            ("导入伏笔", self.step_import_foreshadows),
            ("配置时间系统", self.step_config_time),
            ("设置特殊时段", self.step_config_special_periods),
        ]

        for name, fn in steps:
            try:
                count = fn()
                print(f"  [OK] {name}: {count} 条")
            except Exception as e:
                print(f"  [跳过] {name}: {e}")

        self.session.commit()
        print(f"\n导入完成。故事 ID: {self.story_id}")

    # ── 步骤实现 ──

    def step_create_story(self) -> int:
        s = self.config["story"]
        story = self.repo.create(s["name"], s.get("description"))
        self.story_id = story.id
        self.session = get_session(self.story_id)
        return 1

    def step_create_features(self) -> int:
        groups = self.config.get("feature_groups", {})
        count = 0
        for gname, gcfg in groups.items():
            gid = generate_id()
            g = FeatureDefinition(
                id=gid, story_id=self.story_id, definition_type="group",
                name=gname, description=gcfg.get("description", ""),
                applies_to=gcfg.get("applies_to", "character"),
                sort_order=count,
            )
            self.session.add(g)
            sort = 0
            for fname, fcfg in gcfg.get("features", {}).items():
                fid = generate_id()
                f = FeatureDefinition(
                    id=fid, story_id=self.story_id, definition_type="feature",
                    parent_id=gid, name=fname,
                    description=fcfg.get("description", ""),
                    data_type=fcfg.get("data_type", "text"),
                    config=json.dumps(fcfg.get("config", {})) if fcfg.get("config") else None,
                    sort_order=sort,
                )
                self.session.add(f)
                # 特征名 → ID 映射
                self.feat_ids[fname] = fid
                # 特征组-特征关联
                fgf = FeatureGroupFeature(
                    id=generate_id(), story_id=self.story_id,
                    group_id=gid, feature_id=fid, sort_order=sort,
                )
                self.session.add(fgf)
                sort += 1
            count += 1
        self.session.commit()
        return count

    def step_import_characters(self) -> int:
        char_dir = os.path.join(self.data_dir, self.config["data_sources"].get("character_dir", "角色/"))
        if not os.path.isdir(char_dir):
            return 0

        md_files = glob.glob(os.path.join(char_dir, "*.md"))
        section_cfg = self.config.get("character_sections", {})
        sp_sections = self.config.get("system_prompt_sections", {}).get("sections", [])
        skip_sections = self.config.get("skip_sections", {}).get("sections", [])

        count = 0
        errors = 0
        for fp in md_files:
            try:
                name = os.path.splitext(os.path.basename(fp))[0]
                content = self._read_file(fp)
                if not content:
                    continue

                sections = self._parse_md_sections(content)

                basic = sections.get("## 基本信息", "")
                role = self._extract_bullet(basic, "身份") or self._extract_bullet(basic, "职业") or ""

                cid = generate_id()
                c = Character(
                    id=cid, story_id=self.story_id, name=name,
                    type="protagonist" if name == "阿哲" else "npc",
                    description=role or None, status="active",
                )
                self.session.add(c)
                self.char_ids[name] = cid

                for section_title, scfg in section_cfg.items():
                    if not isinstance(scfg, dict):
                        continue
                    gname = scfg.get("feature_group", "")
                    if not gname:
                        continue
                    text = sections.get(section_title, "")
                    if not text:
                        continue
                    parse_mode = scfg.get("parse_mode", "bullet_list")
                    field_map = scfg.get("field_map", {})
                    if parse_mode == "bullet_list":
                        self._parse_bullet_features(cid, text, gname, field_map)
                    elif parse_mode == "table":
                        self._parse_table_features(cid, text, gname, field_map)

                sp_parts = []
                for sec in sp_sections:
                    if sec in sections:
                        sp_parts.append(sections[sec])
                if sp_parts:
                    c.system_prompt = "\n\n".join(sp_parts)

                self.session.flush()
                count += 1
            except Exception as e:
                errors += 1
                if errors <= 3:
                    print(f"  [warn] {os.path.basename(fp)}: {e}")

        self.session.commit()
        return count

    def _import_characters_from_json(self) -> int:
        """从 JSON 导入角色（当 .md 文件不存在时的备用方案）"""
        jp = os.path.join(self.data_dir, self.config["data_sources"].get("import_json", ""))
        if not os.path.exists(jp):
            return 0
        data = json.loads(self._read_file(jp))
        chars = data.get("characters", [])
        count = 0
        for ch in chars:
            cid = generate_id()
            name = ch.get("name", "未知")
            c = Character(
                id=cid, story_id=self.story_id, name=name,
                type="npc", description=ch.get("display_name", ""),
                system_prompt=ch.get("system_prompt", ""), status="active",
            )
            self.session.add(c)
            self.char_ids[name] = cid
            count += 1
        self.session.commit()
        return count

    def _parse_bullet_features(self, cid: str, text: str, gname: str, field_map: dict):
        """解析 bullet_list 章节，写入 EntityFeature"""
        group = self.config["feature_groups"].get(gname, {})
        valid_features = set(group.get("features", {}).keys())
        for line in text.split("\n"):
            m = re.match(r'- \*\*(.+?)\*\*[：:]\s*(.+?)$', line.strip())
            if not m:
                continue
            key_raw = m.group(1).strip()
            value = m.group(2).strip()
            key = field_map.get(key_raw, key_raw)
            if key not in valid_features:
                continue
            fid = self.feat_ids.get(key)
            if not fid:
                continue
            gid = self._get_group_id(gname)
            if not gid:
                continue
            ef = EntityFeature(
                id=generate_id(), story_id=self.story_id,
                entity_type="character", entity_id=cid,
                feature_path=f"{gid}.{fid}",
                feature_value=json.dumps(value, ensure_ascii=False),
            )
            self.session.add(ef)

    def _parse_table_features(self, cid: str, text: str, gname: str, field_map: dict):
        """解析 markdown 表格章节，写入 EntityFeature"""
        rows = self._parse_table(text)
        if not rows:
            return
        group = self.config["feature_groups"].get(gname, {})
        valid_features = set(group.get("features", {}).keys())
        headers = list(rows[0].keys())
        key_col = headers[0] if headers else ""
        val_col = headers[1] if len(headers) > 1 else key_col
        for row in rows:
            key_raw = row.get(key_col, "").strip()
            value = row.get(val_col, "").strip()
            key = field_map.get(key_raw, key_raw)
            if key not in valid_features:
                continue
            fid = self.feat_ids.get(key)
            if not fid:
                continue
            gid = self._get_group_id(gname)
            if not gid:
                continue
            ef = EntityFeature(
                id=generate_id(), story_id=self.story_id,
                entity_type="character", entity_id=cid,
                feature_path=f"{gid}.{fid}",
                feature_value=json.dumps(value, ensure_ascii=False),
            )
            self.session.add(ef)

    def step_import_scenes(self) -> int:
        scene_dir = os.path.join(self.data_dir, self.config["data_sources"].get("scene_dir", "场景/"))
        if not os.path.isdir(scene_dir):
            return self._import_scenes_from_json()

        md_files = glob.glob(os.path.join(scene_dir, "*.md"))
        count = 0
        for fp in md_files:
            name = os.path.splitext(os.path.basename(fp))[0]
            content = self._read_file(fp)
            if not content:
                continue
            lid = generate_id()
            loc = Location(
                id=lid, story_id=self.story_id, name=name,
                description=content, type="scene", is_unlocked=True,
            )
            self.session.add(loc)
            self.loc_ids[name] = lid
            count += 1
        self.session.commit()
        return count

    def _import_scenes_from_json(self) -> int:
        jp = os.path.join(self.data_dir, self.config["data_sources"].get("import_json", ""))
        if not os.path.exists(jp):
            return 0
        data = json.loads(self._read_file(jp))
        scenes = data.get("scenes", [])
        count = 0
        for sc in scenes:
            lid = generate_id()
            name = sc.get("name", "未知场景")
            parent_name = sc.get("parent_scene_name")
            parent_id = self.loc_ids.get(parent_name) if parent_name else None
            open_periods = sc.get("open_periods", [])
            loc = Location(
                id=lid, story_id=self.story_id, name=name,
                description=sc.get("description", ""),
                type=sc.get("scene_type", "scene"),
                parent_id=parent_id,
                open_periods=json.dumps(open_periods, ensure_ascii=False) if open_periods else None,
                is_unlocked=sc.get("unlock_day", 1) <= 1,
                unlock_condition=f"第{sc.get('unlock_day')}天解锁" if sc.get("unlock_day", 1) > 1 else None,
            )
            self.session.add(loc)
            self.loc_ids[name] = lid
            count += 1
        self.session.commit()
        return count

    def step_import_schedules(self) -> int:
        sf = os.path.join(self.data_dir, self.config["data_sources"].get("npc_schedule_file", ""))
        if not os.path.exists(sf):
            return 0
        content = self._read_file(sf)
        sections = self._parse_md_sections(content)
        periods = self.config["time_system"]["periods"]

        count = 0
        for title, text in sections.items():
            rows = self._parse_table(text)
            for row in rows:
                name = self._find_char_col(row)
                if not name or name not in self.char_ids:
                    continue
                condition = row.get("出场条件", row.get("解锁条件", ""))
                for period in periods:
                    loc_name = row.get(period, "").strip()
                    if not loc_name or loc_name in ("—", "-", "/"):
                        continue
                    loc_id = self.loc_ids.get(loc_name)
                    s = NPCSchedule(
                        id=generate_id(), story_id=self.story_id,
                        character_id=self.char_ids[name],
                        location_id=loc_id,
                        time_period=period,
                        activity=loc_name,
                        unlock_condition=condition if condition else None,
                    )
                    self.session.add(s)
                    count += 1
        self.session.commit()
        return count

    def step_import_relationships(self) -> int:
        return self._import_relationships_from_json() + self._import_relationships_from_family()

    def _import_relationships_from_json(self) -> int:
        jp = os.path.join(self.data_dir, self.config["data_sources"].get("import_json", ""))
        if not os.path.exists(jp):
            return 0
        data = json.loads(self._read_file(jp))
        rels = data.get("relationships", [])
        count = 0
        for r in rels:
            char_a_name = r.get("char_a", "")
            char_b_raw = r.get("char_b", "")
            rtype = r.get("relation_type", "")
            desc = r.get("description", "")

            if char_a_name not in self.char_ids:
                continue

            # char_b 是数字→亲和力，关联到主角
            try:
                affinity = int(char_b_raw)
                protagonist_id = next((v for k, v in self.char_ids.items() if k == "阿哲"), None)
                if not protagonist_id:
                    continue
                cr = CharacterRelationship(
                    id=generate_id(), story_id=self.story_id,
                    character_id_1=self.char_ids[char_a_name],
                    character_id_2=protagonist_id,
                    relationship_type=rtype,
                    description=f"affinity:{affinity}" if desc else f"affinity:{affinity}",
                )
                self.session.add(cr)
                count += 1
            except (ValueError, TypeError):
                # char_b 是名字→两个角色之间的关系
                if char_b_raw not in self.char_ids:
                    continue
                cr = CharacterRelationship(
                    id=generate_id(), story_id=self.story_id,
                    character_id_1=self.char_ids[char_a_name],
                    character_id_2=self.char_ids[char_b_raw],
                    relationship_type=rtype, description=desc,
                )
                self.session.add(cr)
                count += 1
        self.session.commit()
        return count

    def _import_relationships_from_family(self) -> int:
        sf = os.path.join(self.data_dir, self.config["data_sources"].get("relationship_file", ""))
        if not os.path.exists(sf):
            return 0
        content = self._read_file(sf)
        sections = self._parse_md_sections(content)
        count = 0
        for _, text in sections.items():
            rows = self._parse_table(text)
            for row in rows:
                name = self._find_char_col(row)
                if not name or name not in self.char_ids:
                    continue
                cid = self.char_ids[name]

                # 丈夫
                husband = self._extract_name(row.get("丈夫", ""))
                if husband and husband in self.char_ids:
                    cr = CharacterRelationship(
                        id=generate_id(), story_id=self.story_id,
                        character_id_1=cid,
                        character_id_2=self.char_ids[husband],
                        relationship_type="夫妻",
                    )
                    self.session.add(cr)
                    count += 1

                # 子女
                child = self._extract_name(row.get("子女", ""))
                if child and child in self.char_ids:
                    cr = CharacterRelationship(
                        id=generate_id(), story_id=self.story_id,
                        character_id_1=cid,
                        character_id_2=self.char_ids[child],
                        relationship_type="母子",
                    )
                    self.session.add(cr)
                    count += 1
        self.session.commit()
        return count

    def step_import_writing_rules(self) -> int:
        jp = os.path.join(self.data_dir, self.config["data_sources"].get("import_json", ""))
        if not os.path.exists(jp):
            return 0
        data = json.loads(self._read_file(jp))
        rules = data.get("writing_rules", {})
        if isinstance(rules, list):
            return 0
        count = 0
        for name, content in rules.items():
            wr = WritingRule(
                id=generate_id(), story_id=self.story_id,
                category="描写规范", name=name, content=str(content)[:50000],
            )
            self.session.add(wr)
            count += 1
        self.session.commit()
        return count

    def step_import_items(self) -> int:
        jp = os.path.join(self.data_dir, self.config["data_sources"].get("import_json", ""))
        if not os.path.exists(jp):
            return 0
        data = json.loads(self._read_file(jp))
        items = data.get("inventory", [])
        count = 0
        for it in items:
            i = Item(
                id=generate_id(), story_id=self.story_id,
                name=it.get("name", "未知物品"),
                description=it.get("description", ""),
                type=it.get("type", "misc"),
            )
            self.session.add(i)
            count += 1
        self.session.commit()
        return count

    def step_import_events(self) -> int:
        return self._import_generic("events", Event, {"name": "name", "description": "description"}, {"status": "pending"})

    def step_import_quests(self) -> int:
        return self._import_generic("tasks", Quest, {"name": "name", "description": "description"}, {"status": "locked"})

    def step_import_foreshadows(self) -> int:
        jp = os.path.join(self.data_dir, self.config["data_sources"].get("import_json", ""))
        if not os.path.exists(jp):
            return 0
        data = json.loads(self._read_file(jp))
        items = data.get("plot_hooks", [])
        count = 0
        for it in items:
            f = Foreshadow(
                id=generate_id(), story_id=self.story_id,
                chapter_created=1,
                content=it.get("description", it.get("name", "")),
                status="pending",
            )
            self.session.add(f)
            count += 1
        self.session.commit()
        return count

    def _import_generic(self, json_key: str, model_class, field_map: dict, defaults: dict) -> int:
        jp = os.path.join(self.data_dir, self.config["data_sources"].get("import_json", ""))
        if not os.path.exists(jp):
            return 0
        data = json.loads(self._read_file(jp))
        items = data.get(json_key, [])
        count = 0
        for it in items:
            kwargs = {"id": generate_id(), "story_id": self.story_id}
            for k, v in defaults.items():
                kwargs[k] = v
            for json_field, model_field in field_map.items():
                kwargs[model_field] = it.get(json_field, "")
            obj = model_class(**kwargs)
            self.session.add(obj)
            count += 1
        self.session.commit()
        return count

    def step_config_time(self) -> int:
        ts = self.config.get("time_system", {})
        count = 0

        # 月份
        for i, m in enumerate(ts.get("months", [])):
            tu = TimeUnit(
                id=generate_id(), story_id=self.story_id,
                type="month", name=m["name"],
                order_index=i,
            )
            self.session.add(tu)
            count += 1

        # 时段
        for i, p in enumerate(ts.get("periods", [])):
            tu = TimeUnit(
                id=generate_id(), story_id=self.story_id,
                type="period", name=p, order_index=i,
            )
            self.session.add(tu)
            count += 1

        # 日历
        cal = StoryCalendar(
            id=generate_id(), story_id=self.story_id,
            year=ts.get("start_year", 1),
            month=ts.get("start_month", 1),
            day=ts.get("start_day", 1),
            period=ts.get("start_period", "早上"),
            total_days=(ts.get("start_month", 1) - 1) * 30 + ts.get("start_day", 1),
        )
        self.session.add(cal)

        # 季节
        for sname in ["spring", "summer", "autumn", "winter"]:
            sc = SeasonConfig(
                id=generate_id(), story_id=self.story_id,
                season=sname, order_index=["spring", "summer", "autumn", "winter"].index(sname),
            )
            self.session.add(sc)

        self.session.commit()
        return count + 1 + 4  # months + periods + calendar + seasons

    def step_config_special_periods(self) -> int:
        jp = os.path.join(self.data_dir, self.config["data_sources"].get("import_json", ""))
        if not os.path.exists(jp):
            return 0
        data = json.loads(self._read_file(jp))
        cal_cfg = data.get("calendar_config", {})
        sps = cal_cfg.get("special_periods", [])
        if not sps:
            return 0

        cal = self.session.query(StoryCalendar).filter(
            StoryCalendar.story_id == self.story_id
        ).first()
        if cal:
            cal.special_periods = json.dumps(sps, ensure_ascii=False)
            self.session.commit()
        return len(sps)

    # ── 工具方法 ──

    def _read_file(self, path: str) -> str:
        fp = path if os.path.isabs(path) else os.path.join(self.data_dir, path)
        if not os.path.exists(fp):
            return ""
        with open(fp, "r", encoding="utf-8") as f:
            return f.read()

    def _parse_md_sections(self, content: str) -> Dict[str, str]:
        """解析 Markdown 为 {章节标题: 内容} 字典"""
        sections = {}
        current_title = None
        current_content = []
        for line in content.split("\n"):
            if line.startswith("## ") and not line.startswith("### "):
                if current_title:
                    sections[current_title] = "\n".join(current_content).strip()
                current_title = line.strip()
                current_content = []
            elif current_title:
                current_content.append(line)
        if current_title:
            sections[current_title] = "\n".join(current_content).strip()
        return sections

    def _parse_table(self, text: str) -> List[Dict[str, str]]:
        """解析 markdown 表格为 [{列名: 值}] 列表"""
        lines = [l.strip() for l in text.split("\n") if l.strip().startswith("|")]
        if len(lines) < 2:
            return []
        headers = [h.strip() for h in lines[0].split("|")[1:-1]]
        rows = []
        for line in lines[2:]:  # 跳过表头和分隔行
            cols = [c.strip() for c in line.split("|")[1:-1]]
            if len(cols) == len(headers):
                rows.append(dict(zip(headers, cols)))
        return rows

    def _extract_bullet(self, text: str, key: str) -> str:
        m = re.search(rf'-\s*\*\*{re.escape(key)}\*\*[：:]\s*(.+?)$', text, re.MULTILINE)
        return m.group(1).strip() if m else ""

    def _extract_name(self, text: str) -> str:
        """从描述文本中提取人名"""
        if not text:
            return ""
        # 尝试匹配中文名（2-4字）
        m = re.search(r'[\u4e00-\u9fff]{2,4}', text)
        return m.group(0) if m else ""

    def _find_char_col(self, row: dict) -> str:
        """在表格行中找到角色名列"""
        for key in ["角色", "角色名", "名称", "姓名"]:
            if key in row:
                return row[key].strip()
        # 取第一个非空值
        for k, v in row.items():
            if v.strip() and k not in ("出场条件", "解锁条件", "婚姻状态", "丈夫", "子女", "其他家人"):
                return v.strip()
        return ""

    def _get_group_id(self, gname: str) -> Optional[str]:
        """根据组名查 group_id"""
        fd = self.session.query(FeatureDefinition).filter(
            FeatureDefinition.story_id == self.story_id,
            FeatureDefinition.name == gname,
            FeatureDefinition.definition_type == "group",
        ).first()
        return fd.id if fd else None


def main():
    parser = argparse.ArgumentParser(description="通用故事数据导入引擎")
    parser.add_argument("--config", required=True, help="配置文件路径 (JSON)")
    parser.add_argument("--data", required=True, help="故事数据文件夹路径")
    args = parser.parse_args()

    importer = StoryImporter(args.config, args.data)
    importer.run()


if __name__ == "__main__":
    main()
