/**
 * 特征管理页面
 *
 * 管理故事下的特征定义和特征组关系。
 * 支持：
 * - 创建/编辑/删除特征组（支持嵌套）
 * - 创建/编辑/删除特征
 * - 将特征绑定到特征组（支持一对多）
 * - 按类型筛选（角色/场景/物品）
 *
 * 设计特点：
 * - 使用新的设计系统，统一视觉风格
 * - 温暖的橙色主色调，体现人文创作感
 * - 左右布局，清晰的信息层次
 * - 微交互动画，提升用户体验
 */

import { useEffect, useState, useRef } from 'react';
import { useParams, useNavigate } from 'react-router-dom';
import { useFeatureStore } from '../stores/featureStore';
import { useStoryStore } from '../stores/storyStore';
import type { FeatureDefinition, FeatureGroupTree, FeatureGroupFeatureBinding } from '../api/featureApi';

const APPLIES_TO_OPTIONS = [
  { label: '角色', value: 'character' },
  { label: '场景', value: 'location' },
  { label: '物品', value: 'item' },
];

const DATA_TYPE_OPTIONS = [
  { label: '文本', value: 'text' },
  { label: '数字', value: 'number' },
  { label: '布尔值', value: 'boolean' },
  { label: '枚举', value: 'enum' },
  { label: '列表', value: 'list' },
];

const APPLIES_TO_COLOR_MAP: Record<string, string> = {
  character: 'var(--color-secondary)',
  location: 'var(--color-tertiary)',
  item: 'var(--color-accent)',
};

const APPLIES_TO_BG_MAP: Record<string, string> = {
  character: 'rgba(106, 155, 204, 0.1)',
  location: 'rgba(120, 140, 93, 0.1)',
  item: 'rgba(176, 122, 172, 0.1)',
};

const APPLIES_TO_LABEL_MAP: Record<string, string> = {
  character: '角色',
  location: '场景',
  item: '物品',
};

export default function FeatureManagePage() {
  const { storyId } = useParams<{ storyId: string }>();
  const navigate = useNavigate();

  const {
    definitions,
    definitionsLoading,
    groupTree,
    groupTreeLoading,
    currentGroupFeatures,
    currentGroupFeaturesLoading,
    fetchDefinitions,
    fetchGroupTree,
    fetchGroupFeatures,
    createDefinition,
    updateDefinition,
    deleteDefinition,
    importDefinitions,
    bindFeature,
    unbindFeature,
    updateGroupFeatures,
    clearCurrent,
  } = useFeatureStore();
  const { currentStory, fetchStory } = useStoryStore();

  // 筛选状态
  const [filterType, setFilterType] = useState<string>('character');

  // 选中状态
  const [selectedGroupId, setSelectedGroupId] = useState<string | null>(null);
  const [selectedFeatureId, setSelectedFeatureId] = useState<string | null>(null);

  // 创建特征组弹窗
  const [showCreateGroup, setShowCreateGroup] = useState(false);
  const [newGroup, setNewGroup] = useState({
    name: '',
    description: '',
    applies_to: ['character'] as string[],
    parent_id: null as string | null,
  });

  // 创建特征弹窗
  const [showCreateFeature, setShowCreateFeature] = useState(false);
  const [newFeature, setNewFeature] = useState({
    name: '',
    description: '',
    data_type: 'text',
  });

  // 绑定特征弹窗
  const [showBindFeature, setShowBindFeature] = useState(false);
  const [transferTargetKeys, setTransferTargetKeys] = useState<string[]>([]);

  // 编辑弹窗
  const [editingItem, setEditingItem] = useState<FeatureDefinition | null>(null);

  // 批量导入状态
  const [importing, setImporting] = useState(false);
  const fileInputRef = useRef<HTMLInputElement>(null);
  const [editName, setEditName] = useState('');
  const [editDescription, setEditDescription] = useState('');

  useEffect(() => {
    if (storyId) {
      fetchStory(storyId);
      fetchGroupTree(storyId, filterType);
      fetchDefinitions(storyId, 'feature');
    }
    return () => clearCurrent();
  }, [storyId, filterType, fetchStory, fetchGroupTree, fetchDefinitions, clearCurrent]);

  useEffect(() => {
    if (storyId && selectedGroupId) {
      fetchGroupFeatures(storyId, selectedGroupId);
    }
  }, [storyId, selectedGroupId, fetchGroupFeatures]);

  // 创建特征组
  const handleCreateGroup = async () => {
    if (!storyId) return;
    if (!newGroup.name.trim()) {
      return;
    }
    try {
      await createDefinition(storyId, {
        name: newGroup.name.trim(),
        definition_type: 'group',
        parent_id: newGroup.parent_id,
        description: newGroup.description.trim() || undefined,
        applies_to: newGroup.applies_to,
      });
      setShowCreateGroup(false);
      setNewGroup({ name: '', description: '', applies_to: [filterType], parent_id: null });
      fetchGroupTree(storyId, filterType);
    } catch {
      console.error('创建特征组失败');
    }
  };

  // 创建特征
  const handleCreateFeature = async () => {
    if (!storyId) return;
    if (!newFeature.name.trim()) {
      return;
    }
    try {
      await createDefinition(storyId, {
        name: newFeature.name.trim(),
        definition_type: 'feature',
        description: newFeature.description.trim() || undefined,
        data_type: newFeature.data_type,
      });
      setShowCreateFeature(false);
      setNewFeature({ name: '', description: '', data_type: 'text' });
      fetchDefinitions(storyId, 'feature');
    } catch {
      console.error('创建特征失败');
    }
  };

  // 绑定特征到组
  const handleBindFeature = async () => {
    if (!storyId || !selectedGroupId) return;
    try {
      await updateGroupFeatures(storyId, selectedGroupId, transferTargetKeys);
      setShowBindFeature(false);
      setTransferTargetKeys([]);
    } catch {
      console.error('绑定特征失败');
    }
  };

  // 解绑特征
  const handleUnbindFeature = async (featureId: string) => {
    if (!storyId || !selectedGroupId) return;
    if (window.confirm('确定解绑此特征吗？')) {
      try {
        await unbindFeature(storyId, selectedGroupId, featureId);
      } catch {
        console.error('解绑特征失败');
      }
    }
  };

  // 删除特征定义
  const handleDeleteDefinition = async (featureId: string, name: string) => {
    if (!storyId) return;
    if (window.confirm(`确定删除特征「${name}」吗？`)) {
      try {
        await deleteDefinition(storyId, featureId);
        if (selectedGroupId === featureId) {
          setSelectedGroupId(null);
        }
      } catch {
        console.error('删除特征失败');
      }
    }
  };

  // 批量导入
  const handleImport = async (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    if (!file || !storyId) return;
    setImporting(true);
    try {
      const result = await importDefinitions(storyId, file);
      console.log(`导入完成：成功 ${result.imported} 个，跳过 ${result.skipped} 个`);
    } catch {
      console.error('导入失败');
    } finally {
      setImporting(false);
      if (fileInputRef.current) fileInputRef.current.value = '';
    }
  };

  // 下载特征导入模板
  const handleDownloadFeatureTemplate = () => {
    const template = {
      feature_definitions: [
        {
          id: "group_basic",
          name: "基础信息",
          definition_type: "group",
          parent_id: null,
          description: "角色基础信息",
          applies_to: ["character"],
          data_type: null,
          config: null,
          sort_order: 0
        },
        {
          id: "feature_name",
          name: "姓名",
          definition_type: "feature",
          parent_id: null,
          description: "角色姓名",
          applies_to: [],
          data_type: "text",
          config: null,
          sort_order: 0
        },
        {
          id: "feature_age",
          name: "年龄",
          definition_type: "feature",
          parent_id: null,
          description: "角色年龄",
          applies_to: [],
          data_type: "number",
          config: null,
          sort_order: 1
        }
      ]
    };
    const blob = new Blob([JSON.stringify(template, null, 2)], { type: 'application/json' });
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = '特征导入模板.json';
    a.click();
    URL.revokeObjectURL(url);
  };

  // 开始编辑
  const startEdit = (item: FeatureDefinition) => {
    setEditingItem(item);
    setEditName(item.name);
    setEditDescription(item.description || '');
  };

  // 保存编辑
  const handleSaveEdit = async () => {
    if (!storyId || !editingItem) return;
    if (!editName.trim()) {
      return;
    }
    try {
      await updateDefinition(storyId, editingItem.id, {
        name: editName.trim(),
        description: editDescription.trim() || null,
      });
      setEditingItem(null);
      fetchGroupTree(storyId, filterType);
      fetchDefinitions(storyId, 'feature');
    } catch {
      console.error('更新失败');
    }
  };

  // 转换树形数据为树形组件格式
  const renderTreeNodes = (groups: FeatureGroupTree[]): React.ReactNode[] => {
    return groups.map((group) => (
      <div key={group.id} style={{ marginBottom: 'var(--space-2)' }}>
        <div 
          className="flex items-center gap-2 py-2 px-3 rounded-lg cursor-pointer transition-colors"
          style={{ 
            backgroundColor: selectedGroupId === group.id ? 'var(--color-primary-50)' : 'transparent',
            color: selectedGroupId === group.id ? 'var(--color-primary)' : 'var(--color-gray-800)'
          }}
          onClick={() => setSelectedGroupId(group.id)}
        >
          <svg 
            className="w-4 h-4" 
            style={{ color: 'var(--color-warning)' }}
            fill="none" 
            stroke="currentColor" 
            viewBox="0 0 24 24"
          >
            <path 
              strokeLinecap="round" 
              strokeLinejoin="round" 
              strokeWidth={2} 
              d="M3 7v10a2 2 0 002 2h14a2 2 0 002-2V9a2 2 0 00-2-2h-6l-2-2H5a2 2 0 00-2 2z"
            />
          </svg>
          <span style={{ flex: 1 }}>{group.name}</span>
          <span 
            className="tag"
            style={{ 
              backgroundColor: APPLIES_TO_BG_MAP[group.applies_to[0]] || 'var(--color-gray-100)',
              color: APPLIES_TO_COLOR_MAP[group.applies_to[0]] || 'var(--color-gray-500)',
              fontSize: 'var(--text-xs)'
            }}
          >
            {APPLIES_TO_LABEL_MAP[group.applies_to[0]] || group.applies_to[0]}
          </span>
        </div>
        {group.children && group.children.length > 0 && (
          <div style={{ paddingLeft: 'var(--space-6)' }}>
            {renderTreeNodes(group.children)}
          </div>
        )}
      </div>
    ));
  };

  // 过滤可绑定的特征（排除已绑定的）
  const availableFeatures = definitions.filter(
    (f) => !currentGroupFeatures.some((gf) => gf.feature_id === f.id)
  );

  // 获取选中特征组的信息
  const selectedGroup = definitions.find((d) => d.id === selectedGroupId);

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
        <div className="max-w-7xl mx-auto px-6 py-4 flex items-center gap-4">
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
                style={{ color: 'var(--color-gray-600)' }}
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
              特征管理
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
      <div className="max-w-7xl mx-auto px-6 py-6">
        {/* 类型筛选和操作栏 */}
        <div 
          className="flex items-center justify-between mb-6"
          style={{ animation: 'slideUp 0.5s var(--ease-out)' }}
        >
          <div className="flex items-center gap-4">
            <span 
              style={{ 
                fontSize: 'var(--text-sm)',
                fontWeight: 'var(--font-medium)',
                color: 'var(--color-gray-700)'
              }}
            >
              特征类型：
            </span>
            <select
              value={filterType}
              onChange={(e) => {
                setFilterType(e.target.value);
                setSelectedGroupId(null);
              }}
              className="select"
              style={{ 
                width: 'auto',
                minWidth: '120px',
                height: 'var(--button-height-sm)',
                fontSize: 'var(--text-sm)'
              }}
            >
              {APPLIES_TO_OPTIONS.map((option) => (
                <option key={option.value} value={option.value}>
                  {option.label}
                </option>
              ))}
            </select>
          </div>
          <div className="flex items-center gap-2">
            <button
              onClick={handleDownloadFeatureTemplate}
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
              type="file"
              accept=".json"
              className="hidden"
              onChange={handleImport}
              ref={fileInputRef}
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
              onClick={() => {
                setNewGroup({ ...newGroup, applies_to: [filterType], parent_id: selectedGroupId });
                setShowCreateGroup(true);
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
                  d="M12 4v16m8-8H4"
                />
              </svg>
              新增特征组
            </button>
            <button
              onClick={() => setShowCreateFeature(true)}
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
              新增特征
            </button>
          </div>
        </div>

        {/* 左右布局 */}
        <div 
          className="grid grid-cols-12 gap-6"
          style={{ animation: 'slideUp 0.5s var(--ease-out) 0.1s forwards', opacity: 0 }}
        >
          {/* 左侧：特征组树 */}
          <div className="col-span-4">
            <div className="card" style={{ height: '100%' }}>
              <div 
                className="flex items-center gap-2 mb-4"
                style={{ 
                  paddingBottom: 'var(--space-4)',
                  borderBottom: '1px solid var(--color-border)'
                }}
              >
                <svg 
                  className="w-5 h-5" 
                  style={{ color: 'var(--color-warning)' }}
                  fill="none" 
                  stroke="currentColor" 
                  viewBox="0 0 24 24"
                >
                  <path 
                    strokeLinecap="round" 
                    strokeLinejoin="round" 
                    strokeWidth={2} 
                    d="M3 7v10a2 2 0 002 2h14a2 2 0 002-2V9a2 2 0 00-2-2h-6l-2-2H5a2 2 0 00-2 2z"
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
                  特征组
                </h3>
              </div>
              {groupTreeLoading ? (
                <div className="flex items-center justify-center py-8">
                  <div className="spinner"></div>
                </div>
              ) : groupTree.length === 0 ? (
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
                      d="M3 7v10a2 2 0 002 2h14a2 2 0 002-2V9a2 2 0 00-2-2h-6l-2-2H5a2 2 0 00-2 2z"
                    />
                  </svg>
                  <p 
                    style={{ 
                      color: 'var(--color-text-secondary)',
                      margin: '0 0 var(--space-4)'
                    }}
                  >
                    暂无特征组
                  </p>
                  <button
                    onClick={() => {
                      setNewGroup({ ...newGroup, applies_to: [filterType], parent_id: null });
                      setShowCreateGroup(true);
                    }}
                    className="btn btn-primary btn-sm"
                  >
                    创建特征组
                  </button>
                </div>
              ) : (
                <div>
                  {renderTreeNodes(groupTree)}
                </div>
              )}
            </div>
          </div>

          {/* 右侧：特征组详情 */}
          <div className="col-span-8">
            <div className="card" style={{ height: '100%' }}>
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
                    style={{ color: 'var(--color-primary)' }}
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
                    {selectedGroup ? (
                      <span>
                        特征组：{selectedGroup.name}
                        <span 
                          className="tag ml-2"
                          style={{ 
                            backgroundColor: APPLIES_TO_BG_MAP[selectedGroup.applies_to[0]] || 'var(--color-gray-100)',
                            color: APPLIES_TO_COLOR_MAP[selectedGroup.applies_to[0]] || 'var(--color-gray-500)',
                            fontSize: 'var(--text-xs)'
                          }}
                        >
                          {APPLIES_TO_LABEL_MAP[selectedGroup.applies_to[0]] || selectedGroup.applies_to[0]}
                        </span>
                      </span>
                    ) : (
                      '特征组详情'
                    )}
                  </h3>
                </div>
                {selectedGroupId && (
                  <div className="flex items-center gap-2">
                    <button
                      onClick={() => setShowBindFeature(true)}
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
                          d="M13.828 10.172a4 4 0 00-5.656 0l-4 4a4 4 0 105.656 5.656l1.102-1.101m-.758-4.899a4 4 0 005.656 0l4-4a4 4 0 00-5.656-5.656l-1.1 1.1"
                        />
                      </svg>
                      绑定特征
                    </button>
                    <button
                      onClick={() => handleDeleteDefinition(selectedGroupId, selectedGroup?.name || '')}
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
                )}
              </div>

              {selectedGroupId ? (
                currentGroupFeaturesLoading ? (
                  <div className="flex items-center justify-center py-8">
                    <div className="spinner"></div>
                  </div>
                ) : currentGroupFeatures.length === 0 ? (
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
                        d="M13.828 10.172a4 4 0 00-5.656 0l-4 4a4 4 0 105.656 5.656l1.102-1.101m-.758-4.899a4 4 0 005.656 0l4-4a4 4 0 00-5.656-5.656l-1.1 1.1"
                      />
                    </svg>
                    <p 
                      style={{ 
                        color: 'var(--color-text-secondary)',
                        margin: '0 0 var(--space-4)'
                      }}
                    >
                      该特征组下暂无特征
                    </p>
                    <button
                      onClick={() => setShowBindFeature(true)}
                      className="btn btn-primary btn-sm"
                    >
                      绑定特征
                    </button>
                  </div>
                ) : (
                  <div className="space-y-2">
                    {currentGroupFeatures.map((item: FeatureGroupFeatureBinding) => (
                      <div 
                        key={item.feature_id}
                        className="flex items-center justify-between py-3 px-4 rounded-lg hover:bg-gray-50 transition-colors"
                      >
                        <div className="flex items-center gap-3">
                          <svg 
                            className="w-5 h-5" 
                            style={{ color: 'var(--color-info)' }}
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
                          <div>
                            <p 
                              style={{ 
                                fontWeight: 'var(--font-medium)',
                                color: 'var(--color-gray-800)',
                                margin: 0
                              }}
                            >
                              {item.feature_name}
                            </p>
                            {item.feature_description && (
                              <p 
                                style={{ 
                                  fontSize: 'var(--text-sm)',
                                  color: 'var(--color-text-secondary)',
                                  margin: 0
                                }}
                              >
                                {item.feature_description}
                              </p>
                            )}
                          </div>
                          {item.data_type && (
                            <span 
                              className="tag"
                              style={{ 
                                backgroundColor: 'var(--color-gray-100)',
                                color: 'var(--color-gray-600)',
                                fontSize: 'var(--text-xs)'
                              }}
                            >
                              {item.data_type}
                            </span>
                          )}
                        </div>
                        <button
                          onClick={() => handleUnbindFeature(item.feature_id)}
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
                              d="M13.828 10.172a4 4 0 00-5.656 0l-4 4a4 4 0 105.656 5.656l1.102-1.101m-.758-4.899a4 4 0 005.656 0l4-4a4 4 0 00-5.656-5.656l-1.1 1.1"
                            />
                          </svg>
                        </button>
                      </div>
                    ))}
                  </div>
                )
              ) : (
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
                      margin: 0
                    }}
                  >
                    请从左侧选择一个特征组
                  </p>
                </div>
              )}
            </div>
          </div>
        </div>

        {/* 特征列表 */}
        <div 
          className="card mt-6"
          style={{ animation: 'slideUp 0.5s var(--ease-out) 0.2s forwards', opacity: 0 }}
        >
          <div 
            className="flex items-center gap-2 mb-4"
            style={{ 
              paddingBottom: 'var(--space-4)',
              borderBottom: '1px solid var(--color-border)'
            }}
          >
            <svg 
              className="w-5 h-5" 
              style={{ color: 'var(--color-info)' }}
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
            <h3 
              style={{ 
                fontFamily: 'var(--font-heading)',
                fontSize: 'var(--text-lg)',
                fontWeight: 'var(--font-semibold)',
                color: 'var(--color-gray-800)',
                margin: 0
              }}
            >
              所有特征
            </h3>
          </div>
          {definitionsLoading ? (
            <div className="flex items-center justify-center py-8">
              <div className="spinner"></div>
            </div>
          ) : definitions.length === 0 ? (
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
                  d="M9 12h6m-6 4h6m2 5H7a2 2 0 01-2-2V5a2 2 0 012-2h5.586a1 1 0 01.707.293l5.414 5.414a1 1 0 01.293.707V19a2 2 0 01-2 2z"
                />
              </svg>
              <p 
                style={{ 
                  color: 'var(--color-text-secondary)',
                  margin: '0 0 var(--space-4)'
                }}
              >
                暂无特征定义
              </p>
              <button
                onClick={() => setShowCreateFeature(true)}
                className="btn btn-primary btn-sm"
              >
                创建特征
              </button>
            </div>
          ) : (
            <div className="space-y-2">
              {definitions.map((item: FeatureDefinition) => (
                <div 
                  key={item.id}
                  className="flex items-center justify-between py-3 px-4 rounded-lg hover:bg-gray-50 transition-colors"
                >
                  <div className="flex items-center gap-3">
                    <svg 
                      className="w-5 h-5" 
                      style={{ color: 'var(--color-info)' }}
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
                    <div>
                      <p 
                        style={{ 
                          fontWeight: 'var(--font-medium)',
                          color: 'var(--color-gray-800)',
                          margin: 0
                        }}
                      >
                        {item.name}
                      </p>
                      <div className="flex items-center gap-2">
                        {item.description && (
                          <span 
                            style={{ 
                              fontSize: 'var(--text-sm)',
                              color: 'var(--color-text-secondary)'
                            }}
                          >
                            {item.description}
                          </span>
                        )}
                        {item.data_type && (
                          <span 
                            className="tag"
                            style={{ 
                              backgroundColor: 'var(--color-gray-100)',
                              color: 'var(--color-gray-600)',
                              fontSize: 'var(--text-xs)'
                            }}
                          >
                            {item.data_type}
                          </span>
                        )}
                      </div>
                    </div>
                  </div>
                  <div className="flex items-center gap-1">
                    <button
                      onClick={() => startEdit(item)}
                      className="btn btn-ghost btn-sm"
                      style={{ 
                        padding: 'var(--space-1)',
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
                    </button>
                    <button
                      onClick={() => handleDeleteDefinition(item.id, item.name)}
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
              ))}
            </div>
          )}
        </div>
      </div>

      {/* 创建特征组弹窗 */}
      {showCreateGroup && (
        <div className="modal-overlay" onClick={() => setShowCreateGroup(false)}>
          <div 
            className="modal"
            onClick={(e) => e.stopPropagation()}
            style={{ maxWidth: 'var(--modal-width-md)' }}
          >
            <div className="modal-header">
              <h3 className="modal-title">创建特征组</h3>
              <button
                onClick={() => {
                  setShowCreateGroup(false);
                  setNewGroup({ name: '', description: '', applies_to: [filterType], parent_id: null });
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
                <label className="form-label">特征组名称 *</label>
                <input
                  type="text"
                  placeholder="请输入特征组名称"
                  value={newGroup.name}
                  onChange={(e) => setNewGroup((prev) => ({ ...prev, name: e.target.value }))}
                  className="input"
                  autoFocus
                />
              </div>
              <div className="form-group">
                <label className="form-label">描述</label>
                <textarea
                  placeholder="请输入描述（选填）"
                  value={newGroup.description}
                  onChange={(e) => setNewGroup((prev) => ({ ...prev, description: e.target.value }))}
                  rows={3}
                  className="textarea"
                />
              </div>
              <div className="form-group">
                <label className="form-label">适用类型</label>
                <select
                  value={newGroup.applies_to[0] || ''}
                  onChange={(e) => setNewGroup((prev) => ({ ...prev, applies_to: [e.target.value] }))}
                  className="select"
                >
                  {APPLIES_TO_OPTIONS.map((option) => (
                    <option key={option.value} value={option.value}>
                      {option.label}
                    </option>
                  ))}
                </select>
              </div>
              <div className="form-group">
                <label className="form-label">父级特征组（可选）</label>
                <select
                  value={newGroup.parent_id || ''}
                  onChange={(e) => setNewGroup((prev) => ({ ...prev, parent_id: e.target.value || null }))}
                  className="select"
                >
                  <option value="">（顶级特征组）</option>
                  {definitions
                    .filter((d) => d.definition_type === 'group')
                    .map((d) => (
                      <option key={d.id} value={d.id}>
                        {d.name}
                      </option>
                    ))}
                </select>
              </div>
            </div>
            <div className="modal-footer">
              <button
                onClick={() => {
                  setShowCreateGroup(false);
                  setNewGroup({ name: '', description: '', applies_to: [filterType], parent_id: null });
                }}
                className="btn btn-ghost btn-md"
              >
                取消
              </button>
              <button
                onClick={handleCreateGroup}
                disabled={!newGroup.name.trim()}
                className="btn btn-primary btn-md"
              >
                创建
              </button>
            </div>
          </div>
        </div>
      )}

      {/* 创建特征弹窗 */}
      {showCreateFeature && (
        <div className="modal-overlay" onClick={() => setShowCreateFeature(false)}>
          <div 
            className="modal"
            onClick={(e) => e.stopPropagation()}
            style={{ maxWidth: 'var(--modal-width-md)' }}
          >
            <div className="modal-header">
              <h3 className="modal-title">创建特征</h3>
              <button
                onClick={() => {
                  setShowCreateFeature(false);
                  setNewFeature({ name: '', description: '', data_type: 'text' });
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
                <label className="form-label">特征名称 *</label>
                <input
                  type="text"
                  placeholder="请输入特征名称"
                  value={newFeature.name}
                  onChange={(e) => setNewFeature((prev) => ({ ...prev, name: e.target.value }))}
                  className="input"
                  autoFocus
                />
              </div>
              <div className="form-group">
                <label className="form-label">描述</label>
                <textarea
                  placeholder="请输入描述（选填）"
                  value={newFeature.description}
                  onChange={(e) => setNewFeature((prev) => ({ ...prev, description: e.target.value }))}
                  rows={3}
                  className="textarea"
                />
              </div>
              <div className="form-group">
                <label className="form-label">数据类型</label>
                <select
                  value={newFeature.data_type}
                  onChange={(e) => setNewFeature((prev) => ({ ...prev, data_type: e.target.value }))}
                  className="select"
                >
                  {DATA_TYPE_OPTIONS.map((option) => (
                    <option key={option.value} value={option.value}>
                      {option.label}
                    </option>
                  ))}
                </select>
              </div>
            </div>
            <div className="modal-footer">
              <button
                onClick={() => {
                  setShowCreateFeature(false);
                  setNewFeature({ name: '', description: '', data_type: 'text' });
                }}
                className="btn btn-ghost btn-md"
              >
                取消
              </button>
              <button
                onClick={handleCreateFeature}
                disabled={!newFeature.name.trim()}
                className="btn btn-primary btn-md"
              >
                创建
              </button>
            </div>
          </div>
        </div>
      )}

      {/* 绑定特征弹窗 */}
      {showBindFeature && (
        <div className="modal-overlay" onClick={() => {
          setShowBindFeature(false);
          setTransferTargetKeys([]);
        }}>
          <div 
            className="modal modal-xl"
            onClick={(e) => e.stopPropagation()}
          >
            <div className="modal-header">
              <h3 className="modal-title">绑定特征到特征组</h3>
              <button
                onClick={() => {
                  setShowBindFeature(false);
                  setTransferTargetKeys([]);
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
              <p 
                style={{ 
                  fontSize: 'var(--text-sm)',
                  color: 'var(--color-text-secondary)',
                  margin: '0 0 var(--space-4)'
                }}
              >
                选择要绑定到特征组「{selectedGroup?.name}」的特征：
              </p>
              <div className="grid grid-cols-2 gap-4">
                {/* 可选特征 */}
                <div>
                  <h4 
                    style={{ 
                      fontFamily: 'var(--font-heading)',
                      fontWeight: 'var(--font-semibold)',
                      color: 'var(--color-gray-700)',
                      margin: '0 0 var(--space-2)'
                    }}
                  >
                    可选特征
                  </h4>
                  <div 
                    className="space-y-1 overflow-y-auto"
                    style={{ 
                      maxHeight: '300px',
                      border: '1px solid var(--color-border)',
                      borderRadius: 'var(--radius-lg)',
                      padding: 'var(--space-2)'
                    }}
                  >
                    {availableFeatures.map((feature) => (
                      <div 
                        key={feature.id}
                        className="flex items-center gap-2 py-2 px-3 rounded-lg cursor-pointer hover:bg-gray-50 transition-colors"
                        onClick={() => setTransferTargetKeys((prev) => [...prev, feature.id])}
                      >
                        <input
                          type="checkbox"
                          checked={transferTargetKeys.includes(feature.id)}
                          onChange={() => {
                            if (transferTargetKeys.includes(feature.id)) {
                              setTransferTargetKeys((prev) => prev.filter((k) => k !== feature.id));
                            } else {
                              setTransferTargetKeys((prev) => [...prev, feature.id]);
                            }
                          }}
                        />
                        <span 
                          style={{ 
                            fontSize: 'var(--text-sm)',
                            color: 'var(--color-gray-800)'
                          }}
                        >
                          {feature.name}
                        </span>
                      </div>
                    ))}
                  </div>
                </div>
                {/* 已选特征 */}
                <div>
                  <h4 
                    style={{ 
                      fontFamily: 'var(--font-heading)',
                      fontWeight: 'var(--font-semibold)',
                      color: 'var(--color-gray-700)',
                      margin: '0 0 var(--space-2)'
                    }}
                  >
                    已选特征
                  </h4>
                  <div 
                    className="space-y-1 overflow-y-auto"
                    style={{ 
                      maxHeight: '300px',
                      border: '1px solid var(--color-border)',
                      borderRadius: 'var(--radius-lg)',
                      padding: 'var(--space-2)'
                    }}
                  >
                    {transferTargetKeys.length === 0 ? (
                      <p 
                        style={{ 
                          fontSize: 'var(--text-sm)',
                          color: 'var(--color-text-tertiary)',
                          textAlign: 'center',
                          padding: 'var(--space-4)'
                        }}
                      >
                        请从左侧选择特征
                      </p>
                    ) : (
                      transferTargetKeys.map((key) => {
                        const feature = definitions.find((f) => f.id === key);
                        return (
                          <div 
                            key={key}
                            className="flex items-center justify-between py-2 px-3 rounded-lg bg-gray-50"
                          >
                            <span 
                              style={{ 
                                fontSize: 'var(--text-sm)',
                                color: 'var(--color-gray-800)'
                              }}
                            >
                              {feature?.name || key}
                            </span>
                            <button
                              onClick={() => setTransferTargetKeys((prev) => prev.filter((k) => k !== key))}
                              className="btn btn-ghost btn-sm"
                              style={{ 
                                padding: '0',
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
                                  d="M6 18L18 6M6 6l12 12"
                                />
                              </svg>
                            </button>
                          </div>
                        );
                      })
                    )}
                  </div>
                </div>
              </div>
            </div>
            <div className="modal-footer">
              <button
                onClick={() => {
                  setShowBindFeature(false);
                  setTransferTargetKeys([]);
                }}
                className="btn btn-ghost btn-md"
              >
                取消
              </button>
              <button
                onClick={handleBindFeature}
                disabled={transferTargetKeys.length === 0}
                className="btn btn-primary btn-md"
              >
                保存绑定
              </button>
            </div>
          </div>
        </div>
      )}

      {/* 编辑弹窗 */}
      {editingItem && (
        <div className="modal-overlay" onClick={() => setEditingItem(null)}>
          <div 
            className="modal"
            onClick={(e) => e.stopPropagation()}
            style={{ maxWidth: 'var(--modal-width-md)' }}
          >
            <div className="modal-header">
              <h3 className="modal-title">编辑</h3>
              <button
                onClick={() => setEditingItem(null)}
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
                <label className="form-label">名称 *</label>
                <input
                  type="text"
                  value={editName}
                  onChange={(e) => setEditName(e.target.value)}
                  className="input"
                  autoFocus
                />
              </div>
              <div className="form-group">
                <label className="form-label">描述</label>
                <textarea
                  value={editDescription}
                  onChange={(e) => setEditDescription(e.target.value)}
                  rows={3}
                  className="textarea"
                />
              </div>
            </div>
            <div className="modal-footer">
              <button
                onClick={() => setEditingItem(null)}
                className="btn btn-ghost btn-md"
              >
                取消
              </button>
              <button
                onClick={handleSaveEdit}
                disabled={!editName.trim()}
                className="btn btn-primary btn-md"
              >
                保存
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
