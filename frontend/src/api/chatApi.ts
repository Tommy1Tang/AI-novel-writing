/**
 * ============================================================
 *  AI 故事编写对话 API 模块
 * ============================================================
 *
 * 【学习目标】
 * 本文件演示了 SSE（Server-Sent Events）流式请求的完整实现：
 * 1. 使用原生 fetch() 而非 Axios 来处理流式响应
 * 2. AbortController 实现请求取消
 * 3. ReadableStream 逐块读取服务端推送数据
 * 4. 回调函数模式（onChunk/onDone/onError）处理异步流
 *
 * 【为什么 chatStream 用 fetch 而不是 Axios】
 * Axios 的设计适合"一次性"的请求-响应模式，
 * 而 SSE 需要持续读取流式数据（逐行解析），
 * fetch 的 ReadableStream API 更适合这种场景。
 *
 * 【SSE 协议说明】
 * SSE（Server-Sent Events）是服务端向客户端推送数据的协议：
 *   data: {"type": "content", "content": "第一章..."}
 *   data: {"type": "tool_call", "name": "get_character", ...}
 *   data: {"type": "done", "conversation_id": "xxx", "chapter_id": "yyy"}
 *
 * 每行以 "data: " 开头，后面是 JSON 数据，
 * 用空行（\n\n）分隔不同的事件。
 *
 * 【数据流】
 *   聊天页面 (sendMessage)
 *     │  chatStream(storyId, message, onChunk, onDone, onError)
 *     ▼
 *   fetch('/api/stories/:id/chat', { method: 'POST', body: {...} })
 *     │  response.body.getReader() → ReadableStream
 *     │  循环读取 → 解析 SSE 行 → onChunk 回调
 *     ▼
 *   后端 FastAPI（流式章节生成）
 *     │  LLM 逐 token 生成 → SSE 逐行推送
 *     │  生成完成 → 推送 done 事件
 *
 * 【AbortController 的作用】
 * 用户在生成过程中可以点击"停止"按钮，
 * controller.abort() 会终止底层的 fetch 请求，
 * 服务端收到中断信号后停止 LLM 生成。
 */

import api from './index';

/** 对话消息类型 */
export interface ChatMessage {
  role: 'user' | 'assistant';
  content: string;
  timestamp: string;
  id?: string;
}

/** AI 从章节中自动提取的结构化信息 */
export interface ExtractedInfo {
  characters: Array<{ name: string; description: string }>;
  locations: Array<{ name: string; description: string }>;
  items: Array<{ name: string; description: string }>;
}

/** 确认保存章节的响应 */
export interface ChatConfirmResponse {
  success: boolean;
  extracted_info: ExtractedInfo;
  message?: string;
}

/** 重新生成章节的响应 */
export interface ChatRegenerateResponse {
  success: boolean;
  content?: string;
  message?: string;
}

/**
 * ============================================================
 *  chatStream —— SSE 流式 AI 对话
 * ============================================================
 *
 * 这是前端最复杂的 API 方法，需要理解以下几个关键点：
 *
 * 1. fetch 的 signal 参数
 *    传入 AbortController.signal，调用 controller.abort() 即可取消请求。
 *
 * 2. response.body.getReader()
 *    获取可读流的读取器，通过 reader.read() 逐块获取数据。
 *
 * 3. 缓冲区（buffer）机制
 *    因为 SSE 数据可能在任何位置被截断，需要用缓冲区拼接不完整的行。
 *    每次读取后按 \n 分割，最后一行可能是半截数据，保留到下次处理。
 *
 * 4. SSE 行格式
 *    有效行以 "data: " 开头，截掉前缀后就是 JSON 字符串。
 *   "[DONE]" 是特殊标记，表示流结束。
 *
 * @param storyId 故事 ID
 * @param message 用户的编写指令
 * @param onChunk 收到文本片段的回调（用于实时显示）
 * @param onDone 生成完成的回调（返回会话 ID 和章节 ID）
 * @param onError 出错的回调
 * @returns AbortController（供调用方取消请求）
 */
export function chatStream(
  storyId: string,
  message: string,
  onChunk: (text: string) => void,
  onDone: (conversationId?: string, chapterId?: string) => void,
  onError: (error: Error) => void
): AbortController {
  const controller = new AbortController();
  const timeoutId = setTimeout(() => controller.abort(), 120000); // 2 min timeout

  fetch(`/api/stories/${storyId}/chat`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ message }),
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

        // 将新收到的字节解码后追加到缓冲区
        buffer += decoder.decode(value, { stream: true });
        const lines = buffer.split('\n');
        buffer = lines.pop() || ''; // 保留不完整的最后一行

        for (const line of lines) {
          const trimmed = line.trim();
          if (trimmed.startsWith('data: ')) {
            const jsonStr = trimmed.slice(6);
            // 兼容 [DONE] 标记
            if (jsonStr === '[DONE]') {
              onDone();
              return;
            }
            try {
              const data = JSON.parse(jsonStr);
              if (data.type === 'content' && data.content) {
                onChunk(data.content);
              }
              if (data.type === 'done') {
                onDone(data.conversation_id, data.chapter_id);
                return;
              }
            } catch {
              console.warn('SSE: failed to parse line:', line);
            }
          }
        }
      }

      // 流自然结束
      onDone();
    })
    .catch((error) => {
      if (error.name !== 'AbortError') {
        onError(error);
      }
    })
    .finally(() => clearTimeout(timeoutId));

  return controller;
}

/**
 * ============================================================
 *  chatConfirm —— 确认保存章节
 * ============================================================
 *
 * 用户阅读生成的章节后点击"确认保存"按钮：
 * 1. 将章节内容持久化到数据库
 * 2. 触发 AI 自动提取新角色/场景/物品
 * 3. 返回提取的结构化信息供用户确认
 *
 * @param storyId 故事 ID
 * @param content 章节的完整文本内容
 * @returns 保存结果 + 提取的结构化信息
 */
export async function chatConfirm(
  storyId: string,
  content: string
): Promise<ChatConfirmResponse> {
  const response = await api.post<ChatConfirmResponse>(
    `/stories/${storyId}/chat/confirm`,
    {
      content: content,
      confirm_characters: true,
      confirm_locations: true,
      confirm_items: true,
    }
  );
  return response.data;
}

/**
 * ============================================================
 *  chatRegenerate —— 重新生成章节
 * ============================================================
 *
 * 当用户对生成的章节内容不满意时，
 * 调用此接口让 AI 基于相同的上下文重新生成。
 *
 * @param storyId 故事 ID
 * @param conversationId 对话会话 ID
 * @returns 重新生成的结果
 */
export async function chatRegenerate(
  storyId: string,
  conversationId: string
): Promise<ChatRegenerateResponse> {
  const response = await api.post<ChatRegenerateResponse>(
    `/stories/${storyId}/chat/regenerate`,
    { conversation_id: conversationId }
  );
  return response.data;
}
