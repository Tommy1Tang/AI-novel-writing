# LLM 客户端模块
# 封装 OpenAI 兼容 API 调用（DeepSeek、OpenAI、自定义）
import os
import json
import logging
from typing import AsyncGenerator, Optional, List, Dict, Any

import httpx

from config import settings

logger = logging.getLogger(__name__)

# 设置文件路径
SETTINGS_FILE = os.path.join(settings.DATA_DIR, "settings.json")


def _load_settings() -> dict:
    """加载用户设置"""
    if os.path.exists(SETTINGS_FILE):
        try:
            with open(SETTINGS_FILE, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception as e:
            logger.warning(f"Failed to load settings: {e}")
    return {}


class LLMClient:
    """LLM API 客户端

    支持 OpenAI 兼容格式的 API：
    - DeepSeek (https://api.deepseek.com)
    - OpenAI (https://api.openai.com)
    - 自定义 API 地址

    配置优先级：settings.json > config.py 默认值
    """

    def __init__(self):
        self._config: Optional[Dict[str, Any]] = None

    def _get_config(self) -> Dict[str, Any]:
        """获取 LLM 配置（带缓存）"""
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
        """强制重新加载配置"""
        self._config = None

    def _build_headers(self, api_key: str) -> Dict[str, str]:
        """构建请求头"""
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
        """构建请求体"""
        config = self._get_config()

        payload: Dict[str, Any] = {
            "model": model,
            "messages": messages,
            "temperature": temperature if temperature is not None else config["temperature"],
            "max_tokens": max_tokens if max_tokens is not None else config["max_tokens"],
            "stream": stream,
        }

        if tools:
            payload["tools"] = tools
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
        """同步调用 LLM

        Args:
            messages: 对话历史，格式 [{"role": "user", "content": "..."}]
            tools: 工具定义列表（可选）
            tool_choice: 工具选择策略（可选）
            temperature: 温度参数（可选）
            max_tokens: 最大 token 数（可选）
            model: 模型名称（可选，覆盖默认配置）

        Returns:
            LLM 响应字典，包含 content、tool_calls 等

        Raises:
            httpx.HTTPStatusError: API 返回错误状态码
            httpx.ConnectError: 网络连接失败
            ValueError: API key 未配置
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
            stream=False,
        )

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
        """流式调用 LLM

        Args:
            messages: 对话历史
            tools: 工具定义列表（可选）
            tool_choice: 工具选择策略（可选）
            temperature: 温度参数（可选）
            max_tokens: 最大 token 数（可选）
            model: 模型名称（可选）

        Yields:
            流式响应块，格式：
            - {"type": "content", "content": "文本片段"}
            - {"type": "tool_calls", "tool_calls": [...]}
            - {"type": "done", "finish_reason": "stop"}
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
        tool_calls_buffer: Dict[int, Dict[str, Any]] = {}

        async with httpx.AsyncClient(timeout=120.0) as client:
            async with client.stream("POST", url, headers=headers, json=payload) as response:
                response.raise_for_status()

                async for line in response.aiter_lines():
                    if not line:
                        continue

                    # SSE 格式：data: {...}
                    if line.startswith("data: "):
                        data_str = line[6:]
                    elif line.startswith("data:"):
                        data_str = line[5:]
                    else:
                        continue

                    data_str = data_str.strip()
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

                    # 处理文本内容
                    if "content" in delta and delta["content"]:
                        yield {"type": "content", "content": delta["content"]}

                    # 处理 tool_calls 增量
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
                            if tc.get("id"):
                                buf["id"] = tc["id"]
                            func = tc.get("function", {})
                            if func.get("name"):
                                buf["function"]["name"] = func["name"]
                            if func.get("arguments"):
                                buf["function"]["arguments"] += func["arguments"]

                    # 流结束时，如果有 tool_calls 则输出
                    if finish_reason == "tool_calls" and tool_calls_buffer:
                        yield {
                            "type": "tool_calls",
                            "tool_calls": [tool_calls_buffer[i] for i in sorted(tool_calls_buffer.keys())],
                        }
                        tool_calls_buffer.clear()

                    if finish_reason == "stop":
                        yield {"type": "done", "finish_reason": "stop"}

    def _parse_response(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """解析 API 响应

        Returns:
            标准化响应：
            {
                "content": "文本内容",
                "tool_calls": [...] 或 None,
                "finish_reason": "stop" | "tool_calls" | ...
                "usage": {...}
            }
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

        # 解析 tool_calls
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
