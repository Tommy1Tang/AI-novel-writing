/**
 * 特征管理页面
 *
 * 管理故事下的特征定义和特征组关系。
 * 支持：
 * - 创建/编辑/删除特征组（支持嵌套）
 * - 创建/编辑/删除特征
 * - 将特征绑定到特征组（支持一对多）
 * - 按类型筛选（角色/场景/物品）
 */

import { useEffect, useState, useRef } from 'react';
import { useParams, useNavigate } from 'react-router-dom';
import {
  Button,
  Card,
  Spin,
  Tree,
  Modal,
  Input,
  Select,
  message,
  Empty,
  Popconfirm,
  Tag,
  Tabs,
  List,
  Transfer,
} from 'antd';
import {
  ArrowLeftOutlined,
  PlusOutlined,
  DeleteOutlined,
  EditOutlined,
  AppstoreOutlined,
  TeamOutlined,
  EnvironmentOutlined,
  ToolOutlined,
  FolderOutlined,
  FileOutlined,
  LinkOutlined,
  DisconnectOutlined,
  ImportOutlined,
  DownloadOutlined,
} from '@ant-design/icons';
import { useFeatureStore } from '../stores/featureStore';
import { useStoryStore } from '../stores/storyStore';
import type { FeatureDefinition, FeatureGroupTree, FeatureGroupFeatureBinding } from '../api/featureApi';

const APPLIES_TO_OPTIONS = [
  { label: '角色', value: 'character', icon: <TeamOutlined /> },
  { label: '场景', value: 'location', icon: <EnvironmentOutlined /> },
  { label: '物品', value: 'item', icon: <ToolOutlined /> },
];

const DATA_TYPE_OPTIONS = [
  { label: '文本', value: 'text' },
  { label: '数字', value: 'number' },
  { label: '布尔值', value: 'boolean' },
  { label: '枚举', value: 'enum' },
  { label: '列表', value: 'list' },
];

const APPLIES_TO_COLOR_MAP: Record<string, string> = {
  character: 'blue',
  location: 'green',
  item: 'orange',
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

  // ── 筛选状态 ──
  const [filterType, setFilterType] = useState<string>('character');

  // ── 选中状态 ──
  const [selectedGroupId, setSelectedGroupId] = useState<string | null>(null);
  const [selectedFeatureId, setSelectedFeatureId] = useState<string | null>(null);

  // ── 创建特征组弹窗 ──
  const [showCreateGroup, setShowCreateGroup] = useState(false);
  const [newGroup, setNewGroup] = useState({
    name: '',
    description: '',
    applies_to: ['character'] as string[],
    parent_id: null as string | null,
  });

  // ── 创建特征弹窗 ──
  const [showCreateFeature, setShowCreateFeature] = useState(false);
  const [newFeature, setNewFeature] = useState({
    name: '',
    description: '',
    data_type: 'text',
  });

  // ── 绑定特征弹窗 ──
  const [showBindFeature, setShowBindFeature] = useState(false);
  const [transferTargetKeys, setTransferTargetKeys] = useState<string[]>([]);

  // ── 编辑弹窗 ──
  const [editingItem, setEditingItem] = useState<FeatureDefinition | null>(null);

  // ── 批量导入状态 ──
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

  // ── 创建特征组 ──
  const handleCreateGroup = async () => {
    if (!storyId) return;
    if (!newGroup.name.trim()) {
      message.warning('请输入特征组名称');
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
      message.success('特征组创建成功');
      setShowCreateGroup(false);
      setNewGroup({ name: '', description: '', applies_to: [filterType], parent_id: null });
      fetchGroupTree(storyId, filterType);
    } catch {
      message.error('创建特征组失败');
    }
  };

  // ── 创建特征 ──
  const handleCreateFeature = async () => {
    if (!storyId) return;
    if (!newFeature.name.trim()) {
      message.warning('请输入特征名称');
      return;
    }
    try {
      await createDefinition(storyId, {
        name: newFeature.name.trim(),
        definition_type: 'feature',
        description: newFeature.description.trim() || undefined,
        data_type: newFeature.data_type,
      });
      message.success('特征创建成功');
      setShowCreateFeature(false);
      setNewFeature({ name: '', description: '', data_type: 'text' });
      fetchDefinitions(storyId, 'feature');
    } catch {
      message.error('创建特征失败');
    }
  };

  // ── 绑定特征到组 ──
  const handleBindFeature = async () => {
    if (!storyId || !selectedGroupId) return;
    try {
      await updateGroupFeatures(storyId, selectedGroupId, transferTargetKeys);
      message.success('特征绑定成功');
      setShowBindFeature(false);
      setTransferTargetKeys([]);
    } catch {
      message.error('绑定特征失败');
    }
  };

  // ── 解绑特征 ──
  const handleUnbindFeature = async (featureId: string) => {
    if (!storyId || !selectedGroupId) return;
    try {
      await unbindFeature(storyId, selectedGroupId, featureId);
      message.success('特征解绑成功');
    } catch {
      message.error('解绑特征失败');
    }
  };

  // ── 删除特征定义 ──
  const handleDeleteDefinition = async (featureId: string, name: string) => {
    if (!storyId) return;
    try {
      await deleteDefinition(storyId, featureId);
      message.success(`特征「${name}」已删除`);
      if (selectedGroupId === featureId) {
        setSelectedGroupId(null);
      }
    } catch {
      message.error('删除特征失败');
    }
  };

  // ── 批量导入 ──
  const handleImport = async (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    if (!file || !storyId) return;
    setImporting(true);
    try {
      const result = await importDefinitions(storyId, file);
      message.success(`导入完成：成功 ${result.imported} 个，跳过 ${result.skipped} 个`);
    } catch {
      message.error('导入失败，请检查文件格式');
    } finally {
      setImporting(false);
      if (fileInputRef.current) fileInputRef.current.value = '';
    }
  };

  // ── 下载特征导入模板 ──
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

  // ── 开始编辑 ──
  const startEdit = (item: FeatureDefinition) => {
    setEditingItem(item);
    setEditName(item.name);
    setEditDescription(item.description || '');
  };

  // ── 保存编辑 ──
  const handleSaveEdit = async () => {
    if (!storyId || !editingItem) return;
    if (!editName.trim()) {
      message.warning('名称不能为空');
      return;
    }
    try {
      await updateDefinition(storyId, editingItem.id, {
        name: editName.trim(),
        description: editDescription.trim() || null,
      });
      message.success('更新成功');
      setEditingItem(null);
      fetchGroupTree(storyId, filterType);
      fetchDefinitions(storyId, 'feature');
    } catch {
      message.error('更新失败');
    }
  };

  // ── 转换树形数据为 Tree 组件格式 ──
  const convertToTreeData = (groups: FeatureGroupTree[]): any[] => {
    return groups.map((group) => ({
      key: group.id,
      title: (
        <div className="flex items-center gap-2">
          <FolderOutlined className="text-yellow-500" />
          <span>{group.name}</span>
          <Tag color={APPLIES_TO_COLOR_MAP[group.applies_to[0]] || 'default'}>
            {APPLIES_TO_LABEL_MAP[group.applies_to[0]] || group.applies_to[0]}
          </Tag>
        </div>
      ),
      children: group.children ? convertToTreeData(group.children) : [],
    }));
  };

  // ── 过滤可绑定的特征（排除已绑定的） ──
  const availableFeatures = definitions.filter(
    (f) => !currentGroupFeatures.some((gf) => gf.feature_id === f.id)
  );

  // ── 获取选中特征组的信息 ──
  const selectedGroup = definitions.find((d) => d.id === selectedGroupId);

  return (
    <div className="min-h-screen bg-gray-50">
      {/* ── 顶部栏 ── */}
      <div className="bg-white shadow-sm">
        <div className="max-w-7xl mx-auto px-6 py-4 flex items-center gap-4">
          <Button
            icon={<ArrowLeftOutlined />}
            onClick={() => navigate(`/stories/${storyId}`)}
          >
            返回
          </Button>
          <h1 className="text-xl font-bold">
            <AppstoreOutlined className="mr-2" />
            特征管理 — {currentStory?.name || '加载中...'}
          </h1>
        </div>
      </div>

      {/* ── 主内容区 ── */}
      <div className="max-w-7xl mx-auto px-6 py-6">
        {/* ── 类型筛选 ── */}
        <Card className="mb-6">
          <div className="flex items-center gap-4">
            <span className="font-medium">特征类型：</span>
            <Select
              value={filterType}
              onChange={(value) => {
                setFilterType(value);
                setSelectedGroupId(null);
              }}
              options={APPLIES_TO_OPTIONS}
              className="w-32"
            />
            <div className="flex gap-2 ml-auto">
              <Button
                icon={<DownloadOutlined />}
                onClick={handleDownloadFeatureTemplate}
              >
                下载模板
              </Button>
              <input
                type="file"
                accept=".json"
                className="hidden"
                onChange={handleImport}
                ref={fileInputRef}
              />
              <Button
                icon={<ImportOutlined />}
                loading={importing}
                onClick={() => fileInputRef.current?.click()}
              >
                批量导入
              </Button>
              <Button
                icon={<PlusOutlined />}
                onClick={() => {
                  setNewGroup({ ...newGroup, applies_to: [filterType], parent_id: selectedGroupId });
                  setShowCreateGroup(true);
                }}
              >
                新增特征组
              </Button>
              <Button
                icon={<PlusOutlined />}
                onClick={() => setShowCreateFeature(true)}
              >
                新增特征
              </Button>
            </div>
          </div>
        </Card>

        {/* ── 左右布局 ── */}
        <div className="grid grid-cols-12 gap-6">
          {/* ── 左侧：特征组树 ── */}
          <div className="col-span-4">
            <Card title="特征组" className="h-full">
              <Spin spinning={groupTreeLoading}>
                {groupTree.length === 0 ? (
                  <Empty description="暂无特征组">
                    <Button
                      type="primary"
                      icon={<PlusOutlined />}
                      onClick={() => {
                        setNewGroup({ ...newGroup, applies_to: [filterType], parent_id: null });
                        setShowCreateGroup(true);
                      }}
                    >
                      创建特征组
                    </Button>
                  </Empty>
                ) : (
                  <Tree
                    treeData={convertToTreeData(groupTree)}
                    selectedKeys={selectedGroupId ? [selectedGroupId] : []}
                    onSelect={(keys) => {
                      if (keys.length > 0) {
                        setSelectedGroupId(keys[0] as string);
                      } else {
                        setSelectedGroupId(null);
                      }
                    }}
                    defaultExpandAll
                    showLine
                  />
                )}
              </Spin>
            </Card>
          </div>

          {/* ── 右侧：特征组详情 ── */}
          <div className="col-span-8">
            <Card
              title={
                selectedGroup ? (
                  <div className="flex items-center gap-2">
                    <span>特征组：{selectedGroup.name}</span>
                    <Tag color={APPLIES_TO_COLOR_MAP[selectedGroup.applies_to[0]] || 'default'}>
                      {APPLIES_TO_LABEL_MAP[selectedGroup.applies_to[0]] || selectedGroup.applies_to[0]}
                    </Tag>
                  </div>
                ) : (
                  '特征组详情'
                )
              }
              extra={
                selectedGroupId && (
                  <div className="flex gap-2">
                    <Button
                      icon={<LinkOutlined />}
                      onClick={() => setShowBindFeature(true)}
                    >
                      绑定特征
                    </Button>
                    <Popconfirm
                      title="确定删除此特征组吗？"
                      onConfirm={() => handleDeleteDefinition(selectedGroupId, selectedGroup?.name || '')}
                    >
                      <Button danger icon={<DeleteOutlined />}>
                        删除
                      </Button>
                    </Popconfirm>
                  </div>
                )
              }
              className="h-full"
            >
              {selectedGroupId ? (
                <Spin spinning={currentGroupFeaturesLoading}>
                  {currentGroupFeatures.length === 0 ? (
                    <Empty description="该特征组下暂无特征">
                      <Button
                        type="primary"
                        icon={<LinkOutlined />}
                        onClick={() => setShowBindFeature(true)}
                      >
                        绑定特征
                      </Button>
                    </Empty>
                  ) : (
                    <List
                      dataSource={currentGroupFeatures}
                      renderItem={(item: FeatureGroupFeatureBinding) => (
                        <List.Item
                          actions={[
                            <Popconfirm
                              key="unbind"
                              title="确定解绑此特征吗？"
                              onConfirm={() => handleUnbindFeature(item.feature_id)}
                            >
                              <Button type="text" danger icon={<DisconnectOutlined />} />
                            </Popconfirm>,
                          ]}
                        >
                          <List.Item.Meta
                            avatar={<FileOutlined className="text-blue-500" />}
                            title={item.feature_name}
                            description={
                              <div>
                                {item.feature_description && <span>{item.feature_description}</span>}
                                {item.data_type && (
                                  <Tag className="ml-2">{item.data_type}</Tag>
                                )}
                              </div>
                            }
                          />
                        </List.Item>
                      )}
                    />
                  )}
                </Spin>
              ) : (
                <Empty description="请从左侧选择一个特征组" />
              )}
            </Card>
          </div>
        </div>

        {/* ── 特征列表 ── */}
        <Card title="所有特征" className="mt-6">
          <Spin spinning={definitionsLoading}>
            {definitions.length === 0 ? (
              <Empty description="暂无特征定义">
                <Button
                  type="primary"
                  icon={<PlusOutlined />}
                  onClick={() => setShowCreateFeature(true)}
                >
                  创建特征
                </Button>
              </Empty>
            ) : (
              <div className="space-y-2">
                {definitions.map((item: FeatureDefinition) => (
                  <div
                    key={item.id}
                    className="flex items-center justify-between p-3 bg-gray-50 rounded-lg"
                  >
                    <div className="flex items-center gap-3">
                      <FileOutlined className="text-blue-500" />
                      <div>
                        <div className="font-medium">{item.name}</div>
                        <div className="flex items-center gap-2 text-sm text-gray-500">
                          {item.description && <span>{item.description}</span>}
                          {item.data_type && <Tag className="text-xs">{item.data_type}</Tag>}
                        </div>
                      </div>
                    </div>
                    <div className="flex gap-2">
                      <Button
                        type="text"
                        icon={<EditOutlined />}
                        onClick={() => startEdit(item)}
                      />
                      <Popconfirm
                        title={`确定删除特征「${item.name}」吗？`}
                        onConfirm={() => handleDeleteDefinition(item.id, item.name)}
                      >
                        <Button type="text" danger icon={<DeleteOutlined />} />
                      </Popconfirm>
                    </div>
                  </div>
                ))}
              </div>
            )}
          </Spin>
        </Card>
      </div>

      {/* ── 创建特征组弹窗 ── */}
      <Modal
        title="创建特征组"
        open={showCreateGroup}
        onOk={handleCreateGroup}
        onCancel={() => {
          setShowCreateGroup(false);
          setNewGroup({ name: '', description: '', applies_to: [filterType], parent_id: null });
        }}
        okText="创建"
        cancelText="取消"
      >
        <div className="space-y-4">
          <div>
            <label className="block text-sm font-medium mb-1">特征组名称 *</label>
            <Input
              placeholder="请输入特征组名称"
              value={newGroup.name}
              onChange={(e) => setNewGroup((prev) => ({ ...prev, name: e.target.value }))}
            />
          </div>
          <div>
            <label className="block text-sm font-medium mb-1">描述</label>
            <Input.TextArea
              placeholder="请输入描述（选填）"
              value={newGroup.description}
              onChange={(e) => setNewGroup((prev) => ({ ...prev, description: e.target.value }))}
              rows={3}
            />
          </div>
          <div>
            <label className="block text-sm font-medium mb-1">适用类型</label>
            <Select
              mode="multiple"
              placeholder="选择适用类型"
              value={newGroup.applies_to}
              onChange={(value) => setNewGroup((prev) => ({ ...prev, applies_to: value }))}
              options={APPLIES_TO_OPTIONS}
              className="w-full"
            />
          </div>
          <div>
            <label className="block text-sm font-medium mb-1">父级特征组（可选）</label>
            <Select
              placeholder="选择父级特征组（不选则为顶级）"
              value={newGroup.parent_id || undefined}
              onChange={(value) => setNewGroup((prev) => ({ ...prev, parent_id: value || null }))}
              allowClear
              className="w-full"
              options={definitions
                .filter((d) => d.definition_type === 'group')
                .map((d) => ({ label: d.name, value: d.id }))}
            />
          </div>
        </div>
      </Modal>

      {/* ── 创建特征弹窗 ── */}
      <Modal
        title="创建特征"
        open={showCreateFeature}
        onOk={handleCreateFeature}
        onCancel={() => {
          setShowCreateFeature(false);
          setNewFeature({ name: '', description: '', data_type: 'text' });
        }}
        okText="创建"
        cancelText="取消"
      >
        <div className="space-y-4">
          <div>
            <label className="block text-sm font-medium mb-1">特征名称 *</label>
            <Input
              placeholder="请输入特征名称"
              value={newFeature.name}
              onChange={(e) => setNewFeature((prev) => ({ ...prev, name: e.target.value }))}
            />
          </div>
          <div>
            <label className="block text-sm font-medium mb-1">描述</label>
            <Input.TextArea
              placeholder="请输入描述（选填）"
              value={newFeature.description}
              onChange={(e) => setNewFeature((prev) => ({ ...prev, description: e.target.value }))}
              rows={3}
            />
          </div>
          <div>
            <label className="block text-sm font-medium mb-1">数据类型</label>
            <Select
              placeholder="选择数据类型"
              value={newFeature.data_type}
              onChange={(value) => setNewFeature((prev) => ({ ...prev, data_type: value }))}
              options={DATA_TYPE_OPTIONS}
              className="w-full"
            />
          </div>
        </div>
      </Modal>

      {/* ── 绑定特征弹窗 ── */}
      <Modal
        title="绑定特征到特征组"
        open={showBindFeature}
        onOk={handleBindFeature}
        onCancel={() => {
          setShowBindFeature(false);
          setTransferTargetKeys([]);
        }}
        okText="保存绑定"
        cancelText="取消"
        width={800}
      >
        <div className="space-y-4">
          <p className="text-gray-500">
            从左侧选择要绑定到特征组「{selectedGroup?.name}」的特征，点击右箭头移动到右侧：
          </p>
          <Transfer
            dataSource={definitions.map((f) => ({
              key: f.id,
              title: f.name,
              description: f.description || '',
            }))}
            targetKeys={transferTargetKeys}
            onChange={(targetKeys) => setTransferTargetKeys(targetKeys as string[])}
            render={(item) => (
              <div>
                <div className="font-medium">{item.title}</div>
                {item.description && (
                  <div className="text-xs text-gray-400">{item.description}</div>
                )}
              </div>
            )}
            titles={['可选特征', '已绑定特征']}
            showSearch
            filterOption={(inputValue, option) =>
              option.title.toLowerCase().includes(inputValue.toLowerCase())
            }
            styles={{ section: { width: 350, height: 400 } }}
          />
        </div>
      </Modal>

      {/* ── 编辑弹窗 ── */}
      <Modal
        title="编辑"
        open={!!editingItem}
        onOk={handleSaveEdit}
        onCancel={() => setEditingItem(null)}
        okText="保存"
        cancelText="取消"
      >
        <div className="space-y-4">
          <div>
            <label className="block text-sm font-medium mb-1">名称 *</label>
            <Input
              value={editName}
              onChange={(e) => setEditName(e.target.value)}
            />
          </div>
          <div>
            <label className="block text-sm font-medium mb-1">描述</label>
            <Input.TextArea
              value={editDescription}
              onChange={(e) => setEditDescription(e.target.value)}
              rows={3}
            />
          </div>
        </div>
      </Modal>
    </div>
  );
}
