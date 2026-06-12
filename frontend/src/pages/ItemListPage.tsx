/**
 * 物品列表页面
 *
 * 管理故事中的物品，使用表格布局展示。
 * 支持按类型筛选、创建新物品、删除物品等功能。
 * 物品可被角色或场景持有。
 */

import { useEffect, useState } from 'react';
import { useParams, useNavigate } from 'react-router-dom';
import { Button, Input, Modal, Select, Table, message, Tag } from 'antd';
import type { ColumnsType } from 'antd/es/table';
import {
  ArrowLeftOutlined,
  PlusOutlined,
  DeleteOutlined,
  CrownOutlined,
} from '@ant-design/icons';
import { useItemStore } from '../stores/itemStore';
import type { Item } from '../api/itemApi';

const ITEM_TYPE_OPTIONS = [
  { label: '武器', value: 'weapon' },
  { label: '防具', value: 'armor' },
  { label: '道具', value: 'consumable' },
  { label: '任务物品', value: 'quest' },
  { label: '材料', value: 'material' },
  { label: '其他', value: 'other' },
];

const TYPE_COLOR_MAP: Record<string, string> = {
  weapon: 'red',
  armor: 'blue',
  consumable: 'green',
  quest: 'gold',
  material: 'orange',
  other: 'default',
};

const TYPE_LABEL_MAP: Record<string, string> = {
  weapon: '武器',
  armor: '防具',
  consumable: '道具',
  quest: '任务物品',
  material: '材料',
  other: '其他',
};

const HOLDER_TYPE_LABEL: Record<string, string> = {
  character: '角色',
  location: '场景',
};

export default function ItemListPage() {
  const { storyId } = useParams<{ storyId: string }>();
  const navigate = useNavigate();

  const { items, loading, storyName, fetchItems, fetchStoryName, createItem, deleteItem } =
    useItemStore();

  // ── 创建表单状态 ──
  const [createModalOpen, setCreateModalOpen] = useState(false);
  const [newName, setNewName] = useState('');
  const [newType, setNewType] = useState<string>('other');
  const [newDesc, setNewDesc] = useState('');
  const [creating, setCreating] = useState(false);

  useEffect(() => {
    if (storyId) {
      fetchStoryName(storyId);
      fetchItems(storyId);
    }
  }, [storyId, fetchStoryName, fetchItems]);

  // ── 创建物品 ──
  const handleCreate = async () => {
    if (!newName.trim()) {
      message.warning('请输入物品名称');
      return;
    }
    setCreating(true);
    try {
      await createItem(storyId!, {
        name: newName.trim(),
        type: newType,
        description: newDesc.trim() || undefined,
      });
      message.success('物品创建成功');
      setCreateModalOpen(false);
      resetForm();
    } catch {
      message.error('创建失败');
    } finally {
      setCreating(false);
    }
  };

  const resetForm = () => {
    setNewName('');
    setNewType('other');
    setNewDesc('');
  };

  // ── 删除物品 ──
  const handleDelete = async (itemId: string, name: string) => {
    Modal.confirm({
      title: '确认删除',
      content: `确定要删除物品「${name}」吗？此操作不可恢复。`,
      onOk: async () => {
        try {
          await deleteItem(storyId!, itemId);
          message.success('已删除');
        } catch {
          message.error('删除失败');
        }
      },
    });
  };

  // ── 表格列定义 ──
  const columns: ColumnsType<Item> = [
    {
      title: '物品名称',
      dataIndex: 'name',
      key: 'name',
      render: (name: string) => (
        <span className="font-medium">{name}</span>
      ),
    },
    {
      title: '类型',
      dataIndex: 'type',
      key: 'type',
      width: 120,
      render: (type: string | null) =>
        type ? (
          <Tag color={TYPE_COLOR_MAP[type] || 'default'}>
            {TYPE_LABEL_MAP[type] || type}
          </Tag>
        ) : (
          <span className="text-gray-300">未设置</span>
        ),
    },
    {
      title: '持有者',
      key: 'holder',
      width: 150,
      render: (_: unknown, record: Item) =>
        record.holder_id ? (
          <span className="text-blue-600">
            {HOLDER_TYPE_LABEL[record.holder_type || ''] || record.holder_type}
          </span>
        ) : (
          <span className="text-gray-300">无</span>
        ),
    },
    {
      title: '创建时间',
      dataIndex: 'created_at',
      key: 'created_at',
      width: 180,
      render: (val: string | null) =>
        val ? new Date(val).toLocaleString('zh-CN') : '-',
    },
    {
      title: '操作',
      key: 'actions',
      width: 160,
      render: (_: unknown, record: Item) => (
        <div className="flex gap-1">
          <Button
            type="link"
            size="small"
            onClick={() => navigate(`/stories/${storyId}/items/${record.id}`)}
          >
            查看
          </Button>
          <Button
            type="link"
            size="small"
            danger
            icon={<DeleteOutlined />}
            onClick={(e) => {
              e.stopPropagation();
              handleDelete(record.id, record.name);
            }}
          >
            删除
          </Button>
        </div>
      ),
    },
  ];

  return (
    <div className="min-h-screen bg-gray-50">
      {/* ── 顶部栏 ── */}
      <div className="bg-white shadow-sm">
        <div className="max-w-6xl mx-auto px-6 py-4 flex items-center gap-4">
          <Button
            icon={<ArrowLeftOutlined />}
            onClick={() => navigate(`/stories/${storyId}`)}
          >
            返回
          </Button>
          <h1 className="text-xl font-bold">
            <CrownOutlined className="mr-2" />
            物品管理 — {storyName || '加载中...'}
          </h1>
        </div>
      </div>

      {/* ── 主内容区 ── */}
      <div className="max-w-6xl mx-auto px-6 py-6">
        {/* ── 操作栏 ── */}
        <div className="flex items-center justify-between mb-6">
          <span className="text-gray-500">共 {items.length} 个物品</span>
          <Button
            type="primary"
            icon={<PlusOutlined />}
            onClick={() => setCreateModalOpen(true)}
          >
            创建物品
          </Button>
        </div>

        {/* ── 物品表格 ── */}
        <Table
          columns={columns}
          dataSource={items}
          rowKey="id"
          loading={loading}
          pagination={items.length > 10 ? { pageSize: 10 } : false}
          onRow={(record) => ({
            onClick: () => navigate(`/stories/${storyId}/items/${record.id}`),
            style: { cursor: 'pointer' },
          })}
          locale={{ emptyText: '暂无物品，点击上方按钮创建' }}
        />
      </div>

      {/* ── 创建物品弹窗 ── */}
      <Modal
        title="创建新物品"
        open={createModalOpen}
        onOk={handleCreate}
        onCancel={() => {
          setCreateModalOpen(false);
          resetForm();
        }}
        confirmLoading={creating}
        okText="创建"
        cancelText="取消"
      >
        <div className="flex flex-col gap-4 py-2">
          <div>
            <label className="block mb-1 font-medium">物品名称 *</label>
            <Input
              placeholder="请输入物品名称"
              value={newName}
              onChange={(e) => setNewName(e.target.value)}
              onPressEnter={handleCreate}
            />
          </div>
          <div>
            <label className="block mb-1 font-medium">物品类型</label>
            <Select
              className="w-full"
              options={ITEM_TYPE_OPTIONS}
              value={newType}
              onChange={(v) => setNewType(v)}
            />
          </div>
          <div>
            <label className="block mb-1 font-medium">物品描述</label>
            <Input.TextArea
              placeholder="请输入物品描述（选填）"
              value={newDesc}
              onChange={(e) => setNewDesc(e.target.value)}
              rows={3}
            />
          </div>
        </div>
      </Modal>
    </div>
  );
}
