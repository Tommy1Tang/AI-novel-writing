/**
 * AI 故事编写对话 API 模块
 *
 * 提供故事章节的 AI 编写对话功能：
 * - chatStream:   通过 SSE 流式获取 AI 生成的章节内容
 * - chatConfirm:  确认保存 AI 生成的内容并提取结构化信息
 * - chatRegenerate: 重新生成上一次的 AI 回复
 *
 * 流式传输使用原生的 fetch + ReadableStream，
 * 支持 AbortController 取消正在进行的生成。
 */

import api from './index';

/** 对话消息接口 */
export interface ChatMessage {
  role: 'user' | 'assistant';   // 消息发送方：用户或 AI
  content: string;                // 消息文本内容
  timestamp: string;              // 消息发送时间
  id?: string;                    // 消息唯一标识（可选）
}

/** AI 从章节内容中自动提取的结构化信息 */
export interface ExtractedInfo {
  characters: Array<{ name: string; description: string }>;  // 提取的新角色
  locations: Array<{ name: string; description: string }>;   // 提取的新场景
  items: Array<{ name: string; description: string }>;       // 提取的新物品
}

/** 确认保存章节后的响应接口 */
export interface ChatConfirmResponse {
  success: boolean;                // 是否保存成功
  extracted_info: ExtractedInfo;   // 从章节中提取的新实体信息
  message?: string;                // 附加消息（如提取结果说明）
}

/** 重新生成章节的响应接口 */
export interface ChatRegenerateResponse {
  success: boolean;                // 是否成功开始重新生成
  content?: string;                // 新生成的内容（如已就绪）
  message?: string;                // 附加消息
}

/**
 * 通过 SSE（Server-Sent Events）流式发送 AI 编写指令，逐块接收生成的章节内容。
 *
 * 使用 fetch API 发送 POST 请求，通过 ReadableStream 读取服务端流式响应。
 * 支持通过返回的 AbortController 取消正在进行的生成操作。
 *
 * SSE 数据格式约定：
 *   data: {"content": "文本片段..."}  → 内容块
 *   data: {"done": true}              → 生成完成标识
 *   data: [DONE]                      → 流结束标识（兼容格式）
 *
 * @param storyId 故事 ID
 * @param message 用户的编写指令
 * @param onChunk 收到每个文本块时的回调函数
 * @param onDone  全部内容接收完成时的回调函数
 * @param onError 发生错误时的回调函数（AbortError 会被忽略）
 * @returns AbortController 实例，调用 controller.abort() 可取消生成
 */
export function chatStream(
  storyId: string,
  message: string,
  onChunk: (text: string) => void,
  onDone: (conversationId?: string, chapterId?: string) => void,
  onError: (error: Error) => void,
): AbortController {
  const controller = new AbortController();

  // 发起流式 POST 请求
  fetch(`/api/stories/${storyId}/chat`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ message }),
    signal: controller.signal,  // 支持取消
  })
    .then(async (response) => {
      // 检查响应状态
      if (!response.ok) {
        throw new Error(`HTTP ${response.status}: ${response.statusText}`);
      }

      // 获取响应体的 ReadableStream
      const reader = response.body?.getReader();
      if (!reader) {
        throw new Error('Response body is not readable');
      }

      const decoder = new TextDecoder();
      let buffer = '';  // 用于存储不完整的行数据

      // 逐块读取流数据
      while (true) {
        const { done, value } = await reader.read();
        if (done) break;

        // 解码当前块并追加到缓冲区
        buffer += decoder.decode(value, { stream: true });
        const lines = buffer.split('\n');
        buffer = lines.pop() || '';  // 保留可能不完整的最后一行

        // 解析 SSE 数据行
        for (const line of lines) {
          const trimmed = line.trim();
          if (trimmed.startsWith('data: ')) {
            const jsonStr = trimmed.slice(6);  // 去掉 'data: ' 前缀
            // 处理流结束标记
            if (jsonStr === '[DONE]') {
              onDone();
              return;
            }
            try {
              const data = JSON.parse(jsonStr);
              if (data.type === 'content' && data.content) {
                onChunk(data.content);  // 分发内容块
              }
              if (data.type === 'done') {
                onDone(data.conversation_id, data.chapter_id);
                return;
              }
            } catch {
              // 跳过格式异常的 JSON 行，保证流不中断
            }
          }
        }
      }

      // 正常流结束
      onDone();
    })
    .catch((error) => {
      // AbortError 是用户主动取消，不视为错误
      if (error.name !== 'AbortError') {
        onError(error);
      }
    });

  return controller;
}

/**
 * 确认并保存 AI 生成的章节内容。
 *
 * 调用后端接口将生成的章节内容持久化存储，同时触发 AI 自动提取
 * 新出现的角色、场景、物品等结构化信息。
 *
 * @param storyId 故事 ID
 * @param chapterId 章节 ID
 * @returns 保存结果及提取的结构化信息
 */
export async function chatConfirm(
  storyId: string,
  chapterId: string,
): Promise<ChatConfirmResponse> {
  const response = await api.post<ChatConfirmResponse>(
    `/stories/${storyId}/chat/confirm`,
    { chapter_id: chapterId, confirm_characters: true, confirm_locations: true, confirm_items: true },
  );
  return response.data;
}

/**
 * 重新生成上一次的 AI 回复内容。
 *
 * 当对 AI 生成的章节不满意时调用，AI 会基于相同的上下文重新生成。
 *
 * @param storyId 故事 ID
 * @param conversationId 对话 ID
 * @returns 重新生成的结果
 */
export async function chatRegenerate(
  storyId: string,
  conversationId: string,
): Promise<ChatRegenerateResponse> {
  const response = await api.post<ChatRegenerateResponse>(
    `/stories/${storyId}/chat/regenerate`,
    { conversation_id: conversationId },
  );
  return response.data;
}
