# 辅助 API 详解

## 一、伏笔管理

**文件：** `backend/api/foreshadows.py`（第 1-393 行）
**前缀：** `/api/stories/{story_id}/foreshadows`

### 端点清单

```
POST   /api/stories/{sid}/foreshadows              → 创建伏笔
GET    /api/stories/{sid}/foreshadows               → 伏笔列表（支持 status 筛选）
GET    /api/stories/{sid}/foreshadows/{fid}         → 伏笔详情
PUT    /api/stories/{sid}/foreshadows/{fid}         → 更新伏笔
DELETE /api/stories/{sid}/foreshadows/{fid}         → 删除伏笔
PUT    /api/stories/{sid}/foreshadows/{fid}/activate → 推动状态（状态机）
```

### 状态机（第 34-43 行）

```
pending → ready → activated

pending:   刚埋设，条件未满足
ready:     条件已满足，等待回收利用
activated: 已揭示/回收，终态不可逆
```

### 核心字段（`models.py` 第 662-676 行）

| 字段 | 类型 | 说明 |
|------|------|------|
| `chapter_created` | Integer | 伏笔埋设的章节号 |
| `content` | Text | 伏笔内容描述 |
| `status` | String | pending / ready / activated |
| `activation_conditions` | JSON | 回收条件（min_chapter, location 等） |
| `result_quest_id` | String | 回收后触发的任务 ID |
| `result_event_id` | String | 回收后触发的事件 ID |

## 二、任务管理

**文件：** `backend/api/quests.py`（第 1-404 行）
**前缀：** `/api/stories/{story_id}/quests`

### 端点清单

```
POST   /api/stories/{sid}/quests              → 创建任务
GET    /api/stories/{sid}/quests               → 任务列表（支持 status 筛选）
GET    /api/stories/{sid}/quests/{qid}         → 任务详情
PUT    /api/stories/{sid}/quests/{qid}         → 更新任务
DELETE /api/stories/{sid}/quests/{qid}         → 删除任务
PUT    /api/stories/{sid}/quests/{qid}/status  → 更新状态（状态机）
```

### 状态机（第 44-48 行）

```
locked → ready → active → completed / failed
```

| 状态 | 说明 | 自动触发条件 |
|------|------|-------------|
| locked | 锁定（前置条件未满足） | — |
| ready | 就绪（可接取） | `start_total_days` 到达时自动从 locked 转入 |
| active | 进行中 | 手动触发 |
| completed | 已完成 | 手动触发 |
| failed | 已失败 | 手动触发 |

### 时间触发机制（`models.py` 第 711-716 行）

任务通过 `start_total_days` 与日历系统对齐：

```python
# 当 StoryCalendar.total_days >= Quest.start_total_days 时，
# 任务自动从 locked 转为 ready。
# 系统在每次时间推进时自动检查所有等待中的任务。
```

### 前置条件链（`models.py` 第 704-707 行）

```python
prerequisite_quests = Column(Text)  # JSON 数组：["quest_id_1", "quest_id_2"]
prerequisite_events = Column(Text)  # JSON 数组：["event_id_1"]
# 所有前置任务 completed + 所有前置事件 resolved → 当前任务 locked → ready
```

## 三、事件管理

**文件：** `backend/api/events.py`（第 1-389 行）
**前缀：** `/api/stories/{story_id}/events`

### 端点清单

```
POST   /api/stories/{sid}/events              → 创建事件
GET    /api/stories/{sid}/events               → 事件列表
GET    /api/stories/{sid}/events/{eid}         → 事件详情
PUT    /api/stories/{sid}/events/{eid}         → 更新事件
DELETE /api/stories/{sid}/events/{eid}         → 删除事件
PUT    /api/stories/{sid}/events/{eid}/status  → 更新状态（状态机）
```

### 状态机（第 40-43 行）

```
pending → active → resolved / abandoned
```

### 三种触发方式（`models.py` 第 763-771 行）

| 触发方式 | 字段 | 示例 |
|----------|------|------|
| 时间触发 | `trigger_total_days` | 第 100 天自动触发 |
| 位置触发 | `trigger_location_id` | 角色进入王宫时触发 |
| 条件触发 | `trigger_conditions` | `{"quest_completed": "qid"}` |

### 可见性控制（`models.py` 第 782-787 行）

```python
visibility = Column(String, default="public")  # public / restricted
# public:     LLM 可主动查询
# restricted: 仅特定条件下告知 LLM（用于"暗线"）
```

## 四、写作规则

**文件：** `backend/api/writing_rules.py`（第 1-249 行）
**前缀：** `/api/stories/{story_id}/writing-rules`

### 端点清单

```
POST   /api/stories/{sid}/writing-rules              → 创建规则
GET    /api/stories/{sid}/writing-rules               → 规则列表
PUT    /api/stories/{sid}/writing-rules/{rid}         → 更新规则
DELETE /api/stories/{sid}/writing-rules/{rid}         → 删除规则
```

### 规则分类（`models.py` 第 594-609 行）

| 分类 | 值 | 说明 |
|------|-----|------|
| 文风 | `style` | 语言风格、叙述视角 |
| 世界观 | `world` | 地理、历史、社会结构 |
| 角色 | `character` | 性格设定、行为准则 |
| 剧情 | `plot` | 故事结构、节奏控制 |

规则通过 `is_active` 控制生效状态，注入到 LLM 的 System Prompt 中。

## 五、角色记忆

**文件：** `backend/api/memories.py`（第 1-318 行）
**前缀：** `/api/stories/{story_id}/characters/{character_id}/memories`

### 端点清单

```
POST   /api/stories/{sid}/characters/{cid}/memories              → 创建记忆
GET    /api/stories/{sid}/characters/{cid}/memories               → 记忆列表
PUT    /api/stories/{sid}/characters/{cid}/memories/{mid}         → 更新记忆
DELETE /api/stories/{sid}/characters/{cid}/memories/{mid}         → 删除记忆
PUT    /api/stories/{sid}/characters/{cid}/memories/{mid}/status  → 更新状态
```

### 记忆状态（`models.py` 第 546-553 行）

```
active → faded → forgotten

active:   正常召回（优先检索）
faded:    降低权重（可能被召回）
forgotten: 不再参与检索（等同于删除，保留数据用于追溯）
```

### 重要性评分（`models.py` 第 554-560 行）

| 范围 | 含义 | 记忆举例 |
|------|------|----------|
| 1-3 | 日常琐事 | "今天吃了什么" |
| 4-7 | 重要事件 | "打败了山贼" |
| 8-10 | 关键转折 | "师父去世了" |

## 六、角色关系

**文件：** `backend/api/relationships.py`（第 1-229 行）
**前缀：** `/api/stories/{story_id}/relationships`

### 端点清单

```
POST   /api/stories/{sid}/relationships                       → 创建关系
GET    /api/stories/{sid}/relationships                        → 所有关系
GET    /api/stories/{sid}/relationships/characters/{cid}       → 特定角色的所有关系
DELETE /api/stories/{sid}/relationships/{rid}                  → 删除关系
```

### 双向关系模式（`models.py` 第 490-503 行）

```
数据库存储：有向（char_id_1 → char_id_2）
应用程序层：双向查询（OR 匹配两个字段）

示例：林远(id_1) → 师父(id_2)，类型="师徒"
查询：WHERE char_id_1='林远' OR char_id_2='林远'
结果：既查到"林远是徒弟"也查到"林远将来是师父"
```

## 七、时间管理 API

### 7.1 时间单位（`api/time_units.py`，第 1-316 行）

**前缀：** `/api/stories/{story_id}/time-units`

```
POST   /api/stories/{sid}/time-units               → 创建时间单位
GET    /api/stories/{sid}/time-units                → 列表（支持树形）
PUT    /api/stories/{sid}/time-units/{uid}          → 更新
DELETE /api/stories/{sid}/time-units/{uid}          → 删除
POST   /api/stories/{sid}/time-units/import         → 批量导入
```

最多 6 级时间单位，支持 `parent_id` 自引用层级。内置 5 种预设模板：
简单（年/月/日）、标准（年/月/日/时段）、历史（朝代/年号/年/月/日）、
修仙（纪元/年/月/日/时段）、科幻（星系纪元/星历/月/日/时段）。

### 7.2 故事日历（`api/calendar.py`，第 1-409 行）

**前缀：** `/api/stories/{story_id}`

```
GET    /api/stories/{sid}/calendar                → 获取当前时间
PUT    /api/stories/{sid}/calendar                → 设置时间
POST   /api/stories/{sid}/calendar/advance        → 推进时间
POST   /api/stories/{sid}/calendar/reset          → 重置时间
GET    /api/stories/{sid}/calendar/upcoming       → 即将发生的事件/任务
```

时间计算规则（`calendar.py` 第 8-13 行）：

```python
# 1 年 = 12 月 = 360 天（每月固定 30 天）
# 每天 4 个时段：morning / afternoon / evening / night
year = ((total_days - 1) // 360) + 1
month = (((total_days - 1) % 360) // 30) + 1
day = ((total_days - 1) % 30) + 1
```

推进时间时自动检查 `check_time_triggers()`，激活到期的事件和任务。

### 7.3 时间线（`api/timeline.py`，第 1-393 行）

**前缀：** `/api/stories/{story_id}`

```
GET    /api/stories/{sid}/chapters/{cid}/timeline          → 章节时间线
POST   /api/stories/{sid}/chapters/{cid}/timeline          → 创建章节时间线
GET    /api/stories/{sid}/timeline                          → 时间线摘要
POST   /api/stories/{sid}/time-checkpoints                  → 保存检查点
GET    /api/stories/{sid}/time-checkpoints                  → 检查点列表
POST   /api/stories/{sid}/time-checkpoints/{cpid}/restore   → 恢复到检查点
DELETE /api/stories/{sid}/time-checkpoints/{cpid}           → 删除检查点
```

时间线状态值：
- `provisional` — 暂定（章节刚生成）
- `confirmed` — 已确认（章节保存后）
- `flashback` — 闪回
- `time_jump` — 时间跳跃

### 7.4 季节配置（`api/season_configs.py`，第 1-213 行）

**前缀：** `/api/stories/{story_id}/season-configs`

```
POST   /api/stories/{sid}/season-configs            → 创建季节配置
GET    /api/stories/{sid}/season-configs             → 列表
PUT    /api/stories/{sid}/season-configs/{cid}       → 更新
DELETE /api/stories/{sid}/season-configs/{cid}       → 删除
```

每个季节配置包含三个 JSON 数组字段（`models.py` season_configs 表）：
- `weather` — 天气模式列表
- `festivals` — 节日列表（名称、日期、习俗、氛围）
- `descriptions` — 环境描写参考文本

## 八、系统设置

**文件：** `backend/api/settings_api.py`（第 1-261 行）
**前缀：** `/api/settings`（顶级路由，无 story_id）

### 端点清单

```
GET    /api/settings/api              → 获取 API 设置
PUT    /api/settings/api              → 更新 API 设置
POST   /api/settings/api/test         → 测试 API 连接
GET    /api/settings/prompt           → 获取 Prompt 设置
PUT    /api/settings/prompt           → 更新 Prompt 设置
GET    /api/settings/params           → 获取生成参数
PUT    /api/settings/params           → 更新生成参数
```

### 存储方式

与其他模块不同，系统设置使用 JSON 文件而非数据库存储：

```
文件路径：backend/data/settings.json

内容结构：
{
  "provider": "deepseek",          // LLM 提供商
  "api_key": "sk-xxx",             // API Key
  "base_url": "https://...",       // API 地址
  "model": "deepseek-chat",        // 模型名称
  "system_prompt": "...",          // 系统提示词
  "chapter_prompt": "...",         // 章节生成提示词
  "extract_prompt": "...",         // 信息提取提示词
  "temperature": 0.7,              // 生成温度
  "max_tokens": 4096,              // 最大 token 数
  "top_p": 1.0                     // Top P 采样
}
```

## 九、特征管理相关

### 9.1 特征定义管理（`api/features.py`，第 1-423 行）

**前缀：** `/api/stories/{story_id}/features`

```
GET    /api/stories/{sid}/features                        → 特征定义列表
GET    /api/stories/{sid}/features/groups/tree            → 特征组树形结构
POST   /api/stories/{sid}/features                        → 创建特征定义
PUT    /api/stories/{sid}/features/{fid}                  → 更新特征定义
DELETE /api/stories/{sid}/features/{fid}                  → 删除特征定义
POST   /api/stories/{sid}/features/import                 → 批量导入
```

### 9.2 特征组-特征关联（`api/feature_group_features.py`，第 1-470 行）

**前缀：** `/api/stories/{story_id}/feature-group-features`

```
GET    /api/stories/{sid}/feature-group-features/groups/{gid}/features       → 组下所有特征
GET    /api/stories/{sid}/feature-group-features/features/{fid}/groups       → 特征所属的组
POST   /api/stories/{sid}/feature-group-features/bind                        → 绑定（单个）
POST   /api/stories/{sid}/feature-group-features/bind-batch                  → 批量绑定
DELETE /api/stories/{sid}/feature-group-features/unbind                      → 解绑
PUT    /api/stories/{sid}/feature-group-features/groups/{gid}/features       → 全量替换
DELETE /api/stories/{sid}/feature-group-features/groups/{gid}/features       → 清空绑定
```

### 9.3 章节管理（`api/chapters.py`，第 1-274 行）

**前缀：** `/api/stories/{story_id}/chapters`

```
GET    /api/stories/{sid}/chapters              → 章节列表
GET    /api/stories/{sid}/chapters/{cid}        → 章节详情
PUT    /api/stories/{sid}/chapters/{cid}        → 更新章节
DELETE /api/stories/{sid}/chapters/{cid}        → 删除章节
```

章节状态：`draft → saved → published`
