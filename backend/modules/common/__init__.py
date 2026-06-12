"""
公共模块包

提供整个 AI 故事编写引擎共享的基础设施，包括：
- database: 数据库连接管理（SQLite 多数据库架构）
- models: SQLAlchemy ORM 数据模型定义
- exceptions: 自定义业务异常层次结构
- utils: 通用工具函数（ID 生成、JSON 处理、分页等）

各模块通过此包统一对外导出，简化外部导入路径。
"""
