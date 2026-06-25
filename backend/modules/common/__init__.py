"""
公共模块包
==========

本包是 AI 故事编写引擎的公共基础设施层，被所有业务模块（story、feature、settings 等）依赖。

包含的子模块：
- database: 数据库连接管理（SQLite 多数据库架构）
- models: SQLAlchemy ORM 数据模型定义（所有业务表结构）
- exceptions: 自定义业务异常层次结构（统一错误处理）
- utils: 通用工具函数（ID 生成、JSON 处理、分页等）
- import_utils: 批量导入工具（EAV 特征组递归处理）

模块依赖关系：
==============
```
┌──────────────────────────────────────────────────┐
│              业务模块（story / feature ...）      │
│  ┌──────────┐ ┌──────────┐ ┌──────────┐        │
│  │ service  │ │repository│ │ schemas  │        │
│  └────┬─────┘ └────┬─────┘ └──────────┘        │
│       │            │                            │
└───────┼────────────┼────────────────────────────┘
        │            │
┌───────┼────────────┼────────────────────────────┐
│  ┌────┴────────────┴────────────────────────┐   │
│  │         公共模块（common）                 │   │
│  │  ┌──────────┐ ┌──────────┐ ┌──────────┐  │   │
│  │  │database  │ │ models   │ │exceptions│  │   │
│  │  ├──────────┤ ├──────────┤ ├──────────┤  │   │
│  │  │  utils   │ │import_.. │ │          │  │   │
│  │  └──────────┘ └──────────┘ └──────────┘  │   │
│  └──────────────────────────────────────────┘   │
│  ┌──────────────────────────────────────────┐   │
│  │          配置层（config.py）               │   │
│  └──────────────────────────────────────────┘   │
└──────────────────────────────────────────────────┘
```

设计原则：低层次的公共模块不依赖任何业务模块，
而所有业务模块都依赖公共模块提供的数据库和模型能力。
"""

# 显式导出常用类和函数，方便外部模块一次性导入
# 这样业务模块可以写 from modules.common import Base 而不是
# from modules.common.database import Base
from modules.common.database import Base, get_session, get_engine, init_story_db, get_db_path
from modules.common.exceptions import (
    StoryEngineException,
    StoryNotFoundException,
    CharacterNotFoundException,
    LocationNotFoundException,
    ItemNotFoundException,
    FeatureNotFoundException,
    ImportValidationError,
    LLMException,
)
from modules.common.utils import generate_id, json_serialize, json_deserialize, format_error, format_success, paginate
