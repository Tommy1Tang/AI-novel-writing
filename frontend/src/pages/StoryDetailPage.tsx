/**
 * 故事详情页面
 *
 * ═══════════════════════════════════════════════
 * 故事详情页是故事维度的「导航中心」。
 * 用户进入一个故事后首先看到此页面，然后选择进入具体功能模块。
 *
 * ### 页面职责
 *
 * 1. 展示故事统计概览（章节数、角色数、场景数、故事状态）
 * 2. 提供标签页切换导航 → 选择功能入口
 * 3. 功能入口卡片 → 点击跳转到对应的管理页面
 * 4. 快速操作卡片（快速编写、查看角色、查看场景等快捷入口）
 * 5. 支持在线编辑故事名称和简介
 *
 * ### 状态管理（Zustand）
 *
 * - useStoryStore：管理 currentStory、loading 状态
 *   - fetchStory(storyId)：从 API 加载故事详情
 *   - clearCurrentStory()：组件卸载时清理
 *   - updateStory()：保存故事信息编辑
 *
 * ### useEffect 清理模式
 *
 * 注意 return 语句中的清理函数：
 * useEffect(() => {
 *   fetchStory(storyId);
 *   return () => clearCurrentStory();  // 组件卸载时调用
 * }, [storyId, ...]);
 *
 * 这是 React 的「清理副作用」模式，防止组件卸载后数据残留。
 *
 * 功能：
 * - 显示故事基本信息（名称、简介、状态、统计数据）
 * - 提供功能入口：故事编写、角色管理、场景管理、物品管理
 * - 返回故事列表
 *
 * 设计特点：
 * - 使用新的设计系统，统一视觉风格
 * - 温暖的橙色主色调，体现人文创作感
 * - 清晰的功能入口卡片，易于导航
 * - 微交互动画，提升用户体验
 */

// ── React Hooks ──
// useEffect: 生命周期管理（加载数据、清理数据）
// useState:  本地状态管理（当前标签页、编辑状态）
import { useEffect, useState } from 'react';
// ── React Router ──
// useParams: 提取 URL 路由参数（如 /stories/:storyId → { storyId: "xxx" }）
// useNavigate: 编程式导航
import { useParams, useNavigate } from 'react-router-dom';
// ── Zustand Store ──
// useStoryStore: 故事相关的全局状态和方法
//   currentStory: 当前展示的故事数据
//   loading:      数据加载中标记
//   fetchStory:   从 API 加载故事详情
//   clearCurrentStory: 清理当前故事（组件卸载时调用）
//   updateStory:  更新故事信息
import { useStoryStore } from '../stores/storyStore';

/**
 * StoryDetailPage 组件
 *
 * 故事详情页面，展示故事信息和功能入口。
 */
export default function StoryDetailPage() {
  // ── URL 路由参数 ──
  // 从 /stories/:storyId 路径中提取故事 ID
  const { storyId } = useParams<{ storyId: string }>();
  const navigate = useNavigate();

  // ── Zustand Store ──
  // 解构 useStoryStore 中的状态和方法
  const { currentStory, loading, fetchStory, clearCurrentStory, updateStory } = useStoryStore();

  // ── 本地状态 ──
  // activeTab: 当前激活的功能标签页，默认显示「故事编写」
  const [activeTab, setActiveTab] = useState('chat');

  // ── 故事信息编辑状态 ──
  // editing:   是否处于编辑模式
  // editName:  编辑中的故事名称
  // editDesc:  编辑中的故事描述
  const [editing, setEditing] = useState(false);
  const [editName, setEditName] = useState('');
  const [editDesc, setEditDesc] = useState('');

  // ── useEffect：加载故事详情 + 清理 ──
  // 流程：
  // 1. 组件挂载或 storyId 变化时，调用 API 加载故事数据
  // 2. return 的清理函数会在组件卸载时调用
  // 3. clearCurrentStory() 清空 store 中的 currentStory
  // 4. 这是防止内存泄漏和状态污染的常见模式
  useEffect(() => {
    if (storyId) {
      fetchStory(storyId);
    }
    return () => clearCurrentStory();
  }, [storyId, fetchStory, clearCurrentStory]);

  // ── 条件渲染：加载中状态 ──
  // 当 loading 为 true 或 currentStory 尚未加载完成时，
  // 显示全屏居中加载动画。
  // 这种「提前 return」的模式是 React 中处理异步数据加载的常见做法。
  if (loading || !currentStory) {
    return (
      <div 
        className="min-h-screen flex items-center justify-center"
        style={{ backgroundColor: 'var(--color-bg-secondary)' }}
      >
        <div className="spinner-lg"></div>
      </div>
    );
  }

  /**
   * 功能标签页配置数组
   *
   * 每个标签对应一个功能模块的入口。
   * 这是一个「数据驱动 UI」的模式：将配置数据集中定义，
   * 然后在 JSX 中遍历渲染，便于维护和扩展。
   *
   * 每个 tabItem 包含：
   * - key:         标签标识，用于切换和匹配
   * - label:       显示名称
   * - icon:        SVG 图标
   * - description: 功能简介
   * - color:       主题色（用于按钮和卡片高亮）
   * - bgColor:     背景色
   * - path:        点击后的跳转路径
   */
  const tabItems = [
    {
      key: 'chat',
      label: '故事编写',
      icon: (
        <svg 
          className="w-5 h-5" 
          fill="none" 
          stroke="currentColor" 
          viewBox="0 0 24 24"
        >
          <path 
            strokeLinecap="round" 
            strokeLinejoin="round" 
            strokeWidth={2} 
            d="M11 5H6a2 2 0 00-2 2v11a2 2 0 002 2h11a2 2 0 002-2v-5m-1.414-9.414a2 2 0 112.828 2.828L11.828 15H9v-2.828l8.586-8.586z"
          />
        </svg>
      ),
      description: '进入 AI 对话界面，开始编写和生成故事内容。',
      color: 'var(--color-primary)',
      bgColor: 'var(--color-primary-50)',
      path: `/stories/${storyId}/chat`,
    },
    {
      key: 'characters',
      label: '角色管理',
      icon: (
        <svg 
          className="w-5 h-5" 
          fill="none" 
          stroke="currentColor" 
          viewBox="0 0 24 24"
        >
          <path 
            strokeLinecap="round" 
            strokeLinejoin="round" 
            strokeWidth={2} 
            d="M17 20h5v-2a3 3 0 00-5.356-1.857M17 20H7m10 0v-2c0-.656-.126-1.283-.356-1.857M7 20H2v-2a3 3 0 015.356-1.857M7 20v-2c0-.656.126-1.283.356-1.857m0 0a5.002 5.002 0 019.288 0M15 7a3 3 0 11-6 0 3 3 0 016 0zm6 3a2 2 0 11-4 0 2 2 0 014 0zM7 10a2 2 0 11-4 0 2 2 0 014 0z"
          />
        </svg>
      ),
      description: '管理故事中的角色，包括角色创建、特征管理、关系管理等。',
      color: 'var(--color-secondary)',
      bgColor: 'rgba(106, 155, 204, 0.1)',
      path: `/stories/${storyId}/characters`,
    },
    {
      key: 'locations',
      label: '场景管理',
      icon: (
        <svg 
          className="w-5 h-5" 
          fill="none" 
          stroke="currentColor" 
          viewBox="0 0 24 24"
        >
          <path 
            strokeLinecap="round" 
            strokeLinejoin="round" 
            strokeWidth={2} 
            d="M17.657 16.657L13.414 20.9a1.998 1.998 0 01-2.827 0l-4.244-4.243a8 8 0 1111.314 0z"
          />
          <path 
            strokeLinecap="round" 
            strokeLinejoin="round" 
            strokeWidth={2} 
            d="M15 11a3 3 0 11-6 0 3 3 0 016 0z"
          />
        </svg>
      ),
      description: '管理故事中的场景，包括场景创建、层级管理、连通性等。',
      color: 'var(--color-tertiary)',
      bgColor: 'rgba(120, 140, 93, 0.1)',
      path: `/stories/${storyId}/locations`,
    },
    {
      key: 'items',
      label: '物品管理',
      icon: (
        <svg 
          className="w-5 h-5" 
          fill="none" 
          stroke="currentColor" 
          viewBox="0 0 24 24"
        >
          <path 
            strokeLinecap="round" 
            strokeLinejoin="round" 
            strokeWidth={2} 
            d="M5 3v4M3 5h4M6 17v4m-2-2h4m5-16l2.286 6.857L21 12l-5.714 2.143L13 21l-2.286-6.857L5 12l5.714-2.143L13 3z"
          />
        </svg>
      ),
      description: '管理故事中的物品，包括物品创建、特征管理、持有者管理等。',
      color: 'var(--color-accent)',
      bgColor: 'rgba(176, 122, 172, 0.1)',
      path: `/stories/${storyId}/items`,
    },
    {
      key: 'chapters',
      label: '章节管理',
      icon: (
        <svg 
          className="w-5 h-5" 
          fill="none" 
          stroke="currentColor" 
          viewBox="0 0 24 24"
        >
          <path 
            strokeLinecap="round" 
            strokeLinejoin="round" 
            strokeWidth={2} 
            d="M9 12h6m-6 4h6m2 5H7a2 2 0 01-2-2V5a2 2 0 012-2h5.586a1 1 0 01.707.293l5.414 5.414a1 1 0 01.293.707V19a2 2 0 01-2 2z"
          />
        </svg>
      ),
      description: '管理故事中的章节，查看、编辑和删除已生成的章节内容。',
      color: 'var(--color-primary)',
      bgColor: 'var(--color-primary-50)',
      path: `/stories/${storyId}/chapters`,
    },
    {
      key: 'foreshadows',
      label: '伏笔管理',
      icon: (
        <svg 
          className="w-5 h-5" 
          fill="none" 
          stroke="currentColor" 
          viewBox="0 0 24 24"
        >
          <path 
            strokeLinecap="round" 
            strokeLinejoin="round" 
            strokeWidth={2} 
            d="M15 12a3 3 0 11-6 0 3 3 0 016 0z"
          />
          <path 
            strokeLinecap="round" 
            strokeLinejoin="round" 
            strokeWidth={2} 
            d="M2.458 12C3.732 7.943 7.523 5 12 5c4.478 0 8.268 2.943 9.542 7-1.274 4.057-5.064 7-9.542 7-4.477 0-8.268-2.943-9.542-7z"
          />
        </svg>
      ),
      description: '管理故事中的伏笔（线索/暗示），支持状态流转：待激活 → 已就绪 → 已激活。',
      color: 'var(--color-warning)',
      bgColor: 'rgba(217, 119, 87, 0.1)',
      path: `/stories/${storyId}/foreshadows`,
    },
    {
      key: 'events',
      label: '事件管理',
      icon: (
        <svg 
          className="w-5 h-5" 
          fill="none" 
          stroke="currentColor" 
          viewBox="0 0 24 24"
        >
          <path 
            strokeLinecap="round" 
            strokeLinejoin="round" 
            strokeWidth={2} 
            d="M13 10V3L4 14h7v7l9-11h-7z"
          />
        </svg>
      ),
      description: '管理故事中的事件，记录情节发展的关键节点。',
      color: 'var(--color-accent)',
      bgColor: 'rgba(176, 122, 172, 0.1)',
      path: `/stories/${storyId}/events`,
    },
    {
      key: 'quests',
      label: '任务管理',
      icon: (
        <svg 
          className="w-5 h-5" 
          fill="none" 
          stroke="currentColor" 
          viewBox="0 0 24 24"
        >
          <path 
            strokeLinecap="round" 
            strokeLinejoin="round" 
            strokeWidth={2} 
            d="M9 5H7a2 2 0 00-2 2v12a2 2 0 002 2h10a2 2 0 002-2V7a2 2 0 00-2-2h-2M9 5a2 2 0 002 2h2a2 2 0 002-2M9 5a2 2 0 012-2h2a2 2 0 012 2m-3 7h3m-3 4h3m-6-4h.01M9 16h.01"
          />
        </svg>
      ),
      description: '管理故事中的任务，推动情节发展。',
      color: 'var(--color-warning)',
      bgColor: 'rgba(217, 119, 87, 0.1)',
      path: `/stories/${storyId}/quests`,
    },
    {
      key: 'features',
      label: '特征管理',
      icon: (
        <svg 
          className="w-5 h-5" 
          fill="none" 
          stroke="currentColor" 
          viewBox="0 0 24 24"
        >
          <path 
            strokeLinecap="round" 
            strokeLinejoin="round" 
            strokeWidth={2} 
            d="M4 5a1 1 0 011-1h14a1 1 0 011 1v2a1 1 0 01-1 1H5a1 1 0 01-1-1V5zM4 13a1 1 0 011-1h6a1 1 0 011 1v6a1 1 0 01-1 1H5a1 1 0 01-1-1v-6zM16 13a1 1 0 011-1h2a1 1 0 011 1v6a1 1 0 01-1 1h-2a1 1 0 01-1-1v-6z"
          />
        </svg>
      ),
      description: '管理故事中的特征定义和特征组，包括创建特征、创建特征组、绑定特征到特征组等。',
      color: 'var(--color-gray-600)',
      bgColor: 'var(--color-gray-100)',
      path: `/stories/${storyId}/features`,
    },
    {
      key: 'writing-templates',
      label: '写作模板',
      icon: (
        <svg 
          className="w-5 h-5" 
          fill="none" 
          stroke="currentColor" 
          viewBox="0 0 24 24"
        >
          <path 
            strokeLinecap="round" 
            strokeLinejoin="round" 
            strokeWidth={2} 
            d="M11 5H6a2 2 0 00-2 2v11a2 2 0 002 2h11a2 2 0 002-2v-5m-1.414-9.414a2 2 0 112.828 2.828L11.828 15H9v-2.828l8.586-8.586z"
          />
        </svg>
      ),
      description: '管理故事的写作模板，为不同类型的小说添加专属的写作参考（如打斗描写、人物描写等）。',
      color: 'var(--color-primary)',
      bgColor: 'var(--color-primary-50)',
      path: `/stories/${storyId}/writing-templates`,
    },
    {
      key: 'time',
      label: '时间管理',
      icon: (
        <svg 
          className="w-5 h-5" 
          fill="none" 
          stroke="currentColor" 
          viewBox="0 0 24 24"
        >
          <path 
            strokeLinecap="round" 
            strokeLinejoin="round" 
            strokeWidth={2} 
            d="M12 8v4l3 3m6-3a9 9 0 11-18 0 9 9 0 0118 0z"
          />
        </svg>
      ),
      description: '管理故事时间系统，包括时间单位配置、时间推进、季节管理、时间线视图和角色年龄追踪。',
      color: 'var(--color-info)',
      bgColor: 'rgba(102, 179, 255, 0.1)',
      path: `/stories/${storyId}/time`,
    },
  ];

  // ── 获取当前激活标签页的完整信息 ──
  // 用于渲染功能入口卡片的内容和图标
  const activeTabItem = tabItems.find(item => item.key === activeTab);

  // ═════════════════════════════════════════════════════════
  // 渲染（JSX）
  // 整体结构：
  // ┌──────────────────────────────────────────────┐
  // │  顶部导航栏（返回 + 故事名称/编辑）            │
  // ├──────────────────────────────────────────────┤
  // │  统计卡片（章节 / 角色 / 场景 / 状态）         │
  // ├──────────────────────────────────────────────┤
  // │  功能标签页导航（选项卡按钮组）                 │
  // ├──────────────────────────────────────────────┤
  // │  功能入口卡片（当前选中标签的详细描述 + 入口）   │
  // ├──────────────────────────────────────────────┤
  // │  快速操作区（3 个快捷入口卡片）                 │
  // └──────────────────────────────────────────────┘
  // ═════════════════════════════════════════════════════════
  return (
    <div 
      className="min-h-screen"
      style={{ backgroundColor: 'var(--color-bg-secondary)' }}
    >
      {/* ── 顶部导航栏 ──
          左：返回按钮（跳转到故事列表 /stories）
          中：故事名称（可点击编辑图标进入编辑模式）
          编辑模式下显示输入框 + 保存/取消按钮 */}
      <header 
        className="sticky top-0 z-10 backdrop-blur-md"
        style={{ 
          backgroundColor: 'rgba(255, 255, 255, 0.8)',
          borderBottom: '1px solid var(--color-border)',
          boxShadow: 'var(--shadow-sm)'
        }}
      >
        <div className="max-w-6xl mx-auto px-6 py-4 flex items-center gap-4">
          <button
            onClick={() => navigate('/stories')}
            className="btn btn-ghost btn-sm"
            style={{ 
              display: 'flex',
              alignItems: 'center',
              gap: 'var(--space-1)',
              color: 'var(--color-text-secondary)'
            }}
          >
            <svg 
              className="w-5 h-5" 
              fill="none" 
              stroke="currentColor" 
              viewBox="0 0 24 24"
            >
              <path 
                strokeLinecap="round" 
                strokeLinejoin="round" 
                strokeWidth={2} 
                d="M10 19l-7-7m0 0l7-7m-7 7h18"
              />
            </svg>
            返回
          </button>
          {/* ── 故事名称 / 编辑区 ──
              editing 为 true 时显示输入框，false 时显示文本 */}
          <div 
            className="flex-1 min-w-0"
            style={{ 
              paddingLeft: 'var(--space-4)',
              borderLeft: '1px solid var(--color-border)'
            }}
          >
            {editing ? (
              <div className="flex flex-col gap-2">
                <input
                  type="text" value={editName}
                  onChange={(e) => setEditName(e.target.value)}
                  className="px-2 py-1 border rounded text-lg font-bold"
                  style={{ fontFamily: 'var(--font-heading)' }}
                  autoFocus
                />
                <input
                  type="text" value={editDesc}
                  onChange={(e) => setEditDesc(e.target.value)}
                  className="px-2 py-1 border rounded text-sm"
                  placeholder="故事简介（可选）"
                />
                <div className="flex gap-2">
                  <button onClick={async () => {
                    if (storyId && editName.trim()) {
                      // 调用 API 持久化保存
                      await updateStory(storyId, { name: editName.trim(), description: editDesc.trim() || null });
                      setEditing(false);
                    }
                  }} className="btn btn-sm" style={{ color: 'var(--color-primary)' }}>保存</button>
                  <button onClick={() => setEditing(false)} className="btn btn-sm" style={{ color: 'var(--color-text-secondary)' }}>取消</button>
                </div>
              </div>
            ) : (
              <>
                <div className="flex items-center gap-2">
                  <h1 style={{ fontFamily: 'var(--font-heading)', fontSize: 'var(--text-xl)', fontWeight: 'var(--font-bold)', color: 'var(--color-gray-800)', margin: 0 }}>
                    {currentStory.name}
                  </h1>
                  <button onClick={() => { setEditName(currentStory.name); setEditDesc(currentStory.description || ''); setEditing(true); }}
                    className="btn btn-ghost btn-sm" style={{ color: 'var(--color-text-secondary)', flexShrink: 0 }} title="编辑">
                    <svg className="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                      <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M11 5H6a2 2 0 00-2 2v11a2 2 0 002 2h11a2 2 0 002-2v-5m-1.414-9.414a2 2 0 112.828 2.828L11.828 15H9v-2.828l8.586-8.586z" />
                    </svg>
                  </button>
                </div>
                <p style={{ fontSize: 'var(--text-sm)', color: 'var(--color-text-secondary)', margin: 'var(--space-1) 0 0' }}>
                  {currentStory.description || '暂无简介'}
                </p>
              </>
            )}
          </div>
        </div>
      </header>

      <div className="max-w-6xl mx-auto px-6 py-6">
        {/* ── 故事统计信息卡片 ──
             使用 CSS Grid 布局：小屏 2 列，大屏 4 列
             每个卡片显示一个数字指标 + 标签
             chapter_count: 章节总数
             character_count: 角色总数
             location_count: 场景总数
             status: 故事状态（创作中/已完成等） */}
        <div 
          className="grid grid-cols-2 md:grid-cols-4 gap-4 mb-6"
          style={{ animation: 'slideUp 0.5s var(--ease-out)' }}
        >
          <div 
            className="card"
            style={{ 
              padding: 'var(--space-4)',
              textAlign: 'center'
            }}
          >
            <div 
              style={{ 
                fontSize: 'var(--text-3xl)',
                fontWeight: 'var(--font-bold)',
                color: 'var(--color-primary)',
                fontFamily: 'var(--font-heading)',
                lineHeight: 1,
                marginBottom: 'var(--space-2)'
              }}
            >
              {currentStory.chapter_count}
            </div>
            <div 
              style={{ 
                fontSize: 'var(--text-sm)',
                color: 'var(--color-text-secondary)'
              }}
            >
              章节
            </div>
          </div>
          <div 
            className="card"
            style={{ 
              padding: 'var(--space-4)',
              textAlign: 'center'
            }}
          >
            <div 
              style={{ 
                fontSize: 'var(--text-3xl)',
                fontWeight: 'var(--font-bold)',
                color: 'var(--color-secondary)',
                fontFamily: 'var(--font-heading)',
                lineHeight: 1,
                marginBottom: 'var(--space-2)'
              }}
            >
              {currentStory.character_count}
            </div>
            <div 
              style={{ 
                fontSize: 'var(--text-sm)',
                color: 'var(--color-text-secondary)'
              }}
            >
              角色
            </div>
          </div>
          <div 
            className="card"
            style={{ 
              padding: 'var(--space-4)',
              textAlign: 'center'
            }}
          >
            <div 
              style={{ 
                fontSize: 'var(--text-3xl)',
                fontWeight: 'var(--font-bold)',
                color: 'var(--color-tertiary)',
                fontFamily: 'var(--font-heading)',
                lineHeight: 1,
                marginBottom: 'var(--space-2)'
              }}
            >
              {currentStory.location_count}
            </div>
            <div 
              style={{ 
                fontSize: 'var(--text-sm)',
                color: 'var(--color-text-secondary)'
              }}
            >
              场景
            </div>
          </div>
          <div 
            className="card"
            style={{ 
              padding: 'var(--space-4)',
              textAlign: 'center'
            }}
          >
            <div 
              style={{ 
                fontSize: 'var(--text-3xl)',
                fontWeight: 'var(--font-bold)',
                color: 'var(--color-accent)',
                fontFamily: 'var(--font-heading)',
                lineHeight: 1,
                marginBottom: 'var(--space-2)'
              }}
            >
              {currentStory.status}
            </div>
            <div 
              style={{ 
                fontSize: 'var(--text-sm)',
                color: 'var(--color-text-secondary)'
              }}
            >
              状态
            </div>
          </div>
        </div>

        {/* ── 功能标签页导航 ──
             一组可切换的选项卡按钮，点击切换当前显示的功能入口卡片。
             当前选中项高亮显示（背景色 = 功能主题色，文字白色）。
             使用 flex-wrap 支持换行，适应不同屏幕宽度。 */}
        <div 
          className="flex flex-wrap gap-2 mb-6"
          style={{ animation: 'slideUp 0.5s var(--ease-out) 0.1s forwards', opacity: 0 }}
        >
          {tabItems.map((item) => (
            <button
              key={item.key}
              onClick={() => setActiveTab(item.key)}
              className="btn btn-md"
              style={{ 
                display: 'flex',
                alignItems: 'center',
                gap: 'var(--space-2)',
                backgroundColor: activeTab === item.key ? item.color : 'var(--color-bg)',
                color: activeTab === item.key ? 'white' : 'var(--color-text)',
                border: `1px solid ${activeTab === item.key ? item.color : 'var(--color-border)'}`,
                boxShadow: activeTab === item.key ? `0 4px 14px ${item.color}33` : 'none',
                transition: 'var(--transition-normal)'
              }}
            >
              {item.icon}
              {item.label}
            </button>
          ))}
        </div>

        {/* ── 功能入口卡片 ──
             展示当前选中标签的详细描述和「进入」按钮。
             activeTabItem 根据当前激活的标签从 tabItems 中查找匹配项。
             卡片的图标随标签切换而变化。 */}
        <div 
          className="card"
          style={{ 
            animation: 'slideUp 0.5s var(--ease-out) 0.2s forwards',
            opacity: 0
          }}
        >
          <div 
            className="flex items-start gap-6"
            style={{ padding: 'var(--space-6)' }}
          >
            {/* 图标 */}
            <div 
              className="flex-shrink-0 w-16 h-16 rounded-2xl flex items-center justify-center"
              style={{ 
                backgroundColor: activeTabItem?.bgColor,
                color: activeTabItem?.color
              }}
            >
              <svg 
                className="w-8 h-8" 
                fill="none" 
                stroke="currentColor" 
                viewBox="0 0 24 24"
              >
                {activeTabItem?.key === 'chat' && (
                  <path 
                    strokeLinecap="round" 
                    strokeLinejoin="round" 
                    strokeWidth={2} 
                    d="M11 5H6a2 2 0 00-2 2v11a2 2 0 002 2h11a2 2 0 002-2v-5m-1.414-9.414a2 2 0 112.828 2.828L11.828 15H9v-2.828l8.586-8.586z"
                  />
                )}
                {activeTabItem?.key === 'characters' && (
                  <path 
                    strokeLinecap="round" 
                    strokeLinejoin="round" 
                    strokeWidth={2} 
                    d="M17 20h5v-2a3 3 0 00-5.356-1.857M17 20H7m10 0v-2c0-.656-.126-1.283-.356-1.857M7 20H2v-2a3 3 0 015.356-1.857M7 20v-2c0-.656.126-1.283.356-1.857m0 0a5.002 5.002 0 019.288 0M15 7a3 3 0 11-6 0 3 3 0 016 0zm6 3a2 2 0 11-4 0 2 2 0 014 0zM7 10a2 2 0 11-4 0 2 2 0 014 0z"
                  />
                )}
                {activeTabItem?.key === 'locations' && (
                  <path 
                    strokeLinecap="round" 
                    strokeLinejoin="round" 
                    strokeWidth={2} 
                    d="M17.657 16.657L13.414 20.9a1.998 1.998 0 01-2.827 0l-4.244-4.243a8 8 0 1111.314 0z"
                  />
                )}
                {activeTabItem?.key === 'items' && (
                  <path 
                    strokeLinecap="round" 
                    strokeLinejoin="round" 
                    strokeWidth={2} 
                    d="M5 3v4M3 5h4M6 17v4m-2-2h4m5-16l2.286 6.857L21 12l-5.714 2.143L13 21l-2.286-6.857L5 12l5.714-2.143L13 3z"
                  />
                )}
                {activeTabItem?.key === 'features' && (
                  <path 
                    strokeLinecap="round" 
                    strokeLinejoin="round" 
                    strokeWidth={2} 
                    d="M4 5a1 1 0 011-1h14a1 1 0 011 1v2a1 1 0 01-1 1H5a1 1 0 01-1-1V5zM4 13a1 1 0 011-1h6a1 1 0 011 1v6a1 1 0 01-1 1H5a1 1 0 01-1-1v-6zM16 13a1 1 0 011-1h2a1 1 0 011 1v6a1 1 0 01-1 1h-2a1 1 0 01-1-1v-6z"
                  />
                )}
              </svg>
            </div>

            {/* 功能描述 + 进入按钮 */}
            <div style={{ flex: 1 }}>
              <h3 
                style={{ 
                  fontFamily: 'var(--font-heading)',
                  fontSize: 'var(--text-xl)',
                  fontWeight: 'var(--font-semibold)',
                  color: 'var(--color-gray-800)',
                  margin: '0 0 var(--space-2)'
                }}
              >
                {activeTabItem?.label}
              </h3>
              <p 
                style={{ 
                  fontSize: 'var(--text-base)',
                  color: 'var(--color-text-secondary)',
                  margin: '0 0 var(--space-6)',
                  lineHeight: 'var(--leading-relaxed)'
                }}
              >
                {activeTabItem?.description}
              </p>
              <button
                onClick={() => navigate(activeTabItem?.path || '')}
                className="btn btn-primary btn-md"
                style={{ 
                  display: 'flex',
                  alignItems: 'center',
                  gap: 'var(--space-2)'
                }}
              >
                进入{activeTabItem?.label}
                <svg 
                  className="w-4 h-4" 
                  fill="none" 
                  stroke="currentColor" 
                  viewBox="0 0 24 24"
                >
                  <path 
                    strokeLinecap="round" 
                    strokeLinejoin="round" 
                    strokeWidth={2} 
                    d="M14 5l7 7m0 0l-7 7m7-7H3"
                  />
                </svg>
              </button>
            </div>
          </div>
        </div>

        {/* ── 快速操作区域（3 个快捷入口卡片） ──
             提供最常用的 3 个功能的快捷入口：
             1. 快速编写 → /stories/:storyId/chat
             2. 查看角色 → /stories/:storyId/characters
             3. 查看场景 → /stories/:storyId/locations
             卡片可点击（card-interactive），点击直接跳转。 */}
        <div 
          className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4 mt-6"
          style={{ animation: 'slideUp 0.5s var(--ease-out) 0.3s forwards', opacity: 0 }}
        >
          {/* ── 快速编写 ── */}
          <div 
            className="card card-interactive"
            onClick={() => navigate(`/stories/${storyId}/chat`)}
            style={{ cursor: 'pointer' }}
          >
            <div className="flex items-center gap-3">
              <div 
                className="w-10 h-10 rounded-xl flex items-center justify-center"
                style={{ 
                  backgroundColor: 'var(--color-primary-50)',
                  color: 'var(--color-primary)'
                }}
              >
                <svg 
                  className="w-5 h-5" 
                  fill="none" 
                  stroke="currentColor" 
                  viewBox="0 0 24 24"
                >
                  <path 
                    strokeLinecap="round" 
                    strokeLinejoin="round" 
                    strokeWidth={2} 
                    d="M13 10V3L4 14h7v7l9-11h-7z"
                  />
                </svg>
              </div>
              <div>
                <h4 
                  style={{ 
                    fontFamily: 'var(--font-heading)',
                    fontSize: 'var(--text-sm)',
                    fontWeight: 'var(--font-semibold)',
                    color: 'var(--color-gray-800)',
                    margin: 0
                  }}
                >
                  快速编写
                </h4>
                <p 
                  style={{ 
                    fontSize: 'var(--text-xs)',
                    color: 'var(--color-text-secondary)',
                    margin: 0
                  }}
                >
                  开始新的故事创作
                </p>
              </div>
            </div>
          </div>

          {/* ── 查看角色 ── */}
          <div 
            className="card card-interactive"
            onClick={() => navigate(`/stories/${storyId}/characters`)}
            style={{ cursor: 'pointer' }}
          >
            <div className="flex items-center gap-3">
              <div 
                className="w-10 h-10 rounded-xl flex items-center justify-center"
                style={{ 
                  backgroundColor: 'rgba(106, 155, 204, 0.1)',
                  color: 'var(--color-secondary)'
                }}
              >
                <svg 
                  className="w-5 h-5" 
                  fill="none" 
                  stroke="currentColor" 
                  viewBox="0 0 24 24"
                >
                  <path 
                    strokeLinecap="round" 
                    strokeLinejoin="round" 
                    strokeWidth={2} 
                    d="M17 20h5v-2a3 3 0 00-5.356-1.857M17 20H7m10 0v-2c0-.656-.126-1.283-.356-1.857M7 20H2v-2a3 3 0 015.356-1.857M7 20v-2c0-.656.126-1.283.356-1.857m0 0a5.002 5.002 0 019.288 0M15 7a3 3 0 11-6 0 3 3 0 016 0zm6 3a2 2 0 11-4 0 2 2 0 014 0zM7 10a2 2 0 11-4 0 2 2 0 014 0z"
                  />
                </svg>
              </div>
              <div>
                <h4 
                  style={{ 
                    fontFamily: 'var(--font-heading)',
                    fontSize: 'var(--text-sm)',
                    fontWeight: 'var(--font-semibold)',
                    color: 'var(--color-gray-800)',
                    margin: 0
                  }}
                >
                  查看角色
                </h4>
                <p 
                  style={{ 
                    fontSize: 'var(--text-xs)',
                    color: 'var(--color-text-secondary)',
                    margin: 0
                  }}
                >
                  管理故事角色
                </p>
              </div>
            </div>
          </div>

          {/* ── 查看场景 ── */}
          <div 
            className="card card-interactive"
            onClick={() => navigate(`/stories/${storyId}/locations`)}
            style={{ cursor: 'pointer' }}
          >
            <div className="flex items-center gap-3">
              <div 
                className="w-10 h-10 rounded-xl flex items-center justify-center"
                style={{ 
                  backgroundColor: 'rgba(120, 140, 93, 0.1)',
                  color: 'var(--color-tertiary)'
                }}
              >
                <svg 
                  className="w-5 h-5" 
                  fill="none" 
                  stroke="currentColor" 
                  viewBox="0 0 24 24"
                >
                  <path 
                    strokeLinecap="round" 
                    strokeLinejoin="round" 
                    strokeWidth={2} 
                    d="M17.657 16.657L13.414 20.9a1.998 1.998 0 01-2.827 0l-4.244-4.243a8 8 0 1111.314 0z"
                  />
                  <path 
                    strokeLinecap="round" 
                    strokeLinejoin="round" 
                    strokeWidth={2} 
                    d="M15 11a3 3 0 11-6 0 3 3 0 016 0z"
                  />
                </svg>
              </div>
              <div>
                <h4 
                  style={{ 
                    fontFamily: 'var(--font-heading)',
                    fontSize: 'var(--text-sm)',
                    fontWeight: 'var(--font-semibold)',
                    color: 'var(--color-gray-800)',
                    margin: 0
                  }}
                >
                  查看场景
                </h4>
                <p 
                  style={{ 
                    fontSize: 'var(--text-xs)',
                    color: 'var(--color-text-secondary)',
                    margin: 0
                  }}
                >
                  管理故事场景
                </p>
              </div>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}
