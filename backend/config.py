"""
配置管理模块

本模块负责管理 AI 故事编写引擎的所有配置项，包括：
- 应用基础配置（名称、版本、调试模式）
- 服务运行配置（主机地址、端口号）
- 数据存储目录配置
- LLM（大语言模型）API 配置
- 嵌入模型配置（用于向量检索）
- ChromaDB 向量数据库配置
- 章节生成参数配置

配置优先级：环境变量 > .env 文件 > 代码默认值
"""

import os
from pydantic_settings import BaseSettings
from dotenv import load_dotenv

# 加载 .env 文件中的环境变量
load_dotenv()


class Settings(BaseSettings):
    """
    应用配置类

    使用 pydantic-settings 管理配置，支持从环境变量和 .env 文件自动加载。
    所有配置项均可通过环境变量覆盖（环境变量名与字段名相同，不区分大小写）。

    示例：
        设置环境变量覆盖默认配置：
        export LLM_API_KEY="sk-your-api-key"
        export LLM_BASE_URL="https://api.deepseek.com"
    """

    # ==================== 应用基础配置 ====================
    APP_NAME: str = "AI Story Engine"  # 应用名称，显示在 API 文档标题中
    APP_VERSION: str = "0.1.0"         # 应用版本号
    DEBUG: bool = True                  # 调试模式，开启后会输出详细的 SQL 日志

    # ==================== 服务运行配置 ====================
    HOST: str = "0.0.0.0"  # 服务监听地址，0.0.0.0 表示接受所有网络接口的连接
    PORT: int = 11259       # 服务监听端口

    # ==================== 数据存储配置 ====================
    DATA_DIR: str = "./data"  # 数据根目录，存放数据库、向量索引、配置文件等

    # ==================== LLM API 配置 ====================
    # 支持的提供商：deepseek、openai、custom（自定义 OpenAI 兼容 API）
    LLM_PROVIDER: str = "deepseek"                    # LLM 提供商类型
    LLM_API_KEY: str = ""                              # API 密钥，生产环境应通过环境变量设置
    LLM_BASE_URL: str = "https://api.deepseek.com"    # API 基础地址
    LLM_MODEL: str = "deepseek-chat"                   # 默认使用的模型名称

    # ==================== 嵌入模型配置 ====================
    # 用于将文本转换为向量，支持语义搜索和记忆检索
    EMBEDDING_MODEL: str = "all-MiniLM-L6-v2"  # sentence-transformers 模型名称
    EMBEDDING_DEVICE: str = "cpu"               # 运行设备，可选 cpu / cuda

    # ==================== ChromaDB 配置 ====================
    CHROMA_PERSIST_DIR: str = "./data/chroma"  # ChromaDB 持久化目录

    # ==================== 章节生成参数配置 ====================
    CHAPTER_TOKEN_BUDGET: int = 8000    # 章节上下文的 token 预算上限
    MAX_RECENT_SUMMARIES: int = 3       # 最多加载的最近章节数量
    MAX_MEMORY_RESULTS: int = 5         # 向量检索返回的最大记忆条数

    class Config:
        """pydantic 配置元信息"""
        env_file = ".env"                # .env 文件路径
        env_file_encoding = "utf-8"      # .env 文件编码


# 创建全局配置单例，供其他模块直接导入使用
settings = Settings()
