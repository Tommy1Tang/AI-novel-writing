/**
 * 故事编写对话页面
 *
 * ═══════════════════════════════════════════════
 * 核心功能页面：AI 辅助的故事编写对话界面。
 * 这是整个系统最核心、最复杂的页面。
 *
 * ### SSE 流式数据流（后端 → 前端）
 *
 * 本页面通过 Server-Sent Events (SSE) 实现实时内容展示。
 * 后端事件推送格式如下：
 *
 *   data: {"type": "content", "content": "# 第一章"}
 *   data: {"type": "tool_call", "name": "get_character", "input": {...}}
 *   data: {"type": "tool_result", "name": "get_character", "result": {...}}
 *   data: {"type": "content", "content": "清晨的阳光..."}
 *   data: {"type": "done", "word_count": 1500, "conversation_id": "..."}
 *
 * 事件类型详解：
 * - content：   AI 生成的内容片段，实时追加到 currentContent 状态中
 * - tool_call： AI 正在调用工具获取上下文信息（显示加载指示器）
 * - tool_result：工具返回结果（后台处理，对用户透明）
 * - done：      生成结束，附带字数统计和会话 ID
 *
 * ### 状态管理（Zustand）
 *
 * - chatStore： 对话消息(messages)、流式内容(currentContent)、生成状态(isGenerating)
 *               提取信息(extractedInfo)、错误(error)
 * - storyStore：故事元数据（名称、统计数据）
 * - timeStore： 故事时间线（故事日历 calendar）
 *
 * ### 关键交互流程
 *
 * 用户输入 → sendMessage() → 后端 SSE → currentContent 实时渲染
 *     ↓
 * 生成完毕（isGenerating = false）
 *     ↓
 * 用户点击「确认保存」→ confirmSave()
 *     ↓
 * 后端提取新角色/场景/物品 → 显示 ExtractedInfoPanel
 *     ↓
 * 用户确认提取结果 → 自动创建实体到数据库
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

// ── React 核心 Hooks ──
// useEffect:     副作用管理（初始化数据、自动滚动）
// useRef:        DOM 引用管理（消息列表锚点、输入框）
// useState:      本地状态管理（输入值、面板可见性）
import { useEffect, useRef, useState } from 'react';
// ── React Router ──
// useParams:     从 URL 路径中提取参数（如 storyId）
// useNavigate:   编程式导航（跳转到其他页面）
import { useParams, useNavigate } from 'react-router-dom';
// ── Zustand 状态 Store ──
// useStoryStore: 故事元数据（名称、统计数据、加载状态）
import { useStoryStore } from '../stores/storyStore';
// useChatStore:  对话核心（消息列表、流式内容、生成状态、提取信息）
import { useChatStore } from '../stores/chatStore';
// ── API 类型定义 ──
// ExtractedInfo: 提取信息的数据结构（角色列表、场景列表、物品列表）
import type { ExtractedInfo } from '../api/chatApi';
// ── 子组件 ──
// StoryContextPanel: 右侧面板，展示故事上下文信息
import StoryContextPanel from '../components/StoryContextPanel';
// ── 时间管理 Store ──
// useTimeStore:  故事时间线状态（当前时间、日历信息）
import { useTimeStore } from '../stores/timeStore';
// TimeDisplay:   时间显示组件（展示故事当前时间）
import TimeDisplay from '../components/TimeDisplay';

/**
 * 信息提取结果面板组件
 *
 * 展示从章节内容中提取的新角色、场景、物品信息。
 * 数据来源于 chatStore.extractedInfo，在"确认保存"后由后端返回。
 *
 * 提取逻辑（后端实现）：
 * 1. 后端将生成的章节内容发送给 LLM，要求提取其中的实体信息
 * 2. LLM 返回结构化数据 { characters: [], locations: [], items: [] }
 * 3. 前端展示这些信息供用户确认
 * 4. 用户确认后，后端自动创建这些实体到数据库
 *
 * EAV 模式的关键入口：
 * 提取的实体名称会自动匹配已有的特征定义，
 * 后续用户可以在角色/场景/物品详情页补充完整的特征值。
 *
 * @param info - 提取的信息数据，包含 characters/locations/items 三个数组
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
 * 设计要点：
 * - 用户消息：右对齐（flex-row-reverse），橙色背景，右侧圆角
 * - AI 消息：左对齐，白色背景，左侧圆角
 * - 通过 role 字段区分用户与 AI
 * - 使用 slideUp 动画实现新消息的平滑出现
 *
 * 对比 StreamingBubble 组件：
 * - MessageBubble：渲染已完成的、固定的消息内容
 * - StreamingBubble：渲染正在流式生成中的内容（带光标动画）
 *
 * @param message - 消息对象，包含 role（'user' | 'assistant'）和 content（文本内容）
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
 * ### 与 SSE 的关联
 *
 * 当后端通过 SSE 推送 content 事件时，chatStore 的 currentContent 会
 * 不断追加新的内容片段。本组件实时渲染 currentContent 的值。
 *
 * 数据流：
 *   后端 SSE content 事件 → chatStore.currentContent 更新 → 组件重渲染
 *
 * 视觉特征：
 * - AI 头像和气泡结构（与 MessageBubble 的 AI 风格一致）
 * - 右侧边框为橙色（表示生成中）
 * - 内容末尾有脉冲动画光标（类似打字机效果）
 * - 仅当 chatStore.isGenerating === true 且 currentContent 有值时显示
 *
 * @param content - 当前已生成的内容（不断追加中）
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
 * ═══════════════════════════════════════════════
 * 故事编写对话页面的核心组件。
 *
 * ### 组件职责
 *
 * 1. 消费 chatStore 的对话状态（messages、currentContent、isGenerating 等）
 * 2. 提供用户输入界面（文本输入框）
 * 3. 渲染消息列表（已完成消息 + 流式生成消息）
 * 4. 管理交互操作（发送、停止、确认保存、重新生成、清空）
 * 5. 显示提取的信息（新角色/场景/物品）
 * 6. 集成 StoryContextPanel（右侧上下层面板）和 TimeDisplay（时间浮窗）
 *
 * ### 数据流
 *
 * 用户输入 → handleSend → sendMessage(text) → POST /chat → SSE 流
 *     ↓
 * SSE content 事件 → currentContent 更新 → StreamingBubble 实时渲染
 *     ↓
 * SSE done 事件 → isGenerating = false → 消息追加到 messages
 *     ↓
 * 用户点击确认 → confirmSave() → 后端提取实体 → extractedInfo 更新
 */
export default function ChatPage() {
  // ── URL 路由参数 ──
  // 从路径 /stories/:storyId/chat 中提取 storyId
  const { storyId } = useParams<{ storyId: string }>();
  const navigate = useNavigate();

  // ── 从 Zustand Store 解构状态和方法 ──
  // useStoryStore：故事元数据（名称、统计数据）
  const { currentStory, fetchStory } = useStoryStore();

  // useChatStore：对话核心数据和方法
  // messages:       已完成的消息列表 [{role, content}, ...]
  // currentContent: 流式生成中的实时内容（不断追加）
  // isGenerating:   是否正在生成中（控制 UI 交互状态）
  // extractedInfo:  确认保存后的信息提取结果
  // error:          错误信息（API 调用失败等）
  // setStoryId:     通知 store 当前对话关联的故事
  // sendMessage:    发送消息，触发 SSE 流式生成
  // stopGenerating: 中断当前的流式生成
  // regenerate:     重新生成上一条 AI 回复
  // confirmSave:    确认保存当前内容，触发实体提取
  // clearChat:      清空对话历史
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

  // useTimeStore：故事时间线
  // calendar: 故事日历信息（当前时间点、特殊日期等）
  const { calendar, fetchCalendar } = useTimeStore();

  // ── 本地状态（组件级别，非全局） ──
  const [inputValue, setInputValue] = useState('');       // 输入框内容
  const [panelVisible, setPanelVisible] = useState(true); // 右侧面板显隐
  const messagesEndRef = useRef<HTMLDivElement>(null);     // 消息列表底部锚点（自动滚动用）
  const inputRef = useRef<HTMLInputElement>(null);         // 输入框引用（自动聚焦用）

  // ── useEffect：页面初始化 ──
  // 当 storyId 变化时（含首次加载），同步设置 store 中的故事 ID，
  // 同时加载故事元数据和时间线信息。
  // 依赖数组包含所有引用值，确保闭包捕获最新版本。
  useEffect(() => {
    if (storyId) {
      setStoryId(storyId);       // 通知 chatStore 切换故事
      fetchStory(storyId);       // 从 API 加载故事名称、统计数据
      fetchCalendar(storyId);    // 从 API 加载故事日历、时间信息
    }
  }, [storyId, setStoryId, fetchStory, fetchCalendar]);

  // ── useEffect：自动滚动到底部 ──
  // 当 messages（新消息完成）或 currentContent（流式内容更新）变化时，
  // 自动将 messagesEndRef 锚点元素滚动到可视区域。
  // 使用 'smooth' 行为实现平滑滚动。
  useEffect(() => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  }, [messages, currentContent]);

  // ── 事件处理函数 ──

  /**
   * 处理发送消息
   *
   * 流程：
   * 1. 去除输入文本首尾空格
   * 2. 空文本或生成中则忽略（防止重复提交）
   * 3. 调用 chatStore.sendMessage() → 触发后端 SSE 流
   * 4. 清空输入框
   * 5. 重新聚焦输入框，方便连续输入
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
   *
   * 将当前生成的 AI 回复保存为正式章节。
   * 保存后后端自动执行实体提取（新角色/场景/物品），
   * 结果通过 chatStore.extractedInfo 返回并显示。
   *
   * 注意：这是一个异步操作，用户点击后按钮进入 loading 状态。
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
   *
   * 使用相同的对话上下文（历史消息 + 当前输入），
   * 重新调用 LLM 生成新的回复内容。
   * 适用于对当前回复不满意、想尝试不同风格的场景。
   *
   * 实现：调用 chatStore.regenerate()，它会：
   * 1. 移除上一条 AI 回复
   * 2. 使用相同上下文重新发起 SSE 流式生成
   */
  const handleRegenerate = async () => {
    try {
      await regenerate();
    } catch {
      console.error('重新生成失败');
    }
  };

  // ── 确认/重新生成按钮的可见性判断 ──
  // 逻辑：
  // 1. 查找消息列表中最后一条 AI 回复
  // 2. 只有「不在生成中」「有最后一条回复」「尚未提取信息」时，按钮才可用
  // 3. extractedInfo 存在时隐藏按钮（用户已确认，进入信息提取展示阶段）
  const lastAssistantMessage = [...messages].reverse().find((m) => m.role === 'assistant');
  const canConfirm = !isGenerating && lastAssistantMessage && !extractedInfo;
  const canRegenerate = !isGenerating && lastAssistantMessage && !extractedInfo;

  // ── 辅助函数：从右侧面板插入文本到输入框 ──
  // StoryContextPanel 可能包含角色/场景名称等可点击插入的内容
  const handleInsertText = (text: string) => {
    setInputValue(prev => prev + text);
    inputRef.current?.focus();
  };

  // ═══════════════════════════════════════════════════════════════
  // 渲染（JSX）
  // 整体布局：左右两栏结构
  // ┌──────────────────────────────────┬────────────┐
  // │  左：对话区域                    │  右：上下文 │
  // │  ├── 顶部标题栏                  │  面板       │
  // │  ├── 消息列表（滚动区域）         │            │
  // │  ├── 提取信息面板（条件显示）     │            │
  // │  ├── 操作按钮（条件显示）         │            │
  // │  └── 输入区域（固定在底部）       │            │
  // └──────────────────────────────────┴────────────┘
  // ── 右下固定位置：时间信息浮窗 ──
  // ═══════════════════════════════════════════════════════════════
  return (
    <div 
      className="h-screen flex"
      style={{ backgroundColor: 'var(--color-bg-secondary)' }}
    >
      {/* ═══════════════════════ 左侧对话区域 ═══════════════════════ */}
      <div className="flex-1 flex flex-col min-w-0">

        {/* ── 顶部标题栏 ── */}
        <header 
          className="flex-shrink-0"
          style={{ 
            backgroundColor: 'rgba(255, 255, 255, 0.8)',
            borderBottom: '1px solid var(--color-border)',
            backdropFilter: 'blur(8px)'
          }}
        >
          <div className="px-4 py-3 flex items-center gap-3">
          {/* ── 返回按钮：跳转到故事详情页 ── */}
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
          {/* ── 故事名称 + AI 对话标签 ── */}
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
          {/* ── 清空对话按钮：重置上下文但保留已保存章节 ── */}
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

      {/* ── 消息列表区域（可滚动） ── */}
      <div className="flex-1 overflow-y-auto px-4 py-6">
        <div className="max-w-4xl mx-auto space-y-4">
          {/* ── 空状态：无消息时显示欢迎引导 ──
              包含应用图标、引导文案、快捷提示按钮
              条件：messages 为空 且 currentContent 为空（非生成中） */}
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
              {/* ── 快捷提示按钮 ──
                  点击后自动填入输入框，降低用户首次使用门槛 */}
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

          {/* ── 消息列表：渲染所有已完成的对话消息 ──
              使用 messages.map 遍历，每条消息用 MessageBubble 组件展示。
              索引 idx 作为 key（消息顺序不变，可安全使用索引）。 */}
          {messages.map((msg, idx) => (
            <MessageBubble key={idx} message={msg} />
          ))}

          {/* ── 流式生成气泡 ──
              当 currentContent 有值时渲染，内容实时追加。
              currentContent 由 SSE content 事件驱动更新。
              组件销毁条件：生成完成 → isGenerating = false → currentContent 被清空。 */}
          {currentContent && <StreamingBubble content={currentContent} />}

          {/* ── 错误提示 ──
              来自 chatStore.error，可能是 API 调用失败、网络问题等。
              显示为红色的提示标签。 */}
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

          {/* ── 自动滚动锚点 ──
              此 div 作为滚动目标，每次消息更新时自动滚动到此位置。
              引用由 messagesEndRef 管理。 */}
          <div ref={messagesEndRef} />
        </div>
      </div>

      {/* ── 信息提取结果面板 ──
           extractedInfo 在「确认保存」后被设置。
           显示从章节内容中提取的新角色、场景、物品信息。
           用户可以查看提取结果，然后到对应管理页进行调整。 */}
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

      {/* ── 操作按钮区（重新生成 / 确认保存） ──
           仅当有最后一条 AI 回复且未提取信息时显示。
           提取信息后隐藏按钮（进入信息展示阶段）。
           canRegenerate/canConfirm 控制各自按钮的可用性。 */}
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

      {/* ── 一致性检查提示 ──
           确认保存后显示，提醒用户检查提取结果的准确性。
           用户可在对应管理页面进行修改和调整。 */}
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

      {/* ── 输入区域（固定在底部的输入框） ──
           包含圆角输入框和发送/停止按钮。
           isGenerating 为 true 时输入框禁用，按钮变为「停止」。
           支持 Enter 键发送。 */}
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
              // ── 生成中：显示「停止」按钮 ──
              // 点击后调用 chatStore.stopGenerating() 中断 SSE 流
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
              // ── 空闲状态：显示「发送」按钮 ──
              // 输入框为空时 disabled，防止发送空白内容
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

      {/* ═══════════════════ 右侧：故事上下文信息面板 ═══════════════════ */}
      {/* StoryContextPanel：展示角色列表、场景列表、写作规则等上下文信息。
          用户可以快速浏览，点击内容可插入到输入框中。
          visible 控制显隐，onToggle 切换面板状态。 */}
      <StoryContextPanel
        visible={panelVisible}
        onToggle={() => setPanelVisible(!panelVisible)}
        onInsertText={handleInsertText}
      />

      {/* ═══════════════════ 右下：时间信息浮动卡片 ═══════════════════ */}
      {/* 当日历数据加载完成后显示。
          展示故事当前的「时间点」（如：第三年 春季 第十五天），
          提供「管理时间」快捷链接跳转到时间管理页。
          使用 fixed 定位固定在右下角。 */}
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
