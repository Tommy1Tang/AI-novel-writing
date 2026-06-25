# Story Importer

将结构化故事数据（Markdown 角色/场景文件 + JSON 配置）批量导入 AI故事编写引擎。

## 何时使用

- 用户有一批按规范格式编写的角色/场景 Markdown 文件需要导入
- 用户想将外部故事数据迁移到 AI故事编写引擎
- 用户提到"导入故事""批量导入角色""迁移数据到引擎"等关键词
- 用户有一个包含 `角色/`、`场景/` 目录和导入 JSON 的故事文件夹

## 工作流程

### 1. 准备数据

首先确认用户的故事情文件夹结构是否满足要求。读取 `references/md_format_guide.md` 了解规范格式。

典型结构：
```
故事文件夹/
├── 角色/           ← 每个角色一个 .md 文件
│   ├── 张三.md
│   └── 李四.md
├── 场景/           ← 每个场景一个 .md 文件
│   ├── 主城区.md
│   └── 地下城.md
├── 数据/           ← 辅助数据文件
│   ├── 时间维度总表.md
│   └── 家庭关系总表.md
└── 故事名_导入.json ← 物品/事件/任务/伏笔/写作规则
```

### 2. 创建配置文件

复制 `references/config_template.json` 到项目目录，按以下步骤修改：

1. **story**: 填写故事名称和简介
2. **feature_groups**: 定义故事需要的特征组和特征。每个故事的特征体系不同——修仙故事可能有"修为境界/灵力值"，都市故事可能有"职业/社会关系"。删除不需要的组，添加需要的组。
3. **character_sections**: 建立 .md 章节标题 → 特征组的映射。例如 `"## 基本信息"` → `"基本信息"` 特征组。
4. **system_prompt_sections**: 指定哪些 .md 章节内容直接作为角色的 system_prompt。
5. **time_system**: 配置时间系统（月份、时段、起始时间）。
6. **data_sources**: 填写各数据文件的相对路径（相对于故事文件夹）。

### 3. 运行导入

```bash
cd backend
python scripts/import_engine.py \
  --config ../your_story_config.json \
  --data "D:\你的故事文件夹"
```

导入脚本会自动：
- 创建故事
- 创建特征定义（从 config 的 feature_groups）
- 解析角色 .md → 创建角色 + 填充特征值 + 设置 system_prompt
- 解析场景 .md → 创建场景
- 解析时间表 → 创建 NPC 日程
- 解析关系表 → 创建角色关系
- 解析 JSON → 导入物品/事件/任务/伏笔/写作规则
- 配置时间系统
- 设置特殊时段

每一步都会打印进度信息和统计。

## 配置说明

### parse_mode

| 模式 | 说明 | 示例 |
|:--|:--|:--|
| `bullet_list` | 逐行解析 `- **key**：value` | `- **年龄**：38岁` → 年龄=38岁 |
| `table` | 解析 markdown 表格，第一列默认是 key | `\| 头发 \| 出油酸味 \|` → 头发=出油酸味 |
| `text` | 整个章节内容作为单个特征值 | 用于长篇描述类内容 |

### field_map

当 .md 中的字段名和特征名不一致时使用。例如 .md 中写的是"层级"，但你想存为特征"解锁状态"：

```json
"field_map": {
  "层级": "解锁状态",
  "状态": "当前阶段"
}
```

## 依赖

- 脚本路径: `scripts/import_engine.py`
- 配置模板: `references/config_template.json`
- 格式指南: `references/md_format_guide.md`
