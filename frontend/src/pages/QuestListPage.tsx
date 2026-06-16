/**
 * 任务列表页面
 *
 * 管理故事中的任务，使用卡片布局展示。
 * 任务状态流转：locked → ready → active → completed / failed。
 * 支持创建、编辑、删除任务，以及状态变更操作。
 * 支持按状态筛选。
 *
 * 设计特点：
 * - 使用新的设计系统，统一视觉风格
 * - 温暖的橙色主色调，体现人文创作感
 * - 卡片式布局，清晰的信息层次
 * - 微交互动画，提升用户体验
 */

import { useEffect, useState, useCallback } from 'react';
import { useParams, useNavigate } from 'react-router-dom';
import { useQuestStore } from '../stores/questStore';
import { useStoryStore } from '../stores/storyStore';
import type { Quest } from '../api/questApi';

const STATUS_OPTIONS = [
  { label: '全部', value: 'all' },
  { label: '锁定', value: 'locked' },
  { label: '就绪', value: 'ready' },
  { label: '进行中', value: 'active' },
  { label: '已完成', value: 'completed' },
  { label: '失败', value: 'failed' },
];

const STATUS_CONFIG: Record<string, { color: string; bgColor: string; label: string }> = {
  locked: { color: 'var(--color-gray-500)', bgColor: 'var(--color-gray-100)', label: '锁定' },
  ready: { color: 'var(--color-info)', bgColor: 'rgba(106, 155, 204, 0.1)', label: '就绪' },
  active: { color: 'var(--color-warning)', bgColor: 'rgba(217, 119, 87, 0.1)', label: '进行中' },
  completed: { color: 'var(--color-success)', bgColor: 'rgba(120, 140, 93, 0.1)', label: '已完成' },
  failed: { color: 'var(--color-error)', bgColor: 'rgba(196, 90, 58, 0.1)', label: '失败' },
};

const STATUS_TRANSITIONS: Record<string, Quest['status'][]> = {
  locked: ['ready'],
  ready: ['active', 'locked'],
  active: ['completed', 'failed'],
  completed: [],
  failed: ['ready'],
};

export default function QuestListPage() {
  const { storyId } = useParams<{ storyId: string }>();
  const navigate = useNavigate();

  const {
    quests,
    loading,
    statusFilter,
    fetchQuests,
    createQuest,
    deleteQuest,
    updateStatus,
    setStatusFilter,
  } = useQuestStore();
  const { currentStory, fetchStory } = useStoryStore();

  const [createModalOpen, setCreateModalOpen] = useState(false);
  const [newName, setNewName] = useState('');
  const [newDesc, setNewDesc] = useState('');
  const [newPriority, setNewPriority] = useState('');
  const [newDeadline, setNewDeadline] = useState('');
  const [newReward, setNewReward] = useState('');
  const [creating, setCreating] = useState(false);

  useEffect(() => {
    if (storyId) {
      fetchStory(storyId);
      fetchQuests(storyId);
    }
  }, [storyId, fetchStory, fetchQuests]);

  const handleFilterChange = useCallback(
    (value: string) => {
      setStatusFilter(value);
      if (storyId) fetchQuests(storyId, value);
    },
    [storyId, setStatusFilter, fetchQuests]
  );

  const handleCreate = async () => {
    if (!newName.trim()) {
      return;
    }
    setCreating(true);
    try {
      await createQuest(storyId!, {
        name: newName.trim(),
        description: newDesc.trim() || undefined,
        priority: newPriority.trim() || undefined,
        deadline: newDeadline || undefined,
        reward: newReward.trim() || undefined,
      });
      setCreateModalOpen(false);
      resetForm();
    } catch {
      console.error('创建失败');
    } finally {
      setCreating(false);
    }
  };

  const resetForm = () => {
    setNewName('');
    setNewDesc('');
    setNewPriority('');
    setNewDeadline('');
    setNewReward('');
  };

  const handleDelete = async (questId: string, name: string) => {
    if (window.confirm(`确定要删除任务「${name}」吗？此操作不可恢复。`)) {
      try {
        await deleteQuest(storyId!, questId);
      } catch {
        console.error('删除失败');
      }
    }
  };

  const handleStatusChange = async (questId: string, newStatus: Quest['status']) => {
    try {
      await updateStatus(storyId!, questId, newStatus);
    } catch {
      console.error('状态更新失败');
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
                  d="M9 5H7a2 2 0 00-2 2v12a2 2 0 002 2h10a2 2 0 002-2V7a2 2 0 00-2-2h-2M9 5a2 2 0 002 2h2a2 2 0 002-2M9 5a2 2 0 012-2h2a2 2 0 012 2m-3 7h3m-3 4h3m-6-4h.01M9 16h.01"
                />
              </svg>
              任务管理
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
          <div className="flex items-center gap-4">
            <span 
              style={{ 
                fontSize: 'var(--text-sm)',
                color: 'var(--color-text-secondary)'
              }}
            >
              共 {quests.length} 个任务
            </span>
            <select
              value={statusFilter || 'all'}
              onChange={(e) => handleFilterChange(e.target.value)}
              className="select"
              style={{ 
                width: 'auto',
                minWidth: '120px',
                height: 'var(--button-height-sm)',
                fontSize: 'var(--text-sm)'
              }}
            >
              {STATUS_OPTIONS.map((option) => (
                <option key={option.value} value={option.value}>
                  {option.label}
                </option>
              ))}
            </select>
          </div>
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
            创建任务
          </button>
        </div>

        {/* 任务列表 */}
        {loading ? (
          <div className="flex items-center justify-center py-16">
            <div className="spinner-lg"></div>
          </div>
        ) : quests.length === 0 ? (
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
                  d="M9 5H7a2 2 0 00-2 2v12a2 2 0 002 2h10a2 2 0 002-2V7a2 2 0 00-2-2h-2M9 5a2 2 0 002 2h2a2 2 0 002-2M9 5a2 2 0 012-2h2a2 2 0 012 2m-3 7h3m-3 4h3m-6-4h.01M9 16h.01"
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
              创建你的第一个任务
            </h3>
            <p 
              className="empty-state-description"
              style={{ 
                fontSize: 'var(--text-lg)',
                maxWidth: '32rem',
                marginBottom: 'var(--space-8)'
              }}
            >
              为你的故事添加任务，推动情节发展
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
              创建任务
            </button>
          </div>
        ) : (
          <div 
            className="space-y-4"
            style={{ animation: 'slideUp 0.5s var(--ease-out) 0.1s forwards', opacity: 0 }}
          >
            {quests.map((quest, index) => {
              const status = quest.status as string;
              const statusCfg = STATUS_CONFIG[status] || STATUS_CONFIG.locked;
              const transitions = STATUS_TRANSITIONS[status] || [];
              return (
                <div
                  key={quest.id}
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
                        backgroundColor: statusCfg.bgColor,
                        color: statusCfg.color
                      }}
                    >
                      <svg 
                        className="w-5 h-5" 
                        fill="none" 
                        stroke="currentColor" 
                        viewBox="0 0 24 24"
                      >
                        {status === 'locked' && (
                          <path 
                            strokeLinecap="round" 
                            strokeLinejoin="round" 
                            strokeWidth={2} 
                            d="M12 15v2m-6 4h12a2 2 0 002-2v-6a2 2 0 00-2-2H6a2 2 0 00-2 2v6a2 2 0 002 2zm10-10V7a4 4 0 00-8 0v4h8z"
                          />
                        )}
                        {status === 'ready' && (
                          <path 
                            strokeLinecap="round" 
                            strokeLinejoin="round" 
                            strokeWidth={2} 
                            d="M13 10V3L4 14h7v7l9-11h-7z"
                          />
                        )}
                        {status === 'active' && (
                          <path 
                            strokeLinecap="round" 
                            strokeLinejoin="round" 
                            strokeWidth={2} 
                            d="M14.752 11.168l-3.197-2.132A1 1 0 0010 9.87v4.263a1 1 0 001.555.832l3.197-2.132a1 1 0 000-1.664z"
                          />
                        )}
                        {status === 'completed' && (
                          <path 
                            strokeLinecap="round" 
                            strokeLinejoin="round" 
                            strokeWidth={2} 
                            d="M9 12l2 2 4-4m6 2a9 9 0 11-18 0 9 9 0 0118 0z"
                          />
                        )}
                        {status === 'failed' && (
                          <path 
                            strokeLinecap="round" 
                            strokeLinejoin="round" 
                            strokeWidth={2} 
                            d="M10 14l2-2m0 0l2-2m-2 2l-2-2m2 2l2 2m7-2a9 9 0 11-18 0 9 9 0 0118 0z"
                          />
                        )}
                      </svg>
                    </div>

                    {/* 内容 */}
                    <div style={{ flex: 1, minWidth: 0 }}>
                      <div className="flex items-center gap-2 mb-2">
                        <h3 
                          style={{ 
                            fontFamily: 'var(--font-heading)',
                            fontSize: 'var(--text-base)',
                            fontWeight: 'var(--font-semibold)',
                            color: 'var(--color-gray-800)',
                            margin: 0
                          }}
                        >
                          {quest.name}
                        </h3>
                        <span 
                          className="tag"
                          style={{ 
                            backgroundColor: statusCfg.bgColor,
                            color: statusCfg.color,
                            fontSize: 'var(--text-xs)'
                          }}
                        >
                          {statusCfg.label}
                        </span>
                      </div>
                      {quest.description && (
                        <p 
                          style={{ 
                            fontSize: 'var(--text-sm)',
                            color: 'var(--color-text-secondary)',
                            margin: '0 0 var(--space-2)',
                            lineHeight: 'var(--leading-relaxed)'
                          }}
                        >
                          {quest.description}
                        </p>
                      )}
                      <div className="flex items-center gap-4">
                        {quest.priority && (
                          <span 
                            style={{ 
                              fontSize: 'var(--text-xs)',
                              color: 'var(--color-text-tertiary)'
                            }}
                          >
                            优先级: {quest.priority}
                          </span>
                        )}
                        {quest.deadline && (
                          <span 
                            style={{ 
                              fontSize: 'var(--text-xs)',
                              color: 'var(--color-text-tertiary)'
                            }}
                          >
                            截止: {new Date(quest.deadline).toLocaleString('zh-CN')}
                          </span>
                        )}
                        {quest.reward && (
                          <span 
                            style={{ 
                              fontSize: 'var(--text-xs)',
                              color: 'var(--color-text-tertiary)'
                            }}
                          >
                            奖励: {quest.reward}
                          </span>
                        )}
                      </div>
                    </div>

                    {/* 操作按钮 */}
                    <div className="flex items-center gap-2">
                      {transitions.map((s) => {
                        const cfg = STATUS_CONFIG[s];
                        return (
                          <button
                            key={s}
                            onClick={() => handleStatusChange(quest.id, s)}
                            className="btn btn-ghost btn-sm"
                            style={{ 
                              fontSize: 'var(--text-xs)',
                              color: cfg.color
                            }}
                          >
                            {cfg.label}
                          </button>
                        );
                      })}
                      <button
                        onClick={() => handleDelete(quest.id, quest.name)}
                        className="btn btn-ghost btn-sm"
                        style={{ 
                          padding: 'var(--space-1)',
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
                      </button>
                    </div>
                  </div>
                </div>
              );
            })}
          </div>
        )}
      </div>

      {/* 创建任务弹窗 */}
      {createModalOpen && (
        <div className="modal-overlay" onClick={() => setCreateModalOpen(false)}>
          <div 
            className="modal"
            onClick={(e) => e.stopPropagation()}
            style={{ maxWidth: 'var(--modal-width-md)' }}
          >
            <div className="modal-header">
              <h3 className="modal-title">创建新任务</h3>
              <button
                onClick={() => {
                  setCreateModalOpen(false);
                  resetForm();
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
                <label className="form-label">任务名称 *</label>
                <input
                  type="text"
                  placeholder="例如：寻找失落的圣物"
                  value={newName}
                  onChange={(e) => setNewName(e.target.value)}
                  onKeyDown={(e) => e.key === 'Enter' && handleCreate()}
                  className="input"
                  autoFocus
                />
              </div>
              <div className="form-group">
                <label className="form-label">任务描述</label>
                <textarea
                  placeholder="任务的详细说明（选填）"
                  value={newDesc}
                  onChange={(e) => setNewDesc(e.target.value)}
                  rows={3}
                  className="textarea"
                />
              </div>
              <div className="grid grid-cols-2 gap-4">
                <div className="form-group">
                  <label className="form-label">优先级</label>
                  <input
                    type="text"
                    placeholder="例如：高 / 中 / 低"
                    value={newPriority}
                    onChange={(e) => setNewPriority(e.target.value)}
                    className="input"
                  />
                </div>
                <div className="form-group">
                  <label className="form-label">截止时间</label>
                  <input
                    type="datetime-local"
                    value={newDeadline}
                    onChange={(e) => setNewDeadline(e.target.value)}
                    className="input"
                  />
                </div>
              </div>
              <div className="form-group">
                <label className="form-label">奖励</label>
                <input
                  type="text"
                  placeholder="完成任务的奖励描述（选填）"
                  value={newReward}
                  onChange={(e) => setNewReward(e.target.value)}
                  className="input"
                />
              </div>
            </div>
            <div className="modal-footer">
              <button
                onClick={() => {
                  setCreateModalOpen(false);
                  resetForm();
                }}
                className="btn btn-ghost btn-md"
              >
                取消
              </button>
              <button
                onClick={handleCreate}
                disabled={!newName.trim() || creating}
                className={`btn btn-primary btn-md ${creating ? 'btn-loading' : ''}`}
              >
                {creating ? '创建中...' : '创建任务'}
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
