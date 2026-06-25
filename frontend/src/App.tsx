/**
 * 应用根组件 - 路由配置
 *
 * ═══════════════════════════════════════════════
 * 本文件定义了 AI 故事编写引擎前端应用的路由结构。
 * 使用 React Router v6 进行路由管理。
 *
 * ### 路由约定
 *
 * 路径模式：/stories/:storyId/{module}[/:subId]
 * - storyId:   故事 ID（UUID），所有故事相关路由的首段参数
 * - module:    功能模块名称（chat / characters / locations / items / etc.）
 * - subId:     子实体 ID（characterId / locationId / itemId / chapterId）
 *
 * URL 参数通过 useParams() 获取：
 *   useParams<{ storyId: string }>()       → { storyId: "xxx" }
 *   useParams<{ storyId: string; characterId: string }>() → { storyId: "xxx", characterId: "yyy" }
 *
 * ### 路由分组
 *
 * 1. 根路径与系统级
 * 2. 故事管理（列表/详情/对话）
 * 3. 实体管理（角色/场景/物品/章节）
 * 4. 特征与写作模板
 * 5. 情节管理（伏笔/事件/任务）
 * 6. 时间管理（主管理/时间线/配置）
 *
 * ### 共 22 条路由（含重定向）
 */

// ── React Router v6 ──
// BrowserRouter: 使用 HTML5 history API 的路由容器
// Routes:       路由匹配容器，自动选择最佳匹配
// Route:        单条路由定义（path + element）
// Navigate:     重定向组件（replace 属性表示替换历史记录而非新增）
import { BrowserRouter, Routes, Route, Navigate } from 'react-router-dom'

// ═══════════════════════════════════════════════
// 页面组件导入（共 19 个页面）
// 所有页面位于 src/pages/ 目录下
// ═══════════════════════════════════════════════

// ── 系统级页面 ──
import StoryListPage from './pages/StoryListPage'    // 首页：故事列表
import SettingsPage from './pages/SettingsPage'      // 系统设置（LLM API 配置）

// ── 故事管理页面 ──
import StoryDetailPage from './pages/StoryDetailPage' // 故事详情 + 功能入口导航
import ChatPage from './pages/ChatPage'               // 【核心】故事编写对话

// ── 角色管理页面 ──
import CharacterListPage from './pages/CharacterListPage'     // 角色列表
import CharacterDetailPage from './pages/CharacterDetailPage' // 角色详情（特征/关系/记忆）

// ── 场景管理页面 ──
import LocationListPage from './pages/LocationListPage'       // 场景列表
import LocationDetailPage from './pages/LocationDetailPage'   // 场景详情

// ── 物品管理页面 ──
import ItemListPage from './pages/ItemListPage'       // 物品列表
import ItemDetailPage from './pages/ItemDetailPage'   // 物品详情

// ── 情节管理页面 ──
import ForeshadowListPage from './pages/ForeshadowListPage' // 伏笔管理
import EventListPage from './pages/EventListPage'           // 事件管理
import QuestListPage from './pages/QuestListPage'           // 任务管理

// ── 特征与写作模板页面 ──
import FeatureManagePage from './pages/FeatureManagePage'     // 特征定义管理（EAV 配置）
import WritingTemplatePage from './pages/WritingTemplatePage' // 写作模板

// ── 章节管理页面 ──
import ChapterListPage from './pages/ChapterListPage'  // 章节列表
import ChapterEditPage from './pages/ChapterEditPage'  // 章节编辑

// ── 时间管理页面 ──
import TimeManagePage from './pages/TimeManagePage'    // 时间管理主页面
import TimeConfigPage from './pages/TimeConfigPage'    // 时间单位配置
import TimelineViewPage from './pages/TimelineViewPage' // 时间线视图

/**
 * App 根组件
 *
 * 使用 BrowserRouter 提供路由上下文，Routes 定义路由匹配规则。
 * React Router v6 使用 element 属性（而不是 v5 的 component 属性）
 * 来指定渲染的组件。
 */
function App() {
  return (
    <BrowserRouter>
      <Routes>
        {/* ═══════════════════ 分组 1：根路径与系统级 ═══════════════════ */}

        {/* 根路径重定向 → 故事列表页
            replace 属性：替换当前历史记录条目（用户无法通过「返回」回到根路径） */}
        <Route path="/" element={<Navigate to="/stories" replace />} />

        {/* 系统设置页面：配置 LLM API（提供商、Key、模型）、Temperature 等 */}
        <Route path="/settings" element={<SettingsPage />} />

        {/* ═══════════════════ 分组 2：故事管理 ═══════════════════ */}

        {/* 故事列表页（首页）：展示所有故事卡片，支持创建/删除 */}
        <Route path="/stories" element={<StoryListPage />} />

        {/* 故事详情页：展示故事统计概览，提供所有功能模块的导航入口 */}
        <Route path="/stories/:storyId" element={<StoryDetailPage />} />

        {/* 【核心】故事编写对话页：AI 辅助的故事创作界面，支持 SSE 流式生成 */}
        <Route path="/stories/:storyId/chat" element={<ChatPage />} />

        {/* ═══════════════════ 分组 3：角色管理 ═══════════════════ */}

        {/* 角色列表页：展示故事中所有角色，支持创建/删除/批量导入 */}
        <Route path="/stories/:storyId/characters" element={<CharacterListPage />} />

        {/* 角色详情页：查看和编辑角色信息、特征值（EAV）、关系网络、角色记忆 */}
        <Route path="/stories/:storyId/characters/:characterId" element={<CharacterDetailPage />} />

        {/* ═══════════════════ 分组 4：场景管理 ═══════════════════ */}

        {/* 场景列表页：展示故事中的所有场景，支持层级结构 */}
        <Route path="/stories/:storyId/locations" element={<LocationListPage />} />

        {/* 场景详情页：查看和编辑场景信息、特征值、连通性、NPC 日程 */}
        <Route path="/stories/:storyId/locations/:locationId" element={<LocationDetailPage />} />

        {/* ═══════════════════ 分组 5：物品管理 ═══════════════════ */}

        {/* 物品列表页：展示故事中的所有物品 */}
        <Route path="/stories/:storyId/items" element={<ItemListPage />} />

        {/* 物品详情页：查看和编辑物品信息、特征值、持有者 */}
        <Route path="/stories/:storyId/items/:itemId" element={<ItemDetailPage />} />

        {/* ═══════════════════ 分组 6：章节管理 ═══════════════════ */}

        {/* 章节列表页：展示故事的所有已保存章节 */}
        <Route path="/stories/:storyId/chapters" element={<ChapterListPage />} />

        {/* 章节编辑页：编辑已保存的章节内容 */}
        <Route path="/stories/:storyId/chapters/:chapterId" element={<ChapterEditPage />} />

        {/* ═══════════════════ 分组 7：特征与写作模板 ═══════════════════ */}

        {/* 特征管理页：管理 EAV 特征定义和特征组，支持批量导入特征定义 */}
        <Route path="/stories/:storyId/features" element={<FeatureManagePage />} />

        {/* 写作模板页：管理不同类型的写作参考模板（打斗描写、环境描写等） */}
        <Route path="/stories/:storyId/writing-templates" element={<WritingTemplatePage />} />

        {/* ═══════════════════ 分组 8：情节管理 ═══════════════════ */}

        {/* 伏笔管理页：管理故事伏笔（线索/暗示），状态流转：待激活 → 已就绪 → 已激活 */}
        <Route path="/stories/:storyId/foreshadows" element={<ForeshadowListPage />} />

        {/* 事件管理页：管理故事事件，状态流转：待处理 → 进行中 → 已解决/已放弃 */}
        <Route path="/stories/:storyId/events" element={<EventListPage />} />

        {/* 任务管理页：管理故事任务，状态流转：锁定 → 就绪 → 进行中 → 完成/失败 */}
        <Route path="/stories/:storyId/quests" element={<QuestListPage />} />

        {/* ═══════════════════ 分组 9：时间管理 ═══════════════════ */}

        {/* 时间管理主页面：查看/推进故事时间，管理季节、节日、时间线 */}
        <Route path="/stories/:storyId/time" element={<TimeManagePage />} />

        {/* 时间线视图：可视化展示章节的时间分布，支持时间跳跃和闪回标注 */}
        <Route path="/stories/:storyId/time/timeline" element={<TimelineViewPage />} />

        {/* 时间配置页：配置时间单位模板（年/月/日等层级和换算关系） */}
        <Route path="/stories/:storyId/time/config" element={<TimeConfigPage />} />
      </Routes>
    </BrowserRouter>
  )
}

export default App
