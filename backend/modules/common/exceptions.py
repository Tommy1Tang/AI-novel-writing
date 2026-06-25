"""
自定义异常模块
==============

本模块定义了 AI 故事编写引擎的所有业务异常类。

异常层次结构：
    所有自定义异常继承自 StoryEngineException 基类，
    基类又继承自 Python 内置的 Exception。

    这样设计的目的是让异常处理器可以统一捕获 StoryEngineException，
    而不需要分别捕获每个子类。同时也保留了子类的粒度，方便精确处理。

异常层次图：
    StoryEngineException（基础异常，status_code=500）
    ├── StoryNotFoundException（404）
    ├── CharacterNotFoundException（404）
    ├── LocationNotFoundException（404）
    ├── ItemNotFoundException（404）
    ├── FeatureNotFoundException（404）
    ├── ImportValidationError（400）
    └── LLMException（500）

架构模式：异常 + 统一处理器
============================
传统上，Web 框架在路由函数中用 try/except 处理异常。
但随着路由数量增长，这种做法导致大量重复代码。

更好的做法是"定义异常类 + 全局异常处理器"：
1. 业务层抛出描述性的自定义异常
2. FastAPI 的异常处理器（在 main.py 中注册）统一捕获
3. 处理器根据 status_code 返回对应的 HTTP 错误响应

这样做的好处：
- 业务逻辑不需要关心 HTTP 状态码
- 路由函数不需要 try/except 包装（除非需要转换异常）
- 异常处理逻辑集中在一处，修改时不会遗漏

使用方式：
    raise StoryNotFoundException("story-123")
    # FastAPI 自动返回 HTTP 404: {"detail": "Story not found: story-123"}
"""


class StoryEngineException(Exception):
    """
    故事引擎基础异常类

    所有业务异常的父类，包含错误消息和 HTTP 状态码。
    FastAPI 异常处理器会根据 status_code 返回对应的 HTTP 响应。

    设计思路：
    ---------
    将 HTTP 状态码编码到异常类中，使得 Service 层的业务代码
    不需要 import 任何 FastAPI 相关的东西。Service 层只抛出异常，
    路由层的异常处理器负责适配 HTTP 协议。

    这也是"关注点分离"（Separation of Concerns）的实践：
    - Service 层关注业务规则和错误语义
    - API 层关注 HTTP 协议映射

    Attributes:
        message: 错误描述信息（提供给人阅读）
        status_code: HTTP 状态码（提供给 HTTP 协议）
    """

    def __init__(self, message: str, status_code: int = 500):
        # message 会被传给 Exception 基类，成为 str(exception) 的返回值
        self.message = message
        self.status_code = status_code
        super().__init__(self.message)


# ==================== 资源不存在异常 ====================
# 以下这些异常对应 HTTP 404 Not Found。
# 每个资源类型都有独立异常类，使得异常处理器可以精确区分。
# 例如：角色不存在和场景不存在在日志中可以被分别跟踪。

class StoryNotFoundException(StoryEngineException):
    """
    故事不存在异常

    当请求的故事 ID 在数据库中找不到对应记录时抛出。
    对应 HTTP 404 状态码。

    Args:
        story_id: 未找到的故事 ID（方便问题排查）
    """

    def __init__(self, story_id: str):
        # 错误信息中包含 story_id，帮助快速定位问题
        super().__init__(f"Story not found: {story_id}", 404)


class CharacterNotFoundException(StoryEngineException):
    """
    角色不存在异常

    当请求的角色 ID 在数据库中找不到对应记录时抛出。
    对应 HTTP 404 状态码。

    Args:
        character_id: 未找到的角色 ID
    """

    def __init__(self, character_id: str):
        super().__init__(f"Character not found: {character_id}", 404)


class LocationNotFoundException(StoryEngineException):
    """
    场景不存在异常

    当请求的场景 ID 在数据库中找不到对应记录时抛出。
    对应 HTTP 404 状态码。

    Args:
        location_id: 未找到的场景 ID
    """

    def __init__(self, location_id: str):
        super().__init__(f"Location not found: {location_id}", 404)


class ItemNotFoundException(StoryEngineException):
    """
    物品不存在异常

    当请求的物品 ID 在数据库中找不到对应记录时抛出。
    对应 HTTP 404 状态码。

    Args:
        item_id: 未找到的物品 ID
    """

    def __init__(self, item_id: str):
        super().__init__(f"Item not found: {item_id}", 404)


class FeatureNotFoundException(StoryEngineException):
    """
    特征定义不存在异常

    当请求的特征定义 ID 在数据库中找不到对应记录时抛出。
    对应 HTTP 404 状态码。

    特征定义是 EAV（Entity-Attribute-Value）模式中的"Attribute"部分，
    如果引用了不存在的特征定义，说明数据一致性出了问题。

    Args:
        feature_id: 未找到的特征定义 ID
    """

    def __init__(self, feature_id: str):
        super().__init__(f"Feature not found: {feature_id}", 404)


class ImportValidationError(StoryEngineException):
    """
    批量导入验证错误异常

    当批量导入角色、场景或物品时，数据校验失败则抛出此异常。
    对应 HTTP 400 状态码。

    和普通 404 异常不同，这个异常携带详细错误列表：
    - 哪些行数据有问题？
    - 每个问题具体是什么？

    这样前端可以精确定位问题数据，而不只是显示"导入失败"。

    Attributes:
        errors: 校验错误列表，每项包含：
            - index: 数据在数组中的位置（从 0 开始）
            - message: 错误描述

    Args:
        errors: 错误详情列表
    """

    def __init__(self, errors: list):
        self.errors = errors
        # 错误信息显示总错误数，方便快速评估影响范围
        super().__init__(f"Import validation failed: {len(errors)} errors", 400)


class LLMException(StoryEngineException):
    """
    LLM 调用异常

    当调用大语言模型 API 失败时抛出，包括：
    - 网络连接错误（超时、DNS 解析失败）
    - 认证失败（API Key 无效）
    - 响应解析错误（JSON 格式异常）
    - 提供商服务端错误（500）
    - 限流错误（Rate Limit）

    对应 HTTP 500 状态码。

    注意：这是服务器端错误而非客户端错误，所以用 500 而不是 4xx。
    客户端无法自行修复 LLM 连接问题（除非重新配置 API Key）。

    Args:
        message: 错误描述信息（应包含具体的失败原因）
    """

    def __init__(self, message: str):
        super().__init__(f"LLM error: {message}", 500)
