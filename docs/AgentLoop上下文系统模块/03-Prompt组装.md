# Prompt 组装模块 — 分段装配策略

## 概述

`assemble_system_prompt()` 函数位于 `prompt_assembler.py:99-202`，是 System Prompt 的组装工厂。它接收 `lightweight_builder.build_context()` 产出的上下文字典，输出完整的 System Prompt 字符串。

## 为什么需要分段装配？

一个 System Prompt 的本质是 LLM 的"工作记忆"。如果所有内容不分轻重地混合在一起，LLM 会难以区分"这是原则"和"这是当前状态"。分段装配让每个部分有独立的语义边界，并通过空行分隔强化段落间的切换。

```
数据采集 → 文本组装，两阶段分离设计:

  lightweight_builder.build_context() → 产出 15 项原始数据（Dict）
              ↓
  prompt_assembler.assemble_system_prompt() → 消费这些数据，组装成字符串
              ↓
  生成的字符串作为 FastAPI Chat 接口的 system_prompt 参数发送给 LLM
```

这种设计让采集逻辑和排版逻辑可以独立修改。如果将来需要改成 Jinja2 模板或其他格式，只需改组装器。

## 分段装配策略（8 段）

`assemble_system_prompt()` 生成的字符串由 8 个 section 组成，用 `\n\n`（双换行）拼接：

```
装配顺序（由上到下）:

  1. _build_identity_section()         身份和原则（固定）
  2. _build_tools_section()            工具说明（固定）
  3. _build_story_state_section()      故事状态（动态）
  4. _build_recent_chapters_section()  最近章节（动态）
  5. _build_time_section()             时间信息（动态）—— Phase 5 新增
  6. _build_scene_context_section()    可用场景与特殊时段（动态）—— Phase 5 新增
  7. _build_indexes_section()          索引信息（动态）
  8. _build_output_format_section()    输出格式（固定）
```

### 为什么固定部分在两头，动态部分在中间？

利用 LLM 的 **primacy + recency effect**（首因效应+近因效应）：

```
  ┌────────────────────────────┐  ← 开头：LLM 记得最牢
  │ 身份和原则（固定）           │     原则和工具定义放在这里，LLM 不会忘记
  │ 工具说明（固定）             │
  ├────────────────────────────┤  ← 中间：动态情境信息
  │ 故事状态（动态）             │
  │ 最近章节（动态）             │
  │ 时间信息（动态 — Phase 5）  │
  │ 可用场景与特殊时段（动态）    │
  │ 索引信息（动态）             │
  ├────────────────────────────┤  ← 结尾：LLM 刚读过
  │ 输出格式（固定）             │     输出格式放在这里，LLM 输出前刚读到
  └────────────────────────────┘
```

## 固定段 vs 动态段

### 固定段（每轮都带，内容不变）

| Section | 函数 | 位置 | 说明 |
|---------|------|------|------|
| 身份和原则 | `_build_identity_section()` | `prompt_assembler.py:205-228` | 从 settings.json 读取 `system_prompt`，加上 5 条创作原则 |
| 工具说明 | `_build_tools_section()` | `prompt_assembler.py:231-264` | 工具使用指引，不列签名 |
| 输出格式 | `_build_output_format_section()` | `prompt_assembler.py:493-512` | 章节标题+正文+摘要的固定结构 |

### 动态段（每轮变化，视上下文而定）

| Section | 函数 | 位置 | 数据来源 |
|---------|------|------|---------|
| 故事状态 | `_build_story_state_section()` | `prompt_assembler.py:267-349` | `context["story_name"]` 等 |
| 最近章节 | `_build_recent_chapters_section()` | `prompt_assembler.py:352-374` | `context["recent_chapters"]` |
| 时间信息 | `_build_time_section()` | `prompt_assembler.py:515-598` | `context["time_summary"]` |
| 可用场景 | `_build_scene_context_section()` | `prompt_assembler.py:443-490` | `context["available_scenes"]` 等 |
| 索引信息 | `_build_indexes_section()` | `prompt_assembler.py:377-440` | `context["rules_index"]` 等 |

## 工具说明段的演变

这是系统设计的一个关键决策。`_build_tools_section()` 的实现很简单（`prompt_assembler.py:256-264`）：

```python
return """
## 可用工具

⚠️ 重要：不需要在写作前批量查询角色。「当前可用角色」列表已足够...

可用工具包括：get_character、get_location、get_item、search_memories...

工具已通过 API 原生 function calling 提供，直接使用即可。
""".strip()
```

### 为什么不在 Prompt 中列出完整的工具签名？

这是一个有意的设计决策。工具定义已经通过 FastAPI Chat 接口的 `tools` 参数以原生 function calling 格式传递给 LLM（即 API 层面的 JSON Schema 定义）。如果在 System Prompt 的文本中也列出工具签名：

1. **浪费 token** — OpenAI 格式的 tool definition 通常 200-500 tokens/个
2. **可能混淆 LLM** — LLM 可能误以为应该在文本中输出工具调用（如 "function: get_character(name='林远')"），而不是通过 API 的 tool_use 机制调用

所以只在 System Prompt 中提供"使用指引"：
- 有哪些工具（目录）
- 什么时候该用什么工具
- 不要批量查全部数据（控制 token 消耗）

工具的实际定义通过 API 参数传递：

```
API 调用栈:
  chat.py:893  →  llm_client.chat(tools=STORY_TOOLS, ...)
                          ↓
                API 层面的原生 tool_use 机制
                          ↓
                LLM 通过 JSON Schema 知道工具参数格式
```

## 故事状态段的 available_characters 优先级规则

`_build_story_state_section()` 中（`prompt_assembler.py:332-348`）有一个关键的优先级设计：

```
┌─ 有 NPCSchedule 数据? ──→ 显示 available_characters（过滤后的精确列表）
│                           格式: "林远(修炼)@练功房"
│
└─ 无 NPCSchedule 数据? ──→ 降级到 active_characters（全量角色列表）
                            格式: "林远"（仅名称）
```

为什么优先显示过滤后的列表？因为 LLM 的注意力有限。给"当前在练功房的有林远"比"林远、张三、李四..."精确得多。

为什么保留降级方案？因为不是所有故事都配置了 NPCSchedule。对于那些没有日程的简单故事，`active_characters` 提供了基本的角色索引。

## System Prompt 最终结构（完整示例）

```
你是一位专业的故事写作助手。

【创作原则】
- 保持一致性...

## 可用工具

⚠️ 重要：不需要在写作前批量查询角色...

## 当前故事：修仙传

## 主角：林远
⚠️ 核心身份锚定（绝对不能违背）：年龄=18，性别=男，身份=弟子
使用 `get_character('林远')` 获取详细信息

## 当前场景：青石村
使用 `get_location('青石村')` 获取详细信息

## 当前可用角色（按时间+场景过滤）
- 林远(修炼)@练功房
- 清虚道人(讲道)@讲经堂

## 最近章节摘要

### 第1章 青石村的黎明
【摘要内容...】

## 当前时间

- 时间：玄黄纪元 第1年 春 3月15日 morning
- 总天数：第1天
- 当前章节：第1章

时间工具：...

## 当前可用场景

- 练功房
- 藏经阁
> 月圆之夜，桂花飘香，思乡之情涌上心头

## 可用写作规则

- [style] 文风要求
使用 `get_writing_rule('规则名')` 获取完整内容

## 角色记忆索引
- 林远（5条记忆）
使用 `search_memories('关键词')` 搜索相关记忆

## 伏笔状态
- 待激活：2个
...

## 输出格式

# 章节标题

（正文内容）

---

章节摘要：（简要总结...）
```
