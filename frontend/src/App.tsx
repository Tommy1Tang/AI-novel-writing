/**
 * 应用根组件 - 路由配置
 *
 * 本文件定义了 AI 故事编写引擎前端应用的路由结构。
 * 使用 React Router v6 进行路由管理。
 *
 * 路由结构：
 * /                         → 重定向到 /stories
 * /settings                 → 系统设置页面
 * /stories                  → 故事列表页面
 * /stories/:storyId         → 故事详情页面
 * /stories/:storyId/chat    → 故事编写对话页面（核心功能）
 * /stories/:storyId/characters           → 角色列表页面
 * /stories/:storyId/characters/:id       → 角色详情页面
 * /stories/:storyId/locations            → 场景列表页面
 * /stories/:storyId/locations/:id        → 场景详情页面
 * /stories/:storyId/items                → 物品列表页面
 * /stories/:storyId/items/:id            → 物品详情页面
 * /stories/:storyId/foreshadows          → 伏笔管理页面
 * /stories/:storyId/events               → 事件管理页面
 * /stories/:storyId/quests               → 任务管理页面
 */

import { BrowserRouter, Routes, Route, Navigate } from 'react-router-dom'
import StoryListPage from './pages/StoryListPage'
import SettingsPage from './pages/SettingsPage'
import StoryDetailPage from './pages/StoryDetailPage'
import ChatPage from './pages/ChatPage'
import CharacterListPage from './pages/CharacterListPage'
import CharacterDetailPage from './pages/CharacterDetailPage'
import LocationListPage from './pages/LocationListPage'
import LocationDetailPage from './pages/LocationDetailPage'
import ItemListPage from './pages/ItemListPage'
import ItemDetailPage from './pages/ItemDetailPage'
import ForeshadowListPage from './pages/ForeshadowListPage'
import EventListPage from './pages/EventListPage'
import QuestListPage from './pages/QuestListPage'
import FeatureManagePage from './pages/FeatureManagePage'
import WritingTemplatePage from './pages/WritingTemplatePage'
import ChapterListPage from './pages/ChapterListPage'
import ChapterEditPage from './pages/ChapterEditPage'
import TimeManagePage from './pages/TimeManagePage'
import TimeConfigPage from './pages/TimeConfigPage'
import TimelineViewPage from './pages/TimelineViewPage'

/**
 * App 根组件
 *
 * 使用 BrowserRouter 提供路由上下文，Routes 定义路由表。
 */
function App() {
  return (
    <BrowserRouter>
      <Routes>
        {/* 根路径重定向到故事列表 */}
        <Route path="/" element={<Navigate to="/stories" replace />} />

        {/* 系统设置页面 */}
        <Route path="/settings" element={<SettingsPage />} />

        {/* 故事管理路由 */}
        <Route path="/stories" element={<StoryListPage />} />
        <Route path="/stories/:storyId" element={<StoryDetailPage />} />
        <Route path="/stories/:storyId/chat" element={<ChatPage />} />

        {/* 角色管理路由 */}
        <Route path="/stories/:storyId/characters" element={<CharacterListPage />} />
        <Route path="/stories/:storyId/characters/:characterId" element={<CharacterDetailPage />} />

        {/* 场景管理路由 */}
        <Route path="/stories/:storyId/locations" element={<LocationListPage />} />
        <Route path="/stories/:storyId/locations/:locationId" element={<LocationDetailPage />} />

        {/* 物品管理路由 */}
        <Route path="/stories/:storyId/items" element={<ItemListPage />} />
        <Route path="/stories/:storyId/items/:itemId" element={<ItemDetailPage />} />

        {/* 章节管理路由 */}
        <Route path="/stories/:storyId/chapters" element={<ChapterListPage />} />
        <Route path="/stories/:storyId/chapters/:chapterId" element={<ChapterEditPage />} />

        {/* 特征管理路由 */}
        <Route path="/stories/:storyId/features" element={<FeatureManagePage />} />

        {/* 写作模板路由 */}
        <Route path="/stories/:storyId/writing-templates" element={<WritingTemplatePage />} />

        {/* 伏笔、事件、任务管理路由 */}
        <Route path="/stories/:storyId/foreshadows" element={<ForeshadowListPage />} />
        <Route path="/stories/:storyId/events" element={<EventListPage />} />
        <Route path="/stories/:storyId/quests" element={<QuestListPage />} />

        {/* 时间管理路由 */}
        <Route path="/stories/:storyId/time" element={<TimeManagePage />} />
        <Route path="/stories/:storyId/time/timeline" element={<TimelineViewPage />} />
        <Route path="/stories/:storyId/time/config" element={<TimeConfigPage />} />
      </Routes>
    </BrowserRouter>
  )
}

export default App
