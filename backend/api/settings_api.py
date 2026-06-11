"""
系统设置 API

本模块提供系统设置的读取和修改功能，包括：
- API 配置：LLM 提供商、API Key、地址、模型
- Prompt 配置：系统提示词、章节生成提示词、信息提取提示词
- 生成参数：温度、最大 token 数、Top P

设置存储在 data/settings.json 文件中。

API 端点：
- GET    /api           获取 API 设置
- PUT    /api           更新 API 设置
- POST   /api/test      测试 API 连接
- GET    /prompt        获取 Prompt 设置
- PUT    /prompt        更新 Prompt 设置
- GET    /params        获取生成参数
- PUT    /params        更新生成参数
"""

from fastapi import APIRouter, HTTPException
import os
import json

from config import settings

router = APIRouter()

# 设置文件路径
SETTINGS_FILE = os.path.join(settings.DATA_DIR, "settings.json")


def load_settings() -> dict:
    """
    从 settings.json 加载设置

    Returns:
        设置字典，文件不存在时返回空字典
    """
    if os.path.exists(SETTINGS_FILE):
        with open(SETTINGS_FILE, "r", encoding="utf-8") as f:
            return json.load(f)
    return {}


def save_settings(data: dict):
    """
    保存设置到 settings.json

    如果目录不存在会自动创建。

    Args:
        data: 设置字典
    """
    os.makedirs(os.path.dirname(SETTINGS_FILE), exist_ok=True)
    with open(SETTINGS_FILE, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)


@router.get("/api")
async def get_api_settings():
    """
    获取 API 设置

    返回当前的 LLM API 配置，优先返回用户设置，否则返回默认值。

    Returns:
        {"provider": "...", "api_key": "...", "base_url": "...", "model": "..."}
    """
    saved = load_settings()
    return {
        "provider": saved.get("provider", settings.LLM_PROVIDER),
        "api_key": saved.get("api_key", ""),
        "base_url": saved.get("base_url", settings.LLM_BASE_URL),
        "model": saved.get("model", settings.LLM_MODEL)
    }


@router.put("/api")
async def update_api_settings(data: dict):
    """
    更新 API 设置

    Args:
        data: API 设置数据

    Returns:
        {"success": true, "message": "API settings updated"}
    """
    saved = load_settings()

    if "provider" in data:
        saved["provider"] = data["provider"]
    if "api_key" in data:
        saved["api_key"] = data["api_key"]
    if "base_url" in data:
        saved["base_url"] = data["base_url"]
    if "model" in data:
        saved["model"] = data["model"]

    save_settings(saved)

    return {"success": True, "message": "API settings updated"}


@router.post("/api/test")
async def test_api_connection():
    """
    测试 API 连接

    向配置的 LLM API 发送一个简单的测试请求，验证连接是否正常。

    Returns:
        {"success": true/false, "message": "..."}
    """
    saved = load_settings()

    api_key = saved.get("api_key", "")
    base_url = saved.get("base_url", settings.LLM_BASE_URL)
    model = saved.get("model", settings.LLM_MODEL)

    if not api_key:
        return {"success": False, "message": "API key not configured"}

    try:
        import httpx

        async with httpx.AsyncClient() as client:
            response = await client.post(
                f"{base_url}/chat/completions",
                headers={
                    "Authorization": f"Bearer {api_key}",
                    "Content-Type": "application/json"
                },
                json={
                    "model": model,
                    "messages": [{"role": "user", "content": "Hello"}],
                    "max_tokens": 10
                },
                timeout=10.0
            )

            if response.status_code == 200:
                return {"success": True, "message": "Connection successful"}
            else:
                return {"success": False, "message": f"API error: {response.status_code}"}
    except Exception as e:
        return {"success": False, "message": f"Connection failed: {str(e)}"}


@router.get("/prompt")
async def get_prompt_settings():
    """
    获取 Prompt 设置

    Returns:
        {"system_prompt": "...", "chapter_prompt": "...", "extract_prompt": "..."}
    """
    saved = load_settings()
    return {
        "system_prompt": saved.get("system_prompt", ""),
        "chapter_prompt": saved.get("chapter_prompt", ""),
        "extract_prompt": saved.get("extract_prompt", "")
    }


@router.put("/prompt")
async def update_prompt_settings(data: dict):
    """
    更新 Prompt 设置

    Args:
        data: Prompt 设置数据

    Returns:
        {"success": true, "message": "Prompt settings updated"}
    """
    saved = load_settings()

    if "system_prompt" in data:
        saved["system_prompt"] = data["system_prompt"]
    if "chapter_prompt" in data:
        saved["chapter_prompt"] = data["chapter_prompt"]
    if "extract_prompt" in data:
        saved["extract_prompt"] = data["extract_prompt"]

    save_settings(saved)

    return {"success": True, "message": "Prompt settings updated"}


@router.get("/params")
async def get_generation_params():
    """
    获取生成参数

    Returns:
        {"temperature": 0.7, "max_tokens": 4096, "top_p": 1.0}
    """
    saved = load_settings()
    return {
        "temperature": saved.get("temperature", 0.7),
        "max_tokens": saved.get("max_tokens", 4096),
        "top_p": saved.get("top_p", 1.0)
    }


@router.put("/params")
async def update_generation_params(data: dict):
    """
    更新生成参数

    Args:
        data: 生成参数数据

    Returns:
        {"success": true, "message": "Generation params updated"}
    """
    saved = load_settings()

    if "temperature" in data:
        saved["temperature"] = data["temperature"]
    if "max_tokens" in data:
        saved["max_tokens"] = data["max_tokens"]
    if "top_p" in data:
        saved["top_p"] = data["top_p"]

    save_settings(saved)

    return {"success": True, "message": "Generation params updated"}
