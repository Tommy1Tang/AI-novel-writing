/**
 * 角色详情页面
 *
 * 展示单个角色的完整信息，包括基本信息和特征值。
 * 支持在线编辑角色名称、描述和自定义特征值（EAV 模式）。
 * 标签页包含：特征编辑、关系管理（Phase 3）、角色记忆（Phase 3）。
 */

import { useEffect, useState } from 'react';
import { useParams, useNavigate } from 'react-router-dom';
import { Button, Card, Spin, Descriptions, Tag, Tabs, Input, message, Empty } from 'antd';
import {
  ArrowLeftOutlined,
  EditOutlined,
  SaveOutlined,
  UserOutlined,
  TeamOutlined,
  ClockCircleOutlined,
} from '@ant-design/icons';
import { useCharacterStore } from '../stores/characterStore';
import { useStoryStore } from '../stores/storyStore';
import type { CharacterFeature } from '../api/characterApi';

const TYPE_LABEL_MAP: Record<string, string> = {
  protagonist: '主角',
  antagonist: '反派',
  supporting: '配角',
  npc: 'NPC',
};

const TYPE_COLOR_MAP: Record<string, string> = {
  protagonist: 'blue',
  antagonist: 'red',
  supporting: 'green',
  npc: 'default',
};

export default function CharacterDetailPage() {
  const { storyId, characterId } = useParams<{ storyId: string; characterId: string }>();
  const navigate = useNavigate();

  const {
    currentCharacter,
    features,
    loading,
    featuresLoading,
    fetchCurrentCharacter,
    fetchFeatures,
    updateFeatures,
    updateCharacter,
    clearCurrent,
  } = useCharacterStore();
  const { currentStory, fetchStory } = useStoryStore();

  // ── 特征编辑状态 ──
  const [editingFeatures, setEditingFeatures] = useState<Record<string, string>>({});
  const [isEditing, setIsEditing] = useState(false);
  const [saving, setSaving] = useState(false);

  // ── 角色信息编辑 ──
  const [editingInfo, setEditingInfo] = useState(false);
  const [editName, setEditName] = useState('');
  const [editDesc, setEditDesc] = useState('');

  useEffect(() => {
    if (storyId && characterId) {
      fetchStory(storyId);
      fetchCurrentCharacter(storyId, characterId);
      fetchFeatures(storyId, characterId);
    }
    return () => clearCurrent();
  }, [storyId, characterId, fetchStory, fetchCurrentCharacter, fetchFeatures, clearCurrent]);

  // ── 特征按组分组 ──
  const groupedFeatures: Record<string, CharacterFeature[]> = {};
  features.forEach((f) => {
    const group = f.group_name || '未分组';
    if (!groupedFeatures[group]) groupedFeatures[group] = [];
    groupedFeatures[group].push(f);
  });

  // ── 开始编辑特征 ──
  const startEditFeatures = () => {
    const map: Record<string, string> = {};
    features.forEach((f) => {
      map[f.feature_key] = f.value || '';
    });
    setEditingFeatures(map);
    setIsEditing(true);
  };

  // ── 保存特征 ──
  const handleSaveFeatures = async () => {
    if (!storyId || !characterId) return;
    setSaving(true);
    try {
      const items = Object.entries(editingFeatures).map(([feature_key, value]) => ({
        feature_key,
        value: value || null,
      }));
      await updateFeatures(storyId, characterId, items);
      message.success('特征保存成功');
      setIsEditing(false);
    } catch {
      message.error('保存失败');
    } finally {
      setSaving(false);
    }
  };

  // ── 开始编辑角色信息 ──
  const startEditInfo = () => {
    if (!currentCharacter) return;
    setEditName(currentCharacter.name);
    setEditDesc(currentCharacter.description || '');
    setEditingInfo(true);
  };

  // ── 保存角色信息 ──
  const handleSaveInfo = async () => {
    if (!storyId || !characterId) return;
    if (!editName.trim()) {
      message.warning('角色名称不能为空');
      return;
    }
    setSaving(true);
    try {
      await updateCharacter(storyId, characterId, {
        name: editName.trim(),
        description: editDesc.trim() || null,
      });
      message.success('角色信息更新成功');
      setEditingInfo(false);
    } catch {
      message.error('更新失败');
    } finally {
      setSaving(false);
    }
  };

  if (loading || !currentCharacter) {
    return (
      <div className="min-h-screen flex items-center justify-center">
        <Spin size="large" />
      </div>
    );
  }

  // ── Tab 内容：特征面板 ──
  const featuresTab = (
    <Card
      title="角色特征"
      extra={
        isEditing ? (
          <div className="flex gap-2">
            <Button onClick={() => setIsEditing(false)}>取消</Button>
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
        {features.length === 0 && !isEditing ? (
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
                    <div key={feature.feature_id || feature.feature_key} className="flex items-start gap-3">
                      <span className="shrink-0 w-24 text-sm text-gray-600 pt-1.5">
                        {feature.feature_name}
                      </span>
                      <div className="flex-1">
                        {isEditing ? (
                          <Input
                            size="small"
                            value={editingFeatures[feature.feature_key] || ''}
                            onChange={(e) =>
                              setEditingFeatures((prev) => ({
                                ...prev,
                                [feature.feature_key]: e.target.value,
                              }))
                            }
                            placeholder={`输入${feature.feature_name}`}
                          />
                        ) : (
                          <span className="text-sm">
                            {feature.value || (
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

  // ── Tab 内容：关系面板 ──
  const relationshipsTab = (
    <Card title="角色关系">
      <Empty description="关系管理功能将在 Phase 3 实现" />
    </Card>
  );

  // ── Tab 内容：记忆面板 ──
  const memoriesTab = (
    <Card title="角色记忆">
      <div className="flex items-center gap-2 text-gray-400 mb-4">
        <ClockCircleOutlined />
        <span>记忆功能将在 Phase 3 实现</span>
      </div>
      <p className="text-gray-500">
        此功能将包括角色记忆提取、记忆衰减、重要记忆标记等，用于在 AI 对话中保持角色的一致性。
      </p>
    </Card>
  );

  const tabItems = [
    { key: 'features', label: '特征', children: featuresTab },
    { key: 'relationships', label: <span><TeamOutlined /> 关系</span>, children: relationshipsTab },
    { key: 'memories', label: <span><ClockCircleOutlined /> 记忆</span>, children: memoriesTab },
  ];

  return (
    <div className="min-h-screen bg-gray-50">
      {/* ── 顶部栏 ── */}
      <div className="bg-white shadow-sm">
        <div className="max-w-6xl mx-auto px-6 py-4 flex items-center gap-4">
          <Button
            icon={<ArrowLeftOutlined />}
            onClick={() => navigate(`/stories/${storyId}/characters`)}
          >
            返回
          </Button>
          <h1 className="text-xl font-bold">
            <UserOutlined className="mr-2" />
            {currentCharacter.name} — {currentStory?.name || '角色详情'}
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
            <Descriptions.Item label="角色名称">
              {editingInfo ? (
                <Input value={editName} onChange={(e) => setEditName(e.target.value)} size="small" />
              ) : (
                currentCharacter.name
              )}
            </Descriptions.Item>
            <Descriptions.Item label="角色类型">
              <Tag color={TYPE_COLOR_MAP[currentCharacter.character_type] || 'default'}>
                {TYPE_LABEL_MAP[currentCharacter.character_type] || currentCharacter.character_type}
              </Tag>
            </Descriptions.Item>
            <Descriptions.Item label="角色描述" span={2}>
              {editingInfo ? (
                <Input.TextArea
                  value={editDesc}
                  onChange={(e) => setEditDesc(e.target.value)}
                  rows={3}
                />
              ) : (
                currentCharacter.description || '暂无描述'
              )}
            </Descriptions.Item>
            <Descriptions.Item label="创建时间">
              {new Date(currentCharacter.created_at).toLocaleString('zh-CN')}
            </Descriptions.Item>
            <Descriptions.Item label="更新时间">
              {new Date(currentCharacter.updated_at).toLocaleString('zh-CN')}
            </Descriptions.Item>
          </Descriptions>
        </Card>

        {/* ── Tab 面板 ── */}
        <Tabs defaultActiveKey="features" items={tabItems} />
      </div>
    </div>
  );
}
