"""
LLM 客户端模块

本模块封装了与大语言模型（LLM）API 的交互逻辑，支持所有兼容 OpenAI API 格式的 LLM 服务。

支持的 LLM 提供商：
- DeepSeek（默认）: https://api.deepseek.com
- OpenAI: https://api.openai.com
- 自定义: 任何兼容 OpenAI API 格式的服务（如 Ollama、vLLM 等）

核心功能：
- 同步调用（chat）：一次性获取完整响应
- 流式调用（chat_stream）：逐 token 流式返回，支持实时显示
- 工具调用（function calling）：支持 LLM 调用外部工具

配置优先级：settings.json（用户设置）> config.py（代码默认值）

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
from typing import AsyncGenerator, Optional, List, Dict, Any

import httpx

from config import settings

logger = logging.getLogger(__name__)

# 用户配置文件路径（通过前端设置页面修改）
SETTINGS_FILE = os.path.join(settings.DATA_DIR, "settings.json")


def _load_settings() -> dict:
    """
    从 settings.json 加载用户配置

    用户通过前端设置页面保存的配置会写入此文件，
    优先级高于 config.py 中的默认值。

    Returns:
        配置字典，文件不存在时返回空字典
    """
    if os.path.exists(SETTINGS_FILE):
        try:
            with open(SETTINGS_FILE, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception as e:
            logger.warning(f"Failed to load settings: {e}")
    return {}


class LLMClient:
    """
    LLM API 客户端

    封装 OpenAI 兼容格式的 API 调用，提供同步和流式两种调用方式。
    支持工具调用（function calling）功能。

    配置来源：
    1. settings.json（用户通过前端设置）
    2. config.py 默认值（代码内置）

    Attributes:
        _config: 缓存的配置字典，首次使用时加载
    """

    def __init__(self):
        """初始化客户端，配置延迟到首次调用时加载"""
        self._config: Optional[Dict[str, Any]] = None

    def _get_config(self) -> Dict[str, Any]:
        """
        获取 LLM 配置（带缓存）

        首次调用时从 settings.json 和 config.py 加载配置并缓存，
        后续调用直接返回缓存。调用 reload_config() 可强制刷新。

        Returns:
            配置字典，包含 api_key, base_url, model, temperature, max_tokens
        """
        if self._config is None:
            saved = _load_settings()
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
        """
        self._config = None

    def _build_headers(self, api_key: str) -> Dict[str, str]:
        """
        构建 HTTP 请求头

        Args:
            api_key: API 密钥

        Returns:
            包含 Authorization 和 Content-Type 的请求头字典
        """
        return {
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json",
        }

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
            messages: 对话消息列表
            model: 模型名称
            tools: 工具定义列表（用于 function calling）
            tool_choice: 工具选择策略（auto/none/指定工具）
            temperature: 温度参数（0-2，越高越随机）
            max_tokens: 最大生成 token 数
            stream: 是否流式返回

        Returns:
            API 请求体字典
        """
        config = self._get_config()

        payload: Dict[str, Any] = {
            "model": model,
            "messages": messages,
            "temperature": temperature if temperature is not None else config["temperature"],
            "max_tokens": max_tokens if max_tokens is not None else config["max_tokens"],
            "stream": stream,
        }

        # 添加工具调用配置（转换 Anthropic 格式为 OpenAI 格式）
        if tools:
            converted_tools = []
            for tool in tools:
                if "input_schema" in tool:
                    # Anthropic 格式 -> OpenAI 格式
                    converted_tools.append({
                        "type": "function",
                        "function": {
                            "name": tool["name"],
                            "description": tool.get("description", ""),
                            "parameters": tool["input_schema"]
                        }
                    })
                elif "function" in tool:
                    # 已经是 OpenAI 格式
                    converted_tools.append(tool)
                else:
                    # 未知格式，直接传递
                    converted_tools.append(tool)
            payload["tools"] = converted_tools
        if tool_choice is not None:
            payload["tool_choice"] = tool_choice

        return payload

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
            messages: 对话历史，格式 [{"role": "user", "content": "..."}]
            tools: 工具定义列表（可选，用于 function calling）
            tool_choice: 工具选择策略（可选）
            temperature: 温度参数（可选，覆盖默认配置）
            max_tokens: 最大 token 数（可选，覆盖默认配置）
            model: 模型名称（可选，覆盖默认配置）

        Returns:
            标准化响应字典：
            - content: 文本内容
            - tool_calls: 工具调用列表（如有）
            - finish_reason: 结束原因（stop/tool_calls）
            - usage: token 用量统计

        Raises:
            ValueError: API key 未配置
            httpx.HTTPStatusError: API 返回错误状态码
            httpx.ConnectError: 网络连接失败
        """
        config = self._get_config()
        api_key = config["api_key"]
        base_url = config["base_url"]
        use_model = model or config["model"]

        # 校验 API key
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
            stream=False,
        )

        # 发送 HTTP 请求（超时 120 秒）
        async with httpx.AsyncClient(timeout=120.0) as client:
            response = await client.post(url, headers=headers, json=payload)
            response.raise_for_status()
            data = response.json()

        return self._parse_response(data)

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
            - {"type": "content", "content": "文本片段"} - 文本内容
            - {"type": "tool_calls", "tool_calls": [...]} - 工具调用
            - {"type": "done", "finish_reason": "stop"} - 生成结束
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

        # 累积 tool_calls 用的缓冲区
        # tool_calls 在流式响应中是分片到达的，需要按 index 累积
        tool_calls_buffer: Dict[int, Dict[str, Any]] = {}

        async with httpx.AsyncClient(timeout=120.0) as client:
            async with client.stream("POST", url, headers=headers, json=payload) as response:
                response.raise_for_status()

                async for line in response.aiter_lines():
                    if not line:
                        continue

                    # 解析 SSE 格式：data: {...}
                    if line.startswith("data: "):
                        data_str = line[6:]
                    elif line.startswith("data:"):
                        data_str = line[5:]
                    else:
                        continue

                    data_str = data_str.strip()
                    # [DONE] 标记流式响应结束
                    if data_str == "[DONE]":
                        yield {"type": "done", "finish_reason": "stop"}
                        break

                    try:
                        chunk = json.loads(data_str)
                    except json.JSONDecodeError:
                        continue

                    choices = chunk.get("choices", [])
                    if not choices:
                        continue

                    delta = choices[0].get("delta", {})
                    finish_reason = choices[0].get("finish_reason")

                    # 处理文本内容增量
                    if "content" in delta and delta["content"]:
                        yield {"type": "content", "content": delta["content"]}

                    # 处理 tool_calls 增量（分片累积）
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
                            # 累积各字段（流式响应中这些字段可能分多片到达）
                            if tc.get("id"):
                                buf["id"] = tc["id"]
                            func = tc.get("function", {})
                            if func.get("name"):
                                buf["function"]["name"] = func["name"]
                            if func.get("arguments"):
                                buf["function"]["arguments"] += func["arguments"]

                    # 流结束时，如果有 tool_calls 则输出完整结果
                    if finish_reason == "tool_calls" and tool_calls_buffer:
                        yield {
                            "type": "tool_calls",
                            "tool_calls": [tool_calls_buffer[i] for i in sorted(tool_calls_buffer.keys())],
                        }
                        tool_calls_buffer.clear()

                    if finish_reason == "stop":
                        yield {"type": "done", "finish_reason": "stop"}

    def _parse_response(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """
        解析 API 响应为标准化格式

        将 OpenAI API 的原始响应转换为统一的内部格式。

        Args:
            data: API 原始响应字典

        Returns:
            标准化响应字典：
            - content: 文本内容
            - tool_calls: 工具调用列表（无则为 None）
            - finish_reason: 结束原因
            - usage: token 用量统计
        """
        choices = data.get("choices", [])
        if not choices:
            return {
                "content": "",
                "tool_calls": None,
                "finish_reason": "none",
                "usage": data.get("usage"),
            }

        message = choices[0].get("message", {})
        finish_reason = choices[0].get("finish_reason", "stop")

        # 解析 tool_calls（如果存在）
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
