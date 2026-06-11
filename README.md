# AI 故事编写引擎 - 使用指南

## 快速开始

### 1. 启动后端

```bash
cd backend
python -m uvicorn main:app --host 127.0.0.1 --port 11259
```

启动成功后访问 http://127.0.0.1:11259/docs 查看 API 文档。

### 2. 启动前端

```bash
cd frontend
npm run dev
```

启动成功后访问 http://localhost:5173 进入系统。

### 3. 配置 LLM API

首次使用需要配置 LLM API：

1. 打开系统设置页面
2. 选择 API 提供商（DeepSeek / OpenAI / 自定义）
3. 输入 API Key
4. 输入 API 地址（如果不是官方）
5. 选择模型
6. 点击"测试连接"验证配置

**DeepSeek 配置示例**：
```
提供商：deepseek
API Key：sk-xxx
API 地址：https://api.deepseek.com
模型：deepseek-chat
```

**OpenAI 配置示例**：
```
提供商：openai
API Key：sk-xxx
API 地址：https://api.openai.com
模型：gpt-4
```

---

## 使用流程

### 第一步：创建故事

1. 点击"创建新故事"
2. 输入故事名称和简介
3. 点击"创建"

### 第二步：配置特征定义

特征定义决定了角色、场景、物品有哪些属性。

1. 进入故事详情页
2. 点击"特征定义"
3. 创建特征组（如：基础信息、外貌、能力）
4. 在特征组下创建特征（如：姓名、年龄、武功境界）

**特征类型**：
- text — 文本（如：姓名、描述）
- number — 数字（如：年龄、生命值）
- boolean — 布尔（如：是否已婚）
- enum — 枚举（如：性别、境界）
- list — 列表（如：持有物品、掌握技能）

### 第三步：创建角色

1. 进入角色管理页面
2. 点击"创建角色"
3. 填写角色信息（名称、类型、描述）
4. 编辑角色特征值

**角色类型**：
- protagonist — 主角
- npc — NPC

### 第四步：创建场景

1. 进入场景管理页面
2. 点击"创建场景"
3. 填写场景信息（名称、描述、类型）
4. 设置父场景（支持层级结构）
5. 编辑场景特征值

### 第五步：创建物品

1. 进入物品管理页面
2. 点击"创建物品"
3. 填写物品信息（名称、描述、类型）
4. 编辑物品特征值
5. 设置持有者

### 第六步：开始编写

1. 进入故事编写页面
2. 输入编写指令（如："写一个开篇，主角是一个山村少年"）
3. 点击"发送"
4. 等待 AI 生成内容
5. 查看生成的章节内容
6. 点击"确认保存"
7. 查看提取的信息（新角色、新场景、新物品）
8. 确认保存提取的信息

---

## 功能说明

### 故事编写对话

故事编写对话是核心功能，支持：

- **流式生成** — 实时显示 AI 生成的内容
- **信息提取** — 自动从章节中提取新角色、新场景、新物品
- **一致性检查** — 检测与已有内容的冲突
- **自动创建** — 确认后自动创建新实体

### 角色管理

- 创建、编辑、删除角色
- 管理角色特征值
- 管理角色关系
- 批量导入角色（JSON 格式）

### 场景管理

- 创建、编辑、删除场景
- 支持层级结构（父子场景）
- 管理场景特征值
- 批量导入场景（JSON 格式）

### 物品管理

- 创建、编辑、删除物品
- 管理物品特征值
- 管理物品持有者

### 关系管理

- 创建、删除角色关系
- 支持多重关系（既是父子也是师徒）
- 关系类型可配置

### 伏笔管理

- 创建、编辑、删除伏笔
- 伏笔状态：待激活 → 已就绪 → 已激活
- 支持激活条件配置

### 任务管理

- 创建、编辑、删除任务
- 任务状态：锁定 → 就绪 → 进行中 → 完成 / 失败
- 支持前置条件、截止时间

### 事件管理

- 创建、编辑、删除事件
- 事件状态：待处理 → 进行中 → 已解决 / 已放弃
- 支持触发条件配置

---

## 批量导入

### 导入角色

支持 JSON 格式批量导入角色：

```json
{
  "characters": [
    {
      "name": "林远",
      "type": "protagonist",
      "description": "一个普通的山村少年",
      "features": {
        "feature_name": "林远",
        "feature_age": 18
      }
    },
    {
      "name": "清虚道人",
      "type": "npc",
      "description": "青云宗长老",
      "features": {
        "feature_name": "清虚道人",
        "feature_age": 200
      }
    }
  ]
}
```

### 导入场景

支持 JSON 格式批量导入场景：

```json
{
  "locations": [
    {
      "name": "青石村",
      "description": "林远出生的小村庄",
      "features": {
        "feature_name": "青石村"
      }
    },
    {
      "name": "青云宗",
      "description": "修仙界著名宗门",
      "features": {
        "feature_name": "青云宗"
      }
    }
  ]
}
```

### 导入特征定义

支持 JSON 和 CSV 格式批量导入特征定义：

**JSON 格式**：
```json
{
  "feature_definitions": [
    {
      "id": "group_basic",
      "name": "基础信息",
      "definition_type": "group",
      "applies_to": ["all"]
    },
    {
      "id": "feature_name",
      "name": "名称",
      "definition_type": "feature",
      "parent_id": "group_basic",
      "data_type": "text"
    }
  ]
}
```

**CSV 格式**：
```csv
id,name,type,parent_id,applies_to,data_type
group_basic,基础信息,group,,all,
feature_name,名称,feature,group_basic,,text
feature_age,年龄,feature,group_basic,,number
```

---

## 配置文件

### 系统配置

系统配置存储在 `backend/data/settings.json`：

```json
{
  "provider": "deepseek",
  "api_key": "sk-xxx",
  "base_url": "https://api.deepseek.com",
  "model": "deepseek-chat",
  "system_prompt": "你是一个故事编写助手...",
  "chapter_prompt": "请根据以下要求生成章节内容...",
  "extract_prompt": "请从以下内容中提取结构化信息...",
  "temperature": 0.7,
  "max_tokens": 4096,
  "top_p": 1.0
}
```

### 故事配置

每个故事的配置存储在 `backend/data/stories/{story_id}/config/` 目录下。

---

## 数据存储

### 目录结构

```
backend/data/
├── main.db                    # 主数据库（故事列表）
├── settings.json              # 系统配置
├── stories/
│   ├── {story_id}/
│   │   ├── story.db           # 故事数据库
│   │   ├── vectors/           # 向量索引
│   │   └── config/            # 故事配置
│   └── ...
└── chroma/                    # ChromaDB 数据
```

### 数据库表

每个故事有独立的 SQLite 数据库，包含以下表：

- chapters — 章节
- characters — 角色
- locations — 场景
- items — 物品
- feature_definitions — 特征定义
- entity_features — 特征值
- character_relationships — 角色关系
- character_memories — 角色记忆
- foreshadows — 伏笔
- quests — 任务
- events — 事件
- writing_rules — 写作规则

---

## 常见问题

### Q: 如何备份数据？

A: 复制 `backend/data/` 目录即可。

### Q: 如何迁移数据？

A: 复制整个 `backend/data/` 目录到新服务器。

### Q: 支持哪些 LLM？

A: 支持所有兼容 OpenAI API 格式的 LLM，包括：
- DeepSeek
- OpenAI
- Claude（通过兼容层）
- 本地模型（如 Ollama）

### Q: 如何自定义写作规则？

A: 在故事设置页面的"写作规则"中添加规则，支持 Markdown 格式。

### Q: 如何批量导入数据？

A: 在角色/场景/物品管理页面点击"批量导入"按钮，支持 JSON 格式。

### Q: 如何导出故事？

A: 在故事详情页点击"导出"按钮，可导出为 JSON 格式。

---

## 技术栈

### 后端

- Python 3.12
- FastAPI
- SQLAlchemy
- SQLite
- ChromaDB
- sentence-transformers

### 前端

- React 18
- TypeScript
- Ant Design 5
- Tailwind CSS
- Zustand
- Vite 5

### 部署

- Nginx（反向代理）
- HTTPS（自签名证书）

---

## 端口配置

| 服务 | 端口 | 说明 |
|------|------|------|
| 后端 API | 11259 | FastAPI 服务 |
| 前端开发 | 5173 | Vite 开发服务器 |
| Nginx | 443 | HTTPS 访问 |

---

## 开发相关

### 项目结构

```
ai-story-engine/
├── backend/
│   ├── api/                # API 路由
│   ├── modules/            # 模块（common, llm, vector, context）
│   ├── main.py             # FastAPI 入口
│   ├── config.py           # 配置
│   └── requirements.txt    # 依赖
│
├── frontend/
│   ├── src/
│   │   ├── api/            # API 封装
│   │   ├── stores/         # 状态管理
│   │   ├── pages/          # 页面组件
│   │   └── App.tsx         # 路由配置
│   └── package.json
│
├── docs/                   # 文档
│   ├── 架构设计.md
│   ├── 数据库表设计.md
│   ├── 功能清单.md
│   ├── 功能流程详解.md
│   ├── 开发计划.md
│   └── 模块化开发方式.md
│
└── README.md
```

### 启动命令

```bash
# 后端
cd backend
python -m uvicorn main:app --host 127.0.0.1 --port 11259

# 前端
cd frontend
npm run dev
```

### API 文档

访问 http://127.0.0.1:11259/docs 查看完整的 API 文档。
