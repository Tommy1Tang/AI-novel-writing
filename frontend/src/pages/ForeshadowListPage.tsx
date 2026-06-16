/**
 * 伏笔列表页面
 *
 * 管理故事中的伏笔（线索/暗示），支持按状态筛选。
 * 伏笔状态流转：pending → ready → activated。
 * 支持创建、编辑、删除、激活伏笔操作。
 *
 * 设计特点：
 * - 使用新的设计系统，统一视觉风格
 * - 温暖的橙色主色调，体现人文创作感
 * - 卡片式布局，清晰的信息层次
 * - 微交互动画，提升用户体验
 */

import { useEffect, useState } from 'react';
import { useParams, useNavigate } from 'react-router-dom';
import { useForeshadowStore } from '../stores/foreshadowStore';
import { useStoryStore } from '../stores/storyStore';
import type { Foreshadow, ForeshadowStatus } from '../api/foreshadowApi';

// 常量映射
const STATUS_LABEL: Record<ForeshadowStatus, string> = {
  pending: '待激活',
  ready: '已就绪',
  activated: '已激活',
};

const STATUS_COLOR: Record<ForeshadowStatus, string> = {
  pending: 'var(--color-warning)',
  ready: 'var(--color-info)',
  activated: 'var(--color-success)',
};

const STATUS_BG: Record<ForeshadowStatus, string> = {
  pending: 'rgba(217, 119, 87, 0.1)',
  ready: 'rgba(106, 155, 204, 0.1)',
  activated: 'rgba(120, 140, 93, 0.1)',
};

const FILTER_TABS = [
  { key: 'all', label: '全部' },
  { key: 'pending', label: '待激活' },
  { key: 'ready', label: '已就绪' },
  { key: 'activated', label: '已激活' },
];

export default function ForeshadowListPage() {
  const { storyId } = useParams<{ storyId: string }>();
  const navigate = useNavigate();

  const {
    foreshadows,
    loading,
    filterStatus,
    fetchForeshadows,
    fetchStoryName,
    createForeshadow,
    deleteForeshadow,
    activateForeshadow,
    setFilterStatus,
  } = useForeshadowStore();
  const { currentStory, fetchStory } = useStoryStore();

  // 创建表单状态
  const [createModalOpen, setCreateModalOpen] = useState(false);
  const [newContent, setNewContent] = useState('');
  const [newHint, setNewHint] = useState('');
  const [newChapter, setNewChapter] = useState('');
  const [creating, setCreating] = useState(false);

  // 激活弹窗状态
  const [activateModalOpen, setActivateModalOpen] = useState(false);
  const [activateTarget, setActivateTarget] = useState<Foreshadow | null>(null);
  const [activateChapter, setActivateChapter] = useState('');
  const [activating, setActivating] = useState(false);

  useEffect(() => {
    if (storyId) {
      fetchStory(storyId);
      fetchStoryName(storyId);
    }
  }, [storyId, fetchStory, fetchStoryName]);

  useEffect(() => {
    if (storyId) {
      fetchForeshadows(storyId, filterStatus);
    }
  }, [storyId, filterStatus, fetchForeshadows]);

  // 筛选切换
  const handleFilterChange = (key: string) => {
    setFilterStatus(key === 'all' ? undefined : (key as ForeshadowStatus));
  };

  // 创建伏笔
  const handleCreate = async () => {
    if (!newContent.trim()) {
      return;
    }
    setCreating(true);
    try {
      await createForeshadow(storyId!, {
        content: newContent.trim(),
        hint: newHint.trim() || undefined,
        chapter_created: newChapter.trim() || undefined,
      });
      setCreateModalOpen(false);
      resetCreateForm();
    } catch {
      console.error('创建失败');
    } finally {
      setCreating(false);
    }
  };

  const resetCreateForm = () => {
    setNewContent('');
    setNewHint('');
    setNewChapter('');
  };

  // 删除伏笔
  const handleDelete = async (foreshadow: Foreshadow) => {
    if (window.confirm(`确定要删除这条伏笔吗？\n\n"${foreshadow.content.slice(0, 80)}${foreshadow.content.length > 80 ? '...' : ''}"\n\n此操作不可恢复。`)) {
      try {
        await deleteForeshadow(storyId!, foreshadow.id);
      } catch {
        console.error('删除失败');
      }
    }
  };

  // 激活伏笔
  const openActivateModal = (foreshadow: Foreshadow) => {
    setActivateTarget(foreshadow);
    setActivateChapter(foreshadow.chapter_created || '');
    setActivateModalOpen(true);
  };

  const handleActivate = async () => {
    if (!activateTarget) return;
    setActivating(true);
    try {
      await activateForeshadow(storyId!, activateTarget.id, activateChapter.trim() || undefined);
      setActivateModalOpen(false);
      setActivateTarget(null);
      setActivateChapter('');
    } catch {
      console.error('激活失败');
    } finally {
      setActivating(false);
    }
  };

  return (
    <div 
      className="min-h-screen"
      style={{ backgroundColor: 'var(--color-bg-secondary)' }}
    >
      {/* 顶部栏 */}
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
            onClick={() => navigate(`/stories/${storyId}`)}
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
          <div 
            className="flex-1 min-w-0"
            style={{ 
              paddingLeft: 'var(--space-4)',
              borderLeft: '1px solid var(--color-border)'
            }}
          >
            <h1 
              style={{ 
                fontFamily: 'var(--font-heading)',
                fontSize: 'var(--text-xl)',
                fontWeight: 'var(--font-bold)',
                color: 'var(--color-gray-800)',
                margin: 0,
                display: 'flex',
                alignItems: 'center',
                gap: 'var(--space-2)'
              }}
            >
              <svg 
                className="w-6 h-6" 
                style={{ color: 'var(--color-warning)' }}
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
              伏笔管理
            </h1>
            <p 
              style={{ 
                fontSize: 'var(--text-sm)',
                color: 'var(--color-text-secondary)',
                margin: 'var(--space-1) 0 0'
              }}
            >
              {currentStory?.name || '加载中...'}
            </p>
          </div>
        </div>
      </header>

      {/* 主内容区 */}
      <div className="max-w-6xl mx-auto px-6 py-6">
        {/* 筛选和操作栏 */}
        <div 
          className="flex items-center justify-between mb-6"
          style={{ animation: 'slideUp 0.5s var(--ease-out)' }}
        >
          <div className="flex gap-2">
            {FILTER_TABS.map((tab) => (
              <button
                key={tab.key}
                onClick={() => handleFilterChange(tab.key)}
                className="btn btn-sm"
                style={{ 
                  backgroundColor: (filterStatus || 'all') === tab.key ? 'var(--color-primary)' : 'var(--color-bg)',
                  color: (filterStatus || 'all') === tab.key ? 'white' : 'var(--color-text)',
                  border: `1px solid ${(filterStatus || 'all') === tab.key ? 'var(--color-primary)' : 'var(--color-border)'}`,
                  boxShadow: (filterStatus || 'all') === tab.key ? 'var(--shadow-primary)' : 'none',
                  transition: 'var(--transition-normal)'
                }}
              >
                {tab.label}
              </button>
            ))}
          </div>
          <div className="flex items-center gap-3">
            <span 
              style={{ 
                fontSize: 'var(--text-sm)',
                color: 'var(--color-text-tertiary)'
              }}
            >
              共 {foreshadows.length} 条伏笔
            </span>
            <button
              onClick={() => setCreateModalOpen(true)}
              className="btn btn-primary btn-sm"
              style={{ 
                display: 'flex',
                alignItems: 'center',
                gap: 'var(--space-1)'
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
                  d="M12 4v16m8-8H4"
                />
              </svg>
              创建伏笔
            </button>
          </div>
        </div>

        {/* 伏笔列表 */}
        {loading ? (
          <div className="flex items-center justify-center py-16">
            <div className="spinner-lg"></div>
          </div>
        ) : foreshadows.length === 0 ? (
          <div 
            className="empty-state"
            style={{ padding: 'var(--space-16) var(--space-6)' }}
          >
            <div 
              className="empty-state-icon"
              style={{ 
                width: '5rem',
                height: '5rem',
                marginBottom: 'var(--space-6)',
                background: 'linear-gradient(135deg, rgba(217, 119, 87, 0.1), rgba(217, 119, 87, 0.2))',
                borderRadius: 'var(--radius-2xl)',
                display: 'flex',
                alignItems: 'center',
                justifyContent: 'center'
              }}
            >
              <svg 
                className="w-10 h-10" 
                style={{ color: 'var(--color-warning)' }}
                fill="none" 
                stroke="currentColor" 
                viewBox="0 0 24 24"
              >
                <path 
                  strokeLinecap="round" 
                  strokeLinejoin="round" 
                  strokeWidth={1.5} 
                  d="M15 12a3 3 0 11-6 0 3 3 0 016 0z"
                />
                <path 
                  strokeLinecap="round" 
                  strokeLinejoin="round" 
                  strokeWidth={1.5} 
                  d="M2.458 12C3.732 7.943 7.523 5 12 5c4.478 0 8.268 2.943 9.542 7-1.274 4.057-5.064 7-9.542 7-4.477 0-8.268-2.943-9.542-7z"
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
              创建你的第一个伏笔
            </h3>
            <p 
              className="empty-state-description"
              style={{ 
                fontSize: 'var(--text-lg)',
                maxWidth: '32rem',
                marginBottom: 'var(--space-8)'
              }}
            >
              为你的故事埋下伏笔，让情节更加引人入胜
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
              创建伏笔
            </button>
          </div>
        ) : (
          <div 
            className="space-y-4"
            style={{ animation: 'slideUp 0.5s var(--ease-out) 0.1s forwards', opacity: 0 }}
          >
            {foreshadows.map((foreshadow, index) => {
              const status = foreshadow.status as ForeshadowStatus;
              return (
                <div
                  key={foreshadow.id}
                  className="card"
                  style={{ 
                    animationDelay: `${index * 50}ms`,
                    animation: 'slideUp 0.5s var(--ease-out) forwards',
                    opacity: 0
                  }}
                >
                  <div className="flex items-start gap-4">
                    {/* 状态指示器 */}
                    <div 
                      className="flex-shrink-0 w-10 h-10 rounded-xl flex items-center justify-center"
                      style={{ 
                        backgroundColor: STATUS_BG[status],
                        color: STATUS_COLOR[status]
                      }}
                    >
                      <svg 
                        className="w-5 h-5" 
                        fill="none" 
                        stroke="currentColor" 
                        viewBox="0 0 24 24"
                      >
                        {status === 'pending' && (
                          <path 
                            strokeLinecap="round" 
                            strokeLinejoin="round" 
                            strokeWidth={2} 
                            d="M12 8v4l3 3m6-3a9 9 0 11-18 0 9 9 0 0118 0z"
                          />
                        )}
                        {status === 'ready' && (
                          <path 
                            strokeLinecap="round" 
                            strokeLinejoin="round" 
                            strokeWidth={2} 
                            d="M9 12l2 2 4-4m6 2a9 9 0 11-18 0 9 9 0 0118 0z"
                          />
                        )}
                        {status === 'activated' && (
                          <path 
                            strokeLinecap="round" 
                            strokeLinejoin="round" 
                            strokeWidth={2} 
                            d="M13 10V3L4 14h7v7l9-11h-7z"
                          />
                        )}
                      </svg>
                    </div>

                    {/* 内容 */}
                    <div style={{ flex: 1, minWidth: 0 }}>
                      <div className="flex items-center gap-2 mb-2">
                        <span 
                          className="tag"
                          style={{ 
                            backgroundColor: STATUS_BG[status],
                            color: STATUS_COLOR[status],
                            fontSize: 'var(--text-xs)'
                          }}
                        >
                          {STATUS_LABEL[status]}
                        </span>
                        {foreshadow.chapter_created && (
                          <span 
                            style={{ 
                              fontSize: 'var(--text-xs)',
                              color: 'var(--color-text-tertiary)'
                            }}
                          >
                            创建于 {foreshadow.chapter_created}
                          </span>
                        )}
                        {foreshadow.chapter_activated && (
                          <span 
                            style={{ 
                              fontSize: 'var(--text-xs)',
                              color: 'var(--color-text-tertiary)'
                            }}
                          >
                            激活于 {foreshadow.chapter_activated}
                          </span>
                        )}
                      </div>
                      <p 
                        style={{ 
                          color: 'var(--color-gray-800)',
                          margin: '0 0 var(--space-2)',
                          lineHeight: 'var(--leading-relaxed)'
                        }}
                      >
                        {foreshadow.content}
                      </p>
                      {foreshadow.hint && (
                        <p 
                          style={{ 
                            fontSize: 'var(--text-sm)',
                            color: 'var(--color-text-secondary)',
                            margin: 0,
                            fontStyle: 'italic'
                          }}
                        >
                          线索: {foreshadow.hint}
                        </p>
                      )}
                    </div>

                    {/* 操作按钮 */}
                    <div className="flex items-center gap-2">
                      {status !== 'activated' && (
                        <button
                          onClick={() => openActivateModal(foreshadow)}
                          className="btn btn-ghost btn-sm"
                          style={{ 
                            display: 'flex',
                            alignItems: 'center',
                            gap: 'var(--space-1)',
                            color: 'var(--color-success)'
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
                              d="M13 10V3L4 14h7v7l9-11h-7z"
                            />
                          </svg>
                          激活
                        </button>
                      )}
                      <button
                        onClick={() => handleDelete(foreshadow)}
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
                </div>
              );
            })}
          </div>
        )}
      </div>

      {/* 创建伏笔弹窗 */}
      {createModalOpen && (
        <div className="modal-overlay" onClick={() => setCreateModalOpen(false)}>
          <div 
            className="modal modal-lg"
            onClick={(e) => e.stopPropagation()}
          >
            <div className="modal-header">
              <h3 className="modal-title">创建新伏笔</h3>
              <button
                onClick={() => {
                  setCreateModalOpen(false);
                  resetCreateForm();
                }}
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
                <label className="form-label">伏笔内容 *</label>
                <textarea
                  placeholder="请输入伏笔内容，描述这个伏笔的核心设定"
                  value={newContent}
                  onChange={(e) => setNewContent(e.target.value)}
                  rows={4}
                  className="textarea"
                  maxLength={2000}
                />
                <p 
                  style={{ 
                    fontSize: 'var(--text-xs)',
                    color: 'var(--color-text-tertiary)',
                    margin: 'var(--space-1) 0 0',
                    textAlign: 'right'
                  }}
                >
                  {newContent.length}/2000
                </p>
              </div>
              <div className="form-group">
                <label className="form-label">提示/线索</label>
                <input
                  type="text"
                  placeholder="给读者的暗示线索（选填）"
                  value={newHint}
                  onChange={(e) => setNewHint(e.target.value)}
                  className="input"
                />
              </div>
              <div className="form-group">
                <label className="form-label">创建章节</label>
                <input
                  type="text"
                  placeholder="埋下伏笔的章节编号，如 第3章（选填）"
                  value={newChapter}
                  onChange={(e) => setNewChapter(e.target.value)}
                  className="input"
                />
              </div>
            </div>
            <div className="modal-footer">
              <button
                onClick={() => {
                  setCreateModalOpen(false);
                  resetCreateForm();
                }}
                className="btn btn-ghost btn-md"
              >
                取消
              </button>
              <button
                onClick={handleCreate}
                disabled={!newContent.trim() || creating}
                className={`btn btn-primary btn-md ${creating ? 'btn-loading' : ''}`}
              >
                {creating ? '创建中...' : '创建伏笔'}
              </button>
            </div>
          </div>
        </div>
      )}

      {/* 激活伏笔弹窗 */}
      {activateModalOpen && activateTarget && (
        <div className="modal-overlay" onClick={() => {
          setActivateModalOpen(false);
          setActivateTarget(null);
          setActivateChapter('');
        }}>
          <div 
            className="modal"
            onClick={(e) => e.stopPropagation()}
            style={{ maxWidth: 'var(--modal-width-md)' }}
          >
            <div className="modal-header">
              <h3 className="modal-title">激活伏笔</h3>
              <button
                onClick={() => {
                  setActivateModalOpen(false);
                  setActivateTarget(null);
                  setActivateChapter('');
                }}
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
              <div 
                className="card"
                style={{ 
                  backgroundColor: 'var(--color-gray-50)',
                  marginBottom: 'var(--space-4)'
                }}
              >
                <p 
                  style={{ 
                    fontSize: 'var(--text-sm)',
                    color: 'var(--color-text-tertiary)',
                    margin: '0 0 var(--space-1)'
                  }}
                >
                  伏笔内容
                </p>
                <p 
                  style={{ 
                    color: 'var(--color-gray-800)',
                    margin: 0,
                    lineHeight: 'var(--leading-relaxed)'
                  }}
                >
                  {activateTarget.content}
                </p>
              </div>
              <div className="form-group">
                <label className="form-label">激活章节</label>
                <input
                  type="text"
                  placeholder="伏笔揭晓的章节编号，如 第12章"
                  value={activateChapter}
                  onChange={(e) => setActivateChapter(e.target.value)}
                  className="input"
                />
              </div>
            </div>
            <div className="modal-footer">
              <button
                onClick={() => {
                  setActivateModalOpen(false);
                  setActivateTarget(null);
                  setActivateChapter('');
                }}
                className="btn btn-ghost btn-md"
              >
                取消
              </button>
              <button
                onClick={handleActivate}
                disabled={activating}
                className={`btn btn-primary btn-md ${activating ? 'btn-loading' : ''}`}
              >
                {activating ? '激活中...' : '确认激活'}
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
