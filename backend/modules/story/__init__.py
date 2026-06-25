"""
故事管理模块
============

本模块是 AI 故事编写引擎的核心业务模块之一，负责故事的全生命周期管理。

模块职责：
- 故事的创建、查询、更新、删除（CRUD）
- 故事的导入/导出（数据可移植性）
- 故事统计信息查询（章节数、角色数等）

包含的文件：
- schemas.py:    Pydantic 数据模型（DTO），定义 API 请求/响应格式
- repository.py: Repository 数据访问层，封装 SQLAlchemy 数据库操作
- service.py:    Service 业务逻辑层，桥接 API 路由和 Repository

分层架构示意：
==============
```
API 路由 → Service → Repository → SQLAlchemy → SQLite
                    (本模块)    (本模块)
```

模块间的数据流向：
=================
1. 路由函数接收 HTTP 请求，解析路径/查询参数
2. 将请求数据（如创建故事时的名称和描述）传给 Service
3. Service 调用 Repository 执行数据操作
4. Repository 返回 ORM 模型对象
5. Service 将 ORM 对象转换为 Pydantic Schema（DTO）
6. 路由函数将 Schema 序列化为 JSON 响应
"""
