# FastAPI 入口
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

# 创建数据目录
os.makedirs(settings.DATA_DIR, exist_ok=True)

# 创建 FastAPI 应用
app = FastAPI(
    title=settings.APP_NAME,
    version=settings.APP_VERSION,
    description="AI 故事编写引擎 API"
)

# CORS 配置
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# 注册路由
app.include_router(stories_router, prefix="/api/stories", tags=["stories"])
app.include_router(features_router, prefix="/api/stories/{story_id}/features", tags=["features"])
app.include_router(locations_router, prefix="/api/stories/{story_id}/locations", tags=["locations"])
app.include_router(settings_router, prefix="/api/settings", tags=["settings"])
app.include_router(relationships_router, prefix="/api/stories/{story_id}/relationships", tags=["relationships"])
app.include_router(items_router, prefix="/api/stories/{story_id}/items", tags=["items"])
app.include_router(characters_router, prefix="/api/stories/{story_id}/characters", tags=["characters"])
app.include_router(chat_router, prefix="/api/stories/{story_id}", tags=["chat"])
app.include_router(events_router, prefix="/api/stories/{story_id}/events", tags=["events"])
app.include_router(foreshadows_router, prefix="/api/stories/{story_id}/foreshadows", tags=["foreshadows"])
app.include_router(quests_router, prefix="/api/stories/{story_id}/quests", tags=["quests"])


@app.get("/")
async def root():
    return {
        "name": settings.APP_NAME,
        "version": settings.APP_VERSION,
        "status": "running"
    }


@app.get("/health")
async def health():
    return {"status": "healthy"}


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "main:app",
        host=settings.HOST,
        port=settings.PORT,
        reload=settings.DEBUG
    )
