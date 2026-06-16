/**
 * 场景详情页面
 *
 * 展示单个场景的完整信息，包括基本信息和特征值。
 * 支持编辑场景名称、类型、描述、父场景（树形层级），
 * 以及自定义特征值（EAV 模式）。
 * 特征支持分 CRUD 操作（新增/删除单条特征）。
 *
 * 设计特点：
 * - 使用新的设计系统，统一视觉风格
 * - 温暖的橙色主色调，体现人文创作感
 * - 清晰的信息层次，易于阅读和编辑
 * - 微交互动画，提升用户体验
 */

import { useEffect, useState, useCallback } from 'react';
import { useParams, useNavigate } from 'react-router-dom';
import { useStoryStore } from '../stores/storyStore';
import { useLocationStore } from '../stores/locationStore';
import type { LocationFeature } from '../api/locationApi';

/** 场景类型映射 */
const LOCATION_TYPE_MAP: Record<string, { label: string; color: string; bgColor: string }> = {
  region: { label: '区域', color: 'var(--color-primary)', bgColor: 'var(--color-primary-50)' },
  building: { label: '建筑', color: 'var(--color-secondary)', bgColor: 'rgba(106, 155, 204, 0.1)' },
  room: { label: '房间', color: 'var(--color-tertiary)', bgColor: 'rgba(120, 140, 93, 0.1)' },
  outdoor: { label: '户外', color: 'var(--color-accent)', bgColor: 'rgba(176, 122, 172, 0.1)' },
  landmark: { label: '地标', color: 'var(--color-warning)', bgColor: 'var(--color-warning-50)' },
  other: { label: '其他', color: 'var(--color-gray-500)', bgColor: 'var(--color-gray-100)' },
};

export default function LocationDetailPage() {
  const { storyId, locationId } = useParams<{
    storyId: string;
    locationId: string;
  }>();
  const navigate = useNavigate();
  const { currentStory, fetchStory } = useStoryStore();
  const {
    currentLocation,
    features,
    loading,
    featuresLoading,
    fetchLocation,
    fetchFeatures,
    updateLocation,
    deleteLocation,
    updateFeatures,
    clearCurrentLocation,
    clearFeatures,
  } = useLocationStore();

  const [editModalOpen, setEditModalOpen] = useState(false);
  const [editName, setEditName] = useState('');
  const [editType, setEditType] = useState<string>('other');
  const [editDesc, setEditDesc] = useState('');
  const [editParentId, setEditParentId] = useState<string | null>(null);
  const [editing, setEditing] = useState(false);

  // 特征编辑
  const [featureEditModalOpen, setFeatureEditModalOpen] = useState(false);
  const [featureGroupName, setFeatureGroupName] = useState('');
  const [featureName, setFeatureName] = useState('');
  const [featureValue, setFeatureValue] = useState('');
  const [editingFeature, setEditingFeature] = useState<LocationFeature | null>(null);

  // 获取当前场景的子场景
  const childLocations = currentLocation
    ? (currentLocation as unknown as { children?: typeof currentLocation[] }).children || []
    : [];

  useEffect(() => {
    if (storyId && locationId) {
      fetchStory(storyId);
      fetchLocation(storyId, locationId);
      fetchFeatures(storyId, locationId);
    }
    return () => {
      clearCurrentLocation();
      clearFeatures();
    };
  }, [storyId, locationId, fetchStory, fetchLocation, fetchFeatures, clearCurrentLocation, clearFeatures]);

  // 打开编辑弹窗
  const handleOpenEdit = useCallback(() => {
    if (!currentLocation) return;
    setEditName(currentLocation.name);
    setEditType(currentLocation.location_type);
    setEditDesc(currentLocation.description || '');
    setEditParentId(currentLocation.parent_id);
    setEditModalOpen(true);
  }, [currentLocation]);

  // 保存编辑
  const handleSaveEdit = useCallback(async () => {
    if (!storyId || !locationId) return;
    if (!editName.trim()) {
      return;
    }
    setEditing(true);
    try {
      await updateLocation(storyId, locationId, {
        name: editName.trim(),
        location_type: editType,
        description: editDesc.trim() || undefined,
        parent_id: editParentId || null,
      });
      setEditModalOpen(false);
    } catch {
      console.error('更新失败');
    } finally {
      setEditing(false);
    }
  }, [storyId, locationId, editName, editType, editDesc, editParentId, updateLocation]);

  // 删除场景
  const handleDelete = useCallback(async () => {
    if (!storyId || !locationId) return;
    if (window.confirm('确认删除此场景吗？删除后不可恢复，子场景不会被删除（将变为根级场景）。')) {
      try {
        await deleteLocation(storyId, locationId);
        navigate(`/stories/${storyId}/locations`);
      } catch {
        console.error('删除失败');
      }
    }
  }, [storyId, locationId, deleteLocation, navigate]);

  // 添加/编辑特征
  const handleSaveFeature = useCallback(async () => {
    if (!storyId || !locationId || !features) return;
    if (!featureGroupName.trim() || !featureName.trim() || !featureValue.trim()) {
      return;
    }
    try {
      const allFeatures = [...(features.features || [])];
      if (editingFeature) {
        // 编辑：更新已有特征
        const idx = allFeatures.findIndex((f) => f.id === editingFeature.id);
        if (idx >= 0) {
          allFeatures[idx] = {
            ...allFeatures[idx],
            feature_group: featureGroupName.trim(),
            feature_name: featureName.trim(),
            feature_value: featureValue.trim(),
          };
        }
      } else {
        // 新增
        allFeatures.push({
          id: `new_${Date.now()}`,
          location_id: locationId,
          feature_group: featureGroupName.trim(),
          feature_name: featureName.trim(),
          feature_value: featureValue.trim(),
          created_at: new Date().toISOString(),
          updated_at: new Date().toISOString(),
        });
      }
      await updateFeatures(storyId, locationId, allFeatures);
      setFeatureEditModalOpen(false);
      resetFeatureForm();
    } catch {
      console.error('操作失败');
    }
  }, [
    storyId,
    locationId,
    features,
    featureGroupName,
    featureName,
    featureValue,
    editingFeature,
    updateFeatures,
  ]);

  // 删除特征
  const handleDeleteFeature = useCallback(
    async (featureId: string) => {
      if (!storyId || !locationId || !features) return;
      if (window.confirm('确认删除此特征吗？')) {
        try {
          const allFeatures = (features.features || []).filter(
            (f) => f.id !== featureId
          );
          await updateFeatures(storyId, locationId, allFeatures);
        } catch {
          console.error('删除失败');
        }
      }
    },
    [storyId, locationId, features, updateFeatures]
  );

  const resetFeatureForm = () => {
    setFeatureGroupName('');
    setFeatureName('');
    setFeatureValue('');
    setEditingFeature(null);
  };

  // 将特征按 group 分组
  const featureGroups = features?.groups || {};
  const featureEntries = Object.entries(featureGroups);

  if (loading || !currentLocation) {
    return (
      <div 
        className="min-h-screen flex items-center justify-center"
        style={{ backgroundColor: 'var(--color-bg-secondary)' }}
      >
        <div className="spinner-lg"></div>
      </div>
    );
  }

  const typeInfo = LOCATION_TYPE_MAP[currentLocation.location_type] || LOCATION_TYPE_MAP.other;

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
            onClick={() => navigate(`/stories/${storyId}/locations`)}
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
                  {currentLocation.name}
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
                  {currentStory && (
                    <span 
                      style={{ 
                        fontSize: 'var(--text-sm)',
                        color: 'var(--color-text-tertiary)'
                      }}
                    >
                      — {currentStory.name}
                    </span>
                  )}
                </div>
              </div>
            </div>
          </div>
          <div className="flex items-center gap-2">
            <button
              onClick={handleOpenEdit}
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
                  d="M11 5H6a2 2 0 00-2 2v11a2 2 0 002 2h11a2 2 0 002-2v-5m-1.414-9.414a2 2 0 112.828 2.828L11.828 15H9v-2.828l8.586-8.586z"
                />
              </svg>
              编辑
            </button>
            <button
              onClick={handleDelete}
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
              className="flex items-center gap-2 mb-4"
              style={{ 
                paddingBottom: 'var(--space-4)',
                borderBottom: '1px solid var(--color-border)'
              }}
            >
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
                  场景名称
                </label>
                <p 
                  style={{ 
                    fontFamily: 'var(--font-heading)',
                    fontWeight: 'var(--font-medium)',
                    color: 'var(--color-gray-800)',
                    margin: 0
                  }}
                >
                  {currentLocation.name}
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
                  场景类型
                </label>
                <span 
                  className="tag"
                  style={{ 
                    backgroundColor: typeInfo.bgColor,
                    color: typeInfo.color
                  }}
                >
                  {typeInfo.label}
                </span>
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
                  父场景
                </label>
                {currentLocation.parent_id ? (
                  <button
                    onClick={() => navigate(`/stories/${storyId}/locations/${currentLocation.parent_id}`)}
                    className="btn btn-ghost btn-sm"
                    style={{ 
                      color: 'var(--color-primary)',
                      padding: 0
                    }}
                  >
                    查看父场景
                  </button>
                ) : (
                  <span 
                    className="tag"
                    style={{ 
                      backgroundColor: 'var(--color-gray-100)',
                      color: 'var(--color-gray-600)'
                    }}
                  >
                    根级场景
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
                  排序
                </label>
                <p 
                  style={{ 
                    color: 'var(--color-gray-800)',
                    margin: 0
                  }}
                >
                  {currentLocation.sort_order ?? 0}
                </p>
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
                  描述
                </label>
                <p 
                  style={{ 
                    color: currentLocation.description ? 'var(--color-gray-800)' : 'var(--color-text-tertiary)',
                    margin: 0,
                    lineHeight: 'var(--leading-relaxed)'
                  }}
                >
                  {currentLocation.description || '暂无描述'}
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
                  创建时间
                </label>
                <p 
                  style={{ 
                    fontSize: 'var(--text-sm)',
                    color: 'var(--color-text-secondary)',
                    margin: 0
                  }}
                >
                  {new Date(currentLocation.created_at).toLocaleString('zh-CN')}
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
                  {new Date(currentLocation.updated_at).toLocaleString('zh-CN')}
                </p>
              </div>
            </div>
          </div>

          {/* 特征面板 */}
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
                  场景特征
                </h3>
              </div>
              <button
                onClick={() => {
                  resetFeatureForm();
                  setFeatureEditModalOpen(true);
                }}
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
                添加特征
              </button>
            </div>

            {featuresLoading ? (
              <div className="flex items-center justify-center py-8">
                <div className="spinner"></div>
              </div>
            ) : featureEntries.length === 0 ? (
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
                  暂无特征，点击上方按钮添加
                </p>
              </div>
            ) : (
              <div className="space-y-4">
                {featureEntries.map(([groupName, groupFeatures]) => (
                  <div key={groupName}>
                    <div 
                      className="flex items-center gap-2 mb-3"
                      style={{ 
                        paddingBottom: 'var(--space-2)',
                        borderBottom: '1px solid var(--color-border-secondary)'
                      }}
                    >
                      <h4 
                        style={{ 
                          fontFamily: 'var(--font-heading)',
                          fontWeight: 'var(--font-medium)',
                          color: 'var(--color-gray-700)',
                          margin: 0
                        }}
                      >
                        {groupName}
                      </h4>
                      <span 
                        className="tag"
                        style={{ 
                          backgroundColor: 'var(--color-primary-50)',
                          color: 'var(--color-primary)',
                          fontSize: 'var(--text-xs)'
                        }}
                      >
                        {groupFeatures.length} 项
                      </span>
                    </div>
                    <div className="space-y-2">
                      {groupFeatures.map((feature) => (
                        <div 
                          key={feature.id}
                          className="flex items-center justify-between py-2 px-3 rounded-lg hover:bg-gray-50 transition-colors"
                        >
                          <div>
                            <span 
                              style={{ 
                                fontWeight: 'var(--font-medium)',
                                color: 'var(--color-gray-800)',
                                marginRight: 'var(--space-4)'
                              }}
                            >
                              {feature.feature_name}
                            </span>
                            <span 
                              style={{ 
                                fontFamily: 'var(--font-mono)',
                                fontSize: 'var(--text-sm)',
                                color: 'var(--color-text-secondary)'
                              }}
                            >
                              {feature.feature_value}
                            </span>
                          </div>
                          <div className="flex items-center gap-1">
                            <button
                              onClick={() => {
                                setFeatureGroupName(feature.feature_group);
                                setFeatureName(feature.feature_name);
                                setFeatureValue(feature.feature_value);
                                setEditingFeature(feature);
                                setFeatureEditModalOpen(true);
                              }}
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
                              onClick={() => handleDeleteFeature(feature.id)}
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
                  </div>
                ))}
              </div>
            )}
          </div>

          {/* 子场景列表 */}
          <div className="card">
            <div 
              className="flex items-center gap-2 mb-4"
              style={{ 
                paddingBottom: 'var(--space-4)',
                borderBottom: '1px solid var(--color-border)'
              }}
            >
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
                子场景
              </h3>
            </div>
            {childLocations.length === 0 ? (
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
                    d="M17.657 16.657L13.414 20.9a1.998 1.998 0 01-2.827 0l-4.244-4.243a8 8 0 1111.314 0z"
                  />
                  <path 
                    strokeLinecap="round" 
                    strokeLinejoin="round" 
                    strokeWidth={1.5} 
                    d="M15 11a3 3 0 11-6 0 3 3 0 016 0z"
                  />
                </svg>
                <p 
                  style={{ 
                    color: 'var(--color-text-secondary)',
                    margin: 0
                  }}
                >
                  暂无子场景
                </p>
              </div>
            ) : (
              <div className="space-y-2">
                {childLocations.map((child) => {
                  const childType = LOCATION_TYPE_MAP[child.location_type] || LOCATION_TYPE_MAP.other;
                  return (
                    <div 
                      key={child.id}
                      className="flex items-center gap-3 py-3 px-4 rounded-lg hover:bg-gray-50 cursor-pointer transition-colors"
                      onClick={() => navigate(`/stories/${storyId}/locations/${child.id}`)}
                    >
                      <div 
                        className="w-8 h-8 rounded-lg flex items-center justify-center"
                        style={{ 
                          backgroundColor: childType.bgColor,
                          color: childType.color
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
                      <div style={{ flex: 1 }}>
                        <span 
                          style={{ 
                            fontFamily: 'var(--font-heading)',
                            fontWeight: 'var(--font-medium)',
                            color: 'var(--color-gray-800)'
                          }}
                        >
                          {child.name}
                        </span>
                        <span 
                          className="tag ml-2"
                          style={{ 
                            backgroundColor: childType.bgColor,
                            color: childType.color,
                            fontSize: 'var(--text-xs)'
                          }}
                        >
                          {childType.label}
                        </span>
                      </div>
                      <svg 
                        className="w-4 h-4" 
                        style={{ color: 'var(--color-text-tertiary)' }}
                        fill="none" 
                        stroke="currentColor" 
                        viewBox="0 0 24 24"
                      >
                        <path 
                          strokeLinecap="round" 
                          strokeLinejoin="round" 
                          strokeWidth={2} 
                          d="M9 5l7 7-7 7"
                        />
                      </svg>
                    </div>
                  );
                })}
              </div>
            )}
          </div>
        </div>
      </div>

      {/* 编辑弹窗 */}
      {editModalOpen && (
        <div className="modal-overlay" onClick={() => setEditModalOpen(false)}>
          <div 
            className="modal"
            onClick={(e) => e.stopPropagation()}
            style={{ maxWidth: 'var(--modal-width-md)' }}
          >
            <div className="modal-header">
              <h3 className="modal-title">编辑场景</h3>
              <button
                onClick={() => setEditModalOpen(false)}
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
                  value={editName}
                  onChange={(e) => setEditName(e.target.value)}
                  onKeyDown={(e) => e.key === 'Enter' && handleSaveEdit()}
                  className="input"
                  autoFocus
                />
              </div>
              <div className="form-group">
                <label className="form-label">场景类型</label>
                <select
                  value={editType}
                  onChange={(e) => setEditType(e.target.value)}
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
                <label className="form-label">描述</label>
                <textarea
                  value={editDesc}
                  onChange={(e) => setEditDesc(e.target.value)}
                  rows={3}
                  className="textarea"
                />
              </div>
            </div>
            <div className="modal-footer">
              <button
                onClick={() => setEditModalOpen(false)}
                className="btn btn-ghost btn-md"
              >
                取消
              </button>
              <button
                onClick={handleSaveEdit}
                disabled={!editName.trim() || editing}
                className={`btn btn-primary btn-md ${editing ? 'btn-loading' : ''}`}
              >
                {editing ? '保存中...' : '保存'}
              </button>
            </div>
          </div>
        </div>
      )}

      {/* 特征编辑弹窗 */}
      {featureEditModalOpen && (
        <div className="modal-overlay" onClick={() => {
          setFeatureEditModalOpen(false);
          resetFeatureForm();
        }}>
          <div 
            className="modal"
            onClick={(e) => e.stopPropagation()}
            style={{ maxWidth: 'var(--modal-width-md)' }}
          >
            <div className="modal-header">
              <h3 className="modal-title">{editingFeature ? '编辑特征' : '添加特征'}</h3>
              <button
                onClick={() => {
                  setFeatureEditModalOpen(false);
                  resetFeatureForm();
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
                <label className="form-label">特征组 *</label>
                <input
                  type="text"
                  placeholder="如：外观、氛围、声音、气味..."
                  value={featureGroupName}
                  onChange={(e) => setFeatureGroupName(e.target.value)}
                  className="input"
                  autoFocus
                />
              </div>
              <div className="form-group">
                <label className="form-label">特征名 *</label>
                <input
                  type="text"
                  placeholder="如：色调、空间感、光线..."
                  value={featureName}
                  onChange={(e) => setFeatureName(e.target.value)}
                  className="input"
                />
              </div>
              <div className="form-group">
                <label className="form-label">特征值 *</label>
                <textarea
                  placeholder="请输入特征描述"
                  value={featureValue}
                  onChange={(e) => setFeatureValue(e.target.value)}
                  rows={3}
                  className="textarea"
                />
              </div>
            </div>
            <div className="modal-footer">
              <button
                onClick={() => {
                  setFeatureEditModalOpen(false);
                  resetFeatureForm();
                }}
                className="btn btn-ghost btn-md"
              >
                取消
              </button>
              <button
                onClick={handleSaveFeature}
                disabled={!featureGroupName.trim() || !featureName.trim() || !featureValue.trim()}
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
