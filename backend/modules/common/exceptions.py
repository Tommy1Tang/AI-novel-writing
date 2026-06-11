# 公共模块 - 自定义异常


class StoryEngineException(Exception):
    """基础异常"""
    def __init__(self, message: str, status_code: int = 500):
        self.message = message
        self.status_code = status_code
        super().__init__(self.message)


class StoryNotFoundException(StoryEngineException):
    """故事不存在"""
    def __init__(self, story_id: str):
        super().__init__(f"Story not found: {story_id}", 404)


class CharacterNotFoundException(StoryEngineException):
    """角色不存在"""
    def __init__(self, character_id: str):
        super().__init__(f"Character not found: {character_id}", 404)


class LocationNotFoundException(StoryEngineException):
    """场景不存在"""
    def __init__(self, location_id: str):
        super().__init__(f"Location not found: {location_id}", 404)


class ItemNotFoundException(StoryEngineException):
    """物品不存在"""
    def __init__(self, item_id: str):
        super().__init__(f"Item not found: {item_id}", 404)


class FeatureNotFoundException(StoryEngineException):
    """特征不存在"""
    def __init__(self, feature_id: str):
        super().__init__(f"Feature not found: {feature_id}", 404)


class ImportValidationError(StoryEngineException):
    """导入验证错误"""
    def __init__(self, errors: list):
        self.errors = errors
        super().__init__(f"Import validation failed: {len(errors)} errors", 400)


class LLMException(StoryEngineException):
    """LLM 调用异常"""
    def __init__(self, message: str):
        super().__init__(f"LLM error: {message}", 500)
