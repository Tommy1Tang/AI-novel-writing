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
 * 设计特点：
 * - 使用新的设计系统，统一视觉风格
 * - 温暖的橙色主色调，体现人文创作感
 * - 沉浸式对话界面，专注于内容创作
 * - 微交互动画，提升用户体验
 */

import { useEffect, useRef, useState } from 'react';
import { useParams, useNavigate } from 'react-router-dom';
import { useStoryStore } from '../stores/storyStore';
import { useChatStore } from '../stores/chatStore';
import type { ExtractedInfo } from '../api/chatApi';
import StoryContextPanel from '../components/StoryContextPanel';
import { useTimeStore } from '../stores/timeStore';
import TimeDisplay from '../components/TimeDisplay';

/**
 * 信息提取结果面板组件
 *
 * 展示从章节内容中提取的新角色、场景、物品信息。
 *
 * @param info - 提取的信息数据
 */
function ExtractedInfoPanel({ info }: { info: ExtractedInfo }) {
  return (
    <div 
      className="card"
      style={{ 
        backgroundColor: 'rgba(120, 140, 93, 0.05)',
        borderColor: 'var(--color-success)',
        animation: 'slideUp 0.3s var(--ease-out)'
      }}
    >
      <div 
        className="flex items-center gap-2 mb-4"
        style={{ 
          paddingBottom: 'var(--space-3)',
          borderBottom: '1px solid var(--color-border)'
        }}
      >
        <div 
          className="w-6 h-6 rounded-full flex items-center justify-center"
          style={{ backgroundColor: 'var(--color-success)' }}
        >
          <svg 
            className="w-4 h-4 text-white" 
            fill="none" 
            stroke="currentColor" 
            viewBox="0 0 24 24"
          >
            <path 
              strokeLinecap="round" 
              strokeLinejoin="round" 
              strokeWidth={2} 
              d="M5 13l4 4L19 7"
            />
          </svg>
        </div>
        <h4 
          style={{ 
            fontFamily: 'var(--font-heading)',
            fontSize: 'var(--text-sm)',
            fontWeight: 'var(--font-semibold)',
            color: 'var(--color-success-dark)',
            margin: 0
          }}
        >
          信息提取结果
        </h4>
      </div>
      <div className="space-y-3">
        {/* 提取的角色 */}
        {info.characters.length > 0 && (
          <div>
            <div 
              className="flex items-center gap-2 mb-2"
              style={{ 
                fontSize: 'var(--text-xs)',
                fontWeight: 'var(--font-medium)',
                color: 'var(--color-text-secondary)',
                textTransform: 'uppercase',
                letterSpacing: 'var(--tracking-wider)'
              }}
            >
              <svg 
                className="w-4 h-4" 
                style={{ color: 'var(--color-secondary)' }}
                fill="none" 
                stroke="currentColor" 
                viewBox="0 0 24 24"
              >
                <path 
                  strokeLinecap="round" 
                  strokeLinejoin="round" 
                  strokeWidth={2} 
                  d="M17 20h5v-2a3 3 0 00-5.356-1.857M17 20H7m10 0v-2c0-.656-.126-1.283-.356-1.857M7 20H2v-2a3 3 0 015.356-1.857M7 20v-2c0-.656.126-1.283.356-1.857m0 0a5.002 5.002 0 019.288 0M15 7a3 3 0 11-6 0 3 3 0 016 0zm6 3a2 2 0 11-4 0 2 2 0 014 0zM7 10a2 2 0 11-4 0 2 2 0 014 0z"
                />
              </svg>
              角色 ({info.characters.length})
            </div>
            <div className="flex flex-wrap gap-2">
              {info.characters.map((c, i) => (
                <span 
                  key={i} 
                  className="tag"
                  style={{ 
                    backgroundColor: 'rgba(106, 155, 204, 0.1)',
                    color: 'var(--color-info-dark)'
                  }}
                >
                  {c.name}
                </span>
              ))}
            </div>
          </div>
        )}
        {/* 提取的场景 */}
        {info.locations.length > 0 && (
          <div>
            <div 
              className="flex items-center gap-2 mb-2"
              style={{ 
                fontSize: 'var(--text-xs)',
                fontWeight: 'var(--font-medium)',
                color: 'var(--color-text-secondary)',
                textTransform: 'uppercase',
                letterSpacing: 'var(--tracking-wider)'
              }}
            >
              <svg 
                className="w-4 h-4" 
                style={{ color: 'var(--color-tertiary)' }}
                fill="none" 
                stroke="currentColor" 
                viewBox="0 0 24 24"
              >
                <path 
                  strokeLinecap="round" 
                  strokeLinejoin="round" 
                  strokeWidth={2} 
                  d="M17.657 16.657L13.414 20.9a1.998 1.998 0 01-2.827 0l-4.244-4.243a8 8 0 1111.314 0z"
                />
                <path 
                  strokeLinecap="round" 
                  strokeLinejoin="round" 
                  strokeWidth={2} 
                  d="M15 11a3 3 0 11-6 0 3 3 0 016 0z"
                />
              </svg>
              场景 ({info.locations.length})
            </div>
            <div className="flex flex-wrap gap-2">
              {info.locations.map((l, i) => (
                <span 
                  key={i} 
                  className="tag"
                  style={{ 
                    backgroundColor: 'rgba(120, 140, 93, 0.1)',
                    color: 'var(--color-success-dark)'
                  }}
                >
                  {l.name}
                </span>
              ))}
            </div>
          </div>
        )}
        {/* 提取的物品 */}
        {info.items.length > 0 && (
          <div>
            <div 
              className="flex items-center gap-2 mb-2"
              style={{ 
                fontSize: 'var(--text-xs)',
                fontWeight: 'var(--font-medium)',
                color: 'var(--color-text-secondary)',
                textTransform: 'uppercase',
                letterSpacing: 'var(--tracking-wider)'
              }}
            >
              <svg 
                className="w-4 h-4" 
                style={{ color: 'var(--color-accent)' }}
                fill="none" 
                stroke="currentColor" 
                viewBox="0 0 24 24"
              >
                <path 
                  strokeLinecap="round" 
                  strokeLinejoin="round" 
                  strokeWidth={2} 
                  d="M5 3v4M3 5h4M6 17v4m-2-2h4m5-16l2.286 6.857L21 12l-5.714 2.143L13 21l-2.286-6.857L5 12l5.714-2.143L13 3z"
                />
              </svg>
              物品 ({info.items.length})
            </div>
            <div className="flex flex-wrap gap-2">
              {info.items.map((item, i) => (
                <span 
                  key={i} 
                  className="tag"
                  style={{ 
                    backgroundColor: 'rgba(176, 122, 172, 0.1)',
                    color: 'var(--color-accent-dark)'
                  }}
                >
                  {item.name}
                </span>
              ))}
            </div>
          </div>
        )}
      </div>
    </div>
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
    <div 
      className={`flex gap-3 ${isUser ? 'flex-row-reverse' : ''}`}
      style={{ animation: 'slideUp 0.3s var(--ease-out)' }}
    >
      {/* 头像 */}
      <div
        className="flex-shrink-0 w-8 h-8 rounded-full flex items-center justify-center"
        style={{ 
          backgroundColor: isUser ? 'var(--color-primary)' : 'var(--color-secondary)',
          color: 'white',
          fontSize: 'var(--text-xs)',
          fontWeight: 'var(--font-bold)'
        }}
      >
        {isUser ? (
          <svg 
            className="w-4 h-4" 
            fill="none" 
            stroke="currentColor" 
            viewBox="0 0 24 24"
          >
            <path 
              strokeLinecap="round" 
              strokeLinejoin="round" 
              strokeWidth={2} 
              d="M16 7a4 4 0 11-8 0 4 4 0 018 0zM12 14a7 7 0 00-7 7h14a7 7 0 00-7-7z"
            />
          </svg>
        ) : (
          <svg 
            className="w-4 h-4" 
            fill="none" 
            stroke="currentColor" 
            viewBox="0 0 24 24"
          >
            <path 
              strokeLinecap="round" 
              strokeLinejoin="round" 
              strokeWidth={2} 
              d="M9.75 17L9 20l-1 1h8l-1-1-.75-3M3 13h18M5 17h14a2 2 0 002-2V5a2 2 0 00-2-2H5a2 2 0 00-2 2v10a2 2 0 002 2z"
            />
          </svg>
        )}
      </div>
      {/* 消息内容 */}
      <div
        className="max-w-[75%] rounded-2xl px-4 py-3"
        style={{ 
          backgroundColor: isUser ? 'var(--color-primary)' : 'var(--color-bg)',
          color: isUser ? 'white' : 'var(--color-text)',
          borderRadius: isUser 
            ? 'var(--radius-2xl) var(--radius-2xl) var(--radius-sm) var(--radius-2xl)' 
            : 'var(--radius-2xl) var(--radius-2xl) var(--radius-2xl) var(--radius-sm)',
          boxShadow: isUser ? 'var(--shadow-primary)' : 'var(--shadow-sm)',
          border: isUser ? 'none' : '1px solid var(--color-border)',
          fontSize: 'var(--text-sm)',
          lineHeight: 'var(--leading-relaxed)'
        }}
      >
        <div style={{ whiteSpace: 'pre-wrap' }}>{msg.content}</div>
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
    <div 
      className="flex gap-3"
      style={{ animation: 'slideUp 0.3s var(--ease-out)' }}
    >
      {/* AI 头像 */}
      <div 
        className="flex-shrink-0 w-8 h-8 rounded-full flex items-center justify-center"
        style={{ 
          backgroundColor: 'var(--color-secondary)',
          color: 'white',
          fontSize: 'var(--text-xs)',
          fontWeight: 'var(--font-bold)'
        }}
      >
        <svg 
          className="w-4 h-4" 
          fill="none" 
          stroke="currentColor" 
          viewBox="0 0 24 24"
        >
          <path 
            strokeLinecap="round" 
            strokeLinejoin="round" 
            strokeWidth={2} 
            d="M9.75 17L9 20l-1 1h8l-1-1-.75-3M3 13h18M5 17h14a2 2 0 002-2V5a2 2 0 00-2-2H5a2 2 0 00-2 2v10a2 2 0 002 2z"
          />
        </svg>
      </div>
      {/* 消息内容 + 光标 */}
      <div 
        className="max-w-[75%] rounded-2xl rounded-tl-sm px-4 py-3"
        style={{ 
          backgroundColor: 'var(--color-bg)',
          color: 'var(--color-text)',
          borderRadius: 'var(--radius-2xl) var(--radius-2xl) var(--radius-2xl) var(--radius-sm)',
          boxShadow: 'var(--shadow-sm)',
          border: '1px solid var(--color-secondary)',
          fontSize: 'var(--text-sm)',
          lineHeight: 'var(--leading-relaxed)'
        }}
      >
        <div style={{ whiteSpace: 'pre-wrap' }}>
          {content}
          {/* 闪烁光标 */}
          <span 
            className="inline-block w-0.5 h-4 ml-0.5"
            style={{ 
              backgroundColor: 'var(--color-secondary)',
              animation: 'pulse 1s infinite',
              verticalAlign: 'text-bottom'
            }}
          />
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

  const { calendar, fetchCalendar } = useTimeStore();

  const [inputValue, setInputValue] = useState('');
  const [panelVisible, setPanelVisible] = useState(true);
  const messagesEndRef = useRef<HTMLDivElement>(null);
  const inputRef = useRef<HTMLInputElement>(null);

  // 初始化：设置故事 ID 并加载故事信息
  useEffect(() => {
    if (storyId) {
      setStoryId(storyId);
      fetchStory(storyId);
      fetchCalendar(storyId);
    }
  }, [storyId, setStoryId, fetchStory, fetchCalendar]);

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
    } catch {
      console.error('保存失败');
    }
  };

  /**
   * 处理重新生成
   */
  const handleRegenerate = async () => {
    try {
      await regenerate();
    } catch {
      console.error('重新生成失败');
    }
  };

  // 判断是否可以确认/重新生成
  const lastAssistantMessage = [...messages].reverse().find((m) => m.role === 'assistant');
  const canConfirm = !isGenerating && lastAssistantMessage && !extractedInfo;
  const canRegenerate = !isGenerating && lastAssistantMessage && !extractedInfo;

  // 插入文本到输入框
  const handleInsertText = (text: string) => {
    setInputValue(prev => prev + text);
    inputRef.current?.focus();
  };

  return (
    <div 
      className="h-screen flex"
      style={{ backgroundColor: 'var(--color-bg-secondary)' }}
    >
      {/* 左侧对话区域 */}
      <div className="flex-1 flex flex-col min-w-0">
        {/* 顶部标题栏 */}
        <header 
          className="flex-shrink-0"
          style={{ 
            backgroundColor: 'rgba(255, 255, 255, 0.8)',
            borderBottom: '1px solid var(--color-border)',
            backdropFilter: 'blur(8px)'
          }}
        >
          <div className="px-4 py-3 flex items-center gap-3">
          <button
            onClick={() => navigate(`/stories/${storyId}`)}
            className="btn btn-ghost btn-sm"
            style={{ 
              display: 'flex',
              alignItems: 'center',
              gap: 'var(--space-1)',
              color: 'var(--color-text-secondary)'
            }}
          >
            <svg 
              className="w-5 h-5" 
              fill="none" 
              stroke="currentColor" 
              viewBox="0 0 24 24"
            >
              <path 
                strokeLinecap="round" 
                strokeLinejoin="round" 
                strokeWidth={2} 
                d="M10 19l-7-7m0 0l7-7m-7 7h18"
              />
            </svg>
            返回
          </button>
          <div className="flex-1 min-w-0">
            <h5 
              style={{ 
                fontFamily: 'var(--font-heading)',
                fontSize: 'var(--text-base)',
                fontWeight: 'var(--font-semibold)',
                color: 'var(--color-gray-800)',
                margin: 0,
                overflow: 'hidden',
                textOverflow: 'ellipsis',
                whiteSpace: 'nowrap'
              }}
            >
              {currentStory?.name || '故事编写'}
            </h5>
            <p 
              style={{ 
                fontSize: 'var(--text-xs)',
                color: 'var(--color-text-secondary)',
                margin: 0
              }}
            >
              AI 故事编写对话
            </p>
          </div>
          <button
            onClick={() => {
              clearChat();
            }}
            className="btn btn-ghost btn-sm"
            style={{ 
              display: 'flex',
              alignItems: 'center',
              gap: 'var(--space-1)',
              color: 'var(--color-text-tertiary)'
            }}
            title="清空对话"
          >
            <svg 
              className="w-5 h-5" 
              fill="none" 
              stroke="currentColor" 
              viewBox="0 0 24 24"
            >
              <path 
                strokeLinecap="round" 
                strokeLinejoin="round" 
                strokeWidth={2} 
                d="M19 7l-.867 12.142A2 2 0 0116.138 21H7.862a2 2 0 01-1.995-1.858L5 7m5 4v6m4-6v6m1-10V4a1 1 0 00-1-1h-4a1 1 0 00-1 1v3M4 7h16"
              />
            </svg>
            清空
          </button>
        </div>
      </header>

      {/* 消息区域 */}
      <div className="flex-1 overflow-y-auto px-4 py-6">
        <div className="max-w-4xl mx-auto space-y-4">
          {/* 空状态提示 */}
          {messages.length === 0 && !currentContent && (
            <div 
              className="text-center py-16"
              style={{ animation: 'fadeIn 0.5s var(--ease-out)' }}
            >
              <div 
                className="w-16 h-16 mx-auto mb-6 rounded-2xl flex items-center justify-center"
                style={{ 
                  background: 'linear-gradient(135deg, var(--color-primary), var(--color-primary-dark))',
                  boxShadow: 'var(--shadow-primary)'
                }}
              >
                <svg 
                  className="w-8 h-8 text-white" 
                  fill="none" 
                  stroke="currentColor" 
                  viewBox="0 0 24 24"
                >
                  <path 
                    strokeLinecap="round" 
                    strokeLinejoin="round" 
                    strokeWidth={2} 
                    d="M9.75 17L9 20l-1 1h8l-1-1-.75-3M3 13h18M5 17h14a2 2 0 002-2V5a2 2 0 00-2-2H5a2 2 0 00-2 2v10a2 2 0 002 2z"
                  />
                </svg>
              </div>
              <h4 
                style={{ 
                  fontFamily: 'var(--font-heading)',
                  fontSize: 'var(--text-2xl)',
                  fontWeight: 'var(--font-semibold)',
                  color: 'var(--color-gray-700)',
                  margin: '0 0 var(--space-3)'
                }}
              >
                开始编写你的故事
              </h4>
              <p 
                style={{ 
                  fontSize: 'var(--text-base)',
                  color: 'var(--color-text-secondary)',
                  margin: '0 0 var(--space-8)',
                  maxWidth: '28rem',
                  marginLeft: 'auto',
                  marginRight: 'auto'
                }}
              >
                输入你的故事构思、角色设定、场景描述，AI 将帮你生成精彩内容
              </p>
              {/* 快捷提示按钮 */}
              <div 
                className="flex flex-wrap justify-center gap-2"
                style={{ maxWidth: '32rem', margin: '0 auto' }}
              >
                {[
                  '帮我构思一个奇幻冒险故事',
                  '创建一个科幻背景的设定',
                  '写一段悬疑氛围的开场',
                ].map((hint) => (
                  <button
                    key={hint}
                    onClick={() => {
                      setInputValue(hint);
                      inputRef.current?.focus();
                    }}
                    className="btn btn-ghost btn-sm"
                    style={{ 
                      borderRadius: 'var(--radius-full)',
                      fontSize: 'var(--text-xs)',
                      border: '1px solid var(--color-border)',
                      color: 'var(--color-text-secondary)'
                    }}
                  >
                    {hint}
                  </button>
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
            <div 
              className="flex justify-center"
              style={{ animation: 'slideUp 0.3s var(--ease-out)' }}
            >
              <div 
                className="tag"
                style={{ 
                  backgroundColor: 'rgba(196, 90, 58, 0.1)',
                  color: 'var(--color-error-dark)',
                  fontSize: 'var(--text-sm)',
                  padding: 'var(--space-2) var(--space-4)'
                }}
              >
                {error}
              </div>
            </div>
          )}

          {/* 滚动锚点 */}
          <div ref={messagesEndRef} />
        </div>
      </div>

      {/* 信息提取结果 */}
      {extractedInfo && (
        <div 
          className="px-4 pb-2 flex-shrink-0"
          style={{ animation: 'slideUp 0.3s var(--ease-out)' }}
        >
          <div className="max-w-4xl mx-auto">
            <ExtractedInfoPanel info={extractedInfo} />
          </div>
        </div>
      )}

      {/* 操作按钮（重新生成、确认保存） */}
      {lastAssistantMessage && !extractedInfo && (
        <div 
          className="px-4 pb-2 flex-shrink-0"
          style={{ animation: 'slideUp 0.3s var(--ease-out)' }}
        >
          <div className="max-w-4xl mx-auto">
            <div className="flex items-center gap-2">
              {canRegenerate && (
                <button
                  onClick={handleRegenerate}
                  disabled={isGenerating}
                  className="btn btn-ghost btn-sm"
                  style={{ 
                    display: 'flex',
                    alignItems: 'center',
                    gap: 'var(--space-1)',
                    color: 'var(--color-text-secondary)'
                  }}
                >
                  <svg 
                    className="w-4 h-4" 
                    fill="none" 
                    stroke="currentColor" 
                    viewBox="0 0 24 24"
                  >
                    <path 
                      strokeLinecap="round" 
                      strokeLinejoin="round" 
                      strokeWidth={2} 
                      d="M4 4v5h.582m15.356 2A8.001 8.001 0 004.582 9m0 0H9m11 11v-5h-.581m0 0a8.003 8.003 0 01-15.357-2m15.357 2H15"
                    />
                  </svg>
                  重新生成
                </button>
              )}
              {canConfirm && (
                <button
                  onClick={handleConfirm}
                  className="btn btn-primary btn-sm"
                  style={{ 
                    display: 'flex',
                    alignItems: 'center',
                    gap: 'var(--space-1)'
                  }}
                >
                  <svg 
                    className="w-4 h-4" 
                    fill="none" 
                    stroke="currentColor" 
                    viewBox="0 0 24 24"
                  >
                    <path 
                      strokeLinecap="round" 
                      strokeLinejoin="round" 
                      strokeWidth={2} 
                      d="M5 13l4 4L19 7"
                    />
                  </svg>
                  确认保存
                </button>
              )}
            </div>
          </div>
        </div>
      )}

      {/* 一致性检查提示 */}
      {extractedInfo && (
        <div 
          className="px-4 pb-2 flex-shrink-0"
          style={{ animation: 'slideUp 0.3s var(--ease-out)' }}
        >
          <div className="max-w-4xl mx-auto">
            <div 
              className="card"
              style={{ 
                backgroundColor: 'rgba(217, 119, 87, 0.05)',
                borderColor: 'var(--color-warning)',
                padding: 'var(--space-3) var(--space-4)'
              }}
            >
              <p 
                style={{ 
                  fontSize: 'var(--text-xs)',
                  color: 'var(--color-warning-dark)',
                  margin: 0
                }}
              >
                一致性检查：AI 已从对话中提取了角色、场景和物品信息。请确认这些信息是否准确，
                如有需要可在对应管理页面进行调整。
              </p>
            </div>
          </div>
        </div>
      )}

      {/* 输入区域 */}
      <div 
        className="flex-shrink-0"
        style={{ 
          backgroundColor: 'rgba(255, 255, 255, 0.8)',
          borderTop: '1px solid var(--color-border)',
          backdropFilter: 'blur(8px)'
        }}
      >
        <div className="max-w-4xl mx-auto px-4 py-3">
          <div 
            className="flex gap-2 items-end"
            style={{ 
              backgroundColor: 'var(--color-bg)',
              border: '1px solid var(--color-border)',
              borderRadius: 'var(--radius-2xl)',
              padding: 'var(--space-2)',
              boxShadow: 'var(--shadow-sm)',
              transition: 'var(--transition-normal)'
            }}
          >
            <input
              ref={inputRef}
              value={inputValue}
              onChange={(e) => setInputValue(e.target.value)}
              onKeyDown={(e) => e.key === 'Enter' && handleSend()}
              placeholder="输入你的故事构思..."
              disabled={isGenerating}
              style={{ 
                flex: 1,
                border: 'none',
                outline: 'none',
                backgroundColor: 'transparent',
                padding: 'var(--space-2) var(--space-3)',
                fontSize: 'var(--text-base)',
                fontFamily: 'var(--font-body)',
                color: 'var(--color-text)'
              }}
            />
            {isGenerating ? (
              // 生成中显示停止按钮
              <button
                onClick={stopGenerating}
                className="btn btn-danger btn-sm"
                style={{ 
                  borderRadius: 'var(--radius-full)',
                  padding: 'var(--space-2) var(--space-4)'
                }}
              >
                <svg 
                  className="w-4 h-4" 
                  fill="none" 
                  stroke="currentColor" 
                  viewBox="0 0 24 24"
                >
                  <path 
                    strokeLinecap="round" 
                    strokeLinejoin="round" 
                    strokeWidth={2} 
                    d="M21 12a9 9 0 11-18 0 9 9 0 0118 0z"
                  />
                  <path 
                    strokeLinecap="round" 
                    strokeLinejoin="round" 
                    strokeWidth={2} 
                    d="M9 10a1 1 0 011-1h4a1 1 0 011 1v4a1 1 0 01-1 1h-4a1 1 0 01-1-1v-4z"
                  />
                </svg>
                停止
              </button>
            ) : (
              // 空闲状态显示发送按钮
              <button
                onClick={handleSend}
                disabled={!inputValue.trim()}
                className="btn btn-primary btn-sm"
                style={{ 
                  borderRadius: 'var(--radius-full)',
                  padding: 'var(--space-2) var(--space-4)',
                  opacity: !inputValue.trim() ? 0.5 : 1
                }}
              >
                <svg 
                  className="w-4 h-4" 
                  fill="none" 
                  stroke="currentColor" 
                  viewBox="0 0 24 24"
                >
                  <path 
                    strokeLinecap="round" 
                    strokeLinejoin="round" 
                    strokeWidth={2} 
                    d="M12 19l9 2-9-18-9 18 9-2zm0 0v-8"
                  />
                </svg>
                发送
              </button>
            )}
          </div>
        </div>
      </div>

      </div>

      {/* 右侧信息面板 */}
      <StoryContextPanel
        visible={panelVisible}
        onToggle={() => setPanelVisible(!panelVisible)}
        onInsertText={handleInsertText}
      />

      {/* 时间信息浮动卡片 */}
      {calendar && (
        <div
          className="fixed bottom-4 right-4 z-50"
          style={{
            background: 'var(--color-bg)',
            border: '1px solid var(--color-border)',
            borderRadius: 'var(--radius-lg)',
            padding: 'var(--space-3)',
            boxShadow: 'var(--shadow-md)',
            fontSize: 'var(--text-sm)',
            maxWidth: 260,
          }}
        >
          <div className="flex items-center gap-2 mb-1" style={{ color: 'var(--color-text-secondary)' }}>
            <svg className="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M12 8v4l3 3m6-3a9 9 0 11-18 0 9 9 0 0118 0z" />
            </svg>
            <span style={{ fontWeight: 'var(--font-medium)' }}>当前时间</span>
          </div>
          <TimeDisplay time={calendar} format="compact" />
          <a
            href={`/stories/${storyId}/time`}
            className="block mt-2 text-xs"
            style={{ color: 'var(--color-primary)' }}
          >
            管理时间 →
          </a>
        </div>
      )}
    </div>
  );
}
