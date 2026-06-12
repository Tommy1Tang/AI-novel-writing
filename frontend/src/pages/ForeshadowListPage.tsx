/**
 * 伏笔列表页面
 *
 * 管理故事中的伏笔（线索/暗示），支持按状态筛选。
 * 伏笔状态流转：pending → ready → activated。
 * 支持创建、编辑、删除、激活伏笔操作。
 */

import { useEffect, useState } from 'react';
import { useParams, useNavigate } from 'react-router-dom';
import { Button, Input, Modal, Table, Tabs, Tag, message, Empty, Spin, Tooltip } from 'antd';
import type { ColumnsType } from 'antd/es/table';
import {
  ArrowLeftOutlined,
  PlusOutlined,
  DeleteOutlined,
  ThunderboltOutlined,
  EyeOutlined,
} from '@ant-design/icons';
import { useForeshadowStore } from '../stores/foreshadowStore';
import { useStoryStore } from '../stores/storyStore';
import type { Foreshadow, ForeshadowStatus } from '../api/foreshadowApi';

// ── 常量映射 ───────────────────────────────────────────────

const STATUS_LABEL: Record<ForeshadowStatus, string> = {
  pending: '待激活',
  ready: '已就绪',
  activated: '已激活',
};

const STATUS_COLOR: Record<ForeshadowStatus, string> = {
  pending: 'orange',
  ready: 'blue',
  activated: 'green',
};

const FILTER_TABS = [
  { key: 'all', label: '全部' },
  { key: 'pending', label: '待激活' },
  { key: 'ready', label: '已就绪' },
  { key: 'activated', label: '已激活' },
];

// ── 组件 ───────────────────────────────────────────────────

export default function ForeshadowListPage() {
  const { storyId } = useParams<{ storyId: string }>();
  const navigate = useNavigate();

  const {
    foreshadows,
    loading,
    filterStatus,
    fetchForeshadows,
    fetchStoryName,
    createForeshadow,
    deleteForeshadow,
    activateForeshadow,
    setFilterStatus,
  } = useForeshadowStore();
  const { currentStory, fetchStory } = useStoryStore();

  // ── 创建表单状态 ──
  const [createModalOpen, setCreateModalOpen] = useState(false);
  const [newContent, setNewContent] = useState('');
  const [newHint, setNewHint] = useState('');
  const [newChapter, setNewChapter] = useState('');
  const [creating, setCreating] = useState(false);

  // ── 激活弹窗状态 ──
  const [activateModalOpen, setActivateModalOpen] = useState(false);
  const [activateTarget, setActivateTarget] = useState<Foreshadow | null>(null);
  const [activateChapter, setActivateChapter] = useState('');
  const [activating, setActivating] = useState(false);

  useEffect(() => {
    if (storyId) {
      fetchStory(storyId);
      fetchStoryName(storyId);
    }
  }, [storyId, fetchStory, fetchStoryName]);

  useEffect(() => {
    if (storyId) {
      fetchForeshadows(storyId, filterStatus);
    }
  }, [storyId, filterStatus, fetchForeshadows]);

  // ── 筛选切换 ──
  const handleFilterChange = (key: string) => {
    setFilterStatus(key === 'all' ? undefined : (key as ForeshadowStatus));
  };

  // ── 创建伏笔 ──
  const handleCreate = async () => {
    if (!newContent.trim()) {
      message.warning('请输入伏笔内容');
      return;
    }
    setCreating(true);
    try {
      await createForeshadow(storyId!, {
        content: newContent.trim(),
        hint: newHint.trim() || undefined,
        chapter_created: newChapter.trim() || undefined,
      });
      message.success('伏笔创建成功');
      setCreateModalOpen(false);
      resetCreateForm();
    } catch {
      message.error('创建失败');
    } finally {
      setCreating(false);
    }
  };

  const resetCreateForm = () => {
    setNewContent('');
    setNewHint('');
    setNewChapter('');
  };

  // ── 删除伏笔 ──
  const handleDelete = async (foreshadow: Foreshadow) => {
    Modal.confirm({
      title: '确认删除',
      content: `确定要删除这条伏笔吗？\n\n"${foreshadow.content.slice(0, 80)}${foreshadow.content.length > 80 ? '...' : ''}"\n\n此操作不可恢复。`,
      okText: '删除',
      okType: 'danger',
      cancelText: '取消',
      onOk: async () => {
        try {
          await deleteForeshadow(storyId!, foreshadow.id);
          message.success('已删除');
        } catch {
          message.error('删除失败');
        }
      },
    });
  };

  // ── 激活伏笔 ──
  const openActivateModal = (foreshadow: Foreshadow) => {
    setActivateTarget(foreshadow);
    setActivateChapter(foreshadow.chapter_created || '');
    setActivateModalOpen(true);
  };

  const handleActivate = async () => {
    if (!activateTarget) return;
    setActivating(true);
    try {
      await activateForeshadow(storyId!, activateTarget.id, activateChapter.trim() || undefined);
      message.success('伏笔已激活');
      setActivateModalOpen(false);
      setActivateTarget(null);
      setActivateChapter('');
    } catch {
      message.error('激活失败');
    } finally {
      setActivating(false);
    }
  };

  // ── 表格列定义 ─────────────────────────────────────────

  const columns: ColumnsType<Foreshadow> = [
    {
      title: '伏笔内容',
      dataIndex: 'content',
      key: 'content',
      ellipsis: { showTitle: false },
      render: (text: string) => (
        <Tooltip title={text} placement="topLeft">
          <span className="text-gray-800">{text}</span>
        </Tooltip>
      ),
    },
    {
      title: '提示/线索',
      dataIndex: 'hint',
      key: 'hint',
      width: 200,
      ellipsis: { showTitle: false },
      render: (text: string | null) => (
        <Tooltip title={text || ''} placement="topLeft">
          <span className={text ? 'text-gray-600' : 'text-gray-300'}>
            {text || '—'}
          </span>
        </Tooltip>
      ),
    },
    {
      title: '状态',
      dataIndex: 'status',
      key: 'status',
      width: 100,
      render: (status: ForeshadowStatus) => (
        <Tag color={STATUS_COLOR[status]}>{STATUS_LABEL[status]}</Tag>
      ),
    },
    {
      title: '创建章节',
      dataIndex: 'chapter_created',
      key: 'chapter_created',
      width: 120,
      render: (text: string | null) => text || <span className="text-gray-300">—</span>,
    },
    {
      title: '激活章节',
      dataIndex: 'chapter_activated',
      key: 'chapter_activated',
      width: 120,
      render: (text: string | null) => text || <span className="text-gray-300">—</span>,
    },
    {
      title: '创建时间',
      dataIndex: 'created_at',
      key: 'created_at',
      width: 170,
      render: (text: string) => new Date(text).toLocaleString('zh-CN'),
    },
    {
      title: '操作',
      key: 'actions',
      width: 160,
      fixed: 'right',
      render: (_: unknown, record: Foreshadow) => (
        <div className="flex gap-1">
          {record.status !== 'activated' && (
            <Button
              type="link"
              size="small"
              icon={<ThunderboltOutlined />}
              onClick={() => openActivateModal(record)}
            >
              激活
            </Button>
          )}
          {record.status === 'activated' && (
            <Button
              type="link"
              size="small"
              icon={<EyeOutlined />}
              disabled
              className="text-gray-400"
            >
              已激活
            </Button>
          )}
          <Button
            type="link"
            size="small"
            danger
            icon={<DeleteOutlined />}
            onClick={() => handleDelete(record)}
          >
            删除
          </Button>
        </div>
      ),
    },
  ];

  // ── 渲染 ───────────────────────────────────────────────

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
            <EyeOutlined className="mr-2" />
            伏笔管理 — {currentStory?.name || '加载中...'}
          </h1>
        </div>
      </div>

      {/* ── 主内容区 ── */}
      <div className="max-w-6xl mx-auto px-6 py-6">
        {/* ── 操作栏 ── */}
        <div className="flex items-center justify-between mb-4">
          <Tabs
            activeKey={filterStatus || 'all'}
            onChange={handleFilterChange}
            items={FILTER_TABS}
            className="mb-0"
          />
          <div className="flex items-center gap-3">
            <span className="text-gray-400 text-sm">共 {foreshadows.length} 条伏笔</span>
            <Button
              type="primary"
              icon={<PlusOutlined />}
              onClick={() => setCreateModalOpen(true)}
            >
              创建伏笔
            </Button>
          </div>
        </div>

        {/* ── 伏笔表格 ── */}
        <Spin spinning={loading}>
          <Table
            columns={columns}
            dataSource={foreshadows}
            rowKey="id"
            pagination={{ pageSize: 10, showTotal: (total) => `共 ${total} 条` }}
            locale={{ emptyText: <Empty description="暂无伏笔，点击上方按钮创建" /> }}
            size="middle"
          />
        </Spin>
      </div>

      {/* ── 创建伏笔弹窗 ── */}
      <Modal
        title="创建新伏笔"
        open={createModalOpen}
        onOk={handleCreate}
        onCancel={() => {
          setCreateModalOpen(false);
          resetCreateForm();
        }}
        confirmLoading={creating}
        okText="创建"
        cancelText="取消"
        width={600}
      >
        <div className="flex flex-col gap-4 py-2">
          <div>
            <label className="block mb-1 font-medium">
              伏笔内容 <span className="text-red-500">*</span>
            </label>
            <Input.TextArea
              placeholder="请输入伏笔内容，描述这个伏笔的核心设定"
              value={newContent}
              onChange={(e) => setNewContent(e.target.value)}
              rows={4}
              maxLength={2000}
              showCount
            />
          </div>
          <div>
            <label className="block mb-1 font-medium">提示/线索</label>
            <Input
              placeholder="给读者的暗示线索（选填）"
              value={newHint}
              onChange={(e) => setNewHint(e.target.value)}
            />
          </div>
          <div>
            <label className="block mb-1 font-medium">创建章节</label>
            <Input
              placeholder="埋下伏笔的章节编号，如 第3章（选填）"
              value={newChapter}
              onChange={(e) => setNewChapter(e.target.value)}
            />
          </div>
        </div>
      </Modal>

      {/* ── 激活伏笔弹窗 ── */}
      <Modal
        title="激活伏笔"
        open={activateModalOpen}
        onOk={handleActivate}
        onCancel={() => {
          setActivateModalOpen(false);
          setActivateTarget(null);
          setActivateChapter('');
        }}
        confirmLoading={activating}
        okText="确认激活"
        cancelText="取消"
        okButtonProps={{ danger: false }}
      >
        {activateTarget && (
          <div className="flex flex-col gap-4 py-2">
            <div className="bg-gray-50 rounded-lg p-3">
              <p className="text-gray-500 text-sm mb-1">伏笔内容</p>
              <p className="text-gray-800">{activateTarget.content}</p>
            </div>
            <div>
              <label className="block mb-1 font-medium">激活章节</label>
              <Input
                placeholder="伏笔揭晓的章节编号，如 第12章"
                value={activateChapter}
                onChange={(e) => setActivateChapter(e.target.value)}
              />
            </div>
          </div>
        )}
      </Modal>
    </div>
  );
}
