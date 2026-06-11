"""
自定义异常模块

本模块定义了 AI 故事编写引擎的所有业务异常类。

异常层次结构：
    StoryEngineException（基础异常）
    ├── StoryNotFoundException     故事不存在
    ├── CharacterNotFoundException 角色不存在
    ├── LocationNotFoundException  场景不存在
    ├── ItemNotFoundException      物品不存在
    ├── FeatureNotFoundException   特征不存在
    ├── ImportValidationError      导入验证错误
    └── LLMException              LLM 调用异常

使用方式：
    在业务逻辑中抛出异常，FastAPI 的异常处理器会自动捕获并返回对应的 HTTP 状态码。

    raise StoryNotFoundException("story-123")
    # 返回 HTTP 404: {"detail": "Story not found: story-123"}
"""


class StoryEngineException(Exception):
    """
    故事引擎基础异常类

    所有业务异常的父类，包含错误消息和 HTTP 状态码。
    FastAPI 异常处理器会根据 status_code 返回对应的 HTTP 响应。

    Attributes:
        message: 错误描述信息
        status_code: HTTP 状态码，默认 500（服务器内部错误）
    """

    def __init__(self, message: str, status_code: int = 500):
        self.message = message
        self.status_code = status_code
        super().__init__(self.message)


class StoryNotFoundException(StoryEngineException):
    """
    故事不存在异常

    当请求的故事 ID 在数据库中找不到对应记录时抛出。
    对应 HTTP 404 状态码。

    Args:
        story_id: 未找到的故事 ID
    """

    def __init__(self, story_id: str):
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

    Args:
        feature_id: 未找到的特征定义 ID
    """

    def __init__(self, feature_id: str):
        super().__init__(f"Feature not found: {feature_id}", 404)


class ImportValidationError(StoryEngineException):
    """
    批量导入验证错误异常

    当批量导入角色、场景或物品时，数据校验失败则抛出此异常。
    包含所有校验错误的详细列表。
    对应 HTTP 400 状态码。

    Attributes:
        errors: 校验错误列表，每项包含 index（行号）和 message（错误描述）

    Args:
        errors: 错误详情列表
    """

    def __init__(self, errors: list):
        self.errors = errors
        super().__init__(f"Import validation failed: {len(errors)} errors", 400)


class LLMException(StoryEngineException):
    """
    LLM 调用异常

    当调用大语言模型 API 失败时抛出，包括网络错误、认证失败、响应解析错误等。
    对应 HTTP 500 状态码。

    Args:
        message: 错误描述信息
    """

    def __init__(self, message: str):
        super().__init__(f"LLM error: {message}", 500)
