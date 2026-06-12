/**
 * 事件列表页面
 *
 * 管理故事中的事件，支持列表/日历视图切换。
 * 事件是故事中发生的重要情节节点，
 * 支持状态流转：pending → active → resolved / abandoned。
 * 支持按状态、类型、日期范围筛选。
 */

import { useEffect, useState } from 'react';
import { useParams, useNavigate } from 'react-router-dom';
import { Button, Card, Input, Modal, Select, Table, Tag, message, Empty, Spin, DatePicker, Tabs } from 'antd';
import {
  ArrowLeftOutlined,
  PlusOutlined,
  DeleteOutlined,
  ThunderboltOutlined,
  ReloadOutlined,
} from '@ant-design/icons';
import dayjs from 'dayjs';
import { useEventStore } from '../stores/eventStore';
import { useStoryStore } from '../stores/storyStore';
import type { StoryEvent } from '../api/eventApi';
import type { ColumnsType } from 'antd/es/table';

// ── 常量 ──
const EVENT_TYPE_OPTIONS = [
  { label: '剧情事件', value: 'plot' },
  { label: '角色事件', value: 'character' },
  { label: '世界事件', value: 'world' },
  { label: '转折点', value: 'turning_point' },
  { label: '冲突事件', value: 'conflict' },
  { label: '其他', value: 'other' },
];

const STATUS_OPTIONS = [
  { label: '全部', value: '' },
  { label: '待处理', value: 'pending' },
  { label: '进行中', value: 'active' },
  { label: '已解决', value: 'resolved' },
  { label: '已放弃', value: 'abandoned' },
];

const STATUS_COLOR_MAP: Record<string, string> = {
  pending: 'orange',
  active: 'blue',
  resolved: 'green',
  abandoned: 'default',
};

const STATUS_LABEL_MAP: Record<string, string> = {
  pending: '待处理',
  active: '进行中',
  resolved: '已解决',
  abandoned: '已放弃',
};

const TYPE_LABEL_MAP: Record<string, string> = {
  plot: '剧情事件',
  character: '角色事件',
  world: '世界事件',
  turning_point: '转折点',
  conflict: '冲突事件',
  other: '其他',
};

const TYPE_COLOR_MAP: Record<string, string> = {
  plot: 'purple',
  character: 'cyan',
  world: 'geekblue',
  turning_point: 'gold',
  conflict: 'volcano',
  other: 'default',
};

// ── 组件 ──
export default function EventListPage() {
  const { storyId } = useParams<{ storyId: string }>();
  const navigate = useNavigate();

  const {
    events,
    loading,
    statusFilter,
    fetchEvents,
    createEvent,
    deleteEvent,
    updateEventStatus,
    setStatusFilter,
  } = useEventStore();
  const { currentStory, fetchStory } = useStoryStore();

  // ── 创建表单状态 ──
  const [createModalOpen, setCreateModalOpen] = useState(false);
  const [newName, setNewName] = useState('');
  const [newType, setNewType] = useState<string>('plot');
  const [newDesc, setNewDesc] = useState('');
  const [newTriggerTime, setNewTriggerTime] = useState<dayjs.Dayjs | null>(null);
  const [creating, setCreating] = useState(false);

  // ── 加载数据 ──
  useEffect(() => {
    if (storyId) {
      fetchStory(storyId);
      fetchEvents(storyId, statusFilter || undefined);
    }
  }, [storyId, statusFilter, fetchStory, fetchEvents]);

  // ── 筛选切换 ──
  const handleStatusChange = (status: string) => {
    setStatusFilter(status || null);
  };

  // ── 创建事件 ──
  const handleCreate = async () => {
    if (!newName.trim()) {
      message.warning('请输入事件名称');
      return;
    }
    setCreating(true);
    try {
      await createEvent(storyId!, {
        name: newName.trim(),
        event_type: newType,
        description: newDesc.trim() || undefined,
        trigger_time: newTriggerTime?.toISOString() || undefined,
      });
      message.success('事件创建成功');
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
    setNewType('plot');
    setNewDesc('');
    setNewTriggerTime(null);
  };

  // ── 删除事件 ──
  const handleDelete = async (eventId: string, name: string) => {
    Modal.confirm({
      title: '确认删除',
      content: `确定要删除事件「${name}」吗？此操作不可恢复。`,
      onOk: async () => {
        try {
          await deleteEvent(storyId!, eventId);
          message.success('已删除');
        } catch {
          message.error('删除失败');
        }
      },
    });
  };

  // ── 更新状态 ──
  const handleStatusUpdate = async (eventId: string, newStatus: string) => {
    try {
      await updateEventStatus(storyId!, eventId, newStatus);
      message.success(`状态已更新为「${STATUS_LABEL_MAP[newStatus]}」`);
    } catch {
      message.error('状态更新失败');
    }
  };

  // ── 状态操作按钮（根据当前状态显示可切换的目标） ──
  const renderStatusActions = (record: StoryEvent) => {
    const actions: { label: string; status: string; color: string }[] = [];
    switch (record.status) {
      case 'pending':
        actions.push({ label: '开始', status: 'active', color: 'blue' });
        actions.push({ label: '放弃', status: 'abandoned', color: 'default' });
        break;
      case 'active':
        actions.push({ label: '解决', status: 'resolved', color: 'green' });
        actions.push({ label: '放弃', status: 'abandoned', color: 'default' });
        break;
      case 'resolved':
        actions.push({ label: '重新激活', status: 'active', color: 'blue' });
        break;
      case 'abandoned':
        actions.push({ label: '恢复', status: 'pending', color: 'orange' });
        break;
    }

    return (
      <div className="flex gap-1 flex-wrap">
        {actions.map((a) => (
          <Button
            key={a.status}
            size="small"
            color={a.color}
            variant="link"
            onClick={() => handleStatusUpdate(record.id, a.status)}
          >
            {a.label}
          </Button>
        ))}
      </div>
    );
  };

  // ── 表格列 ──
  const columns: ColumnsType<StoryEvent> = [
    {
      title: '事件名称',
      dataIndex: 'name',
      key: 'name',
      ellipsis: true,
      width: 200,
      render: (text: string) => <span className="font-medium">{text}</span>,
    },
    {
      title: '状态',
      dataIndex: 'status',
      key: 'status',
      width: 120,
      render: (status: string) => (
        <Tag color={STATUS_COLOR_MAP[status] || 'default'}>
          {STATUS_LABEL_MAP[status] || status}
        </Tag>
      ),
    },
    {
      title: '类型',
      dataIndex: 'event_type',
      key: 'event_type',
      width: 120,
      render: (type: string) => (
        <Tag color={TYPE_COLOR_MAP[type] || 'default'}>
          {TYPE_LABEL_MAP[type] || type}
        </Tag>
      ),
    },
    {
      title: '触发时间',
      dataIndex: 'trigger_time',
      key: 'trigger_time',
      width: 160,
      render: (time: string | null) =>
        time ? dayjs(time).format('YYYY-MM-DD HH:mm') : <span className="text-gray-400">—</span>,
    },
    {
      title: '描述',
      dataIndex: 'description',
      key: 'description',
      ellipsis: true,
      render: (text: string | null) => (
        <span className="text-gray-500">{text || '暂无描述'}</span>
      ),
    },
    {
      title: '操作',
      key: 'actions',
      width: 200,
      render: (_: unknown, record: StoryEvent) => (
        <div className="flex items-center gap-1">
          {renderStatusActions(record)}
          <Button
            size="small"
            type="link"
            danger
            icon={<DeleteOutlined />}
            onClick={() => handleDelete(record.id, record.name)}
          />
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
            <ThunderboltOutlined className="mr-2" />
            事件管理 — {currentStory?.name || '加载中...'}
          </h1>
        </div>
      </div>

      {/* ── 主内容区 ── */}
      <div className="max-w-6xl mx-auto px-6 py-6">
        {/* ── 筛选 Tabs ── */}
        <Card className="mb-4">
          <div className="flex items-center justify-between flex-wrap gap-3">
            <Tabs
              activeKey={statusFilter || ''}
              onChange={handleStatusChange}
              items={STATUS_OPTIONS.map((opt) => ({
                key: opt.value,
                label: opt.label,
              }))}
            />
            <div className="flex gap-2">
              <Button
                icon={<ReloadOutlined />}
                onClick={() => fetchEvents(storyId!, statusFilter || undefined)}
              >
                刷新
              </Button>
              <Button
                type="primary"
                icon={<PlusOutlined />}
                onClick={() => setCreateModalOpen(true)}
              >
                创建事件
              </Button>
            </div>
          </div>
        </Card>

        {/* ── 事件表格 ── */}
        <Card>
          <Table<StoryEvent>
            rowKey="id"
            columns={columns}
            dataSource={events}
            loading={loading}
            pagination={{ pageSize: 10, showTotal: (total) => `共 ${total} 个事件` }}
            locale={{ emptyText: <Empty description="暂无事件，点击上方按钮创建" /> }}
          />
        </Card>
      </div>

      {/* ── 创建事件弹窗 ── */}
      <Modal
        title="创建新事件"
        open={createModalOpen}
        onOk={handleCreate}
        onCancel={() => {
          setCreateModalOpen(false);
          resetForm();
        }}
        confirmLoading={creating}
        okText="创建"
        cancelText="取消"
        width={520}
      >
        <div className="flex flex-col gap-4 py-2">
          <div>
            <label className="block mb-1 font-medium">事件名称 *</label>
            <Input
              placeholder="请输入事件名称"
              value={newName}
              onChange={(e) => setNewName(e.target.value)}
              onPressEnter={handleCreate}
            />
          </div>
          <div>
            <label className="block mb-1 font-medium">事件类型</label>
            <Select
              className="w-full"
              options={EVENT_TYPE_OPTIONS}
              value={newType}
              onChange={(v) => setNewType(v)}
            />
          </div>
          <div>
            <label className="block mb-1 font-medium">触发时间（选填）</label>
            <DatePicker
              className="w-full"
              showTime
              placeholder="选择触发时间"
              value={newTriggerTime}
              onChange={(v) => setNewTriggerTime(v)}
            />
          </div>
          <div>
            <label className="block mb-1 font-medium">事件描述</label>
            <Input.TextArea
              placeholder="请输入事件描述（选填）"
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
