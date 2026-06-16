/**
 * 场景列表页面
 *
 * 管理故事中的场景，使用树形结构展示层级关系。
 * 支持创建子场景、编辑场景、删除场景、批量导入场景。
 * 场景通过 parent_id 形成树形层级关系（如：大陆 → 国家 → 城市 → 区域）。
 *
 * 设计特点：
 * - 使用新的设计系统，统一视觉风格
 * - 温暖的橙色主色调，体现人文创作感
 * - 树形结构展示，清晰的层级关系
 * - 微交互动画，提升用户体验
 */

import { useEffect, useState, useMemo, useCallback } from 'react';
import { useParams, useNavigate } from 'react-router-dom';
import { useStoryStore } from '../stores/storyStore';
import { useLocationStore } from '../stores/locationStore';
import type { Location, CreateLocationPayload } from '../api/locationApi';

/** 场景类型映射 */
const LOCATION_TYPE_MAP: Record<string, { label: string; color: string; bgColor: string }> = {
  region: { label: '区域', color: 'var(--color-primary)', bgColor: 'var(--color-primary-50)' },
  building: { label: '建筑', color: 'var(--color-secondary)', bgColor: 'rgba(106, 155, 204, 0.1)' },
  room: { label: '房间', color: 'var(--color-tertiary)', bgColor: 'rgba(120, 140, 93, 0.1)' },
  outdoor: { label: '户外', color: 'var(--color-accent)', bgColor: 'rgba(176, 122, 172, 0.1)' },
  landmark: { label: '地标', color: 'var(--color-warning)', bgColor: 'var(--color-warning-50)' },
  other: { label: '其他', color: 'var(--color-gray-500)', bgColor: 'var(--color-gray-100)' },
};

/** 树形节点组件 */
function TreeNode({ 
  location, 
  depth, 
  onNavigate, 
  onDelete 
}: { 
  location: Location; 
  depth: number; 
  onNavigate: (id: string) => void;
  onDelete: (id: string, name: string) => void;
}) {
  const [expanded, setExpanded] = useState(true);
  const hasChildren = location.children && location.children.length > 0;
  const typeInfo = LOCATION_TYPE_MAP[location.location_type] || LOCATION_TYPE_MAP.other;

  return (
    <div>
      <div 
        className="flex items-center gap-3 py-3 px-4 hover:bg-gray-50 cursor-pointer transition-colors group"
        style={{ paddingLeft: `${depth * 24 + 16}px` }}
        onClick={() => onNavigate(location.id)}
      >
        {/* 展开/折叠按钮 */}
        {hasChildren ? (
          <button
            onClick={(e) => {
              e.stopPropagation();
              setExpanded(!expanded);
            }}
            className="w-5 h-5 flex items-center justify-center text-gray-400 hover:text-gray-600 transition-colors"
          >
            <svg 
              className={`w-4 h-4 transition-transform ${expanded ? 'rotate-90' : ''}`}
              fill="none" 
              stroke="currentColor" 
              viewBox="0 0 24 24"
            >
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M9 5l7 7-7 7" />
            </svg>
          </button>
        ) : (
          <div className="w-5 h-5 flex items-center justify-center">
            <div 
              className="w-2 h-2 rounded-full"
              style={{ backgroundColor: typeInfo.color }}
            />
          </div>
        )}

        {/* 场景图标 */}
        <div 
          className="w-8 h-8 rounded-lg flex items-center justify-center flex-shrink-0"
          style={{ backgroundColor: typeInfo.bgColor }}
        >
          <svg 
            className="w-4 h-4" 
            style={{ color: typeInfo.color }}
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

        {/* 场景信息 */}
        <div className="flex-1 min-w-0">
          <div className="flex items-center gap-2">
            <span 
              className="font-medium truncate"
              style={{ 
                fontFamily: 'var(--font-heading)',
                color: 'var(--color-gray-800)'
              }}
            >
              {location.name}
            </span>
            <span 
              className="tag text-xs"
              style={{ 
                backgroundColor: typeInfo.bgColor,
                color: typeInfo.color
              }}
            >
              {typeInfo.label}
            </span>
          </div>
          {location.description && (
            <p 
              className="text-sm truncate mt-1"
              style={{ color: 'var(--color-text-secondary)' }}
            >
              {location.description}
            </p>
          )}
        </div>

        {/* 操作按钮 */}
        <div className="flex items-center gap-2 opacity-0 group-hover:opacity-100 transition-opacity">
          {hasChildren && (
            <span 
              className="text-xs"
              style={{ color: 'var(--color-text-tertiary)' }}
            >
              {location.children!.length} 个子场景
            </span>
          )}
          <button
            onClick={(e) => {
              e.stopPropagation();
              onDelete(location.id, location.name);
            }}
            className="btn btn-ghost btn-sm"
            style={{ 
              color: 'var(--color-error)',
              padding: 'var(--space-1)'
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

      {/* 子节点 */}
      {expanded && hasChildren && (
        <div>
          {location.children!.map((child) => (
            <TreeNode
              key={child.id}
              location={child}
              depth={depth + 1}
              onNavigate={onNavigate}
              onDelete={onDelete}
            />
          ))}
        </div>
      )}
    </div>
  );
}

export default function LocationListPage() {
  const { storyId } = useParams<{ storyId: string }>();
  const navigate = useNavigate();
  const { currentStory, fetchStory } = useStoryStore();
  const {
    locationTree,
    loading,
    fetchLocationTree,
    createLocation,
    deleteLocation,
    importLocations,
  } = useLocationStore();

  const [createModalOpen, setCreateModalOpen] = useState(false);
  const [newName, setNewName] = useState('');
  const [newType, setNewType] = useState<string>('other');
  const [newDesc, setNewDesc] = useState('');
  const [newParentId, setNewParentId] = useState<string | null>(null);
  const [creating, setCreating] = useState(false);
  const [importModalOpen, setImportModalOpen] = useState(false);
  const [importText, setImportText] = useState('');

  useEffect(() => {
    if (storyId) {
      fetchStory(storyId);
      fetchLocationTree(storyId);
    }
  }, [storyId, fetchStory, fetchLocationTree]);

  const handleCreate = useCallback(async () => {
    if (!newName.trim() || !storyId) {
      return;
    }
    setCreating(true);
    try {
      const payload: CreateLocationPayload = {
        name: newName.trim(),
        location_type: newType,
        description: newDesc.trim() || undefined,
        parent_id: newParentId || null,
      };
      await createLocation(storyId, payload);
      resetCreateForm();
    } catch {
      console.error('创建失败');
    } finally {
      setCreating(false);
    }
  }, [newName, newType, newDesc, newParentId, storyId, createLocation]);

  const resetCreateForm = () => {
    setCreateModalOpen(false);
    setNewName('');
    setNewType('other');
    setNewDesc('');
    setNewParentId(null);
  };

  const handleDelete = useCallback(async (locationId: string, name: string) => {
    if (window.confirm(`确定要删除场景「${name}」吗？此操作不可恢复。`)) {
      try {
        await deleteLocation(storyId!, locationId);
      } catch {
        console.error('删除失败');
      }
    }
  }, [storyId, deleteLocation]);

  const handleImport = useCallback(async () => {
    if (!importText.trim() || !storyId) {
      return;
    }
    try {
      const parsed = JSON.parse(importText);
      const locations: CreateLocationPayload[] = Array.isArray(parsed) ? parsed : [parsed];
      await importLocations(storyId, locations);
      setImportModalOpen(false);
      setImportText('');
    } catch {
      console.error('导入失败');
    }
  }, [importText, storyId, importLocations]);

  // 统计场景数量
  const totalCount = useMemo(() => {
    const count = (locations: Location[]): number => {
      return locations.reduce((acc, loc) => acc + 1 + (loc.children ? count(loc.children) : 0), 0);
    };
    return count(locationTree);
  }, [locationTree]);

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
              场景管理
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
        {/* 操作栏 */}
        <div 
          className="flex items-center justify-between mb-6"
          style={{ animation: 'slideUp 0.5s var(--ease-out)' }}
        >
          <span 
            style={{ 
              fontSize: 'var(--text-sm)',
              color: 'var(--color-text-secondary)'
            }}
          >
            共 {totalCount} 个场景
          </span>
          <div className="flex items-center gap-2">
            <button
              onClick={() => setImportModalOpen(true)}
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
                  d="M4 16v1a3 3 0 003 3h10a3 3 0 003-3v-1m-4-8l-4-4m0 0L8 8m4-4v12"
                />
              </svg>
              导入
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
              创建场景
            </button>
          </div>
        </div>

        {/* 场景树 */}
        {loading ? (
          <div className="flex items-center justify-center py-16">
            <div className="spinner-lg"></div>
          </div>
        ) : locationTree.length === 0 ? (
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
                background: 'linear-gradient(135deg, rgba(120, 140, 93, 0.1), rgba(120, 140, 93, 0.2))',
                borderRadius: 'var(--radius-2xl)',
                display: 'flex',
                alignItems: 'center',
                justifyContent: 'center'
              }}
            >
              <svg 
                className="w-10 h-10" 
                style={{ color: 'var(--color-tertiary)' }}
                fill="none" 
                stroke="currentColor" 
                viewBox="0 0 24 24"
              >
                <path 
                  strokeLinecap="round" 
                  strokeLinejoin="round" 
                  strokeWidth={1.5} 
                  d="M17.657 16.657L13.414 20.9a1.998 1.998 0 01-2.827 0l-4.244-4.243a8 8 0 1111.314 0z"
                />
                <path 
                  strokeLinecap="round" 
                  strokeLinejoin="round" 
                  strokeWidth={1.5} 
                  d="M15 11a3 3 0 11-6 0 3 3 0 016 0z"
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
              创建你的第一个场景
            </h3>
            <p 
              className="empty-state-description"
              style={{ 
                fontSize: 'var(--text-lg)',
                maxWidth: '32rem',
                marginBottom: 'var(--space-8)'
              }}
            >
              为你的故事构建世界，添加各种场景和地点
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
              创建场景
            </button>
          </div>
        ) : (
          <div 
            className="card"
            style={{ 
              animation: 'slideUp 0.5s var(--ease-out) 0.1s forwards',
              opacity: 0,
              padding: 0,
              overflow: 'hidden'
            }}
          >
            {/* 树形头部 */}
            <div 
              className="flex items-center justify-between px-6 py-4"
              style={{ borderBottom: '1px solid var(--color-border)' }}
            >
              <div className="flex items-center gap-2">
                <svg 
                  className="w-5 h-5" 
                  style={{ color: 'var(--color-tertiary)' }}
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
                <span 
                  style={{ 
                    fontFamily: 'var(--font-heading)',
                    fontWeight: 'var(--font-semibold)',
                    color: 'var(--color-gray-800)'
                  }}
                >
                  场景层级结构
                </span>
              </div>
              <span 
                style={{ 
                  fontSize: 'var(--text-sm)',
                  color: 'var(--color-text-tertiary)'
                }}
              >
                点击场景名称查看详情
              </span>
            </div>

            {/* 树形内容 */}
            <div>
              {locationTree.map((location) => (
                <TreeNode
                  key={location.id}
                  location={location}
                  depth={0}
                  onNavigate={(id) => navigate(`/stories/${storyId}/locations/${id}`)}
                  onDelete={handleDelete}
                />
              ))}
            </div>
          </div>
        )}
      </div>

      {/* 创建场景弹窗 */}
      {createModalOpen && (
        <div className="modal-overlay" onClick={() => setCreateModalOpen(false)}>
          <div 
            className="modal"
            onClick={(e) => e.stopPropagation()}
            style={{ maxWidth: 'var(--modal-width-md)' }}
          >
            <div className="modal-header">
              <h3 className="modal-title">创建新场景</h3>
              <button
                onClick={resetCreateForm}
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
                <label className="form-label">场景名称 *</label>
                <input
                  type="text"
                  placeholder="请输入场景名称"
                  value={newName}
                  onChange={(e) => setNewName(e.target.value)}
                  onKeyDown={(e) => e.key === 'Enter' && handleCreate()}
                  className="input"
                  autoFocus
                />
              </div>
              <div className="form-group">
                <label className="form-label">场景类型</label>
                <select
                  value={newType}
                  onChange={(e) => setNewType(e.target.value)}
                  className="select"
                >
                  {Object.entries(LOCATION_TYPE_MAP).map(([key, info]) => (
                    <option key={key} value={key}>
                      {info.label}
                    </option>
                  ))}
                </select>
              </div>
              <div className="form-group">
                <label className="form-label">父场景</label>
                <select
                  value={newParentId || ''}
                  onChange={(e) => setNewParentId(e.target.value || null)}
                  className="select"
                >
                  <option value="">（根级场景）</option>
                  {/* 这里需要递归渲染父场景选项 */}
                </select>
              </div>
              <div className="form-group">
                <label className="form-label">场景描述</label>
                <textarea
                  placeholder="请输入场景描述（选填）"
                  value={newDesc}
                  onChange={(e) => setNewDesc(e.target.value)}
                  rows={3}
                  className="textarea"
                />
              </div>
            </div>
            <div className="modal-footer">
              <button
                onClick={resetCreateForm}
                className="btn btn-ghost btn-md"
              >
                取消
              </button>
              <button
                onClick={handleCreate}
                disabled={!newName.trim() || creating}
                className={`btn btn-primary btn-md ${creating ? 'btn-loading' : ''}`}
              >
                {creating ? '创建中...' : '创建场景'}
              </button>
            </div>
          </div>
        </div>
      )}

      {/* 导入弹窗 */}
      {importModalOpen && (
        <div className="modal-overlay" onClick={() => setImportModalOpen(false)}>
          <div 
            className="modal modal-lg"
            onClick={(e) => e.stopPropagation()}
          >
            <div className="modal-header">
              <h3 className="modal-title">批量导入场景</h3>
              <button
                onClick={() => {
                  setImportModalOpen(false);
                  setImportText('');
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
                  backgroundColor: 'rgba(106, 155, 204, 0.05)',
                  borderColor: 'var(--color-info)',
                  marginBottom: 'var(--space-4)'
                }}
              >
                <p 
                  style={{ 
                    fontSize: 'var(--text-sm)',
                    color: 'var(--color-info-dark)',
                    margin: 0
                  }}
                >
                  <strong>导入格式（JSON）：</strong>
                </p>
                <pre 
                  style={{ 
                    fontSize: 'var(--text-xs)',
                    color: 'var(--color-info-dark)',
                    marginTop: 'var(--space-2)',
                    margin: 0
                  }}
                >
{`[
  {
    "name": "场景名称",
    "location_type": "region",
    "description": "描述（选填）",
    "parent_id": null
  }
]`}
                </pre>
              </div>
              <div className="form-group">
                <label className="form-label">粘贴 JSON 数据</label>
                <textarea
                  placeholder="或直接粘贴 JSON 数据"
                  value={importText}
                  onChange={(e) => setImportText(e.target.value)}
                  rows={8}
                  className="textarea"
                  style={{ fontFamily: 'var(--font-mono)', fontSize: 'var(--text-sm)' }}
                />
              </div>
            </div>
            <div className="modal-footer">
              <button
                onClick={() => {
                  setImportModalOpen(false);
                  setImportText('');
                }}
                className="btn btn-ghost btn-md"
              >
                取消
              </button>
              <button
                onClick={handleImport}
                disabled={!importText.trim()}
                className="btn btn-primary btn-md"
              >
                导入
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
