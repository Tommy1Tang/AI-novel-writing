/**
 * 场景详情页面
 *
 * 展示单个场景的完整信息，包括基本信息和特征值。
 * 支持编辑场景名称、类型、描述、父场景（树形层级），
 * 以及自定义特征值（EAV 模式）。
 * 特征支持分 CRUD 操作（新增/删除单条特征）。
 */

import { useEffect, useState, useCallback } from 'react';
import { useParams, useNavigate } from 'react-router-dom';
import {
  Button,
  Card,
  Descriptions,
  Tag,
  Spin,
  Modal,
  Input,
  Select,
  Collapse,
  Table,
  Empty,
  message,
  Popconfirm,
  Space,
} from 'antd';
import {
  ArrowLeftOutlined,
  EnvironmentOutlined,
  EditOutlined,
  DeleteOutlined,
  PlusOutlined,
  ApartmentOutlined,
  NodeIndexOutlined,
} from '@ant-design/icons';
import { useStoryStore } from '../stores/storyStore';
import { useLocationStore } from '../stores/locationStore';
import type { LocationFeature } from '../api/locationApi';

/** 场景类型映射 */
const LOCATION_TYPE_MAP: Record<string, { label: string; color: string; icon: string }> = {
  region: { label: '区域', color: 'blue', icon: '🏙️' },
  building: { label: '建筑', color: 'green', icon: '🏛️' },
  room: { label: '房间', color: 'orange', icon: '🚪' },
  outdoor: { label: '户外', color: 'cyan', icon: '🌿' },
  landmark: { label: '地标', color: 'purple', icon: '🗼' },
  other: { label: '其他', color: 'default', icon: '📍' },
};

function getLocationTypeTag(type: string) {
  const info = LOCATION_TYPE_MAP[type] || LOCATION_TYPE_MAP.other;
  return (
    <Tag color={info.color}>
      {info.icon} {info.label}
    </Tag>
  );
}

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
    fetchLocations,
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
      message.warning('场景名称不能为空');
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
      message.success('更新成功');
      setEditModalOpen(false);
    } catch {
      message.error('更新失败');
    } finally {
      setEditing(false);
    }
  }, [storyId, locationId, editName, editType, editDesc, editParentId, updateLocation]);

  // 删除场景
  const handleDelete = useCallback(async () => {
    if (!storyId || !locationId) return;
    try {
      await deleteLocation(storyId, locationId);
      message.success('已删除');
      navigate(`/stories/${storyId}/locations`);
    } catch {
      message.error('删除失败');
    }
  }, [storyId, locationId, deleteLocation, navigate]);

  // 添加/编辑特征
  const handleSaveFeature = useCallback(async () => {
    if (!storyId || !locationId || !features) return;
    if (!featureGroupName.trim() || !featureName.trim() || !featureValue.trim()) {
      message.warning('请填写完整的特征信息');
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
      message.success(editingFeature ? '特征已更新' : '特征已添加');
      setFeatureEditModalOpen(false);
      resetFeatureForm();
    } catch {
      message.error('操作失败');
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
      try {
        const allFeatures = (features.features || []).filter(
          (f) => f.id !== featureId
        );
        await updateFeatures(storyId, locationId, allFeatures);
        message.success('特征已删除');
      } catch {
        message.error('删除失败');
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

  // 子场景表格列
  const childColumns = [
    {
      title: '名称',
      dataIndex: 'name',
      key: 'name',
      render: (name: string, record: { id: string }) => (
        <Button
          type="link"
          onClick={() =>
            navigate(`/stories/${storyId}/locations/${record.id}`)
          }
        >
          {name}
        </Button>
      ),
    },
    {
      title: '类型',
      dataIndex: 'location_type',
      key: 'location_type',
      render: (type: string) => getLocationTypeTag(type),
    },
    {
      title: '描述',
      dataIndex: 'description',
      key: 'description',
      ellipsis: true,
      render: (desc: string) => desc || '暂无描述',
    },
  ];

  if (loading || !currentLocation) {
    return (
      <div className="min-h-screen flex items-center justify-center">
        <Spin size="large" />
      </div>
    );
  }

  return (
    <div className="min-h-screen bg-gray-50">
      {/* Header */}
      <div className="bg-white shadow-sm">
        <div className="max-w-6xl mx-auto px-6 py-4 flex items-center gap-4">
          <Button
            icon={<ArrowLeftOutlined />}
            onClick={() => navigate(`/stories/${storyId}/locations`)}
          >
            返回
          </Button>
          <div className="flex-1">
            <h1 className="text-xl font-bold flex items-center gap-2">
              <EnvironmentOutlined className="text-blue-500" />
              {currentLocation.name}
              {getLocationTypeTag(currentLocation.location_type)}
              {currentStory && (
                <span className="text-sm font-normal text-gray-400">
                  — {currentStory.name}
                </span>
              )}
            </h1>
          </div>
          <Space>
            <Button icon={<EditOutlined />} onClick={handleOpenEdit}>
              编辑
            </Button>
            <Popconfirm
              title="确认删除"
              description="删除此场景后不可恢复，子场景不会被删除（将变为根级场景）。"
              onConfirm={handleDelete}
              okText="删除"
              cancelText="取消"
              okButtonProps={{ danger: true }}
            >
              <Button danger icon={<DeleteOutlined />}>
                删除
              </Button>
            </Popconfirm>
          </Space>
        </div>
      </div>

      {/* Content */}
      <div className="max-w-6xl mx-auto px-6 py-6 space-y-6">
        {/* 基本信息 */}
        <Card title="基本信息" className="shadow-sm">
          <Descriptions column={2}>
            <Descriptions.Item label="场景名称">
              {currentLocation.name}
            </Descriptions.Item>
            <Descriptions.Item label="场景类型">
              {getLocationTypeTag(currentLocation.location_type)}
            </Descriptions.Item>
            <Descriptions.Item label="父场景">
              {currentLocation.parent_id ? (
                <Button
                  type="link"
                  onClick={() =>
                    navigate(
                      `/stories/${storyId}/locations/${currentLocation.parent_id}`
                    )
                  }
                >
                  查看父场景
                </Button>
              ) : (
                <Tag>根级场景</Tag>
              )}
            </Descriptions.Item>
            <Descriptions.Item label="排序">
              {currentLocation.sort_order ?? 0}
            </Descriptions.Item>
            <Descriptions.Item label="描述" span={2}>
              {currentLocation.description || (
                <span className="text-gray-400">暂无描述</span>
              )}
            </Descriptions.Item>
            <Descriptions.Item label="创建时间">
              {new Date(currentLocation.created_at).toLocaleString('zh-CN')}
            </Descriptions.Item>
            <Descriptions.Item label="更新时间">
              {new Date(currentLocation.updated_at).toLocaleString('zh-CN')}
            </Descriptions.Item>
          </Descriptions>
        </Card>

        {/* 特征面板 */}
        <Card
          title="场景特征"
          className="shadow-sm"
          extra={
            <Button
              type="primary"
              size="small"
              icon={<PlusOutlined />}
              onClick={() => {
                resetFeatureForm();
                setFeatureEditModalOpen(true);
              }}
            >
              添加特征
            </Button>
          }
        >
          <Spin spinning={featuresLoading}>
            {featureEntries.length === 0 ? (
              <Empty description="暂无特征，点击上方按钮添加" />
            ) : (
              <Collapse
                defaultActiveKey={featureEntries.map(([key]) => key)}
                items={featureEntries.map(([groupName, groupFeatures]) => ({
                  key: groupName,
                  label: (
                    <span className="font-medium">
                      {groupName}
                      <Tag className="ml-2" color="blue">
                        {groupFeatures.length} 项
                      </Tag>
                    </span>
                  ),
                  children: (
                    <Table
                      dataSource={groupFeatures}
                      rowKey="id"
                      size="small"
                      pagination={false}
                      columns={[
                        {
                          title: '特征名',
                          dataIndex: 'feature_name',
                          key: 'feature_name',
                        },
                        {
                          title: '特征值',
                          dataIndex: 'feature_value',
                          key: 'feature_value',
                          render: (val: string) => (
                            <span className="font-mono text-sm">{val}</span>
                          ),
                        },
                        {
                          title: '操作',
                          key: 'actions',
                          width: 120,
                          render: (_: unknown, record: LocationFeature) => (
                            <Space>
                              <Button
                                type="link"
                                size="small"
                                onClick={() => {
                                  setFeatureGroupName(
                                    record.feature_group
                                  );
                                  setFeatureName(record.feature_name);
                                  setFeatureValue(record.feature_value);
                                  setEditingFeature(record);
                                  setFeatureEditModalOpen(true);
                                }}
                              >
                                编辑
                              </Button>
                              <Popconfirm
                                title="确认删除此特征？"
                                onConfirm={() =>
                                  handleDeleteFeature(record.id)
                                }
                                okText="删除"
                                cancelText="取消"
                              >
                                <Button type="link" size="small" danger>
                                  删除
                                </Button>
                              </Popconfirm>
                            </Space>
                          ),
                        },
                      ]}
                    />
                  ),
                }))}
              />
            )}
          </Spin>
        </Card>

        {/* 子场景列表 */}
        <Card title="子场景" className="shadow-sm">
          {childLocations.length === 0 ? (
            <Empty description="暂无子场景" />
          ) : (
            <Table
              dataSource={childLocations}
              rowKey="id"
              columns={childColumns}
              pagination={false}
              size="small"
            />
          )}
        </Card>

        {/* 场景连通性（占位） */}
        <Card
          title={
            <span className="flex items-center gap-2">
              <NodeIndexOutlined />
              场景连通性
            </span>
          }
          className="shadow-sm"
        >
          <Empty
            description={
              <div>
                <p className="text-gray-500 mb-2">
                  场景连通性管理功能即将上线
                </p>
                <p className="text-sm text-gray-400">
                  此功能将支持场景之间的路径关系定义、可达性分析、
                  移动规则配置等。
                </p>
              </div>
            }
          />
        </Card>
      </div>

      {/* Edit Modal */}
      <Modal
        title="编辑场景"
        open={editModalOpen}
        onOk={handleSaveEdit}
        onCancel={() => setEditModalOpen(false)}
        confirmLoading={editing}
        okText="保存"
        cancelText="取消"
      >
        <div className="flex flex-col gap-4 py-2">
          <div>
            <label className="block mb-1 font-medium">
              场景名称 <span className="text-red-500">*</span>
            </label>
            <Input
              value={editName}
              onChange={(e) => setEditName(e.target.value)}
              onPressEnter={handleSaveEdit}
            />
          </div>
          <div>
            <label className="block mb-1 font-medium">场景类型</label>
            <Select
              className="w-full"
              value={editType}
              onChange={setEditType}
              options={Object.entries(LOCATION_TYPE_MAP).map(([key, info]) => ({
                label: `${info.icon} ${info.label}`,
                value: key,
              }))}
            />
          </div>
          <div>
            <label className="block mb-1 font-medium">描述</label>
            <Input.TextArea
              value={editDesc}
              onChange={(e) => setEditDesc(e.target.value)}
              rows={3}
            />
          </div>
        </div>
      </Modal>

      {/* Feature Edit Modal */}
      <Modal
        title={editingFeature ? '编辑特征' : '添加特征'}
        open={featureEditModalOpen}
        onOk={handleSaveFeature}
        onCancel={() => {
          setFeatureEditModalOpen(false);
          resetFeatureForm();
        }}
        okText="保存"
        cancelText="取消"
      >
        <div className="flex flex-col gap-4 py-2">
          <div>
            <label className="block mb-1 font-medium">
              特征组 <span className="text-red-500">*</span>
            </label>
            <Input
              placeholder="如：外观、氛围、声音、气味..."
              value={featureGroupName}
              onChange={(e) => setFeatureGroupName(e.target.value)}
            />
          </div>
          <div>
            <label className="block mb-1 font-medium">
              特征名 <span className="text-red-500">*</span>
            </label>
            <Input
              placeholder="如：色调、空间感、光线..."
              value={featureName}
              onChange={(e) => setFeatureName(e.target.value)}
            />
          </div>
          <div>
            <label className="block mb-1 font-medium">
              特征值 <span className="text-red-500">*</span>
            </label>
            <Input.TextArea
              placeholder="请输入特征描述"
              value={featureValue}
              onChange={(e) => setFeatureValue(e.target.value)}
              rows={3}
            />
          </div>
        </div>
      </Modal>
    </div>
  );
}
