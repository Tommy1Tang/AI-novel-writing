/**
 * 写作模板管理页面
 *
 * 管理故事的写作模板，为不同类型的小说添加专属的写作参考。
 * 模板分类：
 * - action: 打斗描写
 * - character: 人物描写
 * - atmosphere: 场景氛围
 * - plot: 情节设计
 * - dialogue: 对话技巧
 * - other: 其他
 */

import { useEffect, useState } from 'react';
import { useParams, useNavigate } from 'react-router-dom';
import { Button, Card, Spin, Modal, Input, Select, message, Empty, Popconfirm, Tag } from 'antd';
import {
  ArrowLeftOutlined,
  PlusOutlined,
  DeleteOutlined,
  EditOutlined,
  FileTextOutlined,
} from '@ant-design/icons';
import api from '../api';
import { useStoryStore } from '../stores/storyStore';

const { TextArea } = Input;

/** 模板分类选项 */
const CATEGORY_OPTIONS = [
  { label: '打斗描写', value: 'action' },
  { label: '人物描写', value: 'character' },
  { label: '场景氛围', value: 'atmosphere' },
  { label: '情节设计', value: 'plot' },
  { label: '对话技巧', value: 'dialogue' },
  { label: '其他', value: 'other' },
];

/** 分类颜色映射 */
const CATEGORY_COLOR_MAP: Record<string, string> = {
  action: 'red',
  character: 'blue',
  atmosphere: 'green',
  plot: 'orange',
  dialogue: 'purple',
  other: 'default',
};

/** 写作模板接口 */
interface WritingTemplate {
  id: string;
  story_id: string;
  category: string;
  name: string;
  description: string | null;
  content: string;
  is_active: boolean;
  sort_order: number;
  created_at: string;
  updated_at: string;
}

export default function WritingTemplatePage() {
  const { storyId } = useParams<{ storyId: string }>();
  const navigate = useNavigate();
  const { currentStory, fetchStory } = useStoryStore();

  const [templates, setTemplates] = useState<WritingTemplate[]>([]);
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);

  // 创建/编辑弹窗状态
  const [showModal, setShowModal] = useState(false);
  const [editingTemplate, setEditingTemplate] = useState<WritingTemplate | null>(null);
  const [formData, setFormData] = useState({
    name: '',
    category: 'action',
    description: '',
    content: '',
  });

  useEffect(() => {
    if (storyId) {
      fetchStory(storyId);
      fetchTemplates();
    }
  }, [storyId, fetchStory]);

  /** 获取模板列表 */
  const fetchTemplates = async () => {
    if (!storyId) return;
    setLoading(true);
    try {
      const response = await api.get(`/stories/${storyId}/writing-rules/`);
      setTemplates(response.data);
    } catch {
      message.error('获取写作模板失败');
    } finally {
      setLoading(false);
    }
  };

  /** 打开创建弹窗 */
  const handleOpenCreate = () => {
    setEditingTemplate(null);
    setFormData({ name: '', category: 'action', description: '', content: '' });
    setShowModal(true);
  };

  /** 打开编辑弹窗 */
  const handleOpenEdit = (template: WritingTemplate) => {
    setEditingTemplate(template);
    setFormData({
      name: template.name,
      category: template.category,
      description: template.description || '',
      content: template.content,
    });
    setShowModal(true);
  };

  /** 保存模板 */
  const handleSave = async () => {
    if (!storyId) return;
    if (!formData.name.trim()) {
      message.warning('请输入模板名称');
      return;
    }
    if (!formData.content.trim()) {
      message.warning('请输入模板内容');
      return;
    }

    setSaving(true);
    try {
      if (editingTemplate) {
        // 更新
        await api.put(`/stories/${storyId}/writing-rules/${editingTemplate.id}`, {
          name: formData.name.trim(),
          category: formData.category,
          description: formData.description.trim() || null,
          content: formData.content.trim(),
        });
        message.success('模板更新成功');
      } else {
        // 创建
        await api.post(`/stories/${storyId}/writing-rules/`, {
          name: formData.name.trim(),
          category: formData.category,
          description: formData.description.trim() || null,
          content: formData.content.trim(),
        });
        message.success('模板创建成功');
      }
      setShowModal(false);
      fetchTemplates();
    } catch {
      message.error('保存失败');
    } finally {
      setSaving(false);
    }
  };

  /** 删除模板 */
  const handleDelete = async (templateId: string) => {
    if (!storyId) return;
    try {
      await api.delete(`/stories/${storyId}/writing-rules/${templateId}`);
      message.success('模板已删除');
      fetchTemplates();
    } catch {
      message.error('删除失败');
    }
  };

  /** 切换模板启用状态 */
  const handleToggleActive = async (template: WritingTemplate) => {
    if (!storyId) return;
    try {
      await api.put(`/stories/${storyId}/writing-rules/${template.id}`, {
        is_active: !template.is_active,
      });
      fetchTemplates();
    } catch {
      message.error('更新状态失败');
    }
  };

  return (
    <div className="min-h-screen bg-gray-50">
      {/* 顶部栏 */}
      <div className="bg-white shadow-sm">
        <div className="max-w-6xl mx-auto px-6 py-4 flex items-center gap-4">
          <Button
            icon={<ArrowLeftOutlined />}
            onClick={() => navigate(`/stories/${storyId}`)}
          >
            返回
          </Button>
          <h1 className="text-xl font-bold">
            <FileTextOutlined className="mr-2" />
            写作模板 — {currentStory?.name || '加载中...'}
          </h1>
        </div>
      </div>

      {/* 主内容区 */}
      <div className="max-w-6xl mx-auto px-6 py-6">
        {/* 说明卡片 */}
        <Card className="mb-6">
          <div className="text-gray-500 text-sm">
            <p className="mb-2">
              <strong>写作模板</strong>用于为不同类型的小说添加专属的写作参考。
            </p>
            <p>
              例如：武侠小说可以添加「打斗描写」模板，科幻小说可以添加「人物描写」模板。
              在生成章节时，AI 会参考这些模板来写作风格。
            </p>
          </div>
        </Card>

        {/* 操作栏 */}
        <div className="flex items-center justify-between mb-6">
          <span className="text-gray-500">共 {templates.length} 个模板</span>
          <Button
            type="primary"
            icon={<PlusOutlined />}
            onClick={handleOpenCreate}
          >
            添加模板
          </Button>
        </div>

        {/* 模板列表 */}
        <Spin spinning={loading}>
          {templates.length === 0 ? (
            <Empty description="暂无写作模板">
              <Button type="primary" icon={<PlusOutlined />} onClick={handleOpenCreate}>
                添加第一个模板
              </Button>
            </Empty>
          ) : (
            <div className="space-y-4">
              {templates.map((template) => (
                <Card
                  key={template.id}
                  className={!template.is_active ? 'opacity-60' : ''}
                >
                  <div className="flex items-start justify-between">
                    <div className="flex-1">
                      <div className="flex items-center gap-2 mb-2">
                        <span className="font-medium text-lg">{template.name}</span>
                        <Tag color={CATEGORY_COLOR_MAP[template.category] || 'default'}>
                          {CATEGORY_OPTIONS.find((c) => c.value === template.category)?.label || template.category}
                        </Tag>
                        {!template.is_active && <Tag color="default">已禁用</Tag>}
                      </div>
                      {template.description && (
                        <p className="text-gray-500 text-sm mb-3">{template.description}</p>
                      )}
                      <div className="bg-gray-50 p-3 rounded text-sm whitespace-pre-wrap max-h-40 overflow-y-auto">
                        {template.content}
                      </div>
                    </div>
                    <div className="flex gap-2 ml-4">
                      <Button
                        size="small"
                        onClick={() => handleToggleActive(template)}
                      >
                        {template.is_active ? '禁用' : '启用'}
                      </Button>
                      <Button
                        size="small"
                        icon={<EditOutlined />}
                        onClick={() => handleOpenEdit(template)}
                      />
                      <Popconfirm
                        title="确定删除此模板吗？"
                        onConfirm={() => handleDelete(template.id)}
                      >
                        <Button size="small" danger icon={<DeleteOutlined />} />
                      </Popconfirm>
                    </div>
                  </div>
                </Card>
              ))}
            </div>
          )}
        </Spin>
      </div>

      {/* 创建/编辑弹窗 */}
      <Modal
        title={editingTemplate ? '编辑模板' : '添加模板'}
        open={showModal}
        onOk={handleSave}
        onCancel={() => setShowModal(false)}
        okText="保存"
        cancelText="取消"
        width={700}
        confirmLoading={saving}
      >
        <div className="space-y-4">
          <div>
            <label className="block text-sm font-medium mb-1">模板名称 *</label>
            <Input
              placeholder="例如：打斗描写、人物外貌、场景氛围"
              value={formData.name}
              onChange={(e) => setFormData((prev) => ({ ...prev, name: e.target.value }))}
            />
          </div>
          <div>
            <label className="block text-sm font-medium mb-1">模板分类</label>
            <Select
              value={formData.category}
              onChange={(value) => setFormData((prev) => ({ ...prev, category: value }))}
              options={CATEGORY_OPTIONS}
              className="w-full"
            />
          </div>
          <div>
            <label className="block text-sm font-medium mb-1">描述（可选）</label>
            <Input
              placeholder="简要说明此模板的用途"
              value={formData.description}
              onChange={(e) => setFormData((prev) => ({ ...prev, description: e.target.value }))}
            />
          </div>
          <div>
            <label className="block text-sm font-medium mb-1">模板内容 *</label>
            <TextArea
              placeholder="输入写作参考内容，AI 会在生成章节时参考这些内容..."
              value={formData.content}
              onChange={(e) => setFormData((prev) => ({ ...prev, content: e.target.value }))}
              rows={10}
              style={{ fontFamily: 'var(--font-mono)', fontSize: 'var(--text-sm)' }}
            />
          </div>
        </div>
      </Modal>
    </div>
  );
}
