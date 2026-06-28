"""
配置管理模块
============

本模块负责管理 AI 故事编写引擎的所有配置项，包括：
- 应用基础配置（名称、版本、调试模式）
- 服务运行配置（主机地址、端口号）
- 数据存储目录配置
- LLM（大语言模型）API 配置
- 嵌入模型配置（用于向量检索）
- ChromaDB 向量数据库配置
- 章节生成参数配置

配置优先级：环境变量 > .env 文件 > 代码默认值
==============================================
为什么要有这个优先级？因为不同环境的配置需求不同：
1. 代码默认值：开发环境开箱即用，新手不需要配任何东西就能跑起来
2. .env 文件：每个开发者可以有自己的本地覆盖，不影响版本库
3. 环境变量：生产环境中 Docker/K8s 通过环境变量注入配置，不写死任何敏感信息

架构模式：单例模式 + pydantic-settings
========================================
本模块底部创建了全局唯一的 settings 实例，其他模块通过
from config import settings 直接使用。这种模式的好处：
- 配置集中管理，一处修改处处生效
- 避免在代码各处硬编码配置值
- 启动时一次性加载和校验，潜在问题尽早暴露
"""

import os
from pydantic_settings import BaseSettings
from dotenv import load_dotenv

# 加载 .env 文件中的环境变量
# ------------------------------------------------------------
# load_dotenv() 会在当前目录和父目录搜索 .env 文件，
# 将其中的 KEY=VALUE 对注入 os.environ。
# 注意：.env 文件不应该提交到版本控制（请添加到 .gitignore），
# 但可以提交一个 .env.example 作为模板。
load_dotenv()


class Settings(BaseSettings):
    """
    应用配置类

    继承自 pydantic-settings 的 BaseSettings。
    这也是 pydantic-settings 最核心的设计——通过继承获得自动加载能力。

    自动加载机制说明：
    -----------------
    1. 字段名自动映射为环境变量名（不区分大小写）
       - 字段 APP_NAME 匹配环境变量 APP_NAME / app_name / App_Name
    2. 字段类型自动进行类型转换
       - 如果环境变量 PORT="8080"，字段 PORT: int 会自动解析为 8080
       - 如果环境变量 DEBUG="true"，字段 DEBUG: bool 会自动解析为 True
    3. 字段有默认值则非必填，无默认值则为必填项
    4. Config 内部类中的 env_file 指定 .env 文件路径

    为什么选择 pydantic-settings 而不是 os.environ.get()？
    ----------------------------------------------------
    - 类型安全：自动将字符串转换为 int/bool 等类型
    - 校验：如果提供了无效值，启动时立即报错而非运行时崩溃
    - 集中管理：所有配置项一目了然，不用散落在各模块中
    - IDE 支持：字段名自动补全，减少拼写错误
    """

    # ==================== 应用基础配置 ====================
    # APP_NAME 和 APP_VERSION 用于 API 文档标题和根路径返回值
    APP_NAME: str = "AI Story Engine"  # 显示在 Swagger 文档标题和根端点
    APP_VERSION: str = "0.1.0"         # 遵循语义化版本（SemVer）
    DEBUG: bool = True                  # True 时输出 SQL 日志 + 热重载

    # ==================== 服务运行配置 ====================
    HOST: str = "127.0.0.1"
    # ^ 127.0.0.1 仅本机访问，生产环境需改为 0.0.0.0 或通过 .env 覆盖
    PORT: int = 11259       # 选择一个不太常见的端口避免冲突

    # ==================== 数据存储配置 ====================
    # DATA_DIR 是所有数据文件的根目录，包括：
    # - main.db（故事列表主数据库）
    # - stories/{story_id}/story.db（每个故事的独立数据库）
    # - chroma/（向量索引持久化目录）
    # - settings.json（用户运行时配置）
    DATA_DIR: str = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data")

    # ==================== LLM API 配置 ====================
    # LLM_PROVIDER 决定使用哪个 API 客户端适配器
    # 支持的提供商：deepseek、openai、custom（自定义 OpenAI 兼容 API）
    LLM_PROVIDER: str = "deepseek"
    LLM_API_KEY: str = ""
    # ^ 生产环境通过环境变量 LLM_API_KEY 注入，不要在 .env 中硬编码
    LLM_BASE_URL: str = "https://api.deepseek.com"
    # ^ API 基础地址。如果是 OpenAI 则改为 https://api.openai.com
    LLM_MODEL: str = "deepseek-chat"
    # ^ 模型名称。OpenAI 用户改为 gpt-4 或 gpt-3.5-turbo

    # ==================== 嵌入模型配置 ====================
    # 用于将文本转换为向量，支持语义搜索和记忆检索。
    # sentence-transformers 模型列表见：
    # https://www.sbert.net/docs/pretrained_models.html
    EMBEDDING_MODEL: str = "all-MiniLM-L6-v2"
    # ^ 轻量级模型，平衡性能和质量。支持中文但不如专门的中文模型
    EMBEDDING_DEVICE: str = "cpu"
    # ^ 运行设备：cpu（通用）或 cuda（NVIDIA GPU 加速）

    # ==================== ChromaDB 配置 ====================
    CHROMA_PERSIST_DIR: str = "./data/chroma"
    # ^ ChromaDB 持久化目录，向量索引会在重启后恢复

    # ==================== 章节生成参数配置 ====================
    CHAPTER_TOKEN_BUDGET: int = 10000
    # ^ 章节上下文 token 预算上限。超过此值系统会截断历史信息
    MAX_RECENT_SUMMARIES: int = 3
    # ^ 最多加载最近多少章的摘要信息到上下文中
    #   太大的话 token 不够用，太小的话 LLM 缺乏连贯性
    MAX_MEMORY_RESULTS: int = 5
    # ^ 向量检索返回的最大记忆条数。语义搜索后取 top-k 结果

    class Config:
        """pydantic 配置元信息"""
        env_file = ".env"                # .env 文件路径
        env_file_encoding = "utf-8"      # .env 文件编码


# 创建全局配置单例，供其他模块直接导入使用
# 这是"单例模式"的简化实现——模块级别的实例天然是单例
# 所有 import config; config.settings 拿到的都是同一个对象
settings = Settings()
