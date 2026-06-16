/**
 * 物品详情页面
 *
 * 展示单个物品的完整信息，包含基本信息和特征值。
 * 支持编辑物品名称、类型、描述，以及自定义特征值（EAV 模式）。
 * 支持更换物品持有者（角色/场景）。
 * 标签页包含：特征编辑、持有者管理。
 *
 * 设计特点：
 * - 使用新的设计系统，统一视觉风格
 * - 温暖的橙色主色调，体现人文创作感
 * - 清晰的信息层次，易于阅读和编辑
 * - 微交互动画，提升用户体验
 */

import { useEffect, useState } from 'react';
import { useParams, useNavigate } from 'react-router-dom';
import { useItemStore } from '../stores/itemStore';
import { useCharacterStore } from '../stores/characterStore';
import type { ItemFeature } from '../api/itemApi';

const TYPE_LABEL_MAP: Record<string, string> = {
  weapon: '武器',
  armor: '防具',
  consumable: '道具',
  quest: '任务物品',
  material: '材料',
  other: '其他',
};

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

const ITEM_TYPE_OPTIONS = [
  { label: '武器', value: 'weapon' },
  { label: '防具', value: 'armor' },
  { label: '道具', value: 'consumable' },
  { label: '任务物品', value: 'quest' },
  { label: '材料', value: 'material' },
  { label: '其他', value: 'other' },
];

const HOLDER_TYPE_LABEL: Record<string, string> = {
  character: '角色',
  location: '场景',
};

export default function ItemDetailPage() {
  const { storyId, itemId } = useParams<{ storyId: string; itemId: string }>();
  const navigate = useNavigate();

  const {
    currentItem,
    features,
    loading,
    featuresLoading,
    fetchStoryName,
    fetchCurrentItem,
    fetchFeatures,
    updateItem,
    updateFeatures,
    updateHolder,
    clearCurrent,
  } = useItemStore();

  const { characters, fetchCharacters } = useCharacterStore();

  // 特征编辑状态
  const [editingFeatures, setEditingFeatures] = useState<Record<string, unknown>>({});
  const [isEditingFeatures, setIsEditingFeatures] = useState(false);
  const [saving, setSaving] = useState(false);

  // 基本信息编辑
  const [editingInfo, setEditingInfo] = useState(false);
  const [editName, setEditName] = useState('');
  const [editType, setEditType] = useState<string>('other');
  const [editDesc, setEditDesc] = useState('');

  // 持有者编辑
  const [editingHolder, setEditingHolder] = useState(false);
  const [holderType, setHolderType] = useState<string | null>(null);
  const [holderId, setHolderId] = useState<string | null>(null);

  // 当前激活的标签页
  const [activeTab, setActiveTab] = useState('features');

  useEffect(() => {
    if (storyId && itemId) {
      fetchStoryName(storyId);
      fetchCurrentItem(storyId, itemId);
      fetchFeatures(storyId, itemId);
      fetchCharacters(storyId);
    }
    return () => clearCurrent();
  }, [storyId, itemId, fetchStoryName, fetchCurrentItem, fetchFeatures, fetchCharacters, clearCurrent]);

  // 特征按路径前缀分组
  const groupedFeatures: Record<string, ItemFeature[]> = {};
  features.forEach((f) => {
    const parts = f.feature_path.split('/');
    const group = parts.length > 1 ? parts[0] : '通用属性';
    if (!groupedFeatures[group]) groupedFeatures[group] = [];
    groupedFeatures[group].push(f);
  });

  // 开始编辑特征
  const startEditFeatures = () => {
    const map: Record<string, unknown> = {};
    features.forEach((f) => {
      map[f.feature_path] = f.feature_value ?? '';
    });
    setEditingFeatures(map);
    setIsEditingFeatures(true);
  };

  // 保存特征
  const handleSaveFeatures = async () => {
    if (!storyId || !itemId) return;
    setSaving(true);
    try {
      const items = Object.entries(editingFeatures).map(([feature_path, feature_value]) => ({
        feature_path,
        feature_value: feature_value || null,
      }));
      await updateFeatures(storyId, itemId, items);
      setIsEditingFeatures(false);
    } catch {
      console.error('保存失败');
    } finally {
      setSaving(false);
    }
  };

  // 开始编辑基本信息
  const startEditInfo = () => {
    if (!currentItem) return;
    setEditName(currentItem.name);
    setEditType(currentItem.type || 'other');
    setEditDesc(currentItem.description || '');
    setEditingInfo(true);
  };

  // 保存基本信息
  const handleSaveInfo = async () => {
    if (!storyId || !itemId) return;
    if (!editName.trim()) {
      return;
    }
    setSaving(true);
    try {
      await updateItem(storyId, itemId, {
        name: editName.trim(),
        type: editType,
        description: editDesc.trim() || null,
      });
      setEditingInfo(false);
    } catch {
      console.error('更新失败');
    } finally {
      setSaving(false);
    }
  };

  // 开始编辑持有者
  const startEditHolder = () => {
    if (!currentItem) return;
    setHolderType(currentItem.holder_type || null);
    setHolderId(currentItem.holder_id || null);
    setEditingHolder(true);
  };

  // 保存持有者
  const handleSaveHolder = async () => {
    if (!storyId || !itemId) return;
    setSaving(true);
    try {
      await updateHolder(storyId, itemId, {
        holder_id: holderId || null,
        holder_type: holderType || null,
      });
      setEditingHolder(false);
    } catch {
      console.error('更新失败');
    } finally {
      setSaving(false);
    }
  };

  if (loading || !currentItem) {
    return (
      <div 
        className="min-h-screen flex items-center justify-center"
        style={{ backgroundColor: 'var(--color-bg-secondary)' }}
      >
        <div className="spinner-lg"></div>
      </div>
    );
  }

  const typeInfo = {
    label: TYPE_LABEL_MAP[currentItem.type || 'other'] || '其他',
    color: TYPE_COLOR_MAP[currentItem.type || 'other'] || 'var(--color-gray-500)',
    bgColor: TYPE_BG_MAP[currentItem.type || 'other'] || 'var(--color-gray-100)',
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
            onClick={() => navigate(`/stories/${storyId}/items`)}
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
            <div className="flex items-center gap-3">
              <div 
                className="w-10 h-10 rounded-xl flex items-center justify-center"
                style={{ 
                  backgroundColor: typeInfo.bgColor,
                  color: typeInfo.color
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
                    d="M5 3v4M3 5h4M6 17v4m-2-2h4m5-16l2.286 6.857L21 12l-5.714 2.143L13 21l-2.286-6.857L5 12l5.714-2.143L13 3z"
                  />
                </svg>
              </div>
              <div>
                <h1 
                  style={{ 
                    fontFamily: 'var(--font-heading)',
                    fontSize: 'var(--text-xl)',
                    fontWeight: 'var(--font-bold)',
                    color: 'var(--color-gray-800)',
                    margin: 0
                  }}
                >
                  {currentItem.name}
                </h1>
                <div className="flex items-center gap-2 mt-1">
                  <span 
                    className="tag"
                    style={{ 
                      backgroundColor: typeInfo.bgColor,
                      color: typeInfo.color,
                      fontSize: 'var(--text-xs)'
                    }}
                  >
                    {typeInfo.label}
                  </span>
                  <span 
                    style={{ 
                      fontSize: 'var(--text-sm)',
                      color: 'var(--color-text-tertiary)'
                    }}
                  >
                    物品详情
                  </span>
                </div>
              </div>
            </div>
          </div>
        </div>
      </header>

      {/* 主内容区 */}
      <div className="max-w-6xl mx-auto px-6 py-6">
        <div 
          className="space-y-6"
          style={{ animation: 'slideUp 0.5s var(--ease-out)' }}
        >
          {/* 基本信息卡片 */}
          <div className="card">
            <div 
              className="flex items-center justify-between mb-4"
              style={{ 
                paddingBottom: 'var(--space-4)',
                borderBottom: '1px solid var(--color-border)'
              }}
            >
              <div className="flex items-center gap-2">
                <svg 
                  className="w-5 h-5" 
                  style={{ color: 'var(--color-accent)' }}
                  fill="none" 
                  stroke="currentColor" 
                  viewBox="0 0 24 24"
                >
                  <path 
                    strokeLinecap="round" 
                    strokeLinejoin="round" 
                    strokeWidth={2} 
                    d="M13 16h-1v-4h-1m1-4h.01M21 12a9 9 0 11-18 0 9 9 0 0118 0z"
                  />
                </svg>
                <h3 
                  style={{ 
                    fontFamily: 'var(--font-heading)',
                    fontSize: 'var(--text-lg)',
                    fontWeight: 'var(--font-semibold)',
                    color: 'var(--color-gray-800)',
                    margin: 0
                  }}
                >
                  基本信息
                </h3>
              </div>
              {editingInfo ? (
                <div className="flex items-center gap-2">
                  <button
                    onClick={() => setEditingInfo(false)}
                    className="btn btn-ghost btn-sm"
                  >
                    取消
                  </button>
                  <button
                    onClick={handleSaveInfo}
                    disabled={saving}
                    className={`btn btn-primary btn-sm ${saving ? 'btn-loading' : ''}`}
                    style={{ display: 'flex', alignItems: 'center', gap: 'var(--space-1)' }}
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
                        d="M5 13l4 4L19 7"
                      />
                    </svg>
                    保存
                  </button>
                </div>
              ) : (
                <button
                  onClick={startEditInfo}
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
              )}
            </div>
            <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
              <div>
                <label 
                  style={{ 
                    fontSize: 'var(--text-sm)',
                    color: 'var(--color-text-tertiary)',
                    display: 'block',
                    marginBottom: 'var(--space-1)'
                  }}
                >
                  物品名称
                </label>
                {editingInfo ? (
                  <input
                    type="text"
                    value={editName}
                    onChange={(e) => setEditName(e.target.value)}
                    className="input"
                  />
                ) : (
                  <p 
                    style={{ 
                      fontFamily: 'var(--font-heading)',
                      fontWeight: 'var(--font-medium)',
                      color: 'var(--color-gray-800)',
                      margin: 0
                    }}
                  >
                    {currentItem.name}
                  </p>
                )}
              </div>
              <div>
                <label 
                  style={{ 
                    fontSize: 'var(--text-sm)',
                    color: 'var(--color-text-tertiary)',
                    display: 'block',
                    marginBottom: 'var(--space-1)'
                  }}
                >
                  物品类型
                </label>
                {editingInfo ? (
                  <select
                    value={editType}
                    onChange={(e) => setEditType(e.target.value)}
                    className="select"
                  >
                    {ITEM_TYPE_OPTIONS.map((option) => (
                      <option key={option.value} value={option.value}>
                        {option.label}
                      </option>
                    ))}
                  </select>
                ) : (
                  <span 
                    className="tag"
                    style={{ 
                      backgroundColor: typeInfo.bgColor,
                      color: typeInfo.color
                    }}
                  >
                    {typeInfo.label}
                  </span>
                )}
              </div>
              <div className="md:col-span-2">
                <label 
                  style={{ 
                    fontSize: 'var(--text-sm)',
                    color: 'var(--color-text-tertiary)',
                    display: 'block',
                    marginBottom: 'var(--space-1)'
                  }}
                >
                  物品描述
                </label>
                {editingInfo ? (
                  <textarea
                    value={editDesc}
                    onChange={(e) => setEditDesc(e.target.value)}
                    rows={3}
                    className="textarea"
                  />
                ) : (
                  <p 
                    style={{ 
                      color: currentItem.description ? 'var(--color-gray-800)' : 'var(--color-text-tertiary)',
                      margin: 0,
                      lineHeight: 'var(--leading-relaxed)'
                    }}
                  >
                    {currentItem.description || '暂无描述'}
                  </p>
                )}
              </div>
              <div>
                <label 
                  style={{ 
                    fontSize: 'var(--text-sm)',
                    color: 'var(--color-text-tertiary)',
                    display: 'block',
                    marginBottom: 'var(--space-1)'
                  }}
                >
                  创建时间
                </label>
                <p 
                  style={{ 
                    fontSize: 'var(--text-sm)',
                    color: 'var(--color-text-secondary)',
                    margin: 0
                  }}
                >
                  {currentItem.created_at
                    ? new Date(currentItem.created_at).toLocaleString('zh-CN')
                    : '-'}
                </p>
              </div>
              <div>
                <label 
                  style={{ 
                    fontSize: 'var(--text-sm)',
                    color: 'var(--color-text-tertiary)',
                    display: 'block',
                    marginBottom: 'var(--space-1)'
                  }}
                >
                  更新时间
                </label>
                <p 
                  style={{ 
                    fontSize: 'var(--text-sm)',
                    color: 'var(--color-text-secondary)',
                    margin: 0
                  }}
                >
                  {currentItem.updated_at
                    ? new Date(currentItem.updated_at).toLocaleString('zh-CN')
                    : '-'}
                </p>
              </div>
            </div>
          </div>

          {/* 标签页导航 */}
          <div className="flex gap-2">
            {[
              { key: 'features', label: '特征', icon: 'M4 5a1 1 0 011-1h14a1 1 0 011 1v2a1 1 0 01-1 1H5a1 1 0 01-1-1V5zM4 13a1 1 0 011-1h6a1 1 0 011 1v6a1 1 0 01-1 1H5a1 1 0 01-1-1v-6zM16 13a1 1 0 011-1h2a1 1 0 011 1v6a1 1 0 01-1 1h-2a1 1 0 01-1-1v-6z' },
              { key: 'holder', label: '持有者', icon: 'M16 7a4 4 0 11-8 0 4 4 0 018 0zM12 14a7 7 0 00-7 7h14a7 7 0 00-7-7z' },
            ].map((tab) => (
              <button
                key={tab.key}
                onClick={() => setActiveTab(tab.key)}
                className="btn btn-md"
                style={{ 
                  display: 'flex',
                  alignItems: 'center',
                  gap: 'var(--space-2)',
                  backgroundColor: activeTab === tab.key ? 'var(--color-primary)' : 'var(--color-bg)',
                  color: activeTab === tab.key ? 'white' : 'var(--color-text)',
                  border: `1px solid ${activeTab === tab.key ? 'var(--color-primary)' : 'var(--color-border)'}`,
                  boxShadow: activeTab === tab.key ? 'var(--shadow-primary)' : 'none',
                  transition: 'var(--transition-normal)'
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
                    d={tab.icon}
                  />
                </svg>
                {tab.label}
              </button>
            ))}
          </div>

          {/* 特征面板 */}
          {activeTab === 'features' && (
            <div className="card">
              <div 
                className="flex items-center justify-between mb-4"
                style={{ 
                  paddingBottom: 'var(--space-4)',
                  borderBottom: '1px solid var(--color-border)'
                }}
              >
                <div className="flex items-center gap-2">
                  <svg 
                    className="w-5 h-5" 
                    style={{ color: 'var(--color-accent)' }}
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
                  <h3 
                    style={{ 
                      fontFamily: 'var(--font-heading)',
                      fontSize: 'var(--text-lg)',
                      fontWeight: 'var(--font-semibold)',
                      color: 'var(--color-gray-800)',
                      margin: 0
                    }}
                  >
                    物品特征
                  </h3>
                </div>
                {isEditingFeatures ? (
                  <div className="flex items-center gap-2">
                    <button
                      onClick={() => setIsEditingFeatures(false)}
                      className="btn btn-ghost btn-sm"
                    >
                      取消
                    </button>
                    <button
                      onClick={handleSaveFeatures}
                      disabled={saving}
                      className={`btn btn-primary btn-sm ${saving ? 'btn-loading' : ''}`}
                      style={{ display: 'flex', alignItems: 'center', gap: 'var(--space-1)' }}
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
                          d="M5 13l4 4L19 7"
                        />
                      </svg>
                      保存
                    </button>
                  </div>
                ) : (
                  <button
                    onClick={startEditFeatures}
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
                )}
              </div>

              {featuresLoading ? (
                <div className="flex items-center justify-center py-8">
                  <div className="spinner"></div>
                </div>
              ) : features.length === 0 && !isEditingFeatures ? (
                <div 
                  className="empty-state"
                  style={{ padding: 'var(--space-8) var(--space-4)' }}
                >
                  <svg 
                    className="w-12 h-12 mb-4" 
                    style={{ color: 'var(--color-text-tertiary)' }}
                    fill="none" 
                    stroke="currentColor" 
                    viewBox="0 0 24 24"
                  >
                    <path 
                      strokeLinecap="round" 
                      strokeLinejoin="round" 
                      strokeWidth={1.5} 
                      d="M4 5a1 1 0 011-1h14a1 1 0 011 1v2a1 1 0 01-1 1H5a1 1 0 01-1-1V5zM4 13a1 1 0 011-1h6a1 1 0 011 1v6a1 1 0 01-1 1H5a1 1 0 01-1-1v-6zM16 13a1 1 0 011-1h2a1 1 0 011 1v6a1 1 0 01-1 1h-2a1 1 0 01-1-1v-6z"
                    />
                  </svg>
                  <p 
                    style={{ 
                      color: 'var(--color-text-secondary)',
                      margin: '0 0 var(--space-4)'
                    }}
                  >
                    暂无特征数据
                  </p>
                  <button
                    onClick={startEditFeatures}
                    className="btn btn-primary btn-sm"
                  >
                    添加特征
                  </button>
                </div>
              ) : (
                <div className="space-y-6">
                  {Object.entries(groupedFeatures).map(([groupName, groupFeatures]) => (
                    <div key={groupName}>
                      <h4 
                        style={{ 
                          fontSize: 'var(--text-sm)',
                          fontWeight: 'var(--font-semibold)',
                          color: 'var(--color-text-tertiary)',
                          textTransform: 'uppercase',
                          letterSpacing: 'var(--tracking-wider)',
                          margin: '0 0 var(--space-3)'
                        }}
                      >
                        {groupName}
                      </h4>
                      <div className="space-y-3">
                        {groupFeatures.map((feature) => (
                          <div 
                            key={feature.id || feature.feature_path}
                            className="flex items-start gap-3 py-2 px-3 rounded-lg hover:bg-gray-50 transition-colors"
                          >
                            <span 
                              style={{ 
                                flexShrink: 0,
                                width: '7rem',
                                fontSize: 'var(--text-sm)',
                                color: 'var(--color-text-secondary)',
                                paddingTop: 'var(--space-1)'
                              }}
                            >
                              {feature.feature_path.split('/').pop()}
                            </span>
                            <div style={{ flex: 1 }}>
                              {isEditingFeatures ? (
                                <input
                                  type="text"
                                  value={String(editingFeatures[feature.feature_path] ?? '')}
                                  onChange={(e) =>
                                    setEditingFeatures((prev) => ({
                                      ...prev,
                                      [feature.feature_path]: e.target.value,
                                    }))
                                  }
                                  placeholder="输入特征值"
                                  className="input"
                                  style={{ fontSize: 'var(--text-sm)' }}
                                />
                              ) : (
                                <span 
                                  style={{ 
                                    fontSize: 'var(--text-sm)',
                                    color: feature.feature_value != null ? 'var(--color-gray-800)' : 'var(--color-text-tertiary)'
                                  }}
                                >
                                  {feature.feature_value != null ? (
                                    typeof feature.feature_value === 'object'
                                      ? JSON.stringify(feature.feature_value)
                                      : String(feature.feature_value)
                                  ) : (
                                    <em>未设置</em>
                                  )}
                                </span>
                              )}
                            </div>
                          </div>
                        ))}
                      </div>
                    </div>
                  ))}
                </div>
              )}
            </div>
          )}

          {/* 持有者面板 */}
          {activeTab === 'holder' && (
            <div className="card">
              <div 
                className="flex items-center justify-between mb-4"
                style={{ 
                  paddingBottom: 'var(--space-4)',
                  borderBottom: '1px solid var(--color-border)'
                }}
              >
                <div className="flex items-center gap-2">
                  <svg 
                    className="w-5 h-5" 
                    style={{ color: 'var(--color-secondary)' }}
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
                  <h3 
                    style={{ 
                      fontFamily: 'var(--font-heading)',
                      fontSize: 'var(--text-lg)',
                      fontWeight: 'var(--font-semibold)',
                      color: 'var(--color-gray-800)',
                      margin: 0
                    }}
                  >
                    物品持有者
                  </h3>
                </div>
                {editingHolder ? (
                  <div className="flex items-center gap-2">
                    <button
                      onClick={() => setEditingHolder(false)}
                      className="btn btn-ghost btn-sm"
                    >
                      取消
                    </button>
                    <button
                      onClick={handleSaveHolder}
                      disabled={saving}
                      className={`btn btn-primary btn-sm ${saving ? 'btn-loading' : ''}`}
                      style={{ display: 'flex', alignItems: 'center', gap: 'var(--space-1)' }}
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
                          d="M5 13l4 4L19 7"
                        />
                      </svg>
                      保存
                    </button>
                  </div>
                ) : (
                  <button
                    onClick={startEditHolder}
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
                    修改持有者
                  </button>
                )}
              </div>

              {editingHolder ? (
                <div className="space-y-4">
                  <div className="form-group">
                    <label className="form-label">持有者类型</label>
                    <select
                      value={holderType || ''}
                      onChange={(e) => {
                        setHolderType(e.target.value || null);
                        setHolderId(null);
                      }}
                      className="select"
                    >
                      <option value="">无</option>
                      <option value="character">角色</option>
                      <option value="location">场景</option>
                    </select>
                  </div>
                  {holderType === 'character' && (
                    <div className="form-group">
                      <label className="form-label">选择角色</label>
                      <select
                        value={holderId || ''}
                        onChange={(e) => setHolderId(e.target.value || null)}
                        className="select"
                      >
                        <option value="">请选择角色</option>
                        {characters.map((c) => (
                          <option key={c.id} value={c.id}>
                            {c.name}
                          </option>
                        ))}
                      </select>
                    </div>
                  )}
                  {holderType === 'location' && (
                    <div className="form-group">
                      <label className="form-label">场景 ID</label>
                      <input
                        type="text"
                        placeholder="请输入场景 ID"
                        value={holderId || ''}
                        onChange={(e) => setHolderId(e.target.value || null)}
                        className="input"
                      />
                    </div>
                  )}
                </div>
              ) : (
                <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                  <div>
                    <label 
                      style={{ 
                        fontSize: 'var(--text-sm)',
                        color: 'var(--color-text-tertiary)',
                        display: 'block',
                        marginBottom: 'var(--space-1)'
                      }}
                    >
                      持有者类型
                    </label>
                    {currentItem.holder_type ? (
                      <span 
                        className="tag"
                        style={{ 
                          backgroundColor: 'var(--color-secondary)',
                          color: 'white'
                        }}
                      >
                        {HOLDER_TYPE_LABEL[currentItem.holder_type] || currentItem.holder_type}
                      </span>
                    ) : (
                      <span 
                        style={{ 
                          color: 'var(--color-text-tertiary)',
                          fontStyle: 'italic'
                        }}
                      >
                        无
                      </span>
                    )}
                  </div>
                  <div>
                    <label 
                      style={{ 
                        fontSize: 'var(--text-sm)',
                        color: 'var(--color-text-tertiary)',
                        display: 'block',
                        marginBottom: 'var(--space-1)'
                      }}
                    >
                      持有者 ID
                    </label>
                    <p 
                      style={{ 
                        color: currentItem.holder_id ? 'var(--color-gray-800)' : 'var(--color-text-tertiary)',
                        margin: 0,
                        fontFamily: currentItem.holder_id ? 'var(--font-mono)' : 'inherit',
                        fontSize: currentItem.holder_id ? 'var(--text-sm)' : 'inherit'
                      }}
                    >
                      {currentItem.holder_id || '无'}
                    </p>
                  </div>
                </div>
              )}
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
