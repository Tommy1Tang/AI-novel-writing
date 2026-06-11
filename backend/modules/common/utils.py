"""
公共工具函数模块

本模块提供项目通用的工具函数，包括：
- UUID 生成（用于实体 ID）
- JSON 序列化/反序列化
- 标准化的成功/错误响应格式
- 分页处理工具

这些工具函数被各 API 路由和业务模块广泛使用。
"""

import uuid
import json
from typing import Any, Dict, List, Optional


def generate_id() -> str:
    """
    生成全局唯一的 UUID 标识符

    使用 UUID4 算法生成随机 UUID，用于故事、角色、场景等实体的主键。
    返回格式示例："550e8400-e29b-41d4-a716-446655440000"

    Returns:
        UUID 字符串
    """
    return str(uuid.uuid4())


def json_serialize(obj: Any) -> str:
    """
    将 Python 对象序列化为 JSON 字符串

    使用 ensure_ascii=False 以保留中文字符的原始形式（不转义为 \\uXXXX），
    使用 indent=2 格式化输出以便于阅读。

    Args:
        obj: 任意可 JSON 序列化的 Python 对象

    Returns:
        格式化的 JSON 字符串
    """
    return json.dumps(obj, ensure_ascii=False, indent=2)


def json_deserialize(json_str: str) -> Any:
    """
    将 JSON 字符串反序列化为 Python 对象

    处理空字符串和 None 输入，返回 None 而非抛出异常。

    Args:
        json_str: JSON 格式的字符串

    Returns:
        反序列化后的 Python 对象，输入为空时返回 None
    """
    if not json_str:
        return None
    return json.loads(json_str)


def format_error(message: str, details: Any = None) -> Dict:
    """
    格式化错误响应

    构建统一的错误响应字典格式，用于 API 错误返回。

    Args:
        message: 错误描述信息
        details: 可选的错误详情（如堆栈、字段校验错误等）

    Returns:
        错误响应字典，格式：{"error": "message", "details": ...}
    """
    error = {"error": message}
    if details:
        error["details"] = details
    return error


def format_success(data: Any = None, message: str = "success") -> Dict:
    """
    格式化成功响应

    构建统一的成功响应字典格式，用于 API 成功返回。

    Args:
        data: 可选的响应数据
        message: 成功描述信息，默认为 "success"

    Returns:
        成功响应字典，格式：{"success": true, "message": "success", "data": ...}
    """
    response = {"success": True, "message": message}
    if data is not None:
        response["data"] = data
    return response


def paginate(items: List, page: int = 1, page_size: int = 20) -> Dict:
    """
    对列表数据进行分页处理

    将完整列表按指定页大小切分，返回当前页数据和分页元信息。

    Args:
        items: 待分页的完整数据列表
        page: 当前页码（从 1 开始）
        page_size: 每页数据条数，默认 20

    Returns:
        分页结果字典，包含：
        - items: 当前页的数据列表
        - total: 总数据条数
        - page: 当前页码
        - page_size: 每页条数
        - total_pages: 总页数
    """
    total = len(items)
    start = (page - 1) * page_size
    end = start + page_size

    return {
        "items": items[start:end],
        "total": total,
        "page": page,
        "page_size": page_size,
        "total_pages": (total + page_size - 1) // page_size  # 向上取整
    }
