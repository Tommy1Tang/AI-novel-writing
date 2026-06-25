"""
系统设置 API (System Settings API)

本模块提供系统设置的读取和修改功能。
设置存储在 data/settings.json 文件中，采用 JSON 文件存储而非数据库。

设置分类：
1. API 配置：LLM 提供商、API Key、地址、模型
2. Prompt 配置：系统提示词、章节生成提示词、信息提取提示词
3. 生成参数：温度、最大 token 数、Top P

与其它 API 路由不同，本模块不涉及 story_id 和数据库会话。
因为系统设置是全局的，跨所有故事共享。

API 端点：
- GET    /api           获取 API 设置
- PUT    /api           更新 API 设置
- POST   /api/test      测试 API 连接
- GET    /prompt        获取 Prompt 设置
- PUT    /prompt        更新 Prompt 设置
- GET    /params        获取生成参数
- PUT    /params        更新生成参数

关键设计模式：
- JSON 文件存储：使用 load_settings/save_settings 读写文件
- 默认值回退：优先返回用户设置，未配置时返回代码默认值
- 测试连接：使用 httpx 异步发送测试请求验证 LLM 可达性
- 文件不存在时自动创建：os.makedirs 确保目录存在
"""

from fastapi import APIRouter, HTTPException
import os
import json

from config import settings

router = APIRouter()

# 设置文件路径：位于 data/settings.json
SETTINGS_FILE = os.path.join(settings.DATA_DIR, "settings.json")


def load_settings() -> dict:
    """
    从 settings.json 文件加载系统设置。

    与使用 SQLite 数据库的其他模块不同，系统设置使用 JSON 文件存储，
    因为设置数据量小且结构简单，JSON 文件更便于手动编辑和版本管理。

    Returns:
        dict: 设置字典，文件不存在时返回空字典
    """
    if os.path.exists(SETTINGS_FILE):
        with open(SETTINGS_FILE, "r", encoding="utf-8") as f:
            return json.load(f)
    return {}


def save_settings(data: dict):
    """
    将系统设置保存到 settings.json 文件。

    如果目录不存在会自动递归创建。
    使用 indent=2 格式化输出，方便人工阅读和手动编辑。

    Args:
        data: 设置字典
    """
    os.makedirs(os.path.dirname(SETTINGS_FILE), exist_ok=True)
    with open(SETTINGS_FILE, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)


@router.get("/api")
async def get_api_settings():
    """
    获取 LLM API 配置设置。

    优先返回用户已保存的自定义设置，
    未设置时使用 config.py 中的默认值。
    api_key 默认为空字符串，不回显真实密钥。

    Returns:
        dict: 包含 provider, api_key, base_url, model 的配置字典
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
    更新 LLM API 配置。

    只更新请求体中存在的字段，未传字段保留原值。
    设置保存后立即生效，无需重启服务。

    Args:
        data: API 设置数据（请求体 JSON）：
            - provider (str, optional): LLM 提供商（deepseek/openai/custom）
            - api_key (str, optional): API 密钥
            - base_url (str, optional): API 地址
            - model (str, optional): 模型名称

    Returns:
        dict: 更新确认信息
    """
    saved = load_settings()

    # 部分更新：只修改请求中提供的字段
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
    测试 LLM API 连接是否正常。

    向配置的 LLM API 发送一个简单的 chat/completions 请求，
    验证 API Key 和网络连接的有效性。
    请求内容为 "Hello"，max_tokens 设为 10 以最小化消耗。

    Returns:
        dict: {"success": True/False, "message": "详细说明"}
    """
    saved = load_settings()

    api_key = saved.get("api_key", "")
    base_url = saved.get("base_url", settings.LLM_BASE_URL)
    model = saved.get("model", settings.LLM_MODEL)

    # 前置检查：API Key 是否已配置
    if not api_key:
        return {"success": False, "message": "API key not configured"}

    try:
        import httpx

        # 发送轻量级测试请求验证连接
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
                    "max_tokens": 10  # 最小化消耗
                },
                timeout=10.0  # 10 秒超时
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
    获取系统提示词设置。

    Returns:
        dict: 包含 system_prompt 字段
    """
    saved = load_settings()
    return {
        "system_prompt": saved.get("system_prompt", "")
    }


@router.put("/prompt")
async def update_prompt_settings(data: dict):
    """
    更新系统提示词设置。

    Args:
        data: Prompt 设置数据（请求体 JSON）：
            - system_prompt (str, optional): 系统提示词内容

    Returns:
        dict: 更新确认信息
    """
    saved = load_settings()

    if "system_prompt" in data:
        saved["system_prompt"] = data["system_prompt"]

    save_settings(saved)

    return {"success": True, "message": "Prompt settings updated"}


@router.get("/params")
async def get_generation_params():
    """
    获取 LLM 生成参数设置。

    默认值：
    - temperature: 0.7（平衡创造性与确定性）
    - max_tokens: 4096（单次生成最大 token 数）
    - top_p: 1.0（使用 nucleus sampling）

    Returns:
        dict: 包含 temperature, max_tokens, top_p 的字典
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
    更新 LLM 生成参数设置。

    Args:
        data: 生成参数数据（请求体 JSON）：
            - temperature (float, optional): 温度参数 0-2
            - max_tokens (int, optional): 最大 token 数
            - top_p (float, optional): Top P 采样参数 0-1

    Returns:
        dict: 更新确认信息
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
