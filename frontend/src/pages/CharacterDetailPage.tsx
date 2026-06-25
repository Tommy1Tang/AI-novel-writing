/**
 * 角色详情页面
 *
 * ═══════════════════════════════════════════════
 * 展示单个角色的完整信息，包含三个功能标签页。
 * 这是 EAV（Entity-Attribute-Value）模式的前端实现。
 *
 * ### EAV 模式说明
 *
 * 角色的特征（Attributes）不是通过固定的数据库字段存储的，
 * 而是以「特征定义 + 特征值」的灵活方式存储。
 * 这种方式允许用户为不同故事的角色自定义任意属性。
 *
 * 数据模型：
 *   feature_definitions → 定义特征的结构（名称、类型、所属组）
 *   entity_features    → 存储实际的特征值（关联到具体的角色）
 *
 * ### 三个标签页
 *
 * 1. 特征（features）：
 *    - 按特征组分组的特征值列表
 *    - 支持在线编辑特征值
 *    - 支持添加新的特征（从已有特征定义中选择）
 *
 * 2. 关系（relationships）：
 *    - 当前角色与其他角色的关系网络
 *    - 支持创建、删除关系
 *    - 关系类型可自定义（如：父子、师徒、朋友）
 *
 * 3. 记忆（memories）：
 *    - 角色的记忆列表，支持多个重要性等级
 *    - 记忆有三种状态：活跃、淡忘、遗忘
 *    - 支持 CRUD 操作和重要性评分
 *
 * ### Ant Design 使用
 *
 * 本页面大量使用 Ant Design 组件：
 * - Card: 信息卡片容器
 * - Descriptions: 键值对信息展示
 * - Tabs: 标签页切换
 * - Modal: 弹窗（添加特征/关系/记忆）
 * - Select: 下拉选择器
 * - List: 关系/记忆列表
 * - Rate: 重要性评分星星
 * - Spin: 加载动画
 * - message: 操作反馈提示
 */

// ── React Hooks ──
// useEffect: 加载角色数据（组件挂载时）
// useState:  管理多个编辑状态和弹窗状态
import { useEffect, useState } from 'react';
// ── React Router ──
// useParams: 从 URL 提取 storyId 和 characterId
// useNavigate: 编程式导航
import { useParams, useNavigate } from 'react-router-dom';
// ── Ant Design 组件 ──
// 构建管理后台常用的 UI 组件库
import {
  Button,        // 按钮
  Card,          // 卡片容器
  Spin,          // 加载动画
  Descriptions,  // 描述列表（键值对展示）
  Tag,           // 标签
  Tabs,          // 标签页
  Input,         // 输入框
  message,       // 消息提示
  Empty,         // 空状态
  Modal,         // 弹窗
  Select,        // 下拉选择器
  List,          // 列表
  Popconfirm,    // 确认弹窗
  Rate,          // 评分组件
  Badge,         // 徽标
} from 'antd';
// ── Ant Design 图标 ──
import {
  ArrowLeftOutlined,       // 返回箭头
  EditOutlined,            // 编辑图标
  SaveOutlined,            // 保存图标
  UserOutlined,            // 用户图标
  TeamOutlined,            // 团队图标
  ClockCircleOutlined,     // 时钟图标
  PlusOutlined,            // 添加图标
  DeleteOutlined,          // 删除图标
  LinkOutlined,            // 链接图标
} from '@ant-design/icons';
// ── Zustand Store ──
// useCharacterStore: 角色数据的管理（包含特征、关系、记忆）
import { useCharacterStore } from '../stores/characterStore';
// useStoryStore: 故事元数据
import { useStoryStore } from '../stores/storyStore';
// ── 类型定义 ──
import type { CharacterFeature, CharacterRelationship, CharacterMemory } from '../api/characterApi';

// ── 常量映射：角色类型 → 中文标签 ──
// 用于在 UI 中显示用户友好的中文名称
const TYPE_LABEL_MAP: Record<string, string> = {
  protagonist: '主角',
  npc: 'NPC',
};

// ── 常量映射：角色类型 → Ant Design Tag 颜色 ──
// Tag 组件使用 color 属性控制颜色
const TYPE_COLOR_MAP: Record<string, string> = {
  protagonist: 'blue',
  npc: 'default',
};

// ── 常量映射：记忆状态 → 中文标签 + 颜色 ──
// 记忆有三种状态，用于 Badge 和 Select 组件展示
const MEMORY_STATUS_MAP: Record<string, { label: string; color: string }> = {
  active: { label: '活跃', color: 'green' },
  faded: { label: '淡忘', color: 'orange' },
  forgotten: { label: '遗忘', color: 'default' },
};

export default function CharacterDetailPage() {
  // ── URL 路由参数 ──
  // 从 /stories/:storyId/characters/:characterId 中提取
  const { storyId, characterId } = useParams<{ storyId: string; characterId: string }>();
  const navigate = useNavigate();

  // ═══════════════════════════════════════════════
  // Zustand Store 解构
  // useCharacterStore：角色相关的全局状态和方法（大量 API 调用）
  // ═══════════════════════════════════════════════
  const {
    // ── 状态数据 ──
    currentCharacter,    // 当前查看的角色详情
    features,            // 角色的特征值列表（EAV）
    loading,             // 角色基本数据加载中
    featuresLoading,     // 特征加载中
    relationships,       // 角色关系列表
    relationshipsLoading, // 关系加载中
    memories,            // 角色记忆列表
    memoriesLoading,     // 记忆加载中
    characters,          // 当前故事的所有角色（用于关系选择）
    featureDefinitions,  // 特征定义列表（用于添加新特征）

    // ── 操作方法 ──
    fetchCurrentCharacter,   // 加载角色基本信息
    fetchFeatures,           // 加载角色特征值
    updateFeatures,          // 更新/保存特征值
    updateCharacter,         // 更新角色基本信息（名称、描述、System Prompt）
    fetchRelationships,      // 加载关系列表
    createRelationship,      // 创建新关系
    deleteRelationship,      // 删除关系
    fetchMemories,           // 加载记忆列表
    createMemory,            // 创建新记忆
    updateMemory,            // 更新记忆
    deleteMemory,            // 删除记忆
    updateMemoryStatus,      // 更新记忆状态（活跃/淡忘/遗忘）
    fetchCharacters,         // 加载所有角色（用于关系选择器）
    fetchFeatureDefinitions, // 加载特征定义
    clearCurrent,            // 清理当前角色数据（组件卸载时）
  } = useCharacterStore();

  // useStoryStore：仅用于获取当前故事名称
  const { currentStory, fetchStory } = useStoryStore();

  // ═══════════════════════════════════════════════
  // 本地状态（组件级别的 useState）
  // 每个状态对应一种操作模式：编辑、添加、删除
  // ═══════════════════════════════════════════════

  // ── 特征编辑状态 ──
  const [editingFeatures, setEditingFeatures] = useState<Record<string, string>>({}); // 编辑中的特征值 KV 键值对
  const [isEditing, setIsEditing] = useState(false);   // 是否处于特征编辑模式
  const [saving, setSaving] = useState(false);         // 是否正在保存中（防重复提交）

  // ── 角色基本信息编辑 ──
  const [editingInfo, setEditingInfo] = useState(false); // 是否处于信息编辑模式
  const [editName, setEditName] = useState('');          // 编辑中的角色名称
  const [editDesc, setEditDesc] = useState('');          // 编辑中的角色描述
  const [editSystemPrompt, setEditSystemPrompt] = useState(''); // 编辑中的 System Prompt

  // ── 关系管理状态 ──
  const [showAddRelationship, setShowAddRelationship] = useState(false);
  const [newRelationship, setNewRelationship] = useState({
    character_id_2: '',      // 目标角色 ID
    relationship_type: '',   // 关系类型（如：父子、师徒）
    description: '',         // 关系描述（可选）
  });

  // ── 记忆管理状态 ──
  const [showAddMemory, setShowAddMemory] = useState(false);
  const [newMemory, setNewMemory] = useState({
    content: '',       // 记忆内容
    tags: [] as string[], // 记忆标签
    importance: 5,     // 重要性（1-10）
  });
  const [editingMemory, setEditingMemory] = useState<CharacterMemory | null>(null); // 正在编辑的记忆

  // ── 添加特征状态 ──
  const [showAddFeature, setShowAddFeature] = useState(false);
  const [selectedFeatureId, setSelectedFeatureId] = useState(''); // 选中的特征定义 ID
  const [newFeatureValue, setNewFeatureValue] = useState('');     // 新特征的值

  // ═══════════════════════════════════════════════
  // useEffect：初始化加载所有角色相关数据
  //
  // 组件挂载时，并行加载 7 类数据：
  // 1. 故事信息（currentStory）
  // 2. 角色基本信息（currentCharacter）
  // 3. 特征值（features）
  // 4. 关系列表（relationships）
  // 5. 记忆列表（memories）
  // 6. 所有角色（characters，用于关系选择器）
  // 7. 特征定义（featureDefinitions，用于添加特征）
  //
  // 清理函数：组件卸载时调用 clearCurrent() 清空 store 数据
  // ═══════════════════════════════════════════════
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

  // ═══════════════════════════════════════════════
  // 数据处理逻辑
  // ═══════════════════════════════════════════════

  // ── 特征按组分组的计算 ──
  // 将 features 数组转换为按 group_name 分组的对象。
  // 这是一个「派生状态」—— 从 features 数组计算得出，无需额外 useState。
  // 结构：{ "基础信息": [feature1, feature2], "外貌": [feature3, ...] }
  const groupedFeatures: Record<string, CharacterFeature[]> = {};
  features.forEach((f) => {
    const group = f.group_name || '未分组';
    if (!groupedFeatures[group]) groupedFeatures[group] = [];
    groupedFeatures[group].push(f);
  });

  // ═══════════════════════════════════════════════
  // 事件处理函数
  // ═══════════════════════════════════════════════

  // ── 开始编辑特征 ──
  // 将当前特征值复制到一个可变的 editingFeatures 字典中，
  // 然后在 UI 上切换到编辑模式。
  const startEditFeatures = () => {
    const map: Record<string, string> = {};
    features.forEach((f) => {
      map[f.feature_key] = f.value || '';
    });
    setEditingFeatures(map);
    setIsEditing(true);
  };

  // ── 保存特征 ──
  // 将 editingFeatures 字典转换为 API 需要的格式并调用 updateFeatures。
  // 每个条目包含 feature_key 和 value，value 为 null 时表示清空。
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
  // 将当前角色数据填入编辑表单的初始值。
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
  // 创建一个从当前角色到目标角色的新关系。
  // character_id_1 是当前角色，character_id_2 是目标角色。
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
  // 使用 Popconfirm 确认后调用 API 删除。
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
  // 创建新的角色记忆，包含内容、标签和重要性评分。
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
  // 编辑已有记忆的内容/标签/重要性。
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
  // 记忆有三种状态：active（活跃）/ faded（淡忘）/ forgotten（遗忘）
  // 状态影响记忆在 LLM 上下文中的权重。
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
  // 从特征定义中选择一个特征，赋值为指定的值。
  // feature_key 是特征定义的 ID，value 是用户输入的值。
  // 添加成功后刷新特征列表以展示新数据。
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
  // 根据 ID 从 characters 数组中查找名称，用于关系列表展示。
  const getCharacterName = (charId: string) => {
    const char = characters.find((c) => c.id === charId);
    return char?.name || '未知角色';
  };

  // ── 过滤可选角色（排除当前角色） ──
  // 在创建关系时，不能选择自己作为目标角色。
  const availableCharacters = characters.filter((c) => c.id !== characterId);

  // ── 条件渲染：加载中状态 ──
  // loading 来自 useCharacterStore，表示角色基本数据正在从 API 加载
  if (loading || !currentCharacter) {
    return (
      <div className="min-h-screen flex items-center justify-center">
        <Spin size="large" />
      </div>
    );
  }

  // ═══════════════════════════════════════════════
  // Tab 内容定义（三个标签页）
  // 每个标签页是一个独立的 React 元素，通过 Ant Design Tabs 组件组织。
  // 这种「在渲染前定义变量」的模式让 JSX 更清晰。
  // ═══════════════════════════════════════════════

  // ── Tab 1：特征面板 ──
  // 核心功能：展示和编辑角色的 EAV 特征。
  // 编辑模式与非编辑模式切换显示不同 UI（Input vs 纯文本）。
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

  // ── Tab 2：关系面板 ──
  // 展示当前角色与其他角色的关系网络。
  // 每条关系显示：当前角色 → 关系类型 → 目标角色
  // 目标角色名称可点击跳转到其详情页。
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

  // ── Tab 3：记忆面板 ──
  // 管理角色的记忆条目，支持 CRUD 和状态流转。
  // 每条记忆包含：内容、重要性评分（1-10 星）、标签、状态。
  // 状态通过右侧 Select 组件切换，重要性通过 Rate 星星组件展示。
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

  // ── Tab 配置 ──
  // Ant Design Tabs 组件的 items 数组，定义三个标签页。
  // defaultActiveKey="features" 表示默认显示「特征」标签。
  const tabItems = [
    { key: 'features', label: '特征', children: featuresTab },
    { key: 'relationships', label: <span><TeamOutlined /> 关系</span>, children: relationshipsTab },
    { key: 'memories', label: <span><ClockCircleOutlined /> 记忆</span>, children: memoriesTab },
  ];

  // ═════════════════════════════════════════════════════════
  // 渲染（JSX）
  // 整体结构：
  // ┌──────────────────────────────────────────────┐
  // │  顶部栏（返回 + 角色名称 + 故事名称）          │
  // ├──────────────────────────────────────────────┤
  // │  主内容                                     │
  // │  ├── 基本信息卡片（Descriptions 组件）         │
  // │  │   ├── 角色名称（可编辑）                   │
  // │  │   ├── 角色类型（Tag 展示）                 │
  // │  │   ├── 角色描述（可编辑）                   │
  // │  │   ├── System Prompt（可编辑）             │
  // │  │   └── 创建/更新时间                       │
  // │  └── Ant Design Tabs（三个标签页）            │
  // │       ├── 特征（编辑/添加）                   │
  // │       ├── 关系（添加/删除）                   │
  // │       └── 记忆（CRUD + 状态切换）            │
  // └──────────────────────────────────────────────┘
  // ═════════════════════════════════════════════════════════
  return (
    <div className="min-h-screen bg-gray-50">
      {/* ── 顶部栏 ──
           左：返回按钮（跳转回角色列表）
           中：当前角色名称 + 故事名称 */}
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
        {/* ── 基本信息卡片 ──
             使用 Ant Design Card 包装，title 为「基本信息」
             extra 控制编辑/保存模式切换（条件渲染）
             使用 Descriptions 组件展示键值对信息
             column={2} 表示两列布局 */}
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
              {/* System Prompt：AI 生成章节时用于角色扮演的提示词。
                  非编辑模式显示前 100 字符，过长时截断加省略号。 */}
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
              {/* 时间戳格式化：使用 toLocaleString('zh-CN') 转为中文时间格式 */}
              {new Date(currentCharacter.created_at).toLocaleString('zh-CN')}
            </Descriptions.Item>
            <Descriptions.Item label="更新时间">
              {new Date(currentCharacter.updated_at).toLocaleString('zh-CN')}
            </Descriptions.Item>
          </Descriptions>
        </Card>

        {/* ── 三个标签页（特征 / 关系 / 记忆） ──
             defaultActiveKey="features" 默认展示特征标签
             items 数组由上方 tabItems 定义 */}
        <Tabs defaultActiveKey="features" items={tabItems} />
      </div>
    </div>
  );
}
