/**
 * 事件列表页面
 *
 * 管理故事中的事件，支持列表/日历视图切换。
 * 事件是故事中发生的重要情节节点，
 * 支持状态流转：pending → active → resolved / abandoned。
 * 支持按状态、类型、日期范围筛选。
 *
 * 设计特点：
 * - 使用新的设计系统，统一视觉风格
 * - 温暖的橙色主色调，体现人文创作感
 * - 卡片式布局，清晰的信息层次
 * - 微交互动画，提升用户体验
 */

import { useEffect, useState } from 'react';
import { useParams, useNavigate } from 'react-router-dom';
import { useEventStore } from '../stores/eventStore';
import { useStoryStore } from '../stores/storyStore';
import type { StoryEvent } from '../api/eventApi';

// 常量
const EVENT_TYPE_OPTIONS = [
  { label: '剧情事件', value: 'plot' },
  { label: '角色事件', value: 'character' },
  { label: '世界事件', value: 'world' },
  { label: '转折点', value: 'turning_point' },
  { label: '冲突事件', value: 'conflict' },
  { label: '其他', value: 'other' },
];

const STATUS_OPTIONS = [
  { label: '全部', value: '' },
  { label: '待处理', value: 'pending' },
  { label: '进行中', value: 'active' },
  { label: '已解决', value: 'resolved' },
  { label: '已放弃', value: 'abandoned' },
];

const STATUS_COLOR_MAP: Record<string, string> = {
  pending: 'var(--color-warning)',
  active: 'var(--color-info)',
  resolved: 'var(--color-success)',
  abandoned: 'var(--color-gray-500)',
};

const STATUS_BG_MAP: Record<string, string> = {
  pending: 'rgba(217, 119, 87, 0.1)',
  active: 'rgba(106, 155, 204, 0.1)',
  resolved: 'rgba(120, 140, 93, 0.1)',
  abandoned: 'var(--color-gray-100)',
};

const STATUS_LABEL_MAP: Record<string, string> = {
  pending: '待处理',
  active: '进行中',
  resolved: '已解决',
  abandoned: '已放弃',
};

const TYPE_LABEL_MAP: Record<string, string> = {
  plot: '剧情事件',
  character: '角色事件',
  world: '世界事件',
  turning_point: '转折点',
  conflict: '冲突事件',
  other: '其他',
};

const TYPE_COLOR_MAP: Record<string, string> = {
  plot: 'var(--color-accent)',
  character: 'var(--color-secondary)',
  world: 'var(--color-info)',
  turning_point: 'var(--color-warning)',
  conflict: 'var(--color-error)',
  other: 'var(--color-gray-500)',
};

const TYPE_BG_MAP: Record<string, string> = {
  plot: 'rgba(176, 122, 172, 0.1)',
  character: 'rgba(106, 155, 204, 0.1)',
  world: 'rgba(106, 155, 204, 0.1)',
  turning_point: 'rgba(217, 119, 87, 0.1)',
  conflict: 'rgba(196, 90, 58, 0.1)',
  other: 'var(--color-gray-100)',
};

export default function EventListPage() {
  const { storyId } = useParams<{ storyId: string }>();
  const navigate = useNavigate();

  const {
    events,
    loading,
    statusFilter,
    fetchEvents,
    createEvent,
    deleteEvent,
    updateEventStatus,
    setStatusFilter,
  } = useEventStore();
  const { currentStory, fetchStory } = useStoryStore();

  // 创建表单状态
  const [createModalOpen, setCreateModalOpen] = useState(false);
  const [newName, setNewName] = useState('');
  const [newType, setNewType] = useState<string>('plot');
  const [newDesc, setNewDesc] = useState('');
  const [newTriggerTime, setNewTriggerTime] = useState('');
  const [creating, setCreating] = useState(false);

  // 加载数据
  useEffect(() => {
    if (storyId) {
      fetchStory(storyId);
      fetchEvents(storyId, statusFilter || undefined);
    }
  }, [storyId, statusFilter, fetchStory, fetchEvents]);

  // 筛选切换
  const handleStatusChange = (status: string) => {
    setStatusFilter(status || null);
  };

  // 创建事件
  const handleCreate = async () => {
    if (!newName.trim()) {
      return;
    }
    setCreating(true);
    try {
      await createEvent(storyId!, {
        name: newName.trim(),
        event_type: newType,
        description: newDesc.trim() || undefined,
        trigger_time: newTriggerTime || undefined,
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
    setNewType('plot');
    setNewDesc('');
    setNewTriggerTime('');
  };

  // 删除事件
  const handleDelete = async (eventId: string, name: string) => {
    if (window.confirm(`确定要删除事件「${name}」吗？此操作不可恢复。`)) {
      try {
        await deleteEvent(storyId!, eventId);
      } catch {
        console.error('删除失败');
      }
    }
  };

  // 更新状态
  const handleStatusUpdate = async (eventId: string, newStatus: string) => {
    try {
      await updateEventStatus(storyId!, eventId, newStatus);
    } catch {
      console.error('状态更新失败');
    }
  };

  // 状态操作按钮
  const getStatusActions = (record: StoryEvent) => {
    const actions: { label: string; status: string }[] = [];
    switch (record.status) {
      case 'pending':
        actions.push({ label: '开始', status: 'active' });
        actions.push({ label: '放弃', status: 'abandoned' });
        break;
      case 'active':
        actions.push({ label: '解决', status: 'resolved' });
        actions.push({ label: '放弃', status: 'abandoned' });
        break;
      case 'resolved':
        actions.push({ label: '重新激活', status: 'active' });
        break;
      case 'abandoned':
        actions.push({ label: '恢复', status: 'pending' });
        break;
    }
    return actions;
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
                style={{ color: 'var(--color-accent)' }}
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
              事件管理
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
            {STATUS_OPTIONS.map((option) => (
              <button
                key={option.value}
                onClick={() => handleStatusChange(option.value)}
                className="btn btn-sm"
                style={{ 
                  backgroundColor: (statusFilter || '') === option.value ? 'var(--color-primary)' : 'var(--color-bg)',
                  color: (statusFilter || '') === option.value ? 'white' : 'var(--color-text)',
                  border: `1px solid ${(statusFilter || '') === option.value ? 'var(--color-primary)' : 'var(--color-border)'}`,
                  boxShadow: (statusFilter || '') === option.value ? 'var(--shadow-primary)' : 'none',
                  transition: 'var(--transition-normal)'
                }}
              >
                {option.label}
              </button>
            ))}
          </div>
          <div className="flex items-center gap-3">
            <button
              onClick={() => fetchEvents(storyId!, statusFilter || undefined)}
              className="btn btn-ghost btn-sm"
              style={{ 
                display: 'flex',
                alignItems: 'center',
                gap: 'var(--space-1)',
                color: 'var(--color-text-secondary)'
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
                  d="M4 4v5h.582m15.356 2A8.001 8.001 0 004.582 9m0 0H9m11 11v-5h-.581m0 0a8.003 8.003 0 01-15.357-2m15.357 2H15"
                />
              </svg>
              刷新
            </button>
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
              创建事件
            </button>
          </div>
        </div>

        {/* 事件列表 */}
        {loading ? (
          <div className="flex items-center justify-center py-16">
            <div className="spinner-lg"></div>
          </div>
        ) : events.length === 0 ? (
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
                background: 'linear-gradient(135deg, rgba(176, 122, 172, 0.1), rgba(176, 122, 172, 0.2))',
                borderRadius: 'var(--radius-2xl)',
                display: 'flex',
                alignItems: 'center',
                justifyContent: 'center'
              }}
            >
              <svg 
                className="w-10 h-10" 
                style={{ color: 'var(--color-accent)' }}
                fill="none" 
                stroke="currentColor" 
                viewBox="0 0 24 24"
              >
                <path 
                  strokeLinecap="round" 
                  strokeLinejoin="round" 
                  strokeWidth={1.5} 
                  d="M13 10V3L4 14h7v7l9-11h-7z"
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
              创建你的第一个事件
            </h3>
            <p 
              className="empty-state-description"
              style={{ 
                fontSize: 'var(--text-lg)',
                maxWidth: '32rem',
                marginBottom: 'var(--space-8)'
              }}
            >
              为你的故事添加重要事件，记录情节发展的关键节点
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
              创建事件
            </button>
          </div>
        ) : (
          <div 
            className="space-y-4"
            style={{ animation: 'slideUp 0.5s var(--ease-out) 0.1s forwards', opacity: 0 }}
          >
            {events.map((event, index) => {
              const status = event.status as string;
              const eventType = event.event_type as string;
              return (
                <div
                  key={event.id}
                  className="card"
                  style={{ 
                    animationDelay: `${index * 50}ms`,
                    animation: 'slideUp 0.5s var(--ease-out) forwards',
                    opacity: 0
                  }}
                >
                  <div className="flex items-start gap-4">
                    {/* 类型指示器 */}
                    <div 
                      className="flex-shrink-0 w-10 h-10 rounded-xl flex items-center justify-center"
                      style={{ 
                        backgroundColor: TYPE_BG_MAP[eventType] || 'var(--color-gray-100)',
                        color: TYPE_COLOR_MAP[eventType] || 'var(--color-gray-500)'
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
                          {event.name}
                        </h3>
                        <span 
                          className="tag"
                          style={{ 
                            backgroundColor: STATUS_BG_MAP[status] || 'var(--color-gray-100)',
                            color: STATUS_COLOR_MAP[status] || 'var(--color-gray-500)',
                            fontSize: 'var(--text-xs)'
                          }}
                        >
                          {STATUS_LABEL_MAP[status] || status}
                        </span>
                        <span 
                          className="tag"
                          style={{ 
                            backgroundColor: TYPE_BG_MAP[eventType] || 'var(--color-gray-100)',
                            color: TYPE_COLOR_MAP[eventType] || 'var(--color-gray-500)',
                            fontSize: 'var(--text-xs)'
                          }}
                        >
                          {TYPE_LABEL_MAP[eventType] || eventType}
                        </span>
                      </div>
                      {event.description && (
                        <p 
                          style={{ 
                            fontSize: 'var(--text-sm)',
                            color: 'var(--color-text-secondary)',
                            margin: '0 0 var(--space-2)',
                            lineHeight: 'var(--leading-relaxed)'
                          }}
                        >
                          {event.description}
                        </p>
                      )}
                      {event.trigger_time && (
                        <p 
                          style={{ 
                            fontSize: 'var(--text-xs)',
                            color: 'var(--color-text-tertiary)',
                            margin: 0
                          }}
                        >
                          触发时间: {new Date(event.trigger_time).toLocaleString('zh-CN')}
                        </p>
                      )}
                    </div>

                    {/* 操作按钮 */}
                    <div className="flex items-center gap-2">
                      {getStatusActions(event).map((action) => (
                        <button
                          key={action.status}
                          onClick={() => handleStatusUpdate(event.id, action.status)}
                          className="btn btn-ghost btn-sm"
                          style={{ 
                            fontSize: 'var(--text-xs)',
                            color: STATUS_COLOR_MAP[action.status] || 'var(--color-text-secondary)'
                          }}
                        >
                          {action.label}
                        </button>
                      ))}
                      <button
                        onClick={() => handleDelete(event.id, event.name)}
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

      {/* 创建事件弹窗 */}
      {createModalOpen && (
        <div className="modal-overlay" onClick={() => setCreateModalOpen(false)}>
          <div 
            className="modal"
            onClick={(e) => e.stopPropagation()}
            style={{ maxWidth: 'var(--modal-width-md)' }}
          >
            <div className="modal-header">
              <h3 className="modal-title">创建新事件</h3>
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
                <label className="form-label">事件名称 *</label>
                <input
                  type="text"
                  placeholder="请输入事件名称"
                  value={newName}
                  onChange={(e) => setNewName(e.target.value)}
                  onKeyDown={(e) => e.key === 'Enter' && handleCreate()}
                  className="input"
                  autoFocus
                />
              </div>
              <div className="form-group">
                <label className="form-label">事件类型</label>
                <select
                  value={newType}
                  onChange={(e) => setNewType(e.target.value)}
                  className="select"
                >
                  {EVENT_TYPE_OPTIONS.map((option) => (
                    <option key={option.value} value={option.value}>
                      {option.label}
                    </option>
                  ))}
                </select>
              </div>
              <div className="form-group">
                <label className="form-label">触发时间（选填）</label>
                <input
                  type="datetime-local"
                  value={newTriggerTime}
                  onChange={(e) => setNewTriggerTime(e.target.value)}
                  className="input"
                />
              </div>
              <div className="form-group">
                <label className="form-label">事件描述</label>
                <textarea
                  placeholder="请输入事件描述（选填）"
                  value={newDesc}
                  onChange={(e) => setNewDesc(e.target.value)}
                  rows={3}
                  className="textarea"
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
                {creating ? '创建中...' : '创建事件'}
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
