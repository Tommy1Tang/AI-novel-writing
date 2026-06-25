/**
 * 角色列表页面
 *
 * ═══════════════════════════════════════════════
 * 展示故事中所有角色的列表，支持创建、删除和批量导入角色。
 * 使用卡片网格布局，每个卡片包含角色头像、名称、类型标签和描述预览。
 *
 * ### 功能
 *
 * 1. 角色卡片列表（支持按类型视觉区分：主角 / NPC）
 * 2. 创建新角色（弹窗表单，选择类型）
 * 3. 删除角色（确认对话框）
 * 4. 快速导入（粘贴 JSON 数据）
 * 5. 批量导入（上传文件）
 *
 * ### 数据流
 *
 * 组件挂载 → useEffect → fetchStory(storyId) + fetchCharacters(storyId)
 *     ↓
 * characters[] → 卡片网格渲染
 *     ↓
 * 用户操作 → createCharacter / deleteCharacter / importCharacters
 *     ↓
 * 自动刷新列表（fetchCharacters）
 *
 * ### 条件渲染的三种状态
 *
 * 1. loading === true          → 加载动画
 * 2. characters.length === 0   → 空状态引导
 * 3. 有数据                    → 角色卡片网格
 *
 * 设计特点：
 * - 使用新的设计系统，统一视觉风格
 * - 温暖的橙色主色调，体现人文创作感
 * - 卡片式布局，清晰的信息层次
 * - 微交互动画，提升用户体验
 */

// ── React Hooks ──
import { useEffect, useState } from 'react';
// ── React Router ──
import { useParams, useNavigate } from 'react-router-dom';
// ── Zustand Store ──
// useCharacterStore: 角色列表和 CRUD 操作
import { useCharacterStore } from '../stores/characterStore';
// useStoryStore: 故事信息（用于展示当前故事名称）
import { useStoryStore } from '../stores/storyStore';
// ── 子组件 ──
// ImportDropdown: 导入功能的下拉菜单（快速导入 + 批量导入）
import ImportDropdown from '../components/ImportDropdown';
// ── 导入提示模板 ──
// 用于「快速导入」功能，指导用户如何输入 JSON 格式数据
import { CHARACTER_IMPORT_PROMPT } from '../prompts/importPrompts';

// ── 常量：角色类型选项（用于创建表单的 select） ──
const CHARACTER_TYPE_OPTIONS = [
  { label: '主角', value: 'protagonist' },
  { label: 'NPC', value: 'npc' },
];

// ── 常量：类型 → 颜色映射 ──
// 用于卡片中角色头像的颜色
const TYPE_COLOR_MAP: Record<string, string> = {
  protagonist: 'var(--color-primary)',
  npc: 'var(--color-gray-500)',
};

// ── 常量：类型 → 背景色映射 ──
const TYPE_BG_MAP: Record<string, string> = {
  protagonist: 'var(--color-primary-50)',
  npc: 'var(--color-gray-100)',
};

// ── 常量：类型 → 中文标签映射 ──
const TYPE_LABEL_MAP: Record<string, string> = {
  protagonist: '主角',
  npc: 'NPC',
};

export default function CharacterListPage() {
  // ── URL 路由参数 ──
  // 从 /stories/:storyId/characters 中提取 storyId
  const { storyId } = useParams<{ storyId: string }>();
  const navigate = useNavigate();

  // ── Zustand Store ──
  // useCharacterStore: 角色 CRUD
  //   characters:       角色列表
  //   loading:          数据加载中
  //   fetchCharacters:  从 API 获取角色列表
  //   createCharacter:  创建新角色
  //   deleteCharacter:  删除角色
  //   importCharacters: 批量导入角色（支持 JSON 数据和文件）
  const {
    characters,
    loading,
    fetchCharacters,
    createCharacter,
    deleteCharacter,
    importCharacters,
  } = useCharacterStore();
  // useStoryStore: 获取故事名称用于标题显示
  const { currentStory, fetchStory } = useStoryStore();

  // ── 本地状态 ──
  // createModalOpen: 控制创建弹窗显隐
  // newName:         新建角色名称
  // newType:         新建角色类型（默认主角）
  // newDesc:         新建角色描述（可选）
  // creating:        防止重复提交
  const [createModalOpen, setCreateModalOpen] = useState(false);
  const [newName, setNewName] = useState('');
  const [newType, setNewType] = useState<string>('protagonist');
  const [newDesc, setNewDesc] = useState('');
  const [creating, setCreating] = useState(false);

  // ── useEffect：初始化加载 ──
  // 组件挂载时并行加载故事信息和角色列表
  useEffect(() => {
    if (storyId) {
      fetchStory(storyId);
      fetchCharacters(storyId);
    }
  }, [storyId, fetchStory, fetchCharacters]);

  // ── 创建角色 ──
  // 调用 API 创建后关闭弹窗、重置表单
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

  // ── 重置创建表单 ──
  // 将表单状态恢复为默认值
  const resetForm = () => {
    setNewName('');
    setNewType('protagonist');
    setNewDesc('');
  };

  // ── 删除角色 ──
  // 使用 window.confirm 二次确认，防止误操作
  const handleDelete = async (characterId: string, name: string) => {
    if (window.confirm(`确定要删除角色「${name}」吗？此操作不可恢复。`)) {
      try {
        await deleteCharacter(storyId!, characterId);
      } catch {
        console.error('删除失败');
      }
    }
  };

  // ── 快速导入（粘贴 JSON 数据） ──
  // ImportDropdown 组件调用此回调，传入解析后的数据对象
  const handleQuickImport = async (data: any) => {
    if (!storyId) return;
    const result = await importCharacters(storyId, data);
    console.log(`导入完成：成功 ${result.imported} 个，错误 ${result.errors?.length || 0} 个`);
    fetchCharacters(storyId); // 刷新列表
  };

  // ── 批量导入（上传文件） ──
  // ImportDropdown 组件调用此回调，传入 File 对象
  const handleBatchImport = async (file: File) => {
    if (!storyId) return;
    const result = await importCharacters(storyId, file);
    console.log(`导入完成：成功 ${result.imported} 个，错误 ${result.errors?.length || 0} 个`);
    fetchCharacters(storyId); // 刷新列表
  };

  // ═════════════════════════════════════════════════════════
  // 渲染（JSX）
  // 整体结构：
  // ┌──────────────────────────────────────────────┐
  // │  顶部导航栏（返回 + 角色管理标题 + 故事名称）   │
  // ├──────────────────────────────────────────────┤
  // │  主内容区                                     │
  // │  ├── 操作栏（总数统计 + 导入下拉 + 创建按钮）   │
  // │  ├── 加载中 → 居中 spinner                    │
  // │  ├── 空状态 → 引导创建第一个角色                │
  // │  └── 角色卡片网格（头像 + 名称 + 描述 + 操作）  │
  // ├──────────────────────────────────────────────┤
  // │  创建角色弹窗                                  │
  // └──────────────────────────────────────────────┘
  // ═════════════════════════════════════════════════════════
  return (
    <div 
      className="min-h-screen"
      style={{ backgroundColor: 'var(--color-bg-secondary)' }}
    >
      {/* ── 顶部导航栏 ──
           左：返回按钮（跳转回故事详情页）
           中：角色管理标题 + 当前故事名称 */}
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
        {/* ── 操作栏 ──
             左：角色总数统计
             右：导入下拉菜单 + 创建角色按钮 */}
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
            {/* ImportDropdown：支持快速粘贴导入和文件批量导入 */}
            <ImportDropdown
              entityName="角色"
              onQuickImport={handleQuickImport}
              onBatchImport={handleBatchImport}
              promptTemplate={CHARACTER_IMPORT_PROMPT}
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
              创建角色
            </button>
          </div>
        </div>

        {/* ── 三种条件渲染状态 ── */}

        {/* 状态 1：加载中 */}
        {loading ? (
          <div className="flex items-center justify-center py-16">
            <div className="spinner-lg"></div>
          </div>
        ) : characters.length === 0 ? (
          /* 状态 2：空状态（首次使用引导） */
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
          /* 状态 3：角色卡片网格
             每个卡片包含：头像、名称、类型标签、描述（最多 2 行）、操作按钮
             卡片可点击进入详情页，按钮使用 e.stopPropagation() 防冒泡 */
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
                  {/* ── 角色头像（圆形图标区，颜色按角色类型区分） ── */}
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

                  {/* ── 角色信息（名称 + 类型标签 + 描述） ── */}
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
                      {/* 角色类型标签（主角高亮 / NPC 灰色） */}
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
                    {/* 描述文字最多显示 2 行，超长截断加省略号 */}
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

                {/* ── 操作按钮（查看详情 / 删除） ── */}
                <div 
                  className="flex items-center justify-end gap-2 mt-4"
                  style={{ 
                    paddingTop: 'var(--space-3)',
                    borderTop: '1px solid var(--color-border)'
                  }}
                >
                  <button
                    onClick={(e) => {
                      e.stopPropagation(); // 阻止冒泡触发卡片点击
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
                      e.stopPropagation(); // 阻止冒泡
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

      {/* ── 创建角色弹窗 ──
           点击遮罩关闭弹窗，弹窗内容点击阻止冒泡。
           表单包含：名称（必填）、类型（select）、描述（选填）
           支持 Enter 键快速提交 */}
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
