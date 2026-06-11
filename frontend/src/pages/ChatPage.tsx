/**
 * 故事编写对话页面
 *
 * 这是系统的核心功能页面，提供 AI 辅助的故事编写对话界面。
 *
 * 功能：
 * - 流式对话：实时显示 AI 生成的章节内容
 * - 信息提取：确认保存后自动提取新角色、场景、物品
 * - 重新生成：对不满意的内容重新生成
 * - 对话管理：清空对话历史
 *
 * 组件结构：
 * - ChatPage: 主页面组件
 * - MessageBubble: 已完成的消息气泡
 * - StreamingBubble: 流式生成中的消息气泡
 * - ExtractedInfoPanel: 信息提取结果面板
 */

import { useEffect, useRef, useState } from 'react';
import { useParams, useNavigate } from 'react-router-dom';
import {
  Button,
  Input,
  Card,
  Tag,
  Typography,
  Space,
  Divider,
  message,
} from 'antd';
import {
  ArrowLeftOutlined,
  SendOutlined,
  ReloadOutlined,
  CheckOutlined,
  StopOutlined,
  UserOutlined,
  RobotOutlined,
  TeamOutlined,
  EnvironmentOutlined,
  CrownOutlined,
  ClearOutlined,
} from '@ant-design/icons';
import { useStoryStore } from '../stores/storyStore';
import { useChatStore } from '../stores/chatStore';
import type { ExtractedInfo } from '../api/chatApi';

const { Text, Title } = Typography;

/**
 * 信息提取结果面板组件
 *
 * 展示从章节内容中提取的新角色、场景、物品信息。
 *
 * @param info - 提取的信息数据
 */
function ExtractedInfoPanel({ info }: { info: ExtractedInfo }) {
  return (
    <Card
      size="small"
      className="mt-4 border-emerald-200 bg-emerald-50"
      title={
        <span className="text-emerald-700 text-sm font-semibold">
          <CheckOutlined className="mr-1" />
          信息提取结果
        </span>
      }
    >
      <div className="space-y-3">
        {/* 提取的角色 */}
        {info.characters.length > 0 && (
          <div>
            <Text strong className="text-xs text-gray-500 uppercase tracking-wide">
              <TeamOutlined className="mr-1" />
              角色 ({info.characters.length})
            </Text>
            <div className="flex flex-wrap gap-1 mt-1">
              {info.characters.map((c, i) => (
                <Tag key={i} color="blue">
                  {c.name}
                </Tag>
              ))}
            </div>
          </div>
        )}
        {/* 提取的场景 */}
        {info.locations.length > 0 && (
          <div>
            <Text strong className="text-xs text-gray-500 uppercase tracking-wide">
              <EnvironmentOutlined className="mr-1" />
              场景 ({info.locations.length})
            </Text>
            <div className="flex flex-wrap gap-1 mt-1">
              {info.locations.map((l, i) => (
                <Tag key={i} color="green">
                  {l.name}
                </Tag>
              ))}
            </div>
          </div>
        )}
        {/* 提取的物品 */}
        {info.items.length > 0 && (
          <div>
            <Text strong className="text-xs text-gray-500 uppercase tracking-wide">
              <CrownOutlined className="mr-1" />
              物品 ({info.items.length})
            </Text>
            <div className="flex flex-wrap gap-1 mt-1">
              {info.items.map((item, i) => (
                <Tag key={i} color="orange">
                  {item.name}
                </Tag>
              ))}
            </div>
          </div>
        )}
      </div>
    </Card>
  );
}

/**
 * 消息气泡组件
 *
 * 展示已完成的对话消息（用户或 AI）。
 *
 * @param message - 消息对象，包含 role 和 content
 */
function MessageBubble({ message: msg }: { message: { role: 'user' | 'assistant'; content: string } }) {
  const isUser = msg.role === 'user';

  return (
    <div className={`flex gap-3 ${isUser ? 'flex-row-reverse' : ''}`}>
      {/* 头像 */}
      <div
        className={`flex-shrink-0 w-8 h-8 rounded-full flex items-center justify-center text-white text-xs font-bold ${
          isUser ? 'bg-indigo-500' : 'bg-violet-500'
        }`}
      >
        {isUser ? <UserOutlined /> : <RobotOutlined />}
      </div>
      {/* 消息内容 */}
      <div
        className={`max-w-[75%] rounded-2xl px-4 py-3 text-sm leading-relaxed ${
          isUser
            ? 'bg-indigo-500 text-white rounded-tr-sm'
            : 'bg-white border border-gray-200 text-gray-800 rounded-tl-sm shadow-sm'
        }`}
      >
        <div className="whitespace-pre-wrap">{msg.content}</div>
      </div>
    </div>
  );
}

/**
 * 流式生成气泡组件
 *
 * 展示正在流式生成的消息，带有闪烁的光标动画。
 *
 * @param content - 当前已生成的内容
 */
function StreamingBubble({ content }: { content: string }) {
  return (
    <div className="flex gap-3">
      {/* AI 头像 */}
      <div className="flex-shrink-0 w-8 h-8 rounded-full bg-violet-500 flex items-center justify-center text-white text-xs font-bold">
        <RobotOutlined />
      </div>
      {/* 消息内容 + 光标 */}
      <div className="max-w-[75%] rounded-2xl rounded-tl-sm px-4 py-3 text-sm leading-relaxed bg-white border border-violet-200 text-gray-800 shadow-sm">
        <div className="whitespace-pre-wrap">
          {content}
          {/* 闪烁光标 */}
          <span className="inline-block w-0.5 h-4 bg-violet-400 ml-0.5 animate-pulse align-text-bottom" />
        </div>
      </div>
    </div>
  );
}

/**
 * ChatPage 主组件
 *
 * 故事编写对话页面的核心组件。
 */
export default function ChatPage() {
  const { storyId } = useParams<{ storyId: string }>();
  const navigate = useNavigate();
  const { currentStory, fetchStory } = useStoryStore();
  const {
    messages,
    currentContent,
    isGenerating,
    extractedInfo,
    error,
    setStoryId,
    sendMessage,
    stopGenerating,
    regenerate,
    confirmSave,
    clearChat,
  } = useChatStore();

  const [inputValue, setInputValue] = useState('');
  const messagesEndRef = useRef<HTMLDivElement>(null);
  const inputRef = useRef<HTMLInputElement>(null);

  // 初始化：设置故事 ID 并加载故事信息
  useEffect(() => {
    if (storyId) {
      setStoryId(storyId);
      fetchStory(storyId);
    }
  }, [storyId, setStoryId, fetchStory]);

  // 自动滚动到最新消息
  useEffect(() => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  }, [messages, currentContent]);

  /**
   * 处理发送消息
   */
  const handleSend = () => {
    const text = inputValue.trim();
    if (!text || isGenerating) return;
    sendMessage(text);
    setInputValue('');
    inputRef.current?.focus();
  };

  /**
   * 处理确认保存
   */
  const handleConfirm = async () => {
    try {
      await confirmSave();
      message.success('内容已确认保存，信息已提取');
    } catch {
      message.error('保存失败，请重试');
    }
  };

  /**
   * 处理重新生成
   */
  const handleRegenerate = async () => {
    try {
      await regenerate();
      message.info('正在重新生成...');
    } catch {
      message.error('重新生成失败');
    }
  };

  // 判断是否可以确认/重新生成
  const lastAssistantMessage = [...messages].reverse().find((m) => m.role === 'assistant');
  const canConfirm = !isGenerating && lastAssistantMessage && !extractedInfo;
  const canRegenerate = !isGenerating && lastAssistantMessage && !extractedInfo;

  return (
    <div className="h-screen flex flex-col bg-gray-50">
      {/* 顶部标题栏 */}
      <div className="bg-white border-b border-gray-200 px-4 py-3 flex-shrink-0">
        <div className="max-w-4xl mx-auto flex items-center gap-3">
          <Button
            type="text"
            icon={<ArrowLeftOutlined />}
            onClick={() => navigate(`/stories/${storyId}`)}
            className="text-gray-500 hover:text-gray-700"
          />
          <div className="flex-1 min-w-0">
            <Title level={5} className="!mb-0 !text-base truncate">
              {currentStory?.name || '故事编写'}
            </Title>
            <Text type="secondary" className="text-xs">
              AI 故事编写对话
            </Text>
          </div>
          <Button
            type="text"
            icon={<ClearOutlined />}
            onClick={() => {
              clearChat();
              message.info('对话已清空');
            }}
            className="text-gray-400 hover:text-gray-600"
            title="清空对话"
          />
        </div>
      </div>

      {/* 消息区域 */}
      <div className="flex-1 overflow-y-auto px-4 py-6">
        <div className="max-w-4xl mx-auto space-y-4">
          {/* 空状态提示 */}
          {messages.length === 0 && !currentContent && (
            <div className="text-center py-16">
              <div className="w-16 h-16 mx-auto mb-4 rounded-full bg-gradient-to-br from-indigo-400 to-violet-500 flex items-center justify-center">
                <RobotOutlined className="text-2xl text-white" />
              </div>
              <Title level={4} className="!text-gray-600">
                开始编写你的故事
              </Title>
              <Text type="secondary" className="text-sm">
                输入你的故事构思、角色设定、场景描述，AI 将帮你生成精彩内容
              </Text>
              {/* 快捷提示按钮 */}
              <div className="flex flex-wrap justify-center gap-2 mt-4 max-w-lg mx-auto">
                {[
                  '帮我构思一个奇幻冒险故事',
                  '创建一个科幻背景的设定',
                  '写一段悬疑氛围的开场',
                ].map((hint) => (
                  <Button
                    key={hint}
                    size="small"
                    type="default"
                    onClick={() => {
                      setInputValue(hint);
                      inputRef.current?.focus();
                    }}
                    className="!rounded-full !text-xs !border-gray-300 !text-gray-600 hover:!border-indigo-400 hover:!text-indigo-600"
                  >
                    {hint}
                  </Button>
                ))}
              </div>
            </div>
          )}

          {/* 已完成的消息 */}
          {messages.map((msg, idx) => (
            <MessageBubble key={idx} message={msg} />
          ))}

          {/* 流式生成中的消息 */}
          {currentContent && <StreamingBubble content={currentContent} />}

          {/* 错误提示 */}
          {error && (
            <div className="flex justify-center">
              <Tag color="error" className="!text-sm !py-1 !px-3">
                {error}
              </Tag>
            </div>
          )}

          {/* 滚动锚点 */}
          <div ref={messagesEndRef} />
        </div>
      </div>

      {/* 信息提取结果 */}
      {extractedInfo && (
        <div className="px-4 pb-2 flex-shrink-0">
          <div className="max-w-4xl mx-auto">
            <ExtractedInfoPanel info={extractedInfo} />
          </div>
        </div>
      )}

      {/* 操作按钮（重新生成、确认保存） */}
      {lastAssistantMessage && !extractedInfo && (
        <div className="px-4 pb-2 flex-shrink-0">
          <div className="max-w-4xl mx-auto">
            <Space>
              {canRegenerate && (
                <Button
                  icon={<ReloadOutlined />}
                  onClick={handleRegenerate}
                  disabled={isGenerating}
                >
                  重新生成
                </Button>
              )}
              {canConfirm && (
                <Button
                  type="primary"
                  icon={<CheckOutlined />}
                  onClick={handleConfirm}
                  className="!bg-emerald-500 hover:!bg-emerald-600 !border-emerald-500 hover:!border-emerald-600"
                >
                  确认保存
                </Button>
              )}
            </Space>
          </div>
        </div>
      )}

      {/* 一致性检查提示 */}
      {extractedInfo && (
        <div className="px-4 pb-2 flex-shrink-0">
          <div className="max-w-4xl mx-auto">
            <Card size="small" className="!bg-amber-50 !border-amber-200">
              <Text className="text-xs text-amber-700">
                一致性检查：AI 已从对话中提取了角色、场景和物品信息。请确认这些信息是否准确，
                如有需要可在对应管理页面进行调整。
              </Text>
            </Card>
          </div>
        </div>
      )}

      {/* 输入区域 */}
      <div className="bg-white border-t border-gray-200 px-4 py-3 flex-shrink-0">
        <div className="max-w-4xl mx-auto">
          <div className="flex gap-2 items-end">
            <Input
              ref={inputRef as never}
              value={inputValue}
              onChange={(e) => setInputValue(e.target.value)}
              onPressEnter={handleSend}
              placeholder="输入你的故事构思..."
              disabled={isGenerating}
              className="!rounded-xl !py-2"
              size="large"
            />
            {isGenerating ? (
              // 生成中显示停止按钮
              <Button
                type="primary"
                danger
                icon={<StopOutlined />}
                onClick={stopGenerating}
                className="!rounded-xl !h-10 !px-4"
              >
                停止
              </Button>
            ) : (
              // 空闲状态显示发送按钮
              <Button
                type="primary"
                icon={<SendOutlined />}
                onClick={handleSend}
                disabled={!inputValue.trim()}
                className="!rounded-xl !h-10 !px-4 !bg-indigo-500 hover:!bg-indigo-600 !border-indigo-500 hover:!border-indigo-600"
              >
                发送
              </Button>
            )}
          </div>
        </div>
      </div>
    </div>
  );
}
