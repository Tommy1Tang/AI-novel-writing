"""
公共工具函数模块
================

本模块提供项目通用的工具函数，包括：
- UUID 生成（用于实体 ID）
- JSON 序列化/反序列化
- 标准化的成功/错误响应格式
- 分页处理工具

这些工具函数被各 API 路由和业务模块广泛使用。

为什么要把这些放在一个公共模块里？
===================================
- 避免重复代码：ID 生成逻辑如果散落在各处，万一要换算法（比如用雪花算法），
  修改起来会很痛苦。
- 统一风格：所有 API 响应使用相同的格式，前端可以统一解析。
- 集中测试：工具函数是纯函数，最容易写单元测试，集中在一处方便测试覆盖。
"""

import uuid
import json
import os
from typing import Any, Dict, List, Optional

from config import settings


def generate_id() -> str:
    """
    生成全局唯一的 UUID 标识符

    使用 UUID4（随机 UUID）算法生成标识符。
    为什么选 UUID4 而不是自增 ID？

    分布式友好：
    - 可以在客户端生成主键，不依赖数据库的自增序列
    - 多个服务实例之间不会产生 ID 冲突
    - 方便数据合并和迁移（不会因为主键冲突而失败）

    安全：
    - UUID4 是随机的，无法通过 ID 推测数据总量
    - 而自增 ID 会暴露"总共有多少条记录"的信息

    代价：
    - UUID 字符串比整数占用更多的存储空间
    - UUID 在 B-Tree 索引中插入时可能引起页面分裂（非顺序写入）
      但对于 SQLite 这种级别的数据量，这个开销可以忽略

    Returns:
        UUID 字符串，格式示例："550e8400-e29b-41d4-a716-446655440000"
    """
    return str(uuid.uuid4())


def json_serialize(obj: Any) -> str:
    """
    将 Python 对象序列化为 JSON 字符串

    与标准的 json.dumps 相比，这里做了两个重要设定：
    1. ensure_ascii=False：保留中文字符的原始形式，不转义为 \\uXXXX
       这样生成的 JSON 对人类可读性更好。
       例：{"name": "林远"} 而非 {"name": "\\u6797\\u8fdc"}
    2. indent=2：格式化输出，每层缩进 2 个空格
       方便开发和调试时查看 JSON 内容

    Args:
        obj: 任意可 JSON 序列化的 Python 对象

    Returns:
        格式化的 JSON 字符串
    """
    return json.dumps(obj, ensure_ascii=False, indent=2)


def json_deserialize(json_str: str) -> Any:
    """
    将 JSON 字符串反序列化为 Python 对象

    这是一个"宽容"的反序列化函数——处理空字符串和 None 输入时，
    返回 None 而不是抛出异常。

    为什么要宽容？因为数据库中很多字段允许 NULL 值，
    如果每次读取都要手动判断 None，代码会很冗长。

    Args:
        json_str: JSON 格式的字符串（可能为 None 或空字符串）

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
    所有 API 端点应当使用此函数生成错误响应，
    确保前端可以统一解析错误格式。

    响应格式：
    {
        "error": "描述性的错误信息",
        "details": {...}    # 仅在需要时包含
    }

    Args:
        message: 人类可读的错误描述信息
        details: 可选的错误详情（如字段校验错误列表、堆栈追踪等）

    Returns:
        格式化的错误响应字典
    """
    error = {"error": message}
    if details:
        error["details"] = details
    return error


def format_success(data: Any = None, message: str = "success") -> Dict:
    """
    格式化成功响应

    构建统一的成功响应字典格式，用于 API 成功返回。
    和 format_error 成对出现，构成 API 响应格式的完整约定。

    响应格式：
    {
        "success": true,
        "message": "success",
        "data": {...}    # 仅在需要时包含
    }

    为什么用 "success": true 而不是 HTTP 状态码？
    - HTTP 状态码已经表达了成功/失败（2xx vs 4xx/5xx）
    - 但有些客户端（如文件下载场景）不方便检查 HTTP 头
    - 双重保证：即使客户端忽略状态码，也能从 body 判断

    Args:
        data: 可选的响应数据（列表、字典等）
        message: 成功描述信息，默认为 "success"

    Returns:
        格式化的成功响应字典
    """
    response = {"success": True, "message": message}
    if data is not None:
        response["data"] = data
    return response


def load_user_settings() -> dict:
    """
    从 data/settings.json 加载用户运行时配置。

    用户通过前端设置页面保存的 LLM 配置（provider、api_key、模型等）
    写入此文件。优先级高于 config.py 中的代码默认值。

    Returns:
        配置字典，文件不存在或解析失败时返回空字典
    """
    path = os.path.join(settings.DATA_DIR, "settings.json")
    if os.path.exists(path):
        try:
            with open(path, "r", encoding="utf-8") as f:
                return json.load(f)
        except (json.JSONDecodeError, OSError):
            pass
    return {}


def paginate(items: List, page: int = 1, page_size: int = 20) -> Dict:
    """
    对列表数据进行分页处理

    将完整列表按指定页大小切分，返回当前页数据和分页元信息。
    这种"应用层分页"的优点是实现简单，适合数据量较小的场景。

    但需要注意：这会把整个结果集加载到内存中再切分。
    如果数据量很大（比如上万条），应该考虑"数据库层分页"——
    使用 SQL 的 LIMIT/OFFSET 直接在查询时过滤。

    当前场景分析：
    - 故事列表：通常不会超过几百个，应用层分页完全够用
    - 章节/角色列表：单个故事内通常不超过几千条，也可接受
    - 如果未来出现大规模数据，可以改为数据库层分页

    Args:
        items: 待分页的完整数据列表
        page: 当前页码（从 1 开始，遵循 RESTful 惯例）
        page_size: 每页数据条数，默认 20

    Returns:
        分页结果字典，包含：
        - items: 当前页的数据列表
        - total: 总数据条数
        - page: 当前页码
        - page_size: 每页条数
        - total_pages: 总页数（前端可据此生成页码导航）
    """
    total = len(items)
    # 计算切片起始位置
    start = (page - 1) * page_size
    end = start + page_size

    return {
        "items": items[start:end],
        "total": total,
        "page": page,
        "page_size": page_size,
        # 向上取整除法的经典写法：(总数 + 每页数 - 1) // 每页数
        # 原理：给总数"多加"不到一页的量，确保有余数时进位
        "total_pages": (total + page_size - 1) // page_size
    }
