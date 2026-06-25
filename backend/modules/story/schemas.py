"""
故事管理模块 - Pydantic 数据模型 (Schemas)
=========================================

本模块定义故事的请求/响应数据模型（DTO，Data Transfer Object），
用于 API 层的数据校验和序列化。

架构角色：Schema 层
====================
在分层架构中，Schema 层位于 API 层（路由）和 Service 层之间，负责：

1. 请求校验（Request Validation）
   - 自动校验客户端发送的数据格式
   - 类型转换（如字符串 "123" 自动转为 int）
   - 必填字段检查

2. 响应序列化（Response Serialization）
   - 将 ORM 对象转换为 JSON 兼容的 Python 字典
   - 过滤敏感字段（如密码）
   - 数据格式转换（如 datetime 转为 ISO 字符串）

3. API 文档生成
   - Pydantic 模型自动生成 OpenAPI Schema
   - 前端可以据此生成 TypeScript 类型定义

为什么用 Pydantic 而不是 Python 原生 dataclass？
==================================================
- Pydantic 的 validate_call 装饰器可以自动校验函数参数
- Pydantic v2 使用 Rust 核心 (pydantic-core)，性能远超 dataclass
- 与 FastAPI 深度集成：路由函数的参数类型提示自动触发校验
- 支持复杂的嵌套校验和自定义验证器

分层架构的数据流：
==================
```
HTTP 请求
  → FastAPI 路由函数
    → Pydantic Schema 校验（本模块）
      → Service 层（业务逻辑）
        → Repository 层（数据访问）
          → SQLAlchemy ORM（数据库操作）
```

包含以下模型：
- StoryCreate:       创建故事时的请求体（入站 DTO）
- StoryUpdate:       更新故事时的请求体（入站 DTO，全字段可选）
- StoryResponse:     故事详情响应体（出站 DTO）
- StoryListResponse: 故事列表响应体（出站 DTO，含分页）
- StoryImportData:   导入故事时的请求体（入站 DTO，复杂结构）
- StoryExportResponse: 导出故事时的响应体（出站 DTO，完整快照）
"""

from pydantic import BaseModel
from typing import Optional, List
from datetime import datetime


class StoryCreate(BaseModel):
    """
    创建故事请求的数据模型。

    这是客户端创建新故事时的入站 DTO（Data Transfer Object）。
    只有客户端需要提供的字段，不包括 id、created_at 等服务端生成的字段。

    Attributes:
        name: 故事名称（必填，字符串）
        description: 故事简介或背景说明（可选，默认为 None）

    使用示例（自动校验）：
        StoryCreate(name="修仙传")
        StoryCreate(name="修仙传", description="一个山村少年的修仙之路")
        # StoryCreate()  # ❌ 校验失败：name 是必填字段
    """
    name: str  # 必填：Pydantic 会自动返回 422 错误如果缺失
    description: Optional[str] = None  # 可选：默认值为 None


class StoryUpdate(BaseModel):
    """
    更新故事请求的数据模型。

    所有字段均为可选。这遵循 RESTful 的 PATCH 语义——
    客户端只需要发送要更新的字段，未提供的字段保持不变。
    这与 PUT（全量替换）不同，PUT 要求客户端发送完整对象。

    为什么用 PATCH 而非 PUT？
    - 客户端通常只需要改故事名称，不需要重新发送所有字段
    - 减少网络传输，简化客户端代码
    - Service 层只更新值不为 None 的字段

    Attributes:
        name: 新的故事名称（可选）
        description: 新的故事简介（可选）
        status: 新的故事状态，如 active / deleted（可选）
    """
    name: Optional[str] = None
    description: Optional[str] = None
    status: Optional[str] = None


class StoryResponse(BaseModel):
    """
    故事详情的响应数据模型。

    这是出站 DTO（Data Transfer Object），
    包含客户端需要的所有故事信息，包括数据库字段（id, status, timestamps）
    和实时统计信息（章节数、角色数、场景数）。

    为什么把统计信息放在这里而不是让前端单独查询？
    - 大多数场景下，前端展示故事列表时也需要显示计数
    - 单独查询每个故事的统计信息需要 N+1 次请求
    - 合并到同一个响应中，一次请求即可获取完整数据

    Attributes:
        id: 故事唯一标识（UUID 字符串）
        name: 故事名称
        description: 故事简介
        status: 故事状态（active / deleted）
        created_at: 创建时间（ISO 格式）
        updated_at: 最后更新时间（ISO 格式）
        chapter_count: 已撰写的章节数（默认 0）
        character_count: 已创建的角色数（默认 0）
        location_count: 已创建的场景数（默认 0）
    """
    id: str
    name: str
    description: Optional[str]
    status: str
    created_at: datetime
    updated_at: datetime
    # 统计信息由 Service 层填充，默认值 0 保证前端不会显示 undefined
    chapter_count: Optional[int] = 0
    character_count: Optional[int] = 0
    location_count: Optional[int] = 0


class StoryListResponse(BaseModel):
    """
    故事列表的响应数据模型。

    封装列表响应的通用模式：数据列表 + 总数。
    这种模式使得前端可以正确渲染分页控件。

    为什么不是直接返回 List[StoryResponse]？
    - 前端需要知道总记录数来计算总页数
    - 如果直接返回数组，缺少元数据（total、page 等）
    - 统一包装为对象，未来可以方便地添加更多元信息

    Attributes:
        items: 故事响应对象列表
        total: 故事总数（用于分页）
    """
    items: List[StoryResponse]
    total: int


class StoryImportData(BaseModel):
    """
    故事导入请求的数据模型。

    这是一个复杂的嵌套 DTO，包含故事基本信息以及所有关联实体数据。
    对应 repository.py 中 import_story() 方法的输入格式。

    导入数据的完整结构：
    ```
    {
        "story": {"name": "修仙传", "description": "..."},
        "feature_definitions": [...],  # 特征定义
        "relation_types": [...],       # 关系类型
        "characters": [...],           # 角色列表（含特征值）
        "locations": [...],            # 场景列表
        "items": [...],               # 物品列表
        "writing_rules": [...]        # 写作规则
    }
    ```

    Attributes:
        story: 故事基本信息（StoryCreate 的完整字段）
        feature_definitions: 特征定义列表
        relation_types: 关系类型列表
        characters: 角色数据列表（含嵌入的 feature_groups）
        locations: 场景数据列表
        items: 物品数据列表
        writing_rules: 写作规则列表
    """
    story: StoryCreate
    feature_definitions: Optional[List[dict]] = []
    relation_types: Optional[List[str]] = []
    characters: Optional[List[dict]] = []
    locations: Optional[List[dict]] = []
    items: Optional[List[dict]] = []
    writing_rules: Optional[List[dict]] = []


class StoryExportResponse(BaseModel):
    """
    故事导出响应的数据模型。

    包含故事及所有关联实体的完整数据快照。
    导出的数据与 import 的输入格式兼容，支持"导出 → 导入"的完整闭环。

    这和 StoryImportData 是什么关系？
    - StoryImportData: 导入请求体（客户端 → 服务器）
    - StoryExportResponse: 导出响应体（服务器 → 客户端）
    两者结构基本对称，保证了导出数据可以无缝重新导入。
    这是"数据可移植性"（Data Portability）的重要设计原则。

    Attributes:
        story: 故事响应对象（含完整的元数据）
        feature_definitions: 所有特征定义（dict 格式）
        characters: 所有角色（dict 格式）
        locations: 所有场景（dict 格式）
        items: 所有物品（dict 格式）
        writing_rules: 所有写作规则（dict 格式）
    """
    story: StoryResponse
    feature_definitions: List[dict]
    characters: List[dict]
    locations: List[dict]
    items: List[dict]
    writing_rules: List[dict]
