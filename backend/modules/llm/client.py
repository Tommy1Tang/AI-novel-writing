"""
LLM 客户端模块 — AI 故事编写引擎的核心网络层
=============================================

本模块封装了与大语言模型（LLM）API 的全部交互逻辑，是整个系统与外部 AI 能力之间的桥梁。
所有需要调用大模型生成文本的地方，最终都会经过这里的 LLMClient。

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
一、设计哲学：OpenAI 兼容格式作为统一协议
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

OpenAI 的 Chat Completion API 格式已经事实成为 LLM 行业的通用标准。DeepSeek、
Ollama、vLLM、Claude（通过代理层）等几乎所有主流 LLM 服务都兼容这一格式。
本模块以此格式为统一协议，避免为不同供应商引入多个 SDK。

支持的供应商：
- DeepSeek（默认）  →  https://api.deepseek.com
- OpenAI            →  https://api.openai.com
- 自定义            →  任何兼容 OpenAI API 格式的服务

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
二、调用模式：同步 vs 流式
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

- chat()        同步调用。等待完整响应返回，适合非交互式场景（如实体提取、摘要生成）。
                 返回标准化字典，含 content、tool_calls、finish_reason、usage。

- chat_stream() 流式调用。逐 token 返回，适合需要实时显示的交互式场景（如故事对话）。
                 通过 async generator 逐个 yield 数据块，前端通过 SSE 接收。

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
三、工具调用（Function Calling）
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

LLM 可以返回 tool_calls 指令，告诉系统需要调用哪些外部函数来获取更多信息。
这是 Agent Loop 的基础，让 LLM 可以主动查询角色、场景、记忆等数据。
本模块负责将工具定义传给 API，并在响应中解析出工具调用结果。

注意格式转换：系统内部的工具定义可能来自不同来源（如 Anthropic 风格的
input_schema 格式），在 _build_payload() 中统一转为 OpenAI 的 function 格式。

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
四、配置优先级链（从高到低）
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

  settings.json（用户设置）       ← 最高优先级，通过前端设置页面写入
  ↓
  config.py（代码默认值）          ← 次优先级，Python 代码中的常量
  ↓
  环境变量（.env）                 ← 最低优先级，启动时加载

  settings.json 中的字段会覆盖 config.py 的对应字段。如果 settings.json 不存在或
  缺少某些字段，则回退到 config.py 中的默认值。这种设计让用户可以在不修改代码的
  前提下自定义 LLM 配置。

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
五、单例模式
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

模块底部导出一个全局实例 llm_client = LLMClient()，其他模块直接导入使用。
这样避免在每个调用点都重新创建客户端，也方便统一管理配置缓存。

使用示例：
    from modules.llm import llm_client

    # 同步调用
    response = await llm_client.chat(
        messages=[{"role": "user", "content": "你好"}]
    )
    print(response["content"])

    # 流式调用
    async for chunk in llm_client.chat_stream(
        messages=[{"role": "user", "content": "写一个故事"}]
    ):
        if chunk["type"] == "content":
            print(chunk["content"], end="")
"""

import os
import json
import logging
import asyncio
from typing import AsyncGenerator, Optional, List, Dict, Any

import httpx

from config import settings

logger = logging.getLogger(__name__)

# 用户配置文件路径（通过前端设置页面修改）
SETTINGS_FILE = os.path.join(settings.DATA_DIR, "settings.json")


# ╔══════════════════════════════════════════════════════════════════════════════╗
# ║  配置加载函数                                                              ║
# ║                                                                              ║
# ║  这里是整个 LLM 配置体系的起点。settings.json 是用户通过前端设置页面写入的  ║
# ║  配置文件，它的优先级高于代码中 config.py 的默认值。这样用户可以在不修改    ║
# ║  代码的前提下自由切换 LLM 供应商、模型和参数。                             ║
# ║                                                                              ║
# ║  配置查找链（从高到低）：                                                    ║
# ║  1. settings.json 中的字段（用户在浏览器中设置）                            ║
# ║  2. config.py 中的默认值常量（代码内置）                                    ║
# ║  3. .env 环境变量（极少使用，仅作为兜底）                                  ║
# ║                                                                              ║
# ║  为什么不用环境变量作为主要配置方式？                                        ║
# ║  - 环境变量对非技术用户不友好                                               ║
# ║  - 前端设置页面需要可读写的持久化存储                                       ║
# ║  - JSON 文件格式天然支持前端的设置表单                                      ║
# ║                                                                              ║
# ║  为什么要有异常处理？                                                        ║
# ║  - 文件可能在写入过程中被损坏（突然断电等）                                 ║
# ║  - 用户可能手动编辑导致 JSON 格式错误                                       ║
# ║  - 出现异常时返回空字典，让上游回退到默认配置                               ║
# ╚══════════════════════════════════════════════════════════════════════════════╝
def _load_settings() -> dict:
    """
    从 settings.json 加载用户配置

    用户通过前端设置页面保存的配置会写入此文件，
    优先级高于 config.py 中的默认值。

    注意：这个函数是模块级函数而非 LLMClient 的方法，因为它不依赖客户端状态，
    是纯粹的 IO 读取操作。每次调用都会重新读取文件，确保获取最新配置。
    缓存逻辑在 LLMClient._get_config() 中处理。

    Returns:
        配置字典，文件不存在或解析失败时返回空字典
    """
    if os.path.exists(SETTINGS_FILE):
        try:
            with open(SETTINGS_FILE, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception as e:
            # 异常处理是防御性编程：宁可回退默认配置，也不让整个应用崩溃
            logger.warning(f"Failed to load settings: {e}")
    return {}


# ╔══════════════════════════════════════════════════════════════════════════════╗
# ║  LLMClient 类 — 大模型 API 客户端                                          ║
# ║                                                                              ║
# ║  这个类是系统与所有外部大语言模型的通信入口。它封装了 HTTP 请求的构建、      ║
# ║  发送、响应解析的全流程，对外提供简洁的 chat() 和 chat_stream() 接口。     ║
# ║                                                                              ║
# ║  设计模式：                                                                    ║
# ║  1. 适配器模式 — 将不同供应商的 API 差异屏蔽在 OpenAI 兼容格式之后          ║
# ║  2. 懒加载模式 — 配置在首次调用时加载并缓存，避免启动时不必要的 IO          ║
# ║  3. 单例模式 — 模块级实例 llm_client 供全局复用                             ║
# ║                                                                              ║
# ║  为什么不用 requests 而用 httpx？                                           ║
# ║  FastAPI 基于 asyncio 异步框架，httpx.AsyncClient 是异步 HTTP 客户端，      ║
# ║  不会阻塞事件循环。如果使用同步的 requests，在高并发时会拖慢整个服务器。    ║
# ║                                                                              ║
# ║  为什么设置 120 秒超时？                                                     ║
# ║  长文本生成（如写一个完整的章节）可能需要较长时间。DeepSeek/OpenAI 的        ║
# ║  流式 API 本身不会超时（持续返回 token），但非流式调用需要等待完整响应，     ║
# ║  对于 4000 token 的生成可能耗时 30-60 秒，120 秒是安全的兜底值。            ║
# ╚══════════════════════════════════════════════════════════════════════════════╝
class LLMClient:
    """
    LLM API 客户端

    封装 OpenAI 兼容格式的 API 调用，提供同步和流式两种调用方式。
    支持工具调用（function calling）功能。

    配置来源：
    1. settings.json（用户通过前端设置）
    2. config.py 默认值（代码内置）

    数据流：
    调用方 → chat()/chat_stream() → _build_payload() → httpx POST → API
                                                              ↓
    调用方 ← 标准化响应字典  ←  _parse_response()  ←  httpx response

    Attributes:
        _config: 缓存的配置字典，首次使用时加载
    """

    MAX_RETRIES = 3

    def __init__(self):
        """初始化客户端，配置延迟到首次调用时加载"""
        self._config: Optional[Dict[str, Any]] = None

    # ──────────────────────────────────────────────────────────────────────────
    #  配置管理
    # ──────────────────────────────────────────────────────────────────────────
    #  采用懒加载 + 缓存模式：
    #  - 首次调用 _get_config() 时从 settings.json 和 config.py 合并配置
    #  - 后续调用直接返回缓存，避免重复读取文件
    #  - 用户修改设置后调用 reload_config() 清除缓存
    #
    #  为什么不用 __init__ 加载？
    #  - 有些场景不需要调用 LLM（如只查看故事列表），此时加载配置是浪费
    #  - settings.json 可能在运行时被修改（用户通过前端保存设置）
    #  - 懒加载确保每次读取的都是最新版本
    # ──────────────────────────────────────────────────────────────────────────
    def _get_config(self) -> Dict[str, Any]:
        """
        获取 LLM 配置（带缓存）

        首次调用时从 settings.json 和 config.py 加载配置并缓存，
        后续调用直接返回缓存。调用 reload_config() 可强制刷新。

        配置合并策略：
        - 如果 settings.json 存在且包含某字段，使用该值
        - 否则回退到 settings 模块（config.py 加载后的配置对象）中的默认值
        - base_url 尾部去除 '/'，避免拼接 URL 时产生双斜杠

        Returns:
            配置字典，包含 api_key, base_url, model, temperature, max_tokens
        """
        if self._config is None:
            saved = _load_settings()
            # saved.get("key", default) 实现了配置优先级：
            # saved 中有值 → 优先使用（用户自定义）
            # saved 中无值 → 回退 default（代码默认）
            self._config = {
                "api_key": saved.get("api_key", settings.LLM_API_KEY),
                "base_url": saved.get("base_url", settings.LLM_BASE_URL).rstrip("/"),
                "model": saved.get("model", settings.LLM_MODEL),
                "temperature": saved.get("temperature", 0.7),
                "max_tokens": saved.get("max_tokens", 4096),
            }
        return self._config

    def reload_config(self):
        """
        强制重新加载配置

        当用户通过前端修改设置后，调用此方法清除缓存，
        下次调用 _get_config() 时会重新从文件加载。

        使用场景：
        1. 用户在设置页面修改了 API Key / Base URL / Model
        2. 前端调用 reload API 通知后端
        3. 后端调用 llm_client.reload_config()
        4. 下次 LLM 调用自动使用新配置
        """
        self._config = None

    def _build_headers(self, api_key: str) -> Dict[str, str]:
        """
        构建 HTTP 请求头

        OpenAI 兼容 API 使用 Bearer Token 认证。
        所有兼容服务（DeepSeek、Ollama、vLLM 等）都使用相同的格式。

        Args:
            api_key: API 密钥

        Returns:
            包含 Authorization 和 Content-Type 的请求头字典
        """
        return {
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json",
        }

    # ╔══════════════════════════════════════════════════════════════════════════╗
    # ║  请求体构建（核心方法之一）                                              ║
    # ║                                                                          ║
    # ║  这个方法将高层参数（messages, tools, temperature 等）组装成 OpenAI      ║
    # ║  Chat Completion API 格式的 JSON 请求体。这是调用 LLM 前最关键的一步。  ║
    # ║                                                                          ║
    # ║  关于 messages 格式：                                                    ║
    # ║  [                                                                      ║
    # ║    {"role": "system", "content": "你是一个故事编写助手..."},            ║
    # ║    {"role": "user", "content": "写一个开篇"},                          ║
    # ║    {"role": "assistant", "content": "# 第一章\n\n清晨的阳光..."},        ║
    # ║    {"role": "tool", "tool_call_id": "xxx", "content": "工具返回结果"}   ║
    # ║  ]                                                                      ║
    # ║  - system: 系统提示词，设定 LLM 的身份和行为规则                        ║
    # ║  - user: 用户消息（编写指令）                                           ║
    # ║  - assistant: LLM 的回复（历史对话）                                    ║
    # ║  - tool: 工具调用的返回结果（Agent Loop 中使用）                        ║
    # ║                                                                          ║
    # ║  关于工具格式转换：                                                      ║
    # ║  内部系统可能使用不同风格的工具定义（如 Anthropic 的 input_schema        ║
    # ║  格式 vs OpenAI 的 function 格式）。这里统一检测并转换。                 ║
    # ║                                                                          ║
    # ║  关于参数覆盖：                                                          ║
    # ║  temperature 和 max_tokens 允许调用方传参覆盖默认配置，这对不同场景      ║
    # ║  很重要：实体提取用低 temperature（0.3，更确定性），创意写作用            ║
    # ║  高 temperature（0.7-0.9，更有创意）。                                 ║
    # ╚══════════════════════════════════════════════════════════════════════════╝
    def _build_payload(
        self,
        messages: List[Dict[str, Any]],
        model: str,
        tools: Optional[List[Dict[str, Any]]] = None,
        tool_choice: Optional[Any] = None,
        temperature: Optional[float] = None,
        max_tokens: Optional[int] = None,
        stream: bool = False,
    ) -> Dict[str, Any]:
        """
        构建 API 请求体

        将调用参数组装为 OpenAI API 格式的请求体。
        未指定的参数使用配置文件中的默认值。

        Args:
            messages: 对话消息列表，格式 [{role, content}, ...]
            model: 模型名称
            tools: 工具定义列表（用于 function calling）
            tool_choice: 工具选择策略（"auto"/"none"/{"type":"function","function":{"name":"xxx"}}）
            temperature: 温度参数（0-2，越高越随机）
            max_tokens: 最大生成 token 数
            stream: 是否流式返回

        Returns:
            API 请求体字典（可直接 json.dumps 后发送）
        """
        config = self._get_config()

        # ── 基础参数：无论是否流式都需要 ──
        payload: Dict[str, Any] = {
            "model": model,
            "messages": messages,
            # 注意：如果调用方显式传了 None，我们用默认值
            # 如果调用方显式传了 0（有效值），我们使用 0
            "temperature": temperature if temperature is not None else config["temperature"],
            "max_tokens": max_tokens if max_tokens is not None else config["max_tokens"],
            "stream": stream,
        }

        # ── 工具调用配置 ──
        # 工具定义在 Agent Loop 中使用，让 LLM 可以调用外部函数获取信息
        if tools:
            converted_tools = []
            for tool in tools:
                # 处理不同的工具定义格式
                if "input_schema" in tool:
                    # Anthropic 格式 → OpenAI 格式
                    # Anthropic 使用 input_schema 字段，OpenAI 使用 function.parameters
                    # 这里做兼容转换，让同一套工具定义可以用于不同 API
                    converted_tools.append({
                        "type": "function",
                        "function": {
                            "name": tool["name"],
                            "description": tool.get("description", ""),
                            "parameters": tool["input_schema"]
                        }
                    })
                elif "function" in tool:
                    # 已经是 OpenAI 标准的 function 格式，直接使用
                    converted_tools.append(tool)
                else:
                    # 未知格式：不转换，直接传递
                    # 这可能来自第三方工具定义，直接交给 API 处理
                    converted_tools.append(tool)
            payload["tools"] = converted_tools

        # tool_choice 控制 LLM 是否必须调用工具
        # "auto"  = LLM 自行决定
        # "none"  = 禁止调用工具
        # {"type":"function","function":{"name":"xxx"}} = 强制调用指定工具
        if tool_choice is not None:
            payload["tool_choice"] = tool_choice

        return payload

    # ╔══════════════════════════════════════════════════════════════════════════╗
    # ║  同步调用 chat()                                                         ║
    # ║                                                                          ║
    # ║  这是非流式调用入口。发送完整请求，等待 API 返回完整响应后一次性解析。   ║
    # ║  适用于不需要实时展示的场景：                                            ║
    # ║  - 实体提取（从章节中提取角色、场景、物品）                              ║
    # ║  - 章节摘要生成                                                          ║
    # ║  - 一致性检查                                                            ║
    # ║  - 工具调用循环中的 LLM 调用（Agent Loop）                               ║
    # ║                                                                          ║
    # ║  数据流：                                                                ║
    # ║  调用方传入 messages + tools                                             ║
    # ║    → _build_payload() 组装请求体                                        ║
    # ║    → httpx.AsyncClient.post() 发送 HTTP 请求                            ║
    # ║    → 等待 API 返回完整 JSON 响应                                        ║
    # ║    → _parse_response() 解析为标准化格式                                 ║
    # ║    → 返回 {"content": "...", "tool_calls": [...], "finish_reason": "..."} ║
    # ║                                                                          ║
    # ║  关于返回值中的 tool_calls：                                              ║
 # ║  当 LLM 认为需要外部信息时，会返回 tool_calls 而不是 content。            ║
    # ║  每个 tool_call 包含：                                                   ║
    # ║  - id: 唯一标识（用于关联 tool 角色的回复）                              ║
    # ║  - type: 固定为 "function"                                               ║
    # ║  - function.name: 要调用的工具名                                        ║
    # ║  - function.arguments: 参数字符串（JSON 格式，需要 json.loads）          ║
    # ║                                                                          ║
    # ║  Agent Loop 中，调用方需要：                                              ║
    # ║  1. 检查 response["tool_calls"] 是否有值                                 ║
    # ║  2. 如果有，执行工具并将结果以 tool 角色追加回 messages                  ║
    # ║  3. 再次调用 chat()，让 LLM 基于工具结果继续生成                        ║
    # ╚══════════════════════════════════════════════════════════════════════════╝
    async def chat(
        self,
        messages: List[Dict[str, Any]],
        tools: Optional[List[Dict[str, Any]]] = None,
        tool_choice: Optional[Any] = None,
        temperature: Optional[float] = None,
        max_tokens: Optional[int] = None,
        model: Optional[str] = None,
    ) -> Dict[str, Any]:
        """
        同步调用 LLM（等待完整响应）

        发送请求到 LLM API 并等待完整响应返回。适用于不需要实时显示的场景。

        Args:
            messages: 对话历史，格式 [{"role": "user/assistant/system/tool", "content": "..."}]
            tools: 工具定义列表（可选，用于 function calling）
            tool_choice: 工具选择策略（可选）
            temperature: 温度参数（可选，覆盖默认配置）
            max_tokens: 最大 token 数（可选，覆盖默认配置）
            model: 模型名称（可选，覆盖默认配置）

        Returns:
            标准化响应字典：
            - content: 文本内容（无工具调用时）
            - tool_calls: 工具调用列表（有工具调用时），格式见 _parse_response
            - finish_reason: 结束原因（"stop"/"tool_calls"/"length"/"none"）
            - usage: token 用量统计（含 prompt_tokens, completion_tokens）

        Raises:
            ValueError: API key 未配置
            httpx.HTTPStatusError: API 返回错误状态码
            httpx.ConnectError: 网络连接失败
        """
        config = self._get_config()
        api_key = config["api_key"]
        base_url = config["base_url"]
        use_model = model or config["model"]

        # ── API key 校验 ──
        # 如果没有配置 API key，前端设置页面会提示用户配置
        # 这里抛出 ValueError，由上层（API 路由层）捕获并转为 HTTP 400 响应
        if not api_key:
            raise ValueError("API key not configured. Please set it in Settings.")

        # ── 构建请求 ──
        # URL 固定为 /chat/completions，这是 OpenAI 兼容 API 的统一端点
        url = f"{base_url}/chat/completions"
        headers = self._build_headers(api_key)
        payload = self._build_payload(
            messages=messages,
            model=use_model,
            tools=tools,
            tool_choice=tool_choice,
            temperature=temperature,
            max_tokens=max_tokens,
            stream=False,
        )

        # ── 发送请求（含自动重试）──
        # 仅对网络层异常（超时/连接失败）重试，HTTP 错误直接抛出
        # 重试间隔：1s → 2s → 4s（指数退避）
        last_error = None
        for attempt in range(self.MAX_RETRIES):
            try:
                async with httpx.AsyncClient(timeout=120.0) as client:
                    response = await client.post(url, headers=headers, json=payload)
                    response.raise_for_status()
                    data = response.json()
                    break
            except (httpx.TimeoutException, httpx.ConnectError) as e:
                last_error = e
                if attempt == self.MAX_RETRIES - 1:
                    raise
                sleep_time = 2 ** attempt  # 1s, 2s, 4s
                logger.warning(
                    f"LLM request failed (attempt {attempt + 1}/{self.MAX_RETRIES}): {e}, "
                    f"retrying in {sleep_time}s"
                )
                await asyncio.sleep(sleep_time)

        # ── 解析响应 ──
        # 将 OpenAI API 原始响应转为内部标准格式
        return self._parse_response(data)

    # ╔══════════════════════════════════════════════════════════════════════════╗
    # ║  流式调用 chat_stream() — SSE 逐 token 传输                             ║
    # ║                                                                          ║
    # ║  这是流式调用入口。通过 SSE（Server-Sent Events）协议逐块接收 LLM 响应。 ║
    # ║  适用于需要实时显示生成内容的交互式场景。                                ║
    # ║                                                                          ║
    # ║  SSE 协议简介：                                                          ║
    # ║  SSE 是 HTTP 长连接的一种，服务端可以持续向客户端推送数据。              ║
    # ║  格式非常简单：每行以 "data: " 开头，空行分隔事件：                      ║
    # ║    data: {"type": "content", "content": "第一章"}                       ║
    # ║    <空行>                                                                ║
    # ║    data: {"type": "content", "content": "\n\n清晨"}                     ║
    # ║    <空行>                                                                ║
    # ║    data: [DONE]                                                         ║
    # ║    <空行>                                                                ║
    # ║  前端通过 EventSource API 或 fetch + ReadableStream 解析。               ║
    # ║                                                                          ║
    # ║  流式响应 vs 非流式响应：                                                ║
    # ║  非流式响应：等待 LLM 生成完整内容后一次性返回整个 JSON                 ║
    # ║  流式响应：LLM 每生成一个 token 就通过 SSE 推送一次                     ║
    # ║  流式的优点：用户不需要等待全部生成完成即可开始阅读                     ║
    # ║  流式的代价：tool_calls 的分片到达，需要缓冲区累积                       ║
    # ║                                                                          ║
    # ║  数据流：                                                                ║
    # ║  调用方传入 messages + tools                                             ║
    # ║    → stream=True 的请求体                                               ║
    # ║    → httpx client.stream() 建立长连接                                   ║
    # ║    → 逐行读取 SSE 数据流                                                ║
    # ║    → 解析每行 data: {...} JSON                                           ║
    # ║    → yield {"type": "content", "content": "token"} 逐个返回             ║
    # ║    → 遇到 [DONE] 标记结束                                               ║
    # ║                                                                          ║
    # ║  tool_calls 分片累积（重要）：                                           ║
    # ║  在流式 API 中，tool_calls 的字段（id、name、arguments）可能分多个       ║
    # ║  chunk 到达。例如：                                                      ║
    # ║    chunk 1: {"tool_calls": [{"index": 0, "id": "call_xxx"}]}            ║
    # ║    chunk 2: {"tool_calls": [{"index": 0, "function": {"name": "get_"}}]} ║
    # ║    chunk 3: {"tool_calls": [{"index": 0, "function": {"arguments": "{\"}}]} ║
    # ║  我们需要按 index 累积这些分片，等 finish_reason 为 tool_calls 时输出。  ║
    # ╚══════════════════════════════════════════════════════════════════════════╝
    async def chat_stream(
        self,
        messages: List[Dict[str, Any]],
        tools: Optional[List[Dict[str, Any]]] = None,
        tool_choice: Optional[Any] = None,
        temperature: Optional[float] = None,
        max_tokens: Optional[int] = None,
        model: Optional[str] = None,
    ) -> AsyncGenerator[Dict[str, Any], None]:
        """
        流式调用 LLM（逐块返回响应）

        通过 SSE（Server-Sent Events）协议逐块接收 LLM 响应，
        适用于需要实时显示生成内容的场景。

        Args:
            messages: 对话历史
            tools: 工具定义列表（可选）
            tool_choice: 工具选择策略（可选）
            temperature: 温度参数（可选）
            max_tokens: 最大 token 数（可选）
            model: 模型名称（可选）

        Yields:
            流式响应块，格式：
            - {"type": "content",        "content": "文本片段"}     ← 文本内容
            - {"type": "tool_calls",     "tool_calls": [...]}      ← 工具调用（累积完成）
            - {"type": "done",           "finish_reason": "stop"}  ← 生成结束
        """
        config = self._get_config()
        api_key = config["api_key"]
        base_url = config["base_url"]
        use_model = model or config["model"]

        if not api_key:
            raise ValueError("API key not configured. Please set it in Settings.")

        url = f"{base_url}/chat/completions"
        headers = self._build_headers(api_key)
        payload = self._build_payload(
            messages=messages,
            model=use_model,
            tools=tools,
            tool_choice=tool_choice,
            temperature=temperature,
            max_tokens=max_tokens,
            stream=True,
        )

        # ── tool_calls 分片累积缓冲区 ──
        # 流式 API 中 tool_calls 是增量到达的，需要按 index 索引分组累积。
        # 例如同一个工具调用的 id、name、arguments 可能分 5 个 chunk 到达。
        # 缓冲区结构：{index: {"id": "...", "type": "function", "function": {"name": "", "arguments": ""}}}
        # 当 finish_reason == "tool_calls" 时，合并输出并清空缓冲区。
        tool_calls_buffer: Dict[int, Dict[str, Any]] = {}

        # ── 建立 SSE 流式连接 ──
        # 使用 client.stream 而非 client.post 来逐行读取响应体
        async with httpx.AsyncClient(timeout=120.0) as client:
            async with client.stream("POST", url, headers=headers, json=payload) as response:
                response.raise_for_status()

                # ── 逐行解析 SSE 数据流 ──
                async for line in response.aiter_lines():
                    if not line:
                        continue

                    # ── 解析 SSE 格式 ──
                    # OpenAI 兼容 API 的 SSE 格式为 "data: {json}\n\n"
                    # 处理 data: 前缀（带空格和不带空格两种变体）
                    if line.startswith("data: "):
                        data_str = line[6:]
                    elif line.startswith("data:"):
                        data_str = line[5:]
                    else:
                        continue

                    data_str = data_str.strip()

                    # ── [DONE] 标记 ──
                    # 这是 OpenAI 流式响应的结束标记，表示所有 chunk 已发送完毕
                    if data_str == "[DONE]":
                        yield {"type": "done", "finish_reason": "stop"}
                        break

                    # ── 尝试解析 JSON ──
                    # 极少数情况下可能收到空行或非 JSON 行，直接跳过
                    try:
                        chunk = json.loads(data_str)
                    except json.JSONDecodeError:
                        continue

                    choices = chunk.get("choices", [])
                    if not choices:
                        continue

                    # choices[0].delta 包含本 chunk 的增量内容
                    delta = choices[0].get("delta", {})
                    finish_reason = choices[0].get("finish_reason")

                    # ── 文本内容增量 ──
                    # 每次 yield 一个 token（或几个 token），前端逐步追加显示
                    if "content" in delta and delta["content"]:
                        yield {"type": "content", "content": delta["content"]}

                    # ── tool_calls 增量处理（分片累积） ──
                    # 流式 API 中，工具调用的完整信息分散在多个 chunk 中：
                    # chunk 1: delta.tool_calls[0].index=0, id="call_xxx"
                    # chunk 2: delta.tool_calls[0].index=0, function.name="get_character"
                    # chunk 3: delta.tool_calls[0].index=0, function.arguments='{"name":'
                    # chunk 4: delta.tool_calls[0].index=0, function.arguments='"林远"}'
                    # 我们需要在 finish_reason == "tool_calls" 时再输出完整结果
                    if "tool_calls" in delta:
                        for tc in delta["tool_calls"]:
                            idx = tc.get("index", 0)
                            if idx not in tool_calls_buffer:
                                tool_calls_buffer[idx] = {
                                    "id": tc.get("id", ""),
                                    "type": "function",
                                    "function": {"name": "", "arguments": ""},
                                }
                            buf = tool_calls_buffer[idx]
                            # 累积各字段（可能分多片到达）
                            if tc.get("id"):
                                buf["id"] = tc["id"]
                            func = tc.get("function", {})
                            if func.get("name"):
                                buf["function"]["name"] = func["name"]
                            if func.get("arguments"):
                                # 关键操作：字符串拼接累积 arguments
                                buf["function"]["arguments"] += func["arguments"]

                    # ── 流结束处理 ──
                    if finish_reason == "tool_calls" and tool_calls_buffer:
                        # 将累积的 tool_calls 按 index 排序后输出
                        yield {
                            "type": "tool_calls",
                            "tool_calls": [tool_calls_buffer[i] for i in sorted(tool_calls_buffer.keys())],
                        }
                        tool_calls_buffer.clear()

                    if finish_reason == "stop":
                        yield {"type": "done", "finish_reason": "stop"}

    # ╔══════════════════════════════════════════════════════════════════════════╗
    # ║  响应解析器 _parse_response()                                           ║
    # ║                                                                          ║
    # ║  将 OpenAI API 的原始响应转换为内部标准格式。这样做的好处：              ║
    # ║  1. 屏蔽 API 差异 —— 如果未来更换供应商，只需改这里                    ║
    # ║  2. 统一返回值格式 —— 调用方不需要关心原始 JSON 的结构                   ║
    # ║  3. 提供默认值 —— 即使是空响应也能返回有效结构                          ║
    # ║                                                                          ║
    # ║  OpenAI 原始响应格式（非流式）：                                         ║
    # ║  {                                                                      ║
    # ║    "id": "chatcmpl-xxx",                                               ║
    # ║    "choices": [{                                                        ║
    # ║      "message": {"role": "assistant", "content": "...",                ║
    # ║        "tool_calls": [...]},                                            ║
    # ║      "finish_reason": "stop"                                            ║
    # ║    }],                                                                  ║
    # ║    "usage": {"prompt_tokens": 100, "completion_tokens": 200}           ║
    # ║  }                                                                      ║
    # ║                                                                          ║
    # ║  本函数提取其中的关键字段，统一返回：                                    ║
    # ║  - content: 文本内容（可能为空字符串，如果 LLM 只返回了工具调用）        ║
    # ║  - tool_calls: 工具调用列表（可能是 None）                              ║
    # ║  - finish_reason: 结束原因（"stop"/"tool_calls"/"length"/"none"）       ║
    # ║  - usage: token 用量（用于统计和计费监控）                              ║
    # ╚══════════════════════════════════════════════════════════════════════════╝
    def _parse_response(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """
        解析 API 响应为标准化格式

        将 OpenAI API 的原始响应转换为统一的内部格式。

        Args:
            data: API 原始响应字典

        Returns:
            标准化响应字典：
            - content: 文本内容（字符串，可能为空）
            - tool_calls: 工具调用列表（无则为 None）
            - finish_reason: 结束原因（"stop"/"tool_calls"/"length"/"none"）
            - usage: token 用量统计（含 prompt_tokens, completion_tokens）
        """
        # ── 防御：API 可能返回非 dict 类型（如空响应、错误 HTML） ──
        if not isinstance(data, dict):
            return {"content": "", "finish_reason": "error", "tool_calls": None}

        choices = data.get("choices", [])
        if not choices:
            # ── 空响应处理 ──
            # 极少数情况下 API 可能返回空 choices 列表（如请求被拦截但未报错）
            # 返回空值结构，让调用方自行判断
            return {
                "content": "",
                "tool_calls": None,
                "finish_reason": "none",
                "usage": data.get("usage"),
            }

        message = choices[0].get("message", {})
        finish_reason = choices[0].get("finish_reason", "stop")

        # ── tool_calls 解析 ──
        # 如果 LLM 决定调用工具，message 中会包含 tool_calls 字段
        # 每个 tool_call 结构：
        # {
        #   "id": "call_xxx",           // 工具调用 ID，用于关联后续的 tool 消息
        #   "type": "function",
        #   "function": {
        #     "name": "get_character",   // 要调用的工具名称
        #     "arguments": '{"name": "林远"}'  // JSON 字符串，需要 json.loads
        #   }
        # }
        tool_calls = None
        raw_tool_calls = message.get("tool_calls")
        if raw_tool_calls:
            tool_calls = [
                {
                    "id": tc.get("id", ""),
                    "type": "function",
                    "function": {
                        "name": tc["function"]["name"],
                        "arguments": tc["function"]["arguments"],
                    },
                }
                for tc in raw_tool_calls
            ]

        return {
            "content": message.get("content", ""),
            "tool_calls": tool_calls,
            "finish_reason": finish_reason,
            "usage": data.get("usage"),
        }


# 全局单例，供其他模块直接导入使用
llm_client = LLMClient()
