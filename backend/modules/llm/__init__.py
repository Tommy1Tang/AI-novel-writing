# LLM 集成模块
from .client import LLMClient

llm_client = LLMClient()

__all__ = ["LLMClient", "llm_client"]
