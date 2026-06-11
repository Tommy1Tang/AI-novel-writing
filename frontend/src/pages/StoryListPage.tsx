/**
 * 故事列表页面
 *
 * 这是应用的首页，展示所有故事的列表。
 * 用户可以在此页面创建新故事、进入故事详情、删除故事。
 *
 * 功能：
 * - 展示故事列表（卡片布局）
 * - 创建新故事（弹窗表单）
 * - 删除故事（确认弹窗）
 * - 进入故事详情页
 * - 进入系统设置页
 */

import { useEffect, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { Button, Card, Input, Modal, message, Empty, Spin } from 'antd';
import { PlusOutlined, DeleteOutlined, EnterOutlined, SettingOutlined } from '@ant-design/icons';
import { useStoryStore } from '../stores/storyStore';

/**
 * StoryListPage 组件
 *
 * 故事列表页面的主组件。
 */
export default function StoryListPage() {
  const navigate = useNavigate();
  // 从 Zustand store 获取状态和方法
  const { stories, loading, fetchStories, createStory, deleteStory } = useStoryStore();

  // 创建弹窗相关状态
  const [createModalOpen, setCreateModalOpen] = useState(false);
  const [newName, setNewName] = useState('');
  const [newDesc, setNewDesc] = useState('');
  const [creating, setCreating] = useState(false);

  // 页面加载时获取故事列表
  useEffect(() => {
    fetchStories();
  }, [fetchStories]);

  /**
   * 处理创建故事
   *
   * 验证表单后调用 API 创建故事，成功后跳转到故事详情页。
   */
  const handleCreate = async () => {
    if (!newName.trim()) {
      message.warning('请输入故事名称');
      return;
    }
    setCreating(true);
    try {
      const story = await createStory(newName.trim(), newDesc.trim() || undefined);
      message.success('故事创建成功');
      setCreateModalOpen(false);
      setNewName('');
      setNewDesc('');
      navigate(`/stories/${story.id}`);
    } catch {
      message.error('创建失败');
    } finally {
      setCreating(false);
    }
  };

  /**
   * 处理删除故事
   *
   * 弹出确认对话框，确认后删除故事。
   *
   * @param id - 故事 ID
   * @param name - 故事名称（用于确认提示）
   */
  const handleDelete = async (id: string, name: string) => {
    Modal.confirm({
      title: '确认删除',
      content: `确定要删除故事「${name}」吗？此操作不可恢复。`,
      onOk: async () => {
        try {
          await deleteStory(id);
          message.success('已删除');
        } catch {
          message.error('删除失败');
        }
      },
    });
  };

  return (
    <div className="min-h-screen bg-gray-50 p-6">
      <div className="max-w-4xl mx-auto">
        {/* 页面标题和操作按钮 */}
        <div className="flex items-center justify-between mb-6">
          <h1 className="text-2xl font-bold">AI 故事编写引擎</h1>
          <div className="flex gap-2">
            <Button icon={<SettingOutlined />} onClick={() => navigate('/settings')}>
              系统设置
            </Button>
            <Button type="primary" icon={<PlusOutlined />} onClick={() => setCreateModalOpen(true)}>
              创建故事
            </Button>
          </div>
        </div>

        {/* 故事列表 */}
        <Spin spinning={loading}>
          {stories.length === 0 && !loading ? (
            // 空状态提示
            <Empty description="暂无故事，点击上方按钮创建">
              <Button type="primary" onClick={() => setCreateModalOpen(true)}>
                创建第一个故事
              </Button>
            </Empty>
          ) : (
            // 故事卡片列表
            <div className="grid gap-4">
              {stories.map((story) => (
                <Card
                  key={story.id}
                  hoverable
                  onClick={() => navigate(`/stories/${story.id}`)}
                  actions={[
                    <Button
                      key="enter"
                      type="link"
                      icon={<EnterOutlined />}
                      onClick={(e) => {
                        e.stopPropagation(); // 阻止冒泡，避免触发卡片点击
                        navigate(`/stories/${story.id}`);
                      }}
                    >
                      进入
                    </Button>,
                    <Button
                      key="delete"
                      type="link"
                      danger
                      icon={<DeleteOutlined />}
                      onClick={(e) => {
                        e.stopPropagation();
                        handleDelete(story.id, story.name);
                      }}
                    >
                      删除
                    </Button>,
                  ]}
                >
                  <Card.Meta
                    title={story.name}
                    description={
                      <div>
                        <p>{story.description || '暂无描述'}</p>
                        <div className="flex gap-4 mt-2 text-sm text-gray-500">
                          <span>章节: {story.chapter_count}</span>
                          <span>角色: {story.character_count}</span>
                          <span>场景: {story.location_count}</span>
                        </div>
                      </div>
                    }
                  />
                </Card>
              ))}
            </div>
          )}
        </Spin>

        {/* 创建故事弹窗 */}
        <Modal
          title="创建新故事"
          open={createModalOpen}
          onOk={handleCreate}
          onCancel={() => setCreateModalOpen(false)}
          confirmLoading={creating}
          okText="创建"
          cancelText="取消"
        >
          <div className="flex flex-col gap-4 py-2">
            <div>
              <label className="block mb-1 font-medium">故事名称 *</label>
              <Input
                placeholder="请输入故事名称"
                value={newName}
                onChange={(e) => setNewName(e.target.value)}
                onPressEnter={handleCreate}
              />
            </div>
            <div>
              <label className="block mb-1 font-medium">故事简介</label>
              <Input.TextArea
                placeholder="请输入故事简介（选填）"
                value={newDesc}
                onChange={(e) => setNewDesc(e.target.value)}
                rows={3}
              />
            </div>
          </div>
        </Modal>
      </div>
    </div>
  );
}
