/**
 * 场景列表页面
 *
 * 管理故事中的场景，使用 Ant Design Tree 树形组件展示层级结构。
 * 支持创建子场景、编辑场景、删除场景、批量导入场景。
 * 场景通过 parent_id 形成树形层级关系（如：大陆 → 国家 → 城市 → 区域）。
 */

import { useEffect, useState, useMemo, useCallback } from 'react';
import { useParams, useNavigate } from 'react-router-dom';
import {
  Button,
  Card,
  Tree,
  Modal,
  Input,
  Select,
  Upload,
  message,
  Empty,
  Spin,
  Tag,
  Tooltip,
} from 'antd';
import {
  ArrowLeftOutlined,
  PlusOutlined,
  UploadOutlined,
  EnvironmentOutlined,
  DeleteOutlined,
  EditOutlined,
  FolderOutlined,
  ApartmentOutlined,
} from '@ant-design/icons';
import { useStoryStore } from '../stores/storyStore';
import { useLocationStore } from '../stores/locationStore';
import type { Location, CreateLocationPayload } from '../api/locationApi';
import type { DataNode } from 'antd/es/tree';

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
    <Tag color={info.color} className="ml-1">
      {info.icon} {info.label}
    </Tag>
  );
}

/** 将树形 Location[] 转换为 Ant Design Tree 的 DataNode[] */
function buildTreeData(
  locations: Location[],
  onLocationClick: (location: Location) => void
): DataNode[] {
  return locations.map((loc) => ({
    key: loc.id,
    title: (
      <span
        className="cursor-pointer hover:text-blue-500 transition-colors inline-flex items-center gap-1"
        onClick={(e) => {
          e.stopPropagation();
          onLocationClick(loc);
        }}
      >
        <span className="font-medium">{loc.name}</span>
        {getLocationTypeTag(loc.location_type)}
      </span>
    ),
    icon: <EnvironmentOutlined className="text-blue-400" />,
    children: loc.children
      ? buildTreeData(loc.children, onLocationClick)
      : undefined,
    isLeaf: !loc.children || loc.children.length === 0,
    location: loc,
  }));
}

/** 构建父场景选项（递归扁平化） */
function flattenLocations(
  locations: Location[],
  excludeId?: string
): { label: string; value: string; depth: number }[] {
  const result: { label: string; value: string; depth: number }[] = [];
  const walk = (items: Location[], depth: number) => {
    for (const loc of items) {
      if (loc.id === excludeId) continue;
      const prefix = '─'.repeat(depth);
      result.push({
        label: `${prefix ? prefix + ' ' : ''}${loc.name}`,
        value: loc.id,
        depth,
      });
      if (loc.children && loc.children.length > 0) {
        walk(loc.children, depth + 1);
      }
    }
  };
  walk(locations, 0);
  return result;
}

export default function LocationListPage() {
  const { storyId } = useParams<{ storyId: string }>();
  const navigate = useNavigate();
  const { currentStory, fetchStory } = useStoryStore();
  const {
    locationTree,
    loading,
    fetchLocationTree,
    createLocation,
    importLocations,
  } = useLocationStore();

  const [createModalOpen, setCreateModalOpen] = useState(false);
  const [newName, setNewName] = useState('');
  const [newType, setNewType] = useState<string>('other');
  const [newDesc, setNewDesc] = useState('');
  const [newParentId, setNewParentId] = useState<string | null>(null);
  const [creating, setCreating] = useState(false);
  const [importModalOpen, setImportModalOpen] = useState(false);
  const [importText, setImportText] = useState('');

  useEffect(() => {
    if (storyId) {
      fetchStory(storyId);
      fetchLocationTree(storyId);
    }
  }, [storyId, fetchStory, fetchLocationTree]);

  const parentOptions = useMemo(
    () => [
      { label: '（根级场景）', value: '' },
      ...flattenLocations(locationTree).map((opt) => ({
        label: opt.label,
        value: opt.value,
      })),
    ],
    [locationTree]
  );

  const handleCreate = useCallback(async () => {
    if (!newName.trim() || !storyId) {
      message.warning('请输入场景名称');
      return;
    }
    setCreating(true);
    try {
      const payload: CreateLocationPayload = {
        name: newName.trim(),
        location_type: newType,
        description: newDesc.trim() || undefined,
        parent_id: newParentId || null,
      };
      await createLocation(storyId, payload);
      message.success('场景创建成功');
      resetCreateForm();
    } catch {
      message.error('创建失败');
    } finally {
      setCreating(false);
    }
  }, [newName, newType, newDesc, newParentId, storyId, createLocation]);

  const resetCreateForm = () => {
    setCreateModalOpen(false);
    setNewName('');
    setNewType('other');
    setNewDesc('');
    setNewParentId(null);
  };

  const handleLocationClick = useCallback(
    (location: Location) => {
      navigate(`/stories/${storyId}/locations/${location.id}`);
    },
    [storyId, navigate]
  );

  const treeData = useMemo(
    () => buildTreeData(locationTree, handleLocationClick),
    [locationTree, handleLocationClick]
  );

  const handleImport = useCallback(async () => {
    if (!importText.trim() || !storyId) {
      message.warning('请输入导入数据');
      return;
    }
    try {
      const parsed = JSON.parse(importText);
      const locations: CreateLocationPayload[] = Array.isArray(parsed)
        ? parsed
        : [parsed];

      await importLocations(storyId, locations);
      message.success(`成功导入 ${locations.length} 个场景`);
      setImportModalOpen(false);
      setImportText('');
    } catch {
      message.error('导入失败，请检查 JSON 格式');
    }
  }, [importText, storyId, importLocations]);

  return (
    <div className="min-h-screen bg-gray-50">
      {/* Header */}
      <div className="bg-white shadow-sm">
        <div className="max-w-6xl mx-auto px-6 py-4 flex items-center gap-4">
          <Button
            icon={<ArrowLeftOutlined />}
            onClick={() => navigate(`/stories/${storyId}`)}
          >
            返回
          </Button>
          <div className="flex-1">
            <h1 className="text-xl font-bold flex items-center gap-2">
              <EnvironmentOutlined className="text-blue-500" />
              场景管理
              {currentStory && (
                <span className="text-sm font-normal text-gray-400">
                  — {currentStory.name}
                </span>
              )}
            </h1>
          </div>
          <div className="flex gap-2">
            <Tooltip title="批量导入场景（JSON格式）">
              <Button
                icon={<UploadOutlined />}
                onClick={() => setImportModalOpen(true)}
              >
                导入
              </Button>
            </Tooltip>
            <Button
              type="primary"
              icon={<PlusOutlined />}
              onClick={() => setCreateModalOpen(true)}
            >
              创建场景
            </Button>
          </div>
        </div>
      </div>

      {/* Content */}
      <div className="max-w-6xl mx-auto px-6 py-6">
        <Spin spinning={loading}>
          {locationTree.length === 0 && !loading ? (
            <Card>
              <Empty description="暂无场景，点击上方按钮创建">
                <Button
                  type="primary"
                  onClick={() => setCreateModalOpen(true)}
                >
                  创建第一个场景
                </Button>
              </Empty>
            </Card>
          ) : (
            <Card>
              <div className="mb-4 flex items-center justify-between">
                <h2 className="text-lg font-semibold flex items-center gap-2">
                  <ApartmentOutlined />
                  场景层级结构
                </h2>
                <span className="text-sm text-gray-400">
                  共 {locationTree.length} 个根级场景，点击场景名称查看详情
                </span>
              </div>
              <Tree
                showIcon
                defaultExpandAll
                treeData={treeData}
                className="text-base"
                blockNode
              />
            </Card>
          )}
        </Spin>
      </div>

      {/* Create Modal */}
      <Modal
        title="创建新场景"
        open={createModalOpen}
        onOk={handleCreate}
        onCancel={resetCreateForm}
        confirmLoading={creating}
        okText="创建"
        cancelText="取消"
      >
        <div className="flex flex-col gap-4 py-2">
          <div>
            <label className="block mb-1 font-medium">
              场景名称 <span className="text-red-500">*</span>
            </label>
            <Input
              placeholder="请输入场景名称"
              value={newName}
              onChange={(e) => setNewName(e.target.value)}
              onPressEnter={handleCreate}
            />
          </div>
          <div>
            <label className="block mb-1 font-medium">场景类型</label>
            <Select
              className="w-full"
              value={newType}
              onChange={setNewType}
              options={Object.entries(LOCATION_TYPE_MAP).map(([key, info]) => ({
                label: `${info.icon} ${info.label}`,
                value: key,
              }))}
            />
          </div>
          <div>
            <label className="block mb-1 font-medium">父场景</label>
            <Select
              className="w-full"
              placeholder="选择父场景（留空为根级）"
              value={newParentId ?? ''}
              onChange={(v) => setNewParentId(v || null)}
              options={parentOptions}
              allowClear
              showSearch
              filterOption={(input, option) =>
                (option?.label ?? '')
                  .toLowerCase()
                  .includes(input.toLowerCase())
              }
            />
          </div>
          <div>
            <label className="block mb-1 font-medium">描述</label>
            <Input.TextArea
              placeholder="请输入场景描述（选填）"
              value={newDesc}
              onChange={(e) => setNewDesc(e.target.value)}
              rows={3}
            />
          </div>
        </div>
      </Modal>

      {/* Import Modal */}
      <Modal
        title="批量导入场景"
        open={importModalOpen}
        onOk={handleImport}
        onCancel={() => {
          setImportModalOpen(false);
          setImportText('');
        }}
        okText="导入"
        cancelText="取消"
        width={600}
      >
        <div className="flex flex-col gap-4 py-2">
          <div className="bg-blue-50 border border-blue-200 rounded p-3 text-sm text-blue-700">
            <p className="font-medium mb-1">导入格式（JSON）：</p>
            <pre className="text-xs text-blue-600">{`[
  {
    "name": "场景名称",
    "location_type": "region",
    "description": "描述（选填）",
    "parent_id": null
  }
]`}</pre>
          </div>
          <Upload.Dragger
            accept=".json"
            showUploadList={false}
            beforeUpload={(file) => {
              const reader = new FileReader();
              reader.onload = (e) => {
                const text = e.target?.result;
                if (typeof text === 'string') {
                  setImportText(text);
                }
              };
              reader.readAsText(file);
              return false; // 阻止默认上传
            }}
          >
            <p className="ant-upload-text">点击或拖拽 JSON 文件到此处</p>
            <p className="ant-upload-hint">支持 .json 格式的场景数据文件</p>
          </Upload.Dragger>
          <Input.TextArea
            placeholder="或直接粘贴 JSON 数据"
            value={importText}
            onChange={(e) => setImportText(e.target.value)}
            rows={8}
            className="font-mono text-sm"
          />
        </div>
      </Modal>
    </div>
  );
}
