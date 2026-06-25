/**
 * 故事列表页面
 *
 * ═══════════════════════════════════════════════
 * 这是应用的首页，展示所有故事的列表。
 * 用户第一次打开应用时首先看到此页面。
 *
 * ### 页面职责
 *
 * 1. 展示所有故事（卡片网格布局，含统计信息）
 * 2. 创建新故事（弹窗表单，成功后自动跳转到详情页）
 * 3. 删除故事（确认弹窗防止误操作）
 * 4. 进入故事详情页（点击卡片或编辑按钮）
 * 5. 进入系统设置页（配置 LLM API 等）
 *
 * ### 状态管理
 *
 * - useStoryStore（Zustand）
 *   - stories[]:     故事列表数组
 *   - loading:       数据加载中标记
 *   - fetchStories(): 从 API 获取所有故事
 *   - createStory():  调用 API 创建新故事
 *   - deleteStory():  调用 API 删除故事
 *
 * ### 条件渲染的三种状态
 *
 * 1. loading === true        → 显示加载动画
 * 2. stories.length === 0    → 显示空状态引导（含「创建第一个故事」按钮）
 * 3. 有数据                  → 渲染故事卡片网格
 *
 * 功能：
 * - 展示故事列表（卡片布局）
 * - 创建新故事（弹窗表单）
 * - 删除故事（确认弹窗）
 * - 进入故事详情页
 * - 进入系统设置页
 *
 * 设计特点：
 * - 使用新的设计系统，统一视觉风格
 * - 温暖的橙色主色调，体现人文创作感
 * - 卡片式布局，清晰的信息层次
 * - 微交互动画，提升用户体验
 */

// ── React Hooks ──
// useEffect: 组件挂载时获取故事列表数据
// useState:  管理弹窗显隐、表单输入、创建状态
import { useEffect, useState } from 'react';
// ── React Router ──
// useNavigate: 编程式导航（创建成功后跳转、点击故事进入详情等）
import { useNavigate } from 'react-router-dom';
// ── Zustand Store ──
// useStoryStore: 故事 CRUD 操作
//   stories:       故事列表（从 API 获取）
//   loading:       加载状态
//   fetchStories:  获取所有故事
//   createStory:   创建新故事（返回新创建的故事对象）
//   deleteStory:   删除指定故事
import { useStoryStore } from '../stores/storyStore';

/**
 * StoryListPage 组件
 *
 * 故事列表页面的主组件。
 */
export default function StoryListPage() {
  // ── 导航 ──
  const navigate = useNavigate();

  // ── Zustand Store ──
  // 解构 useStoryStore，获取故事数据和 CRUD 方法
  const { stories, loading, fetchStories, createStory, deleteStory } = useStoryStore();

  // ── 本地状态 ──
  // createModalOpen: 控制创建弹窗的显隐
  // newName:         新建故事的名称（表单输入）
  // newDesc:         新建故事的描述（表单输入，可选）
  // creating:        防止重复提交的锁标记
  const [createModalOpen, setCreateModalOpen] = useState(false);
  const [newName, setNewName] = useState('');
  const [newDesc, setNewDesc] = useState('');
  const [creating, setCreating] = useState(false);

  // ── useEffect：页面加载时获取故事列表 ──
  // 空依赖数组意味着只在组件挂载时执行一次。
  // fetchStories 放在依赖数组中是为了满足 React 的 exhaustive-deps 规则。
  // 注意：fetchStories 是从 Zustand store 解构的引用，稳定不变。
  useEffect(() => {
    fetchStories();
  }, [fetchStories]);

  /**
   * 处理创建故事
   *
   * 流程：
   * 1. 验证表单（故事名称不能为空）
   * 2. 调用 API 创建故事（setCreating 防止重复提交）
   * 3. 成功后关闭弹窗、重置表单、自动跳转到新故事详情页
   * 4. 失败时在控制台输出错误
   *
   * 注意：createStory 是异步方法，返回新创建的故事对象（含 id）。
   */
  const handleCreate = async () => {
    if (!newName.trim()) {
      // 使用更优雅的提示方式
      return;
    }
    setCreating(true);
    try {
      const story = await createStory(newName.trim(), newDesc.trim() || undefined);
      setCreateModalOpen(false);
      setNewName('');
      setNewDesc('');
      navigate(`/stories/${story.id}`);
    } catch {
      console.error('创建失败');
    } finally {
      setCreating(false);
    }
  };

  /**
   * 处理删除故事
   *
   * 弹出浏览器原生确认对话框，确认后调用 API 删除。
   * 使用 window.confirm 是一种轻量级的确认方式，
   * 也可以替换为 Ant Design 的 Modal.confirm 获取更好的 UI 体验。
   *
   * @param id - 故事 ID
   * @param name - 故事名称（用于确认提示）
   */
  const handleDelete = async (id: string, name: string) => {
    if (window.confirm(`确定要删除故事「${name}」吗？此操作不可恢复。`)) {
      try {
        await deleteStory(id);
      } catch {
        console.error('删除失败');
      }
    }
  };

  // ═════════════════════════════════════════════════════════
  // 渲染（JSX）
  // 整体结构：
  // ┌──────────────────────────────────────────────┐
  // │  顶部导航栏                                   │
  // │  ├── Logo + 标题 「AI 故事编写引擎」           │
  // │  └── 操作按钮「系统设置」「创建故事」           │
  // ├──────────────────────────────────────────────┤
  // │  主内容区（三种状态之一）                       │
  // │  ├── 加载中 → 全屏居中 spinner                 │
  // │  ├── 空状态 → 引导创建第一个故事               │
  // │  └── 故事卡片网格 → 列表展示                  │
  // ├──────────────────────────────────────────────┤
  // │  创建故事弹窗（Modal）                         │
  // └──────────────────────────────────────────────┘
  // ═════════════════════════════════════════════════════════
  return (
    <div className="min-h-screen" style={{ backgroundColor: 'var(--color-bg-secondary)' }}>
      {/* ── 页面顶部导航栏 ──
           sticky 定位：滚动时固定在顶部
           backdrop-blur：毛玻璃效果 */}
      <header 
        className="sticky top-0 z-10 backdrop-blur-md"
        style={{ 
          backgroundColor: 'rgba(255, 255, 255, 0.8)',
          borderBottom: '1px solid var(--color-border)',
          boxShadow: 'var(--shadow-sm)'
        }}
      >
        <div className="max-w-6xl mx-auto px-6 py-4">
          <div className="flex items-center justify-between">
            {/* ── Logo 和标题 ──
                 左侧：应用图标 + 名称 + 标语 */}
            <div className="flex items-center gap-4">
              <div 
                className="w-10 h-10 rounded-xl flex items-center justify-center"
                style={{ 
                  background: 'linear-gradient(135deg, var(--color-primary), var(--color-primary-dark))',
                  boxShadow: 'var(--shadow-primary)'
                }}
              >
                <svg 
                  className="w-6 h-6 text-white" 
                  fill="none" 
                  stroke="currentColor" 
                  viewBox="0 0 24 24"
                >
                  <path 
                    strokeLinecap="round" 
                    strokeLinejoin="round" 
                    strokeWidth={2} 
                    d="M12 6.253v13m0-13C10.832 5.477 9.246 5 7.5 5S4.168 5.477 3 6.253v13C4.168 18.477 5.754 18 7.5 18s3.332.477 4.5 1.253m0-13C13.168 5.477 14.754 5 16.5 5c1.747 0 3.332.477 4.5 1.253v13C19.832 18.477 18.247 18 16.5 18c-1.746 0-3.332.477-4.5 1.253"
                  />
                </svg>
              </div>
              <div>
                <h1 
                  className="text-xl font-bold"
                  style={{ 
                    fontFamily: 'var(--font-heading)',
                    color: 'var(--color-gray-800)'
                  }}
                >
                  AI 故事编写引擎
                </h1>
                <p 
                  className="text-sm"
                  style={{ color: 'var(--color-text-secondary)' }}
                >
                  用 AI 创造你的故事世界
                </p>
              </div>
            </div>

            {/* ── 操作按钮（右侧） ──
                 「系统设置」：跳转到 LLM API 配置页
                 「创建故事」：打开创建弹窗 */}
            <div className="flex items-center gap-3">
              <button
                onClick={() => navigate('/settings')}
                className="btn btn-ghost btn-md"
                style={{ 
                  display: 'flex',
                  alignItems: 'center',
                  gap: 'var(--space-2)'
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
                    d="M10.325 4.317c.426-1.756 2.924-1.756 3.35 0a1.724 1.724 0 002.573 1.066c1.543-.94 3.31.826 2.37 2.37a1.724 1.724 0 001.066 2.573c1.756.426 1.756 2.924 0 3.35a1.724 1.724 0 00-1.066 2.573c.94 1.543-.826 3.31-2.37 2.37a1.724 1.724 0 00-2.573 1.066c-.426 1.756-2.924 1.756-3.35 0a1.724 1.724 0 00-2.573-1.066c-1.543.94-3.31-.826-2.37-2.37a1.724 1.724 0 00-1.066-2.573c-1.756-.426-1.756-2.924 0-3.35a1.724 1.724 0 001.066-2.573c-.94-1.543.826-3.31 2.37-2.37.996.608 2.296.07 2.572-1.065z"
                  />
                  <path 
                    strokeLinecap="round" 
                    strokeLinejoin="round" 
                    strokeWidth={2} 
                    d="M15 12a3 3 0 11-6 0 3 3 0 016 0z"
                  />
                </svg>
                系统设置
              </button>
              <button
                onClick={() => setCreateModalOpen(true)}
                className="btn btn-primary btn-md"
                style={{ 
                  display: 'flex',
                  alignItems: 'center',
                  gap: 'var(--space-2)'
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
                    d="M12 4v16m8-8H4"
                  />
                </svg>
                创建故事
              </button>
            </div>
          </div>
        </div>
      </header>

      {/* ── 主内容区 ──
           三种条件渲染状态（互斥）：
           1. loading 为 true → 加载动画
           2. stories 为空数组 → 空状态引导
           3. 有数据 → 故事卡片网格 */}
      <main className="max-w-6xl mx-auto px-6 py-8">
        {/* ── 状态 1：加载中 ── */}
        {loading ? (
          <div className="flex items-center justify-center py-16">
            <div className="spinner-lg"></div>
          </div>
        ) : stories.length === 0 ? (
          /* ── 状态 2：空状态（首次使用引导） ──
               当用户没有任何故事时显示，引导创建第一个故事。
               包含 App 图标、鼓励文案、醒目的创建按钮。 */}
          <div className="empty-state" style={{ padding: 'var(--space-16) var(--space-6)' }}>
            <div 
              className="empty-state-icon"
              style={{ 
                width: '5rem',
                height: '5rem',
                marginBottom: 'var(--space-6)',
                background: 'linear-gradient(135deg, var(--color-primary-100), var(--color-primary-200))',
                borderRadius: 'var(--radius-2xl)',
                display: 'flex',
                alignItems: 'center',
                justifyContent: 'center'
              }}
            >
              <svg 
                className="w-10 h-10" 
                style={{ color: 'var(--color-primary)' }}
                fill="none" 
                stroke="currentColor" 
                viewBox="0 0 24 24"
              >
                <path 
                  strokeLinecap="round" 
                  strokeLinejoin="round" 
                  strokeWidth={1.5} 
                  d="M12 6.253v13m0-13C10.832 5.477 9.246 5 7.5 5S4.168 5.477 3 6.253v13C4.168 18.477 5.754 18 7.5 18s3.332.477 4.5 1.253m0-13C13.168 5.477 14.754 5 16.5 5c1.747 0 3.332.477 4.5 1.253v13C19.832 18.477 18.247 18 16.5 18c-1.746 0-3.332.477-4.5 1.253"
                />
              </svg>
            </div>
            <h3 
              className="empty-state-title"
              style={{ 
                fontSize: 'var(--text-2xl)',
                marginBottom: 'var(--space-3)'
              }}
            >
              开始你的创作之旅
            </h3>
            <p 
              className="empty-state-description"
              style={{ 
                fontSize: 'var(--text-lg)',
                maxWidth: '32rem',
                marginBottom: 'var(--space-8)'
              }}
            >
              创建你的第一个故事，让 AI 帮你构建精彩的世界和角色
            </p>
            <button
              onClick={() => setCreateModalOpen(true)}
              className="btn btn-primary btn-lg"
              style={{ 
                display: 'flex',
                alignItems: 'center',
                gap: 'var(--space-2)',
                padding: 'var(--space-4) var(--space-8)'
              }}
            >
              <svg 
                className="w-6 h-6" 
                fill="none" 
                stroke="currentColor" 
                viewBox="0 0 24 24"
              >
                <path 
                  strokeLinecap="round" 
                  strokeLinejoin="round" 
                  strokeWidth={2} 
                  d="M12 4v16m8-8H4"
                />
              </svg>
              创建第一个故事
            </button>
          </div>
        ) : (
          /* ── 状态 3：故事卡片网格列表 ──
               CSS Grid 布局：小屏 1 列，中屏 2 列，大屏 3 列
               每个卡片包含：
               - 故事名称 + 描述（文字截断）
               - 统计信息（章节数、角色数、场景数）
               - 操作按钮（编辑、删除）
               卡片可点击（card-interactive），整张卡片点击进入详情。
               按钮使用 e.stopPropagation() 防止冒泡触发卡片点击。 */}
          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
            {stories.map((story, index) => (
              <div
                key={story.id}
                className="card card-interactive"
                style={{ 
                  animationDelay: `${index * 50}ms`,
                  animation: 'slideUp 0.5s var(--ease-out) forwards',
                  opacity: 0
                }}
                onClick={() => navigate(`/stories/${story.id}`)}
              >
                {/* 卡片头部：名称 + 描述 */}
                <div className="card-header" style={{ marginBottom: 'var(--space-4)' }}>
                  <div style={{ flex: 1, minWidth: 0 }}>
                    <h3 
                      className="card-title"
                      style={{ 
                        fontSize: 'var(--text-lg)',
                        marginBottom: 'var(--space-1)',
                        overflow: 'hidden',
                        textOverflow: 'ellipsis',
                        whiteSpace: 'nowrap'
                      }}
                    >
                      {story.name}
                    </h3>
                    <p 
                      className="card-description"
                      style={{ 
                        fontSize: 'var(--text-sm)',
                        color: 'var(--color-text-secondary)',
                        display: '-webkit-box',
                        WebkitLineClamp: 2,
                        WebkitBoxOrient: 'vertical',
                        overflow: 'hidden'
                      }}
                    >
                      {story.description || '暂无描述'}
                    </p>
                  </div>
                </div>

                {/* 统计信息：章节 / 角色 / 场景数量 */}
                <div 
                  className="flex items-center gap-4"
                  style={{ 
                    padding: 'var(--space-3) 0',
                    borderTop: '1px solid var(--color-border)',
                    borderBottom: '1px solid var(--color-border)',
                    marginBottom: 'var(--space-4)'
                  }}
                >
                  <div className="flex items-center gap-2">
                    <svg 
                      className="w-4 h-4" 
                      style={{ color: 'var(--color-primary)' }}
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
                    <span 
                      className="text-sm font-medium"
                      style={{ color: 'var(--color-gray-600)' }}
                    >
                      {story.chapter_count} 章节
                    </span>
                  </div>
                  <div className="flex items-center gap-2">
                    <svg 
                      className="w-4 h-4" 
                      style={{ color: 'var(--color-secondary)' }}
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
                    <span 
                      className="text-sm font-medium"
                      style={{ color: 'var(--color-gray-600)' }}
                    >
                      {story.character_count} 角色
                    </span>
                  </div>
                  <div className="flex items-center gap-2">
                    <svg 
                      className="w-4 h-4" 
                      style={{ color: 'var(--color-tertiary)' }}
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
                    <span 
                      className="text-sm font-medium"
                      style={{ color: 'var(--color-gray-600)' }}
                    >
                      {story.location_count} 场景
                    </span>
                  </div>
                </div>

                {/* 卡片操作按钮：编辑 / 删除 */}
                <div className="flex items-center justify-between">
                  <button
                    onClick={(e) => {
                      e.stopPropagation(); // 阻止冒泡，避免触发卡片点击
                      navigate(`/stories/${story.id}`);
                    }}
                    className="btn btn-ghost btn-sm"
                    style={{ 
                      display: 'flex',
                      alignItems: 'center',
                      gap: 'var(--space-1)',
                      color: 'var(--color-primary)'
                    }}
                  >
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
                        d="M11 5H6a2 2 0 00-2 2v11a2 2 0 002 2h11a2 2 0 002-2v-5m-1.414-9.414a2 2 0 112.828 2.828L11.828 15H9v-2.828l8.586-8.586z"
                      />
                    </svg>
                    编辑
                  </button>
                  <button
                    onClick={(e) => {
                      e.stopPropagation(); // 阻止冒泡
                      handleDelete(story.id, story.name);
                    }}
                    className="btn btn-ghost btn-sm"
                    style={{ 
                      display: 'flex',
                      alignItems: 'center',
                      gap: 'var(--space-1)',
                      color: 'var(--color-error)'
                    }}
                  >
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
                        d="M19 7l-.867 12.142A2 2 0 0116.138 21H7.862a2 2 0 01-1.995-1.858L5 7m5 4v6m4-6v6m1-10V4a1 1 0 00-1-1h-4a1 1 0 00-1 1v3M4 7h16"
                      />
                    </svg>
                    删除
                  </button>
                </div>
              </div>
            ))}
          </div>
        )}
      </main>

      {/* ── 创建故事弹窗（Modal） ──
           点击遮罩层（modal-overlay）关闭弹窗。
           弹窗内容点击时阻止冒泡（e.stopPropagation）。
           表单包含：
           - 故事名称（必填，支持 Enter 键提交）
           - 故事简介（选填，textarea）
           底部操作：取消 / 创建 */}
      {createModalOpen && (
        <div className="modal-overlay" onClick={() => setCreateModalOpen(false)}>
          <div 
            className="modal"
            onClick={(e) => e.stopPropagation()}
            style={{ maxWidth: 'var(--modal-width-md)' }}
          >
            <div className="modal-header">
              <h3 className="modal-title">创建新故事</h3>
              <button
                onClick={() => setCreateModalOpen(false)}
                className="modal-close"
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
                    d="M6 18L18 6M6 6l12 12"
                  />
                </svg>
              </button>
            </div>
            <div className="modal-body">
              <div className="form-group">
                <label className="form-label">故事名称 *</label>
                <input
                  type="text"
                  placeholder="请输入故事名称"
                  value={newName}
                  onChange={(e) => setNewName(e.target.value)}
                  onKeyDown={(e) => e.key === 'Enter' && handleCreate()}
                  className="input"
                  autoFocus
                />
              </div>
              <div className="form-group">
                <label className="form-label">故事简介</label>
                <textarea
                  placeholder="请输入故事简介（选填）"
                  value={newDesc}
                  onChange={(e) => setNewDesc(e.target.value)}
                  rows={3}
                  className="textarea"
                />
              </div>
            </div>
            <div className="modal-footer">
              <button
                onClick={() => setCreateModalOpen(false)}
                className="btn btn-ghost btn-md"
              >
                取消
              </button>
              <button
                onClick={handleCreate}
                disabled={!newName.trim() || creating}
                className={`btn btn-primary btn-md ${creating ? 'btn-loading' : ''}`}
              >
                {creating ? '创建中...' : '创建故事'}
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
