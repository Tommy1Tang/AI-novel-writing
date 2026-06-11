# 配置文件
import os
from pydantic_settings import BaseSettings
from dotenv import load_dotenv

load_dotenv()


class Settings(BaseSettings):
    # 应用配置
    APP_NAME: str = "AI Story Engine"
    APP_VERSION: str = "0.1.0"
    DEBUG: bool = True
    
    # 服务配置
    HOST: str = "0.0.0.0"
    PORT: int = 11259
    
    # 数据目录
    DATA_DIR: str = "./data"
    
    # LLM 配置
    LLM_PROVIDER: str = "deepseek"  # deepseek, openai, custom
    LLM_API_KEY: str = ""
    LLM_BASE_URL: str = "https://api.deepseek.com"
    LLM_MODEL: str = "deepseek-chat"
    
    # 嵌入模型配置
    EMBEDDING_MODEL: str = "all-MiniLM-L6-v2"
    EMBEDDING_DEVICE: str = "cpu"
    
    # ChromaDB 配置
    CHROMA_PERSIST_DIR: str = "./data/chroma"
    
    # 章节生成配置
    CHAPTER_TOKEN_BUDGET: int = 8000
    MAX_RECENT_SUMMARIES: int = 3
    MAX_MEMORY_RESULTS: int = 5
    
    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"


settings = Settings()
