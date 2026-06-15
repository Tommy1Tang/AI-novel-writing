/**
 * 故事编写对话状态管理 Store
 *
 * 使用 Zustand 管理 AI 故事编写对话的全局状态。
 * 核心功能：
 * - 流式消息发送与接收（SSE 协议）
 * - 生成内容实时展示
 * - 停止生成、重新生成
 * - 确认保存章节并提取信息
 * - AbortController 管理请求取消
 */

import { create } from 'zustand';
import {
  chatStream,
  chatConfirm,
  type ChatMessage,
  type ExtractedInfo,
} from '../api/chatApi';

interface ChatStore {
  messages: ChatMessage[];
  currentContent: string;
  generatedContent: string | null;
  isGenerating: boolean;
  extractedInfo: ExtractedInfo | null;
  error: string | null;
  storyId: string | null;
  conversationId: string | null;
  chapterId: string | null;
  abortController: AbortController | null;

  setStoryId: (id: string) => void;
  sendMessage: (message: string) => void;
  stopGenerating: () => void;
  regenerate: () => Promise<void>;
  confirmSave: () => Promise<void>;
  clearChat: () => void;
}

export const useChatStore = create<ChatStore>((set, get) => ({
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

  setStoryId: (id: string) => {
    set({ storyId: id, conversationId: null, chapterId: null, generatedContent: null, messages: [], currentContent: '', extractedInfo: null, error: null });
  },

  sendMessage: (message: string) => {
    const { storyId, isGenerating } = get();
    if (!storyId || isGenerating) return;

    const userMessage: ChatMessage = {
      role: 'user',
      content: message,
      timestamp: new Date().toISOString(),
    };

    set((state) => ({
      messages: [...state.messages, userMessage],
      currentContent: '',
      isGenerating: true,
      error: null,
    }));

    const controller = chatStream(
      storyId,
      message,
      (chunk) => {
        set((state) => ({
          currentContent: state.currentContent + chunk,
        }));
      },
      (conversationId, chapterId) => {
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
      (error) => {
        set({
          error: error.message,
          isGenerating: false,
          abortController: null,
        });
      },
    );

    set({ abortController: controller });
  },

  stopGenerating: () => {
    const { abortController, currentContent } = get();
    if (abortController) {
      abortController.abort();
    }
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

  regenerate: async () => {
    const { storyId, conversationId } = get();
    if (!storyId || !conversationId) return;

    // 移除最后一条助手消息（如果存在）
    set((state) => {
      const messages = [...state.messages];
      if (messages.length > 0 && messages[messages.length - 1].role === 'assistant') {
        messages.pop();
      }
      return { messages, isGenerating: true, currentContent: '', error: null };
    });

    // 使用流式请求调用 regenerate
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

        while (true) {
          const { done, value } = await reader.read();
          if (done) break;

          buffer += decoder.decode(value, { stream: true });
          const lines = buffer.split('\n');
          buffer = lines.pop() || '';

          for (const line of lines) {
            const trimmed = line.trim();
            if (trimmed.startsWith('data: ')) {
              const jsonStr = trimmed.slice(6);
              if (jsonStr === '[DONE]') {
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
                    conversationId: data.conversation_id || state.conversationId,
                  }));
                  return;
                }
                if (data.type === 'error') {
                  throw new Error(data.message);
                }
              } catch {
                // Skip invalid JSON
              }
            }
          }
        }

        // Stream ended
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

  confirmSave: async () => {
    const { storyId, generatedContent } = get();
    if (!storyId || !generatedContent) return;

    set({ isGenerating: true, error: null });

    try {
      const result = await chatConfirm(storyId, generatedContent);
      if (result.success) {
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
