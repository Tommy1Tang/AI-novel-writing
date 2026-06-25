/**
 * ============================================================
 *  故事编写对话 Store (Zustand)
 * ============================================================
 *
 * 【学习目标】
 * 本文件演示了复杂异步流程的状态管理：
 * 1. SSE（Server-Sent Events）流式请求的状态控制
 * 2. AbortController 实现请求取消（停止生成/重新生成）
 * 3. 使用 get() 读取当前状态（区别于 set 的只写）
 * 4. 回调函数 vs 原生 fetch 的流式处理
 * 5. store 中同时管理多个关联状态的一致性
 *
 * 【核心功能】
 * - sendMessage: 发送编写指令 → SSE 流式接收 AI 生成内容
 * - stopGenerating: 中止当前生成（用户点击停止按钮）
 * - regenerate: 重新生成（移除最后一条回复，重新流式请求）
 * - confirmSave: 确认保存生成内容（调用 AI 信息提取）
 * - clearChat: 清空对话（离开页面时调用）
 *
 * 【SSE 数据流】
 *   Page 组件（编写对话框）
 *     │  sendMessage("写一个开篇...")
 *     ▼
 *   ChatStore.sendMessage()
 *     │  ① set({ isGenerating: true })
 *     │  ② chatStream(storyId, message, onChunk, onDone, onError)
 *     │      ↓ 内部使用 fetch() + ReadableStream
 *     ▼
 *   api/chatApi.ts
 *     │  POST /api/stories/:storyId/chat
 *     │  Content-Type: application/json
 *     │  Body: { message: "写一个开篇..." }
 *     ▼
 *   后端 FastAPI（SSE 响应流）
 *     │  逐块返回 data: {"type": "content", "content": "文本..."}
 *     │  最终返回 data: {"type": "done", "conversation_id": "...", "chapter_id": "..."}
 *     ▼
 *   onChunk 回调 → set({ currentContent: prev + chunk })
 *   onDone 回调 → 构建 assistantMessage → 追加到 messages
 */

import { create } from 'zustand';
import {
  chatStream,
  chatConfirm,
  type ChatMessage,
  type ExtractedInfo,
} from '../api/chatApi';

/**
 * ChatStore 接口定义
 */
interface ChatStore {
  /** 对话消息历史列表（按时间顺序存储 user 和 assistant 消息） */
  messages: ChatMessage[];
  /** 正在流式接收中的当前内容（尚未完成），实时展示给用户 */
  currentContent: string;
  /** 上一次完整生成的最终内容（用于确认保存时提交） */
  generatedContent: string | null;
  /** 是否正在生成中（用于控制按钮禁用和 loading 动画） */
  isGenerating: boolean;
  /** AI 从生成内容中提取的结构化信息（新角色/场景/物品） */
  extractedInfo: ExtractedInfo | null;
  /** 错误信息（网络异常、服务端错误等） */
  error: string | null;
  /** 当前对话关联的故事 ID */
  storyId: string | null;
  /** 当前对话的唯一标识（用于重新生成等操作） */
  conversationId: string | null;
  /** 当前生成的章节 ID（保存时使用） */
  chapterId: string | null;
  /** AbortController 实例，调用 abort() 可中断进行中的 fetch 请求 */
  abortController: AbortController | null;

  /** 设置当前故事 ID（进入编写页面时调用），同时重置对话状态 */
  setStoryId: (id: string) => void;
  /** 发送编写指令并开始流式接收生成内容 */
  sendMessage: (message: string) => void;
  /** 停止当前的生成过程 */
  stopGenerating: () => void;
  /** 删除上一条 AI 回复并重新生成 */
  regenerate: () => Promise<void>;
  /** 确认保存生成的章节内容，触发 AI 信息提取 */
  confirmSave: () => Promise<void>;
  /** 清除所有对话状态（离开页面时调用） */
  clearChat: () => void;
}

/**
 * ============================================================
 *  创建 ChatStore
 * ============================================================
 *
 * ⚠️ 注意：这个 store 使用了 (set, get) 两个参数：
 * - set：更新状态（同其他 store）
 * - get：读取当前最新状态（因为异步回调中需要获取最新的 currentContent）
 *
 * 如果只使用 (set) => ({...})，在回调闭包中无法获取最新的 state，
 * 必须通过 get() 实时读取。
 */
export const useChatStore = create<ChatStore>((set, get) => ({
  // ── 初始状态（所有字段清空） ──
  messages: [],
  currentContent: '',
  generatedContent: null,
  isGenerating: false,
  extractedInfo: null,
  error: null,
  storyId: null,
  conversationId: null,
  chapterId: null,
  abortController: null,

  // ============================================================
  //  setStoryId —— 进入编写页面时设置故事 ID
  //  同时重置所有之前的对话状态，避免跨故事数据混乱
  // ============================================================
  setStoryId: (id: string) => {
    set({
      storyId: id,
      conversationId: null,
      chapterId: null,
      generatedContent: null,
      messages: [],
      currentContent: '',
      extractedInfo: null,
      error: null,
    });
  },

  // ============================================================
  //  sendMessage —— 发送 AI 编写指令
  //
  //  流程：
  //  1. 校验 storyId 和 isGenerating（防止重复发送）
  //  2. 构建 userMessage 并追加到 messages
  //  3. 调用 chatStream() 发起 SSE 请求
  //  4. 在 onChunk 回调中逐块追加 currentContent
  //  5. 在 onDone 回调中将完整回复作为 assistantMessage 追加
  // ============================================================
  sendMessage: (message: string) => {
    const { storyId, isGenerating } = get();
    // 保护条件：没有故事 ID 或正在生成中则忽略
    if (!storyId || isGenerating) return;

    // 构建用户消息对象
    const userMessage: ChatMessage = {
      role: 'user',
      content: message,
      timestamp: new Date().toISOString(),
    };

    // 追加用户消息，清空 currentContent，开启生成状态
    set((state) => ({
      messages: [...state.messages, userMessage],
      currentContent: '',
      isGenerating: true,
      error: null,
    }));

    // 发起 SSE 流式请求
    // chatStream 返回 AbortController，用于后续停止生成
    const controller = chatStream(
      storyId,
      message,
      // onChunk：收到新的文本片段时，追加到 currentContent
      (chunk) => {
        set((state) => ({
          currentContent: state.currentContent + chunk,
        }));
      },
      // onDone：生成完成，将完整回复转为 assistant 消息
      (conversationId, chapterId) => {
        // 使用 get() 获取最终的 currentContent
        const { currentContent } = get();
        const assistantMessage: ChatMessage = {
          role: 'assistant',
          content: currentContent,
          timestamp: new Date().toISOString(),
        };
        set((state) => ({
          messages: [...state.messages, assistantMessage],
          currentContent: '',
          generatedContent: currentContent,
          isGenerating: false,
          abortController: null,
          conversationId: conversationId || state.conversationId,
          chapterId: chapterId || state.chapterId,
        }));
      },
      // onError：生成出错
      (error) => {
        set({
          error: error.message,
          isGenerating: false,
          abortController: null,
        });
      }
    );

    // 保存 AbortController 供 stopGenerating 使用
    set({ abortController: controller });
  },

  // ============================================================
  //  stopGenerating —— 停止生成
  //
  //  两种情况：
  //  1. currentContent 不为空 → 把已生成的部分作为完整回复保存
  //  2. currentContent 为空（刚点击发送）→ 直接重置状态
  // ============================================================
  stopGenerating: () => {
    const { abortController, currentContent } = get();
    // 终止底层的 fetch 请求
    if (abortController) {
      abortController.abort();
    }
    // 如果已有已生成的内容，把它作为 assistant 消息保存
    if (currentContent) {
      const assistantMessage: ChatMessage = {
        role: 'assistant',
        content: currentContent,
        timestamp: new Date().toISOString(),
      };
      set((state) => ({
        messages: [...state.messages, assistantMessage],
        currentContent: '',
        isGenerating: false,
        abortController: null,
      }));
    } else {
      set({ isGenerating: false, abortController: null });
    }
  },

  // ============================================================
  //  regenerate —— 重新生成上一次回复
  //
  //  流程：
  //  1. 移除 messages 中最后一条 assistant 消息
  //  2. 使用原生 fetch() 手动处理 SSE 流
  //  3. 流式接收新内容（同 sendMessage 的 onChunk 逻辑）
  //
  //  注意：这里没有复用 chatStream() 而是手动处理，
  //  因为 regenerate 需要先移除上一条回复再发送新请求。
  // ============================================================
  regenerate: async () => {
    const { storyId, conversationId } = get();
    if (!storyId || !conversationId) return;

    // 第一步：移除最后一条 assistant 消息
    set((state) => {
      const messages = [...state.messages];
      if (
        messages.length > 0 &&
        messages[messages.length - 1].role === 'assistant'
      ) {
        messages.pop();
      }
      return { messages, isGenerating: true, currentContent: '', error: null };
    });

    // 第二步：手动发 fetch 请求处理 SSE 流
    const controller = new AbortController();

    fetch(`/api/stories/${storyId}/chat/regenerate`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ conversation_id: conversationId }),
      signal: controller.signal,
    })
      .then(async (response) => {
        if (!response.ok) {
          throw new Error(`HTTP ${response.status}: ${response.statusText}`);
        }

        const reader = response.body?.getReader();
        if (!reader) {
          throw new Error('Response body is not readable');
        }

        const decoder = new TextDecoder();
        let buffer = '';

        // 循环读取流数据
        while (true) {
          const { done, value } = await reader.read();
          if (done) break;

          buffer += decoder.decode(value, { stream: true });
          const lines = buffer.split('\n');
          buffer = lines.pop() || '';

          for (const line of lines) {
            const trimmed = line.trim();
            if (trimmed.startsWith('data: ')) {
              const jsonStr = trimmed.slice(6); // 去掉 'data: ' 前缀
              if (jsonStr === '[DONE]') {
                // 流结束标记
                const { currentContent } = get();
                const assistantMessage: ChatMessage = {
                  role: 'assistant',
                  content: currentContent,
                  timestamp: new Date().toISOString(),
                };
                set((state) => ({
                  messages: [...state.messages, assistantMessage],
                  currentContent: '',
                  isGenerating: false,
                  abortController: null,
                }));
                return;
              }
              try {
                const data = JSON.parse(jsonStr);
                if (data.type === 'content' && data.content) {
                  set((state) => ({
                    currentContent: state.currentContent + data.content,
                  }));
                }
                if (data.type === 'done') {
                  const { currentContent } = get();
                  const assistantMessage: ChatMessage = {
                    role: 'assistant',
                    content: currentContent,
                    timestamp: new Date().toISOString(),
                  };
                  set((state) => ({
                    messages: [...state.messages, assistantMessage],
                    currentContent: '',
                    isGenerating: false,
                    abortController: null,
                    chapterId: data.chapter_id || state.chapterId,
                    conversationId:
                      data.conversation_id || state.conversationId,
                  }));
                  return;
                }
                if (data.type === 'error') {
                  throw new Error(data.message);
                }
              } catch {
                // 跳过解析失败的 JSON 行（保证流不中断）
              }
            }
          }
        }

        // 流正常结束（没有收到 done 标记时）
        const { currentContent } = get();
        if (currentContent) {
          const assistantMessage: ChatMessage = {
            role: 'assistant',
            content: currentContent,
            timestamp: new Date().toISOString(),
          };
          set((state) => ({
            messages: [...state.messages, assistantMessage],
            currentContent: '',
            isGenerating: false,
            abortController: null,
          }));
        } else {
          set({ isGenerating: false, abortController: null });
        }
      })
      .catch((error) => {
        // AbortError 是用户主动取消，不视为错误
        if (error.name !== 'AbortError') {
          set({
            error: error.message || '重新生成失败',
            isGenerating: false,
            abortController: null,
          });
        }
      });

    set({ abortController: controller });
  },

  // ============================================================
  //  confirmSave —— 确认保存生成的章节
  //
  //  流程：
  //  1. 调用 chatConfirm() 发送 POST 请求
  //  2. 后端保存章节内容并触发 AI 信息提取
  //  3. 将提取的新实体（角色/场景/物品）存入 extractedInfo
  //  4. 前端展示提取结果供用户确认
  // ============================================================
  confirmSave: async () => {
    const { storyId, generatedContent } = get();
    if (!storyId || !generatedContent) return;

    set({ isGenerating: true, error: null });

    try {
      const result = await chatConfirm(storyId, generatedContent);
      if (result.success) {
        // 保存成功，提取信息存到 store 中供用户确认
        set({ extractedInfo: result.extracted_info, isGenerating: false });
      } else {
        set({ error: result.message || '确认保存失败', isGenerating: false });
      }
    } catch (error) {
      set({
        error: error instanceof Error ? error.message : '确认保存失败',
        isGenerating: false,
      });
    }
  },

  // ============================================================
  //  clearChat —— 清理对话
  //  离开编写页面时调用，如果有正在进行的生成则先取消
  // ============================================================
  clearChat: () => {
    const { abortController } = get();
    if (abortController) {
      abortController.abort();
    }
    set({
      messages: [],
      currentContent: '',
      isGenerating: false,
      extractedInfo: null,
      error: null,
      abortController: null,
    });
  },
}));
