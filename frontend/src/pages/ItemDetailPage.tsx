/**
 * 物品详情页面
 *
 * 展示单个物品的完整信息，包含基本信息和特征值。
 * 支持编辑物品名称、类型、描述，以及自定义特征值（EAV 模式）。
 * 支持更换物品持有者（角色/场景）。
 * 标签页包含：特征编辑、持有者管理。
 */

import { useEffect, useState } from 'react';
import { useParams, useNavigate } from 'react-router-dom';
import { Button, Card, Spin, Descriptions, Tabs, Input, Select, Tag, message, Empty } from 'antd';
import {
  ArrowLeftOutlined,
  EditOutlined,
  SaveOutlined,
  CrownOutlined,
} from '@ant-design/icons';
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
  weapon: 'red',
  armor: 'blue',
  consumable: 'green',
  quest: 'gold',
  material: 'orange',
  other: 'default',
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

  // ── 特征编辑状态 ──
  const [editingFeatures, setEditingFeatures] = useState<Record<string, unknown>>({});
  const [isEditingFeatures, setIsEditingFeatures] = useState(false);
  const [saving, setSaving] = useState(false);

  // ── 基本信息编辑 ──
  const [editingInfo, setEditingInfo] = useState(false);
  const [editName, setEditName] = useState('');
  const [editType, setEditType] = useState<string>('other');
  const [editDesc, setEditDesc] = useState('');

  // ── 持有者编辑 ──
  const [editingHolder, setEditingHolder] = useState(false);
  const [holderType, setHolderType] = useState<string | null>(null);
  const [holderId, setHolderId] = useState<string | null>(null);

  useEffect(() => {
    if (storyId && itemId) {
      fetchStoryName(storyId);
      fetchCurrentItem(storyId, itemId);
      fetchFeatures(storyId, itemId);
      fetchCharacters(storyId);
    }
    return () => clearCurrent();
  }, [storyId, itemId, fetchStoryName, fetchCurrentItem, fetchFeatures, fetchCharacters, clearCurrent]);

  // ── 特征按路径前缀分组 ──
  const groupedFeatures: Record<string, ItemFeature[]> = {};
  features.forEach((f) => {
    // 用 "/" 分割路径，取第一段作为分组名
    const parts = f.feature_path.split('/');
    const group = parts.length > 1 ? parts[0] : '通用属性';
    if (!groupedFeatures[group]) groupedFeatures[group] = [];
    groupedFeatures[group].push(f);
  });

  // ── 开始编辑特征 ──
  const startEditFeatures = () => {
    const map: Record<string, unknown> = {};
    features.forEach((f) => {
      map[f.feature_path] = f.feature_value ?? '';
    });
    setEditingFeatures(map);
    setIsEditingFeatures(true);
  };

  // ── 保存特征 ──
  const handleSaveFeatures = async () => {
    if (!storyId || !itemId) return;
    setSaving(true);
    try {
      const items = Object.entries(editingFeatures).map(([feature_path, feature_value]) => ({
        feature_path,
        feature_value: feature_value || null,
      }));
      await updateFeatures(storyId, itemId, items);
      message.success('特征保存成功');
      setIsEditingFeatures(false);
    } catch {
      message.error('保存失败');
    } finally {
      setSaving(false);
    }
  };

  // ── 开始编辑基本信息 ──
  const startEditInfo = () => {
    if (!currentItem) return;
    setEditName(currentItem.name);
    setEditType(currentItem.type || 'other');
    setEditDesc(currentItem.description || '');
    setEditingInfo(true);
  };

  // ── 保存基本信息 ──
  const handleSaveInfo = async () => {
    if (!storyId || !itemId) return;
    if (!editName.trim()) {
      message.warning('物品名称不能为空');
      return;
    }
    setSaving(true);
    try {
      await updateItem(storyId, itemId, {
        name: editName.trim(),
        type: editType,
        description: editDesc.trim() || null,
      });
      message.success('物品信息更新成功');
      setEditingInfo(false);
    } catch {
      message.error('更新失败');
    } finally {
      setSaving(false);
    }
  };

  // ── 开始编辑持有者 ──
  const startEditHolder = () => {
    if (!currentItem) return;
    setHolderType(currentItem.holder_type || null);
    setHolderId(currentItem.holder_id || null);
    setEditingHolder(true);
  };

  // ── 保存持有者 ──
  const handleSaveHolder = async () => {
    if (!storyId || !itemId) return;
    setSaving(true);
    try {
      await updateHolder(storyId, itemId, {
        holder_id: holderId || null,
        holder_type: holderType || null,
      });
      message.success('持有者更新成功');
      setEditingHolder(false);
    } catch {
      message.error('更新失败');
    } finally {
      setSaving(false);
    }
  };

  if (loading || !currentItem) {
    return (
      <div className="min-h-screen flex items-center justify-center">
        <Spin size="large" />
      </div>
    );
  }

  // ── 特征面板 ──
  const featuresTab = (
    <Card
      title="物品特征"
      extra={
        isEditingFeatures ? (
          <div className="flex gap-2">
            <Button onClick={() => setIsEditingFeatures(false)}>取消</Button>
            <Button type="primary" icon={<SaveOutlined />} loading={saving} onClick={handleSaveFeatures}>
              保存
            </Button>
          </div>
        ) : (
          <Button icon={<EditOutlined />} onClick={startEditFeatures}>
            编辑
          </Button>
        )
      }
    >
      <Spin spinning={featuresLoading}>
        {features.length === 0 && !isEditingFeatures ? (
          <Empty description="暂无特征数据">
            <Button type="primary" onClick={startEditFeatures}>
              添加特征
            </Button>
          </Empty>
        ) : (
          <div className="space-y-6">
            {Object.entries(groupedFeatures).map(([groupName, groupFeatures]) => (
              <div key={groupName}>
                <h4 className="text-sm font-semibold text-gray-500 uppercase tracking-wide mb-3">
                  {groupName}
                </h4>
                <div className="space-y-3">
                  {groupFeatures.map((feature) => (
                    <div key={feature.id || feature.feature_path} className="flex items-start gap-3">
                      <span className="shrink-0 w-28 text-sm text-gray-600 pt-1.5">
                        {feature.feature_path.split('/').pop()}
                      </span>
                      <div className="flex-1">
                        {isEditingFeatures ? (
                          <Input
                            size="small"
                            value={String(editingFeatures[feature.feature_path] ?? '')}
                            onChange={(e) =>
                              setEditingFeatures((prev) => ({
                                ...prev,
                                [feature.feature_path]: e.target.value,
                              }))
                            }
                            placeholder="输入特征值"
                          />
                        ) : (
                          <span className="text-sm">
                            {feature.feature_value != null ? (
                              typeof feature.feature_value === 'object'
                                ? JSON.stringify(feature.feature_value)
                                : String(feature.feature_value)
                            ) : (
                              <span className="text-gray-300 italic">未设置</span>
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
      </Spin>
    </Card>
  );

  // ── 持有者面板 ──
  const holderTab = (
    <Card
      title="物品持有者"
      extra={
        editingHolder ? (
          <div className="flex gap-2">
            <Button onClick={() => setEditingHolder(false)}>取消</Button>
            <Button type="primary" icon={<SaveOutlined />} loading={saving} onClick={handleSaveHolder}>
              保存
            </Button>
          </div>
        ) : (
          <Button icon={<EditOutlined />} onClick={startEditHolder}>
            修改持有者
          </Button>
        )
      }
    >
      {editingHolder ? (
        <div className="flex flex-col gap-4">
          <div>
            <label className="block mb-1 font-medium">持有者类型</label>
            <Select
              className="w-full"
              allowClear
              placeholder="选择持有者类型"
              options={[
                { label: '角色', value: 'character' },
                { label: '场景', value: 'location' },
              ]}
              value={holderType}
              onChange={(v) => {
                setHolderType(v || null);
                setHolderId(null);
              }}
            />
          </div>
          {holderType === 'character' && (
            <div>
              <label className="block mb-1 font-medium">选择角色</label>
              <Select
                className="w-full"
                showSearch
                optionFilterProp="label"
                placeholder="搜索角色..."
                options={characters.map((c) => ({ label: c.name, value: c.id }))}
                value={holderId}
                onChange={(v) => setHolderId(v)}
              />
            </div>
          )}
          {holderType === 'location' && (
            <div>
              <label className="block mb-1 font-medium">场景 ID</label>
              <Input
                placeholder="请输入场景 ID"
                value={holderId || ''}
                onChange={(e) => setHolderId(e.target.value || null)}
              />
            </div>
          )}
        </div>
      ) : (
        <Descriptions column={1}>
          <Descriptions.Item label="持有者类型">
            {currentItem.holder_type ? (
              <Tag>{HOLDER_TYPE_LABEL[currentItem.holder_type] || currentItem.holder_type}</Tag>
            ) : (
              <span className="text-gray-400">无</span>
            )}
          </Descriptions.Item>
          <Descriptions.Item label="持有者 ID">
            {currentItem.holder_id || <span className="text-gray-400">无</span>}
          </Descriptions.Item>
        </Descriptions>
      )}
    </Card>
  );

  const tabItems = [
    { key: 'features', label: '特征', children: featuresTab },
    { key: 'holder', label: '持有者', children: holderTab },
  ];

  return (
    <div className="min-h-screen bg-gray-50">
      {/* ── 顶部栏 ── */}
      <div className="bg-white shadow-sm">
        <div className="max-w-6xl mx-auto px-6 py-4 flex items-center gap-4">
          <Button
            icon={<ArrowLeftOutlined />}
            onClick={() => navigate(`/stories/${storyId}/items`)}
          >
            返回
          </Button>
          <h1 className="text-xl font-bold">
            <CrownOutlined className="mr-2" />
            {currentItem.name} — {currentItem.story_id ? '物品详情' : '物品详情'}
          </h1>
        </div>
      </div>

      {/* ── 主内容区 ── */}
      <div className="max-w-6xl mx-auto px-6 py-6">
        {/* ── 基本信息卡片 ── */}
        <Card
          className="mb-6"
          title="基本信息"
          extra={
            editingInfo ? (
              <div className="flex gap-2">
                <Button onClick={() => setEditingInfo(false)}>取消</Button>
                <Button type="primary" icon={<SaveOutlined />} loading={saving} onClick={handleSaveInfo}>
                  保存
                </Button>
              </div>
            ) : (
              <Button icon={<EditOutlined />} onClick={startEditInfo}>
                编辑
              </Button>
            )
          }
        >
          <Descriptions column={2}>
            <Descriptions.Item label="物品名称">
              {editingInfo ? (
                <Input value={editName} onChange={(e) => setEditName(e.target.value)} size="small" />
              ) : (
                currentItem.name
              )}
            </Descriptions.Item>
            <Descriptions.Item label="物品类型">
              {editingInfo ? (
                <Select
                  className="w-full"
                  options={ITEM_TYPE_OPTIONS}
                  value={editType}
                  onChange={(v) => setEditType(v)}
                  size="small"
                />
              ) : (
                <Tag color={TYPE_COLOR_MAP[currentItem.type || ''] || 'default'}>
                  {TYPE_LABEL_MAP[currentItem.type || ''] || currentItem.type || '未设置'}
                </Tag>
              )}
            </Descriptions.Item>
            <Descriptions.Item label="物品描述" span={2}>
              {editingInfo ? (
                <Input.TextArea
                  value={editDesc}
                  onChange={(e) => setEditDesc(e.target.value)}
                  rows={3}
                />
              ) : (
                currentItem.description || '暂无描述'
              )}
            </Descriptions.Item>
            <Descriptions.Item label="创建时间">
              {currentItem.created_at
                ? new Date(currentItem.created_at).toLocaleString('zh-CN')
                : '-'}
            </Descriptions.Item>
            <Descriptions.Item label="更新时间">
              {currentItem.updated_at
                ? new Date(currentItem.updated_at).toLocaleString('zh-CN')
                : '-'}
            </Descriptions.Item>
          </Descriptions>
        </Card>

        {/* ── Tab 面板 ── */}
        <Tabs defaultActiveKey="features" items={tabItems} />
      </div>
    </div>
  );
}
