/**
 * 角色列表页面
 *
 * 展示故事中所有角色的列表，支持创建、删除和批量导入角色。
 * 使用卡片网格布局展示角色信息，包含类型标签和描述预览。
 *
 * 设计特点：
 * - 使用新的设计系统，统一视觉风格
 * - 温暖的橙色主色调，体现人文创作感
 * - 卡片式布局，清晰的信息层次
 * - 微交互动画，提升用户体验
 */

import { useEffect, useState, useRef } from 'react';
import { useParams, useNavigate } from 'react-router-dom';
import { useCharacterStore } from '../stores/characterStore';
import { useStoryStore } from '../stores/storyStore';

const CHARACTER_TYPE_OPTIONS = [
  { label: '主角', value: 'protagonist' },
  { label: 'NPC', value: 'npc' },
];

const TYPE_COLOR_MAP: Record<string, string> = {
  protagonist: 'var(--color-primary)',
  npc: 'var(--color-gray-500)',
};

const TYPE_BG_MAP: Record<string, string> = {
  protagonist: 'var(--color-primary-50)',
  npc: 'var(--color-gray-100)',
};

const TYPE_LABEL_MAP: Record<string, string> = {
  protagonist: '主角',
  npc: 'NPC',
};

export default function CharacterListPage() {
  const { storyId } = useParams<{ storyId: string }>();
  const navigate = useNavigate();
  const fileInputRef = useRef<HTMLInputElement>(null);

  const {
    characters,
    loading,
    fetchCharacters,
    createCharacter,
    deleteCharacter,
    importCharacters,
  } = useCharacterStore();
  const { currentStory, fetchStory } = useStoryStore();

  // ── 创建表单状态 ──
  const [createModalOpen, setCreateModalOpen] = useState(false);
  const [newName, setNewName] = useState('');
  const [newType, setNewType] = useState<string>('protagonist');
  const [newDesc, setNewDesc] = useState('');
  const [creating, setCreating] = useState(false);

  // ── 导入状态 ──
  const [importing, setImporting] = useState(false);

  useEffect(() => {
    if (storyId) {
      fetchStory(storyId);
      fetchCharacters(storyId);
    }
  }, [storyId, fetchStory, fetchCharacters]);

  // ── 创建角色 ──
  const handleCreate = async () => {
    if (!newName.trim()) {
      return;
    }
    setCreating(true);
    try {
      await createCharacter(storyId!, {
        name: newName.trim(),
        character_type: newType,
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
    setNewType('protagonist');
    setNewDesc('');
  };

  // ── 删除角色 ──
  const handleDelete = async (characterId: string, name: string) => {
    if (window.confirm(`确定要删除角色「${name}」吗？此操作不可恢复。`)) {
      try {
        await deleteCharacter(storyId!, characterId);
      } catch {
        console.error('删除失败');
      }
    }
  };

  // ── 批量导入 ──
  const handleImport = async (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    if (!file) return;
    setImporting(true);
    try {
      const result = await importCharacters(storyId!, file);
      console.log(`导入完成：成功 ${result.imported} 个，跳过 ${result.skipped} 个`);
    } catch {
      console.error('导入失败');
    } finally {
      setImporting(false);
      if (fileInputRef.current) fileInputRef.current.value = '';
    }
  };

  // ── 下载角色导入模板 ──
  const handleDownloadTemplate = () => {
    const template = {
      characters: [
        {
          name: "林远",
          character_type: "protagonist",
          description: "一个普通的山村少年，性格坚毅",
          features: {
            "feature_name": "林远",
            "feature_age": 18,
            "feature_gender": "男"
          }
        },
        {
          name: "清虚道人",
          character_type: "npc",
          description: "青云宗长老，修为高深",
          features: {
            "feature_name": "清虚道人",
            "feature_age": 200,
            "feature_gender": "男"
          }
        }
      ]
    };
    const blob = new Blob([JSON.stringify(template, null, 2)], { type: 'application/json' });
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = '角色导入模板.json';
    a.click();
    URL.revokeObjectURL(url);
  };

  return (
    <div 
      className="min-h-screen"
      style={{ backgroundColor: 'var(--color-bg-secondary)' }}
    >
      {/* ── 顶部栏 ── */}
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
              角色管理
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

      {/* ── 主内容区 ── */}
      <div className="max-w-6xl mx-auto px-6 py-6">
        {/* ── 操作栏 ── */}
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
            共 {characters.length} 个角色
          </span>
          <div className="flex items-center gap-2">
            <button
              onClick={handleDownloadTemplate}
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
                  d="M12 10v6m0 0l-3-3m3 3l3-3m2 8H7a2 2 0 01-2-2V5a2 2 0 012-2h5.586a1 1 0 01.707.293l5.414 5.414a1 1 0 01.293.707V19a2 2 0 01-2 2z"
                />
              </svg>
              下载模板
            </button>
            <input
              ref={fileInputRef}
              type="file"
              accept=".json,.csv"
              className="hidden"
              onChange={handleImport}
            />
            <button
              onClick={() => fileInputRef.current?.click()}
              disabled={importing}
              className={`btn btn-ghost btn-sm ${importing ? 'btn-loading' : ''}`}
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
              批量导入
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
              创建角色
            </button>
          </div>
        </div>

        {/* ── 角色卡片列表 ── */}
        {loading ? (
          <div className="flex items-center justify-center py-16">
            <div className="spinner-lg"></div>
          </div>
        ) : characters.length === 0 ? (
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
                background: 'linear-gradient(135deg, rgba(106, 155, 204, 0.1), rgba(106, 155, 204, 0.2))',
                borderRadius: 'var(--radius-2xl)',
                display: 'flex',
                alignItems: 'center',
                justifyContent: 'center'
              }}
            >
              <svg 
                className="w-10 h-10" 
                style={{ color: 'var(--color-secondary)' }}
                fill="none" 
                stroke="currentColor" 
                viewBox="0 0 24 24"
              >
                <path 
                  strokeLinecap="round" 
                  strokeLinejoin="round" 
                  strokeWidth={1.5} 
                  d="M17 20h5v-2a3 3 0 00-5.356-1.857M17 20H7m10 0v-2c0-.656-.126-1.283-.356-1.857M7 20H2v-2a3 3 0 015.356-1.857M7 20v-2c0-.656.126-1.283.356-1.857m0 0a5.002 5.002 0 019.288 0M15 7a3 3 0 11-6 0 3 3 0 016 0zm6 3a2 2 0 11-4 0 2 2 0 014 0zM7 10a2 2 0 11-4 0 2 2 0 014 0z"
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
              创建你的第一个角色
            </h3>
            <p 
              className="empty-state-description"
              style={{ 
                fontSize: 'var(--text-lg)',
                maxWidth: '32rem',
                marginBottom: 'var(--space-8)'
              }}
            >
              为你的故事添加角色，让他们拥有独特的特征和背景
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
              创建角色
            </button>
          </div>
        ) : (
          <div 
            className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4"
            style={{ animation: 'slideUp 0.5s var(--ease-out) 0.1s forwards', opacity: 0 }}
          >
            {characters.map((character, index) => (
              <div
                key={character.id}
                className="card card-interactive"
                style={{ 
                  animationDelay: `${index * 50}ms`,
                  animation: 'slideUp 0.5s var(--ease-out) forwards',
                  opacity: 0
                }}
                onClick={() => navigate(`/stories/${storyId}/characters/${character.id}`)}
              >
                <div className="flex items-start gap-3">
                  {/* 角色头像 */}
                  <div 
                    className="flex-shrink-0 w-12 h-12 rounded-xl flex items-center justify-center"
                    style={{ 
                      backgroundColor: TYPE_BG_MAP[character.character_type] || 'var(--color-gray-100)',
                      color: TYPE_COLOR_MAP[character.character_type] || 'var(--color-gray-500)'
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
                        d="M16 7a4 4 0 11-8 0 4 4 0 018 0zM12 14a7 7 0 00-7 7h14a7 7 0 00-7-7z"
                      />
                    </svg>
                  </div>

                  {/* 角色信息 */}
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
                        {character.name}
                      </h3>
                      <span 
                        className="tag"
                        style={{ 
                          backgroundColor: TYPE_BG_MAP[character.character_type] || 'var(--color-gray-100)',
                          color: TYPE_COLOR_MAP[character.character_type] || 'var(--color-gray-500)',
                          fontSize: 'var(--text-xs)',
                          padding: '0.125rem 0.5rem'
                        }}
                      >
                        {TYPE_LABEL_MAP[character.character_type] || character.character_type}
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
                      {character.description || '暂无描述'}
                    </p>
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
                      navigate(`/stories/${storyId}/characters/${character.id}`);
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
                      handleDelete(character.id, character.name);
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

      {/* ── 创建角色弹窗 ── */}
      {createModalOpen && (
        <div className="modal-overlay" onClick={() => setCreateModalOpen(false)}>
          <div 
            className="modal"
            onClick={(e) => e.stopPropagation()}
            style={{ maxWidth: 'var(--modal-width-md)' }}
          >
            <div className="modal-header">
              <h3 className="modal-title">创建新角色</h3>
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
                <label className="form-label">角色名称 *</label>
                <input
                  type="text"
                  placeholder="请输入角色名称"
                  value={newName}
                  onChange={(e) => setNewName(e.target.value)}
                  onKeyDown={(e) => e.key === 'Enter' && handleCreate()}
                  className="input"
                  autoFocus
                />
              </div>
              <div className="form-group">
                <label className="form-label">角色类型</label>
                <select
                  value={newType}
                  onChange={(e) => setNewType(e.target.value)}
                  className="select"
                >
                  {CHARACTER_TYPE_OPTIONS.map((option) => (
                    <option key={option.value} value={option.value}>
                      {option.label}
                    </option>
                  ))}
                </select>
              </div>
              <div className="form-group">
                <label className="form-label">角色描述</label>
                <textarea
                  placeholder="请输入角色描述（选填）"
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
                {creating ? '创建中...' : '创建角色'}
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
