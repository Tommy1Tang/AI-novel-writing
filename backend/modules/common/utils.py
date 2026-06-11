# 公共模块 - 工具函数
import uuid
import json
from typing import Any, Dict, List, Optional


def generate_id() -> str:
    """生成 UUID"""
    return str(uuid.uuid4())


def json_serialize(obj: Any) -> str:
    """JSON 序列化"""
    return json.dumps(obj, ensure_ascii=False, indent=2)


def json_deserialize(json_str: str) -> Any:
    """JSON 反序列化"""
    if not json_str:
        return None
    return json.loads(json_str)


def format_error(message: str, details: Any = None) -> Dict:
    """格式化错误响应"""
    error = {"error": message}
    if details:
        error["details"] = details
    return error


def format_success(data: Any = None, message: str = "success") -> Dict:
    """格式化成功响应"""
    response = {"success": True, "message": message}
    if data is not None:
        response["data"] = data
    return response


def paginate(items: List, page: int = 1, page_size: int = 20) -> Dict:
    """分页"""
    total = len(items)
    start = (page - 1) * page_size
    end = start + page_size
    
    return {
        "items": items[start:end],
        "total": total,
        "page": page,
        "page_size": page_size,
        "total_pages": (total + page_size - 1) // page_size
    }
