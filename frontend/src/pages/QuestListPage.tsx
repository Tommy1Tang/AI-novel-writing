/**
 * 任务列表页面
 *
 * 管理故事中的任务，使用表格布局展示。
 * 任务状态流转：locked → ready → active → completed / failed。
 * 支持创建、编辑、删除任务，以及状态变更操作。
 * 支持按状态筛选。
 */

import { useEffect, useState, useCallback } from 'react';
import { useParams, useNavigate } from 'react-router-dom';
import {
  Button,
  Table,
  Modal,
  Form,
  Input,
  DatePicker,
  Select,
  Tag,
  message,
  Empty,
  Space,
  Popconfirm,
  Tooltip,
} from 'antd';
import {
  ArrowLeftOutlined,
  PlusOutlined,
  DeleteOutlined,
  EditOutlined,
  ThunderboltOutlined,
  ClockCircleOutlined,
  CheckCircleOutlined,
  CloseCircleOutlined,
  LockOutlined,
  PlayCircleOutlined,
} from '@ant-design/icons';
import type { ColumnsType } from 'antd/es/table';
import dayjs from 'dayjs';
import { useQuestStore } from '../stores/questStore';
import { useStoryStore } from '../stores/storyStore';
import type { Quest } from '../api/questApi';

const STATUS_OPTIONS = [
  { label: '全部', value: 'all' },
  { label: '锁定', value: 'locked' },
  { label: '就绪', value: 'ready' },
  { label: '进行中', value: 'active' },
  { label: '已完成', value: 'completed' },
  { label: '失败', value: 'failed' },
];

const STATUS_CONFIG: Record<string, { color: string; icon: React.ReactNode; label: string }> = {
  locked: { color: 'default', icon: <LockOutlined />, label: '锁定' },
  ready: { color: 'processing', icon: <ThunderboltOutlined />, label: '就绪' },
  active: { color: 'warning', icon: <PlayCircleOutlined />, label: '进行中' },
  completed: { color: 'success', icon: <CheckCircleOutlined />, label: '已完成' },
  failed: { color: 'error', icon: <CloseCircleOutlined />, label: '失败' },
};

const STATUS_TRANSITIONS: Record<string, Quest['status'][]> = {
  locked: ['ready'],
  ready: ['active', 'locked'],
  active: ['completed', 'failed'],
  completed: [],
  failed: ['ready'],
};

export default function QuestListPage() {
  const { storyId } = useParams<{ storyId: string }>();
  const navigate = useNavigate();
  const [form] = Form.useForm();

  const {
    quests,
    loading,
    statusFilter,
    fetchQuests,
    createQuest,
    deleteQuest,
    updateStatus,
    setStatusFilter,
  } = useQuestStore();
  const { currentStory, fetchStory } = useStoryStore();

  const [createModalOpen, setCreateModalOpen] = useState(false);
  const [creating, setCreating] = useState(false);

  useEffect(() => {
    if (storyId) {
      fetchStory(storyId);
      fetchQuests(storyId);
    }
  }, [storyId, fetchStory, fetchQuests]);

  const handleFilterChange = useCallback(
    (value: string) => {
      setStatusFilter(value);
      if (storyId) fetchQuests(storyId, value);
    },
    [storyId, setStatusFilter, fetchQuests]
  );

  const handleCreate = async () => {
    try {
      const values = await form.validateFields();
      setCreating(true);
      const payload = {
        name: values.name.trim(),
        description: values.description?.trim() || undefined,
        priority: values.priority?.trim() || undefined,
        deadline: values.deadline ? values.deadline.toISOString() : undefined,
        reward: values.reward?.trim() || undefined,
      };
      await createQuest(storyId!, payload);
      message.success('任务创建成功');
      setCreateModalOpen(false);
      form.resetFields();
    } catch {
      // form validation failed or API error
    } finally {
      setCreating(false);
    }
  };

  const handleDelete = async (questId: string, name: string) => {
    try {
      await deleteQuest(storyId!, questId);
      message.success('已删除');
    } catch {
      message.error('删除失败');
    }
  };

  const handleStatusChange = async (questId: string, newStatus: Quest['status']) => {
    try {
      await updateStatus(storyId!, questId, newStatus);
      message.success(`状态已更新为「${STATUS_CONFIG[newStatus].label}」`);
    } catch {
      message.error('状态更新失败');
    }
  };

  const columns: ColumnsType<Quest> = [
    {
      title: '任务名称',
      dataIndex: 'name',
      key: 'name',
      width: 200,
      render: (text: string) => <span className="font-medium">{text}</span>,
    },
    {
      title: '状态',
      dataIndex: 'status',
      key: 'status',
      width: 120,
      render: (status: Quest['status']) => {
        const cfg = STATUS_CONFIG[status] || STATUS_CONFIG.locked;
        return (
          <Tag color={cfg.color} icon={cfg.icon}>
            {cfg.label}
          </Tag>
        );
      },
    },
    {
      title: '描述',
      dataIndex: 'description',
      key: 'description',
      ellipsis: true,
      render: (text: string) => (
        <Tooltip title={text}>
          <span className="text-gray-500">{text || '—'}</span>
        </Tooltip>
      ),
    },
    {
      title: '截止时间',
      dataIndex: 'deadline',
      key: 'deadline',
      width: 160,
      render: (val: string | null) =>
        val ? (
          <span className="flex items-center gap-1">
            <ClockCircleOutlined className="text-gray-400" />
            {dayjs(val).format('YYYY-MM-DD HH:mm')}
          </span>
        ) : (
          <span className="text-gray-400">—</span>
        ),
    },
    {
      title: '操作',
      key: 'actions',
      width: 200,
      render: (_, record) => {
        const transitions = STATUS_TRANSITIONS[record.status] || [];
        return (
          <Space size="small">
            {transitions.map((s) => (
              <Button
                key={s}
                size="small"
                type="link"
                icon={STATUS_CONFIG[s].icon}
                onClick={() => handleStatusChange(record.id, s)}
              >
                {STATUS_CONFIG[s].label}
              </Button>
            ))}
            <Popconfirm
              title="确认删除此任务？"
              onConfirm={() => handleDelete(record.id, record.name)}
              okText="确认"
              cancelText="取消"
            >
              <Button size="small" type="link" danger icon={<DeleteOutlined />} />
            </Popconfirm>
          </Space>
        );
      },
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
            任务管理 — {currentStory?.name || '加载中...'}
          </h1>
        </div>
      </div>

      {/* ── 主内容区 ── */}
      <div className="max-w-6xl mx-auto px-6 py-6">
        {/* ── 操作栏 ── */}
        <div className="flex items-center justify-between mb-6">
          <div className="flex items-center gap-4">
            <span className="text-gray-500">共 {quests.length} 个任务</span>
            <Select
              className="w-32"
              options={STATUS_OPTIONS}
              value={statusFilter}
              onChange={handleFilterChange}
            />
          </div>
          <Button
            type="primary"
            icon={<PlusOutlined />}
            onClick={() => setCreateModalOpen(true)}
          >
            创建任务
          </Button>
        </div>

        {/* ── 任务表格 ── */}
        <Table
          rowKey="id"
          columns={columns}
          dataSource={quests}
          loading={loading}
          pagination={{ pageSize: 10, showTotal: (t) => `共 ${t} 条` }}
          locale={{
            emptyText: (
              <Empty description="暂无任务，点击上方按钮创建">
                <Button type="primary" onClick={() => setCreateModalOpen(true)}>
                  创建第一个任务
                </Button>
              </Empty>
            ),
          }}
        />
      </div>

      {/* ── 创建任务弹窗 ── */}
      <Modal
        title="创建新任务"
        open={createModalOpen}
        onOk={handleCreate}
        onCancel={() => {
          setCreateModalOpen(false);
          form.resetFields();
        }}
        confirmLoading={creating}
        okText="创建"
        cancelText="取消"
        width={520}
      >
        <Form form={form} layout="vertical" className="mt-4">
          <Form.Item
            name="name"
            label="任务名称"
            rules={[{ required: true, message: '请输入任务名称' }]}
          >
            <Input placeholder="例如：寻找失落的圣物" />
          </Form.Item>
          <Form.Item name="description" label="任务描述">
            <Input.TextArea placeholder="任务的详细说明（选填）" rows={3} />
          </Form.Item>
          <div className="grid grid-cols-2 gap-4">
            <Form.Item name="priority" label="优先级">
              <Input placeholder="例如：高 / 中 / 低" />
            </Form.Item>
            <Form.Item name="deadline" label="截止时间">
              <DatePicker showTime className="w-full" placeholder="选择截止时间" />
            </Form.Item>
          </div>
          <Form.Item name="reward" label="奖励">
            <Input placeholder="完成任务的奖励描述（选填）" />
          </Form.Item>
        </Form>
      </Modal>
    </div>
  );
}
