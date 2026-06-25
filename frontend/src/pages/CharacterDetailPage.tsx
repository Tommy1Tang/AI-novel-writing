/**
 * 角色详情页面
 *
 * 展示单个角色的完整信息，包括基本信息和特征值。
 * 支持在线编辑角色名称、描述和自定义特征值（EAV 模式）。
 * 标签页包含：特征编辑、关系管理、角色记忆。
 */

import { useEffect, useState } from 'react';
import { useParams, useNavigate } from 'react-router-dom';
import {
  Button,
  Card,
  Spin,
  Descriptions,
  Tag,
  Tabs,
  Input,
  message,
  Empty,
  Modal,
  Select,
  List,
  Popconfirm,
  Rate,
  Badge,
} from 'antd';
import {
  ArrowLeftOutlined,
  EditOutlined,
  SaveOutlined,
  UserOutlined,
  TeamOutlined,
  ClockCircleOutlined,
  PlusOutlined,
  DeleteOutlined,
  LinkOutlined,
} from '@ant-design/icons';
import { useCharacterStore } from '../stores/characterStore';
import { useStoryStore } from '../stores/storyStore';
import type { CharacterFeature, CharacterRelationship, CharacterMemory } from '../api/characterApi';

const TYPE_LABEL_MAP: Record<string, string> = {
  protagonist: '主角',
  npc: 'NPC',
};

const TYPE_COLOR_MAP: Record<string, string> = {
  protagonist: 'blue',
  npc: 'default',
};

const MEMORY_STATUS_MAP: Record<string, { label: string; color: string }> = {
  active: { label: '活跃', color: 'green' },
  faded: { label: '淡忘', color: 'orange' },
  forgotten: { label: '遗忘', color: 'default' },
};

export default function CharacterDetailPage() {
  const { storyId, characterId } = useParams<{ storyId: string; characterId: string }>();
  const navigate = useNavigate();

  const {
    currentCharacter,
    features,
    loading,
    featuresLoading,
    relationships,
    relationshipsLoading,
    memories,
    memoriesLoading,
    characters,
    fetchCurrentCharacter,
    fetchFeatures,
    updateFeatures,
    updateCharacter,
    fetchRelationships,
    createRelationship,
    deleteRelationship,
    fetchMemories,
    createMemory,
    updateMemory,
    deleteMemory,
    updateMemoryStatus,
    fetchCharacters,
    featureDefinitions,
    fetchFeatureDefinitions,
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
  const [editSystemPrompt, setEditSystemPrompt] = useState('');

  // ── 关系管理状态 ──
  const [showAddRelationship, setShowAddRelationship] = useState(false);
  const [newRelationship, setNewRelationship] = useState({
    character_id_2: '',
    relationship_type: '',
    description: '',
  });

  // ── 记忆管理状态 ──
  const [showAddMemory, setShowAddMemory] = useState(false);
  const [newMemory, setNewMemory] = useState({
    content: '',
    tags: [] as string[],
    importance: 5,
  });
  const [editingMemory, setEditingMemory] = useState<CharacterMemory | null>(null);

  // ── 添加特征状态 ──
  const [showAddFeature, setShowAddFeature] = useState(false);
  const [selectedFeatureId, setSelectedFeatureId] = useState('');
  const [newFeatureValue, setNewFeatureValue] = useState('');

  useEffect(() => {
    if (storyId && characterId) {
      fetchStory(storyId);
      fetchCurrentCharacter(storyId, characterId);
      fetchFeatures(storyId, characterId);
      fetchRelationships(storyId, characterId);
      fetchMemories(storyId, characterId);
      fetchCharacters(storyId);
      fetchFeatureDefinitions(storyId);
    }
    return () => clearCurrent();
  }, [storyId, characterId, fetchStory, fetchCurrentCharacter, fetchFeatures, fetchRelationships, fetchMemories, fetchCharacters, fetchFeatureDefinitions, clearCurrent]);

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
    setEditSystemPrompt(currentCharacter.system_prompt || '');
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
        system_prompt: editSystemPrompt.trim() || null,
      });
      message.success('角色信息更新成功');
      setEditingInfo(false);
    } catch {
      message.error('更新失败');
    } finally {
      setSaving(false);
    }
  };

  // ── 添加关系 ──
  const handleAddRelationship = async () => {
    if (!storyId || !characterId) return;
    if (!newRelationship.character_id_2 || !newRelationship.relationship_type) {
      message.warning('请选择目标角色和关系类型');
      return;
    }
    try {
      await createRelationship(storyId, {
        character_id_1: characterId,
        character_id_2: newRelationship.character_id_2,
        relationship_type: newRelationship.relationship_type,
        description: newRelationship.description || undefined,
      });
      message.success('关系创建成功');
      setShowAddRelationship(false);
      setNewRelationship({ character_id_2: '', relationship_type: '', description: '' });
    } catch {
      message.error('创建关系失败');
    }
  };

  // ── 删除关系 ──
  const handleDeleteRelationship = async (relationshipId: string) => {
    if (!storyId) return;
    try {
      await deleteRelationship(storyId, relationshipId);
      message.success('关系删除成功');
    } catch {
      message.error('删除关系失败');
    }
  };

  // ── 添加记忆 ──
  const handleAddMemory = async () => {
    if (!storyId || !characterId) return;
    if (!newMemory.content.trim()) {
      message.warning('请输入记忆内容');
      return;
    }
    try {
      await createMemory(storyId, characterId, {
        content: newMemory.content.trim(),
        tags: newMemory.tags.length > 0 ? newMemory.tags : undefined,
        importance: newMemory.importance,
      });
      message.success('记忆创建成功');
      setShowAddMemory(false);
      setNewMemory({ content: '', tags: [], importance: 5 });
    } catch {
      message.error('创建记忆失败');
    }
  };

  // ── 更新记忆 ──
  const handleUpdateMemory = async () => {
    if (!storyId || !characterId || !editingMemory) return;
    if (!editingMemory.content.trim()) {
      message.warning('请输入记忆内容');
      return;
    }
    try {
      await updateMemory(storyId, characterId, editingMemory.id, {
        content: editingMemory.content.trim(),
        tags: editingMemory.tags || undefined,
        importance: editingMemory.importance,
      });
      message.success('记忆更新成功');
      setEditingMemory(null);
    } catch {
      message.error('更新记忆失败');
    }
  };

  // ── 删除记忆 ──
  const handleDeleteMemory = async (memoryId: string) => {
    if (!storyId || !characterId) return;
    try {
      await deleteMemory(storyId, characterId, memoryId);
      message.success('记忆删除成功');
    } catch {
      message.error('删除记忆失败');
    }
  };

  // ── 更新记忆状态 ──
  const handleUpdateMemoryStatus = async (memoryId: string, status: string) => {
    if (!storyId || !characterId) return;
    try {
      await updateMemoryStatus(storyId, characterId, memoryId, status);
      message.success('状态更新成功');
    } catch {
      message.error('更新状态失败');
    }
  };

  // ── 添加特征 ──
  const handleAddFeature = async () => {
    if (!storyId || !characterId) return;
    if (!selectedFeatureId) {
      message.warning('请选择特征');
      return;
    }
    try {
      await updateFeatures(storyId, characterId, [
        { feature_key: selectedFeatureId, value: newFeatureValue.trim() || null },
      ]);
      message.success('特征添加成功');
      setShowAddFeature(false);
      setSelectedFeatureId('');
      setNewFeatureValue('');
      // 刷新特征列表
      fetchFeatures(storyId, characterId);
    } catch {
      message.error('添加特征失败');
    }
  };

  // ── 获取角色名称 ──
  const getCharacterName = (charId: string) => {
    const char = characters.find((c) => c.id === charId);
    return char?.name || '未知角色';
  };

  // ── 过滤可选角色（排除当前角色） ──
  const availableCharacters = characters.filter((c) => c.id !== characterId);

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
          <div className="flex gap-2">
            <Button icon={<PlusOutlined />} onClick={() => setShowAddFeature(true)}>
              添加特征
            </Button>
            <Button icon={<EditOutlined />} onClick={startEditFeatures}>
              编辑
            </Button>
          </div>
        )
      }
    >
      <Spin spinning={featuresLoading}>
        {features.length === 0 && !isEditing ? (
          <Empty description="暂无特征数据">
            <Button type="primary" icon={<PlusOutlined />} onClick={() => setShowAddFeature(true)}>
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

      {/* 添加特征弹窗 */}
      <Modal
        title="添加特征"
        open={showAddFeature}
        onOk={handleAddFeature}
        onCancel={() => {
          setShowAddFeature(false);
          setSelectedFeatureId('');
          setNewFeatureValue('');
        }}
        okText="添加"
        cancelText="取消"
      >
        <div className="space-y-4">
          <div>
            <label className="block text-sm font-medium mb-1">选择特征</label>
            <Select
              placeholder="请选择要添加的特征"
              value={selectedFeatureId || undefined}
              onChange={(value) => setSelectedFeatureId(value)}
              className="w-full"
              showSearch
              filterOption={(input, option) =>
                (option?.label ?? '').toLowerCase().includes(input.toLowerCase())
              }
              options={featureDefinitions
                .filter((fd) => fd.definition_type === 'feature')
                .map((fd) => {
                  const group = featureDefinitions.find((g) => g.id === fd.parent_id);
                  return {
                    value: fd.id,
                    label: group ? `${group.name} - ${fd.name}` : fd.name,
                  };
                })}
            />
          </div>
          <div>
            <label className="block text-sm font-medium mb-1">特征值</label>
            <Input
              placeholder="请输入特征值"
              value={newFeatureValue}
              onChange={(e) => setNewFeatureValue(e.target.value)}
            />
          </div>
        </div>
      </Modal>
    </Card>
  );

  // ── Tab 内容：关系面板 ──
  const relationshipsTab = (
    <Card
      title="角色关系"
      extra={
        <Button
          type="primary"
          icon={<PlusOutlined />}
          onClick={() => setShowAddRelationship(true)}
        >
          添加关系
        </Button>
      }
    >
      <Spin spinning={relationshipsLoading}>
        {relationships.length === 0 ? (
          <Empty description="暂无关系数据" />
        ) : (
          <List
            dataSource={relationships}
            renderItem={(rel: CharacterRelationship) => {
              const isChar1 = rel.character_id_1 === characterId;
              const otherCharId = isChar1 ? rel.character_id_2 : rel.character_id_1;
              const otherCharName = getCharacterName(otherCharId);

              return (
                <List.Item
                  actions={[
                    <Popconfirm
                      key="delete"
                      title="确定删除此关系吗？"
                      onConfirm={() => handleDeleteRelationship(rel.id)}
                    >
                      <Button type="text" danger icon={<DeleteOutlined />} />
                    </Popconfirm>,
                  ]}
                >
                  <List.Item.Meta
                    avatar={<LinkOutlined className="text-blue-500 text-lg" />}
                    title={
                      <span>
                        <span className="font-medium">{currentCharacter.name}</span>
                        <span className="mx-2 text-gray-400">→</span>
                        <Tag color="blue">{rel.relationship_type}</Tag>
                        <span className="mx-2 text-gray-400">→</span>
                        <span
                          className="font-medium text-blue-600 cursor-pointer hover:underline"
                          onClick={() => navigate(`/stories/${storyId}/characters/${otherCharId}`)}
                        >
                          {otherCharName}
                        </span>
                      </span>
                    }
                    description={rel.description || '暂无描述'}
                  />
                </List.Item>
              );
            }}
          />
        )}
      </Spin>

      {/* 添加关系弹窗 */}
      <Modal
        title="添加角色关系"
        open={showAddRelationship}
        onOk={handleAddRelationship}
        onCancel={() => {
          setShowAddRelationship(false);
          setNewRelationship({ character_id_2: '', relationship_type: '', description: '' });
        }}
        okText="创建"
        cancelText="取消"
      >
        <div className="space-y-4">
          <div>
            <label className="block text-sm font-medium mb-1">目标角色</label>
            <Select
              placeholder="选择目标角色"
              value={newRelationship.character_id_2 || undefined}
              onChange={(value) => setNewRelationship((prev) => ({ ...prev, character_id_2: value }))}
              options={availableCharacters.map((c) => ({ label: c.name, value: c.id }))}
              className="w-full"
            />
          </div>
          <div>
            <label className="block text-sm font-medium mb-1">关系类型</label>
            <Input
              placeholder="请输入关系类型，如：父子、师徒、朋友等"
              value={newRelationship.relationship_type}
              onChange={(e) => setNewRelationship((prev) => ({ ...prev, relationship_type: e.target.value }))}
            />
          </div>
          <div>
            <label className="block text-sm font-medium mb-1">关系描述（可选）</label>
            <Input.TextArea
              placeholder="描述关系的详细情况"
              value={newRelationship.description}
              onChange={(e) => setNewRelationship((prev) => ({ ...prev, description: e.target.value }))}
              rows={3}
            />
          </div>
        </div>
      </Modal>
    </Card>
  );

  // ── Tab 内容：记忆面板 ──
  const memoriesTab = (
    <Card
      title="角色记忆"
      extra={
        <Button
          type="primary"
          icon={<PlusOutlined />}
          onClick={() => setShowAddMemory(true)}
        >
          添加记忆
        </Button>
      }
    >
      <Spin spinning={memoriesLoading}>
        {memories.length === 0 ? (
          <Empty description="暂无记忆数据" />
        ) : (
          <List
            dataSource={memories}
            renderItem={(memory: CharacterMemory) => {
              const statusInfo = MEMORY_STATUS_MAP[memory.status] || { label: memory.status, color: 'default' };

              return (
                <List.Item
                  actions={[
                    <Button
                      key="edit"
                      type="text"
                      icon={<EditOutlined />}
                      onClick={() => setEditingMemory({ ...memory })}
                    />,
                    <Popconfirm
                      key="delete"
                      title="确定删除此记忆吗？"
                      onConfirm={() => handleDeleteMemory(memory.id)}
                    >
                      <Button type="text" danger icon={<DeleteOutlined />} />
                    </Popconfirm>,
                  ]}
                >
                  <List.Item.Meta
                    avatar={<ClockCircleOutlined className="text-purple-500 text-lg" />}
                    title={
                      <div className="flex items-center gap-2">
                        <span className="line-clamp-1">{memory.content}</span>
                        <Badge status={statusInfo.color as any} text={statusInfo.label} />
                      </div>
                    }
                    description={
                      <div className="space-y-1">
                        <div className="flex items-center gap-2">
                          <span className="text-xs text-gray-400">重要性：</span>
                          <Rate disabled value={memory.importance} count={10} className="text-xs" />
                        </div>
                        {memory.tags && memory.tags.length > 0 && (
                          <div className="flex gap-1">
                            {memory.tags.map((tag, idx) => (
                              <Tag key={idx} className="text-xs">
                                {tag}
                              </Tag>
                            ))}
                          </div>
                        )}
                        {memory.created_chapter && (
                          <span className="text-xs text-gray-400">第 {memory.created_chapter} 章</span>
                        )}
                      </div>
                    }
                  />
                  <Select
                    size="small"
                    value={memory.status}
                    onChange={(value) => handleUpdateMemoryStatus(memory.id, value)}
                    options={[
                      { label: '活跃', value: 'active' },
                      { label: '淡忘', value: 'faded' },
                      { label: '遗忘', value: 'forgotten' },
                    ]}
                    className="w-20"
                  />
                </List.Item>
              );
            }}
          />
        )}
      </Spin>

      {/* 添加记忆弹窗 */}
      <Modal
        title="添加角色记忆"
        open={showAddMemory}
        onOk={handleAddMemory}
        onCancel={() => {
          setShowAddMemory(false);
          setNewMemory({ content: '', tags: [], importance: 5 });
        }}
        okText="创建"
        cancelText="取消"
      >
        <div className="space-y-4">
          <div>
            <label className="block text-sm font-medium mb-1">记忆内容</label>
            <Input.TextArea
              placeholder="描述角色的记忆内容"
              value={newMemory.content}
              onChange={(e) => setNewMemory((prev) => ({ ...prev, content: e.target.value }))}
              rows={4}
            />
          </div>
          <div>
            <label className="block text-sm font-medium mb-1">重要性 (1-10)</label>
            <Rate
              count={10}
              value={newMemory.importance}
              onChange={(value) => setNewMemory((prev) => ({ ...prev, importance: value }))}
            />
          </div>
          <div>
            <label className="block text-sm font-medium mb-1">标签（可选，按回车添加）</label>
            <Select
              mode="tags"
              placeholder="输入标签后按回车"
              value={newMemory.tags}
              onChange={(value) => setNewMemory((prev) => ({ ...prev, tags: value }))}
              className="w-full"
            />
          </div>
        </div>
      </Modal>

      {/* 编辑记忆弹窗 */}
      <Modal
        title="编辑角色记忆"
        open={!!editingMemory}
        onOk={handleUpdateMemory}
        onCancel={() => setEditingMemory(null)}
        okText="保存"
        cancelText="取消"
      >
        {editingMemory && (
          <div className="space-y-4">
            <div>
              <label className="block text-sm font-medium mb-1">记忆内容</label>
              <Input.TextArea
                value={editingMemory.content}
                onChange={(e) => setEditingMemory((prev) => prev ? { ...prev, content: e.target.value } : null)}
                rows={4}
              />
            </div>
            <div>
              <label className="block text-sm font-medium mb-1">重要性 (1-10)</label>
              <Rate
                count={10}
                value={editingMemory.importance}
                onChange={(value) => setEditingMemory((prev) => prev ? { ...prev, importance: value } : null)}
              />
            </div>
            <div>
              <label className="block text-sm font-medium mb-1">标签（可选，按回车添加）</label>
              <Select
                mode="tags"
                value={editingMemory.tags || []}
                onChange={(value) => setEditingMemory((prev) => prev ? { ...prev, tags: value } : null)}
                className="w-full"
              />
            </div>
          </div>
        )}
      </Modal>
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
              <Tag color={TYPE_COLOR_MAP[currentCharacter.type] || 'default'}>
                {TYPE_LABEL_MAP[currentCharacter.type] || currentCharacter.type}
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
            <Descriptions.Item label="角色提示词(System Prompt)" span={2}>
              {editingInfo ? (
                <Input.TextArea
                  value={editSystemPrompt}
                  onChange={(e) => setEditSystemPrompt(e.target.value)}
                  rows={6}
                />
              ) : (
                currentCharacter.system_prompt
                  ? (currentCharacter.system_prompt.length > 100
                    ? currentCharacter.system_prompt.slice(0, 100) + '...'
                    : currentCharacter.system_prompt)
                  : '暂无提示词'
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
