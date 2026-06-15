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
  chatRegenerate,
  type ChatMessage,
  type ExtractedInfo,
} from '../api/chatApi';

interface ChatStore {
  messages: ChatMessage[];
  currentContent: string;
  isGenerating: boolean;
  extractedInfo: ExtractedInfo | null;
  error: string | null;
  storyId: string | null;
  conversationId: string | null;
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
  isGenerating: false,
  extractedInfo: null,
  error: null,
  storyId: null,
  conversationId: null,
  abortController: null,

  setStoryId: (id: string) => {
    set({ storyId: id, conversationId: null, messages: [], currentContent: '', extractedInfo: null, error: null });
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
      (conversationId) => {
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
          conversationId: conversationId || state.conversationId,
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

    set({ isGenerating: true, currentContent: '', error: null });

    try {
      await chatRegenerate(storyId, conversationId);
      // After regeneration, the backend may return the new content
      // For now, we'll clear and let the user try again
      set({ isGenerating: false });
    } catch (error) {
      set({
        error: error instanceof Error ? error.message : '重新生成失败',
        isGenerating: false,
      });
    }
  },

  confirmSave: async () => {
    const { storyId, messages } = get();
    if (!storyId || messages.length === 0) return;

    // Get the last assistant message content
    const lastAssistant = [...messages].reverse().find((m) => m.role === 'assistant');
    if (!lastAssistant) return;

    set({ isGenerating: true, error: null });

    try {
      const result = await chatConfirm(storyId, lastAssistant.content);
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
