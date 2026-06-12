/**
 * 故事详情页面
 *
 * 展示故事的详细信息，并提供进入各子功能的入口。
 *
 * 功能：
 * - 显示故事基本信息（名称、简介、状态、统计数据）
 * - 提供功能入口：故事编写、角色管理、场景管理、物品管理
 * - 返回故事列表
 */

import { useEffect } from 'react';
import { useParams, useNavigate } from 'react-router-dom';
import { Button, Card, Spin, Descriptions, Tabs } from 'antd';
import { ArrowLeftOutlined, SettingOutlined, TeamOutlined, EnvironmentOutlined, BookOutlined, CrownOutlined, AppstoreOutlined } from '@ant-design/icons';
import { useStoryStore } from '../stores/storyStore';

/**
 * StoryDetailPage 组件
 *
 * 故事详情页面，展示故事信息和功能入口。
 */
export default function StoryDetailPage() {
  const { storyId } = useParams<{ storyId: string }>();
  const navigate = useNavigate();
  const { currentStory, loading, fetchStory, clearCurrentStory } = useStoryStore();

  // 加载故事详情，离开时清除
  useEffect(() => {
    if (storyId) {
      fetchStory(storyId);
    }
    return () => clearCurrentStory();
  }, [storyId, fetchStory, clearCurrentStory]);

  // 加载中状态
  if (loading || !currentStory) {
    return (
      <div className="min-h-screen flex items-center justify-center">
        <Spin size="large" />
      </div>
    );
  }

  /**
   * 功能标签页配置
   *
   * 每个标签对应一个功能模块的入口。
   */
  const tabItems = [
    {
      key: 'chat',
      label: (
        <span><BookOutlined /> 故事编写</span>
      ),
      children: (
        <Card>
          <p>故事编写对话功能</p>
          <p className="text-gray-500 mt-2 mb-4">进入 AI 对话界面，开始编写和生成故事内容。</p>
          <Button type="primary" onClick={() => navigate(`/stories/${storyId}/chat`)}>
            进入故事编写
          </Button>
        </Card>
      ),
    },
    {
      key: 'characters',
      label: (
        <span><TeamOutlined /> 角色管理</span>
      ),
      children: (
        <Card>
          <p>角色管理功能</p>
          <p className="text-gray-500 mt-2 mb-4">管理故事中的角色，包括角色创建、特征管理、关系管理等。</p>
          <Button type="primary" onClick={() => navigate(`/stories/${storyId}/characters`)}>
            进入角色管理
          </Button>
        </Card>
      ),
    },
    {
      key: 'locations',
      label: (
        <span><EnvironmentOutlined /> 场景管理</span>
      ),
      children: (
        <Card>
          <p>场景管理功能</p>
          <p className="text-gray-500 mt-2 mb-4">管理故事中的场景，包括场景创建、层级管理、连通性等。</p>
          <Button type="primary" onClick={() => navigate(`/stories/${storyId}/locations`)}>
            进入场景管理
          </Button>
        </Card>
      ),
    },
    {
      key: 'items',
      label: (
        <span><CrownOutlined /> 物品管理</span>
      ),
      children: (
        <Card>
          <p>物品管理功能</p>
          <p className="text-gray-500 mt-2 mb-4">管理故事中的物品，包括物品创建、特征管理、持有者管理等。</p>
          <Button type="primary" onClick={() => navigate(`/stories/${storyId}/items`)}>
            进入物品管理
          </Button>
        </Card>
      ),
    },
    {
      key: 'features',
      label: (
        <span><AppstoreOutlined /> 特征管理</span>
      ),
      children: (
        <Card>
          <p>特征管理功能</p>
          <p className="text-gray-500 mt-2 mb-4">管理故事中的特征定义和特征组，包括创建特征、创建特征组、绑定特征到特征组等。</p>
          <Button type="primary" onClick={() => navigate(`/stories/${storyId}/features`)}>
            进入特征管理
          </Button>
        </Card>
      ),
    },
  ];

  return (
    <div className="min-h-screen bg-gray-50">
      {/* 顶部导航栏 */}
      <div className="bg-white shadow-sm">
        <div className="max-w-6xl mx-auto px-6 py-4 flex items-center gap-4">
          <Button icon={<ArrowLeftOutlined />} onClick={() => navigate('/stories')}>
            返回
          </Button>
          <h1 className="text-xl font-bold">故事：{currentStory.name}</h1>
        </div>
      </div>

      <div className="max-w-6xl mx-auto px-6 py-6">
        {/* 故事基本信息卡片 */}
        <Card className="mb-6">
          <Descriptions column={3}>
            <Descriptions.Item label="故事名称">{currentStory.name}</Descriptions.Item>
            <Descriptions.Item label="简介">{currentStory.description || '暂无'}</Descriptions.Item>
            <Descriptions.Item label="状态">{currentStory.status}</Descriptions.Item>
            <Descriptions.Item label="章节数">{currentStory.chapter_count}</Descriptions.Item>
            <Descriptions.Item label="角色数">{currentStory.character_count}</Descriptions.Item>
            <Descriptions.Item label="场景数">{currentStory.location_count}</Descriptions.Item>
          </Descriptions>
        </Card>

        {/* 功能标签页 */}
        <Tabs defaultActiveKey="chat" items={tabItems} />
      </div>
    </div>
  );
}
