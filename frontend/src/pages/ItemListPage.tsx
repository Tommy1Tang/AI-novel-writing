/**
 * 物品列表页面
 *
 * 管理故事中的物品，使用卡片网格布局展示。
 * 支持按类型筛选、创建新物品、删除物品等功能。
 * 物品可被角色或场景持有。
 *
 * 设计特点：
 * - 使用新的设计系统，统一视觉风格
 * - 温暖的橙色主色调，体现人文创作感
 * - 卡片式布局，清晰的信息层次
 * - 微交互动画，提升用户体验
 */

import { useEffect, useState } from 'react';
import { useParams, useNavigate } from 'react-router-dom';
import { useItemStore } from '../stores/itemStore';
import type { Item } from '../api/itemApi';
import ImportDropdown from '../components/ImportDropdown';
import { ITEM_IMPORT_PROMPT } from '../prompts/importPrompts';

const ITEM_TYPE_OPTIONS = [
  { label: '武器', value: 'weapon' },
  { label: '防具', value: 'armor' },
  { label: '道具', value: 'consumable' },
  { label: '任务物品', value: 'quest' },
  { label: '材料', value: 'material' },
  { label: '其他', value: 'other' },
];

const TYPE_COLOR_MAP: Record<string, string> = {
  weapon: 'var(--color-error)',
  armor: 'var(--color-info)',
  consumable: 'var(--color-success)',
  quest: 'var(--color-warning)',
  material: 'var(--color-accent)',
  other: 'var(--color-gray-500)',
};

const TYPE_BG_MAP: Record<string, string> = {
  weapon: 'rgba(196, 90, 58, 0.1)',
  armor: 'rgba(106, 155, 204, 0.1)',
  consumable: 'rgba(120, 140, 93, 0.1)',
  quest: 'rgba(217, 119, 87, 0.1)',
  material: 'rgba(176, 122, 172, 0.1)',
  other: 'var(--color-gray-100)',
};

const TYPE_LABEL_MAP: Record<string, string> = {
  weapon: '武器',
  armor: '防具',
  consumable: '道具',
  quest: '任务物品',
  material: '材料',
  other: '其他',
};

const HOLDER_TYPE_LABEL: Record<string, string> = {
  character: '角色',
  location: '场景',
};

export default function ItemListPage() {
  const { storyId } = useParams<{ storyId: string }>();
  const navigate = useNavigate();

  const { items, loading, storyName, fetchItems, fetchStoryName, createItem, deleteItem, importItems } =
    useItemStore();

  // 创建表单状态
  const [createModalOpen, setCreateModalOpen] = useState(false);
  const [newName, setNewName] = useState('');
  const [newType, setNewType] = useState<string>('other');
  const [newDesc, setNewDesc] = useState('');
  const [creating, setCreating] = useState(false);

  // 筛选状态
  const [filterType, setFilterType] = useState<string>('all');

  useEffect(() => {
    if (storyId) {
      fetchStoryName(storyId);
      fetchItems(storyId);
    }
  }, [storyId, fetchStoryName, fetchItems]);

  // ── 快速导入 ──
  const handleQuickImport = async (data: any) => {
    if (!storyId) return;
    await importItems(storyId, data);
    fetchItems(storyId);
  };

  // ── 批量导入 ──
  const handleBatchImport = async (file: File) => {
    if (!storyId) return;
    const text = await file.text();
    const data = JSON.parse(text);
    await importItems(storyId, data);
    fetchItems(storyId);
  };

  // 创建物品
  const handleCreate = async () => {
    if (!newName.trim()) {
      return;
    }
    setCreating(true);
    try {
      await createItem(storyId!, {
        name: newName.trim(),
        type: newType,
        description: newDesc.trim() || undefined,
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
    setNewType('other');
    setNewDesc('');
  };

  // 删除物品
  const handleDelete = async (itemId: string, name: string) => {
    if (window.confirm(`确定要删除物品「${name}」吗？此操作不可恢复。`)) {
      try {
        await deleteItem(storyId!, itemId);
      } catch {
        console.error('删除失败');
      }
    }
  };

  // 筛选物品
  const filteredItems = filterType === 'all' 
    ? items 
    : items.filter(item => item.type === filterType);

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
                  d="M5 3v4M3 5h4M6 17v4m-2-2h4m5-16l2.286 6.857L21 12l-5.714 2.143L13 21l-2.286-6.857L5 12l5.714-2.143L13 3z"
                />
              </svg>
              物品管理
            </h1>
            <p 
              style={{ 
                fontSize: 'var(--text-sm)',
                color: 'var(--color-text-secondary)',
                margin: 'var(--space-1) 0 0'
              }}
            >
              {storyName || '加载中...'}
            </p>
          </div>
        </div>
      </header>

      {/* 主内容区 */}
      <div className="max-w-6xl mx-auto px-6 py-6">
        {/* 操作栏 */}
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
              共 {filteredItems.length} 个物品
            </span>
            {/* 类型筛选 */}
            <select
              value={filterType}
              onChange={(e) => setFilterType(e.target.value)}
              className="select"
              style={{ 
                width: 'auto',
                minWidth: '120px',
                fontSize: 'var(--text-sm)'
              }}
            >
              <option value="all">全部类型</option>
              {ITEM_TYPE_OPTIONS.map((option) => (
                <option key={option.value} value={option.value}>
                  {option.label}
                </option>
              ))}
            </select>
          </div>
          <div className="flex items-center gap-2">
            <ImportDropdown
              entityName="物品"
              onQuickImport={handleQuickImport}
              onBatchImport={handleBatchImport}
              promptTemplate={ITEM_IMPORT_PROMPT}
              buttonStyle="dropdown"
            />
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
              创建物品
            </button>
          </div>
        </div>

        {/* 物品列表 */}
        {loading ? (
          <div className="flex items-center justify-center py-16">
            <div className="spinner-lg"></div>
          </div>
        ) : filteredItems.length === 0 ? (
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
                  d="M5 3v4M3 5h4M6 17v4m-2-2h4m5-16l2.286 6.857L21 12l-5.714 2.143L13 21l-2.286-6.857L5 12l5.714-2.143L13 3z"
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
              {filterType === 'all' ? '创建你的第一个物品' : '没有找到该类型的物品'}
            </h3>
            <p 
              className="empty-state-description"
              style={{ 
                fontSize: 'var(--text-lg)',
                maxWidth: '32rem',
                marginBottom: 'var(--space-8)'
              }}
            >
              {filterType === 'all' 
                ? '为你的故事添加各种物品，武器、防具、道具等' 
                : '尝试切换到其他类型，或创建新物品'}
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
              创建物品
            </button>
          </div>
        ) : (
          <div 
            className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4"
            style={{ animation: 'slideUp 0.5s var(--ease-out) 0.1s forwards', opacity: 0 }}
          >
            {filteredItems.map((item, index) => (
              <div
                key={item.id}
                className="card card-interactive"
                style={{ 
                  animationDelay: `${index * 50}ms`,
                  animation: 'slideUp 0.5s var(--ease-out) forwards',
                  opacity: 0
                }}
                onClick={() => navigate(`/stories/${storyId}/items/${item.id}`)}
              >
                <div className="flex items-start gap-3">
                  {/* 物品图标 */}
                  <div 
                    className="flex-shrink-0 w-12 h-12 rounded-xl flex items-center justify-center"
                    style={{ 
                      backgroundColor: TYPE_BG_MAP[item.type || 'other'] || 'var(--color-gray-100)',
                      color: TYPE_COLOR_MAP[item.type || 'other'] || 'var(--color-gray-500)'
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
                        d="M5 3v4M3 5h4M6 17v4m-2-2h4m5-16l2.286 6.857L21 12l-5.714 2.143L13 21l-2.286-6.857L5 12l5.714-2.143L13 3z"
                      />
                    </svg>
                  </div>

                  {/* 物品信息 */}
                  <div style={{ flex: 1, minWidth: 0 }}>
                    <div className="flex items-center gap-2 mb-1">
                      <h3 
                        style={{ 
                          fontFamily: 'var(--font-heading)',
                          fontSize: 'var(--text-base)',
                          fontWeight: 'var(--font-semibold)',
                          color: 'var(--color-gray-800)',
                          margin: 0,
                          overflow: 'hidden',
                          textOverflow: 'ellipsis',
                          whiteSpace: 'nowrap'
                        }}
                      >
                        {item.name}
                      </h3>
                      <span 
                        className="tag"
                        style={{ 
                          backgroundColor: TYPE_BG_MAP[item.type || 'other'] || 'var(--color-gray-100)',
                          color: TYPE_COLOR_MAP[item.type || 'other'] || 'var(--color-gray-500)',
                          fontSize: 'var(--text-xs)',
                          padding: '0.125rem 0.5rem'
                        }}
                      >
                        {TYPE_LABEL_MAP[item.type || 'other'] || '其他'}
                      </span>
                    </div>
                    <p 
                      style={{ 
                        fontSize: 'var(--text-sm)',
                        color: 'var(--color-text-secondary)',
                        margin: 0,
                        display: '-webkit-box',
                        WebkitLineClamp: 2,
                        WebkitBoxOrient: 'vertical',
                        overflow: 'hidden'
                      }}
                    >
                      {item.description || '暂无描述'}
                    </p>
                    {item.holder_id && (
                      <div 
                        className="flex items-center gap-1 mt-2"
                        style={{ 
                          fontSize: 'var(--text-xs)',
                          color: 'var(--color-text-tertiary)'
                        }}
                      >
                        <svg 
                          className="w-3 h-3" 
                          fill="none" 
                          stroke="currentColor" 
                          viewBox="0 0 24 24"
                        >
                          <path 
                            strokeLinecap="round" 
                            strokeLinejoin="round" 
                            strokeWidth={2} 
                            d="M16 7a4 4 0 11-8 0 4 4 0 018 0zM12 14a7 7 0 00-7 7h14a7 7 0 00-7-7z"
                          />
                        </svg>
                        持有者: {HOLDER_TYPE_LABEL[item.holder_type || ''] || item.holder_type}
                      </div>
                    )}
                  </div>
                </div>

                {/* 操作按钮 */}
                <div 
                  className="flex items-center justify-end gap-2 mt-4"
                  style={{ 
                    paddingTop: 'var(--space-3)',
                    borderTop: '1px solid var(--color-border)'
                  }}
                >
                  <button
                    onClick={(e) => {
                      e.stopPropagation();
                      navigate(`/stories/${storyId}/items/${item.id}`);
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
                        d="M15 12a3 3 0 11-6 0 3 3 0 016 0z"
                      />
                      <path 
                        strokeLinecap="round" 
                        strokeLinejoin="round" 
                        strokeWidth={2} 
                        d="M2.458 12C3.732 7.943 7.523 5 12 5c4.478 0 8.268 2.943 9.542 7-1.274 4.057-5.064 7-9.542 7-4.477 0-8.268-2.943-9.542-7z"
                      />
                    </svg>
                    查看详情
                  </button>
                  <button
                    onClick={(e) => {
                      e.stopPropagation();
                      handleDelete(item.id, item.name);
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
      </div>

      {/* 创建物品弹窗 */}
      {createModalOpen && (
        <div className="modal-overlay" onClick={() => setCreateModalOpen(false)}>
          <div 
            className="modal"
            onClick={(e) => e.stopPropagation()}
            style={{ maxWidth: 'var(--modal-width-md)' }}
          >
            <div className="modal-header">
              <h3 className="modal-title">创建新物品</h3>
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
                <label className="form-label">物品名称 *</label>
                <input
                  type="text"
                  placeholder="请输入物品名称"
                  value={newName}
                  onChange={(e) => setNewName(e.target.value)}
                  onKeyDown={(e) => e.key === 'Enter' && handleCreate()}
                  className="input"
                  autoFocus
                />
              </div>
              <div className="form-group">
                <label className="form-label">物品类型</label>
                <select
                  value={newType}
                  onChange={(e) => setNewType(e.target.value)}
                  className="select"
                >
                  {ITEM_TYPE_OPTIONS.map((option) => (
                    <option key={option.value} value={option.value}>
                      {option.label}
                    </option>
                  ))}
                </select>
              </div>
              <div className="form-group">
                <label className="form-label">物品描述</label>
                <textarea
                  placeholder="请输入物品描述（选填）"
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
                {creating ? '创建中...' : '创建物品'}
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
