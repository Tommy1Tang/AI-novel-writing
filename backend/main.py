"""
AI 故事编写引擎 - FastAPI 应用入口

本模块是整个后端服务的入口文件，负责：
1. 创建 FastAPI 应用实例
2. 配置 CORS 跨域中间件
3. 注册所有 API 路由
4. 提供健康检查端点
5. 启动 uvicorn 服务器

启动方式：
    python main.py
    # 或
    uvicorn main:app --host 127.0.0.1 --port 11259

访问 http://127.0.0.1:11259/docs 查看 Swagger API 文档。
"""

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
import os

from config import settings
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

# 确保数据目录存在
os.makedirs(settings.DATA_DIR, exist_ok=True)

# 创建 FastAPI 应用实例
app = FastAPI(
    title=settings.APP_NAME,
    version=settings.APP_VERSION,
    description="AI 故事编写引擎 API - 支持 AI 辅助的故事创作、角色管理、场景管理等功能"
)

# 配置 CORS 中间件（允许前端跨域请求）
# 生产环境应限制 allow_origins 为具体域名
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],           # 允许所有来源（开发环境）
    allow_credentials=True,        # 允许携带凭证
    allow_methods=["*"],           # 允许所有 HTTP 方法
    allow_headers=["*"],           # 允许所有请求头
)

# ==================== 注册路由 ====================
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
app.include_router(
    memories_router,
    prefix="/api/stories/{story_id}/characters/{character_id}/memories",
    tags=["memories"]
)
app.include_router(
    feature_group_features_router,
    prefix="/api/stories/{story_id}/feature-group-features",
    tags=["feature-group-features"]
)

# 时间管理模块（2026-06-24 新增）
app.include_router(time_units_router, prefix="/api/stories/{story_id}/time-units", tags=["time-units"])
app.include_router(calendar_router, prefix="/api/stories/{story_id}", tags=["calendar"])
app.include_router(timeline_router, prefix="/api/stories/{story_id}", tags=["timeline"])
app.include_router(season_configs_router, prefix="/api/stories/{story_id}/season-configs", tags=["season-configs"])

# 系统设置（顶级路由）
app.include_router(settings_router, prefix="/api/settings", tags=["settings"])


@app.get("/")
async def root():
    """
    根路径 - 返回应用基本信息

    Returns:
        {"name": "...", "version": "...", "status": "running"}
    """
    return {
        "name": settings.APP_NAME,
        "version": settings.APP_VERSION,
        "status": "running"
    }


@app.get("/health")
async def health():
    """
    健康检查端点

    用于监控和负载均衡器检查服务是否正常运行。

    Returns:
        {"status": "healthy"}
    """
    return {"status": "healthy"}


if __name__ == "__main__":
    # 直接运行 python main.py 时启动 uvicorn 服务器
    import uvicorn
    uvicorn.run(
        "main:app",
        host=settings.HOST,
        port=settings.PORT,
        reload=settings.DEBUG  # 调试模式下开启热重载
    )
