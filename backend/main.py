"""
AI 故事编写引擎 - FastAPI 应用入口
====================================

本模块是整个后端服务的入口文件（Entry Point），负责：
1. 创建 FastAPI 应用实例
2. 配置 CORS 跨域中间件
3. 注册所有 API 路由
4. 提供健康检查端点
5. 启动 uvicorn 服务器

应用的启动流程（按顺序）：
=========================
1. 导入所有 Python 模块（Python 解释器初始化）
2. 从 config.py 读取配置（settings 单例）
3. 确保 data/ 数据目录存在
4. 创建 FastAPI 应用实例（设置标题、版本等元信息）
5. 注册 CORS 中间件（允许前端跨域访问）
6. 注册每个 API 路由模块（Router）
7. 运行 uvicorn 服务器（监听 HTTP 请求）

数据流全景（请求 → 响应）：
=============================
```
HTTP 请求
  → uvicorn（ASGI 服务器）
    → FastAPI 应用（路由匹配）
      → CORS 中间件（检查跨域）
        → API 路由函数（解析路径/查询/body 参数）
          → Pydantic Schema 校验（请求体验证）
            → Service 层（业务逻辑编排）
              → Repository 层（数据访问）
                → SQLAlchemy ORM（对象关系映射）
                  → SQLite 数据库
              ← ORM 对象返回
            ← Pydantic Schema 返回
          ← 路由函数返回
        ← JSON 响应
      ← 中间件链路返回
    ← FastAPI 应用返回
  ← uvicorn 发送响应
← HTTP 响应
```

启动方式：
    python main.py          # 直接运行
    uvicorn main:app        # 或通过 uvicorn 命令（生产环境推荐）

访问 http://127.0.0.1:11259/docs 查看 Swagger API 文档。
"""

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
import os

from config import settings

# ==================== 导入所有 API 路由模块 ====================
# 每个路由模块都定义了一个 APIRouter 实例，
# 在 include_router 时指定前缀（prefix）和标签（tags）。
# 这种模块组织方式的好处：
# - 每个路由文件专注于一个资源类型
# - 路由文件之间没有依赖关系
# - 新增路由只需导入 + 注册两行代码
from api.stories import router as stories_router
from api.features import router as features_router
from api.locations import router as locations_router
from api.settings_api import router as settings_router
from api.relationships import router as relationships_router
from api.items import router as items_router
from api.characters import router as characters_router
from api.chat import router as chat_router
from api.events import router as events_router
from api.foreshadows import router as foreshadows_router
from api.quests import router as quests_router
from api.memories import router as memories_router
from api.feature_group_features import router as feature_group_features_router
from api.chapters import router as chapters_router
from api.writing_rules import router as writing_rules_router
from api.time_units import router as time_units_router
from api.calendar import router as calendar_router
from api.timeline import router as timeline_router
from api.season_configs import router as season_configs_router

# ==================== 初始化 ====================

# 确保数据目录存在
# 如果 data/ 目录不存在，后续的数据库文件创建会失败
os.makedirs(settings.DATA_DIR, exist_ok=True)

# 创建 FastAPI 应用实例
app = FastAPI(
    title=settings.APP_NAME,
    version=settings.APP_VERSION,
    description="AI 故事编写引擎 API - 支持 AI 辅助的故事创作、角色管理、场景管理等功能"
)

# ==================== CORS 中间件 ====================
# 为什么需要 CORS？
# -----------------
# 浏览器的同源策略（Same-Origin Policy）默认禁止一个域名下的网页
# 向另一个域名发送 AJAX 请求。前端开发时运行在 localhost:5173（Vite），
# 后端运行在 localhost:11259，不同端口视为不同源，所以需要 CORS。
#
# allow_origins=["*"] 的含义：
# - "*" 表示允许任何来源（Any Origin）的请求
# - 开发环境很方便，但生产环境应该限制为具体的前端域名
# - 例如：allow_origins=["https://mystory.app"]
#
# allow_credentials=True 的作用：
# - 允许前端在跨域请求中发送 Cookie 和 HTTP 认证信息
# - 如果前端需要传递 Session Token 等，这个必须为 True
# - 注意：allow_origins=["*"] 和 allow_credentials=True 不能同时存在
#   因为浏览器规范禁止"通配符 + 凭证"的组合。
#   生产环境中请改用具体域名列表。
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173"],  # 允许前端 dev server 来源；通配符+credentials 违反 Fetch 规范
    allow_credentials=True,        # 允许携带凭证（Cookie/Token）
    allow_methods=["*"],           # 允许所有 HTTP 方法（GET/POST/PUT/DELETE 等）
    allow_headers=["*"],           # 允许所有请求头
)

# ==================== 注册 API 路由 ====================
# 路由注册的设计原则：
# -----------------
# 1. prefix 定义 URL 前缀，统一为 /api/stories/... 格式
# 2. tags 定义 API 文档中的分组标签
# 3. 顶级资源（stories、settings）直接挂在 /api/ 下
# 4. 子资源（characters、locations etc.）挂在 /api/stories/{story_id}/ 下
# 5. 这符合 RESTful API 的资源嵌套惯例
#
# 前缀说明：
# - /api/stories: 故事列表和单个故事操作
# - /api/stories/{story_id}/characters: 故事下的角色管理
# - /api/stories/{story_id}/locations: 故事下的场景管理
# - 以此类推...

# 故事管理（顶级路由）
app.include_router(stories_router, prefix="/api/stories", tags=["stories"])

# 故事子资源（需要 story_id 路径参数）
app.include_router(features_router, prefix="/api/stories/{story_id}/features", tags=["features"])
app.include_router(locations_router, prefix="/api/stories/{story_id}/locations", tags=["locations"])
app.include_router(relationships_router, prefix="/api/stories/{story_id}/relationships", tags=["relationships"])
app.include_router(items_router, prefix="/api/stories/{story_id}/items", tags=["items"])
app.include_router(characters_router, prefix="/api/stories/{story_id}/characters", tags=["characters"])
app.include_router(chat_router, prefix="/api/stories/{story_id}", tags=["chat"])
app.include_router(events_router, prefix="/api/stories/{story_id}/events", tags=["events"])
app.include_router(foreshadows_router, prefix="/api/stories/{story_id}/foreshadows", tags=["foreshadows"])
app.include_router(quests_router, prefix="/api/stories/{story_id}/quests", tags=["quests"])
app.include_router(chapters_router, prefix="/api/stories/{story_id}/chapters", tags=["chapters"])
app.include_router(writing_rules_router, prefix="/api/stories/{story_id}/writing-rules", tags=["writing-rules"])
# 记忆管理（双层嵌套：故事 → 角色 → 记忆）
# prefix 包含两层路径参数：story_id 和 character_id
app.include_router(
    memories_router,
    prefix="/api/stories/{story_id}/characters/{character_id}/memories",
    tags=["memories"]
)
# 特征组-特征关联（管理特征的多对多关系）
app.include_router(
    feature_group_features_router,
    prefix="/api/stories/{story_id}/feature-group-features",
    tags=["feature-group-features"]
)

# 时间管理模块（2026-06-24 新增）
# -------------------------------
# 时间管理是独立的功能模块，但数据关联到具体故事，
# 所以也使用 /api/stories/{story_id}/ 前缀。
app.include_router(time_units_router, prefix="/api/stories/{story_id}/time-units", tags=["time-units"])
app.include_router(calendar_router, prefix="/api/stories/{story_id}", tags=["calendar"])
app.include_router(timeline_router, prefix="/api/stories/{story_id}", tags=["timeline"])
app.include_router(season_configs_router, prefix="/api/stories/{story_id}/season-configs", tags=["season-configs"])

# 系统设置（顶级路由，不归属于具体故事）
# 路由前缀 /api/settings，管理全局配置
app.include_router(settings_router, prefix="/api/settings", tags=["settings"])


# ==================== 全局异常处理器 ====================

@app.exception_handler(500)
async def internal_error_handler(request: Request, exc: Exception):
    # Don't leak tracebacks in production
    return JSONResponse(
        status_code=500,
        content={"detail": "Internal server error"}
    )

@app.exception_handler(404)
async def not_found_handler(request: Request, exc: Exception):
    return JSONResponse(
        status_code=404,
        content={"detail": "Not found"}
    )


# ==================== 根路径端点 ====================

@app.get("/")
async def root():
    """
    根路径 - 返回应用基本信息

    这个端点是 API 的"门面"（Facade），
    前端或客户端首先访问这里获取应用元信息。

    用途：
    - 客户端可以快速检查后端是否在线
    - 显示应用名称和版本号给开发者
    - 作为 API 文档的快捷入口

    Returns:
        {"name": "...", "version": "...", "status": "running"}
    """
    return {
        "name": settings.APP_NAME,
        "version": settings.APP_VERSION,
        "status": "running"
    }


# ==================== 健康检查端点 ====================

@app.get("/health")
async def health():
    """
    健康检查端点

    这是为基础设施监控设计的端点，用于：
    1. 负载均衡器：检查后端实例是否存活，决定流量分发
    2. 容器编排（K8s）：liveness probe 和 readiness probe
    3. 监控系统：定期轮询检查服务可用性
    4. CI/CD 管道：部署后验证服务是否成功启动

    为什么单独有一个 /health 端点而不是用根路径？
    - 职责分离：/ 返回业务信息，/health 返回健康状态
    - 监控系统通常只关心 200/非 200，不关心返回值内容
    - 避免根路径的业务逻辑影响健康检查的准确性

    Returns:
        {"status": "healthy"}
    """
    return {"status": "healthy"}


# ==================== 启动入口 ====================

if __name__ == "__main__":
    """
    直接运行 python main.py 时的启动逻辑。

    这里使用 uvicorn.run() 编程式启动 ASGI 服务器，
    相当于在命令行执行：uvicorn main:app --host 0.0.0.0 --port 11259

    为什么同时支持两种启动方式？
    - python main.py：开发时最方便，一行命令搞定
    - uvicorn main:app：生产环境用，可以配置更多参数（workers、ssl 等）

    reload=True 的作用：
    - 代码变更时自动重启服务器（开发效率提升神器）
    - 底层使用 watchfiles 库监控文件变更
    - 注意：生产环境不要开启 reload，会有性能开销
    """
    import uvicorn
    uvicorn.run(
        "main:app",
        host=settings.HOST,
        port=settings.PORT,
        reload=settings.DEBUG  # 调试模式下开启热重载
    )
