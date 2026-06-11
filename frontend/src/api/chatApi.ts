import api from './index';

export interface ChatMessage {
  role: 'user' | 'assistant';
  content: string;
  timestamp: string;
  id?: string;
}

export interface ExtractedInfo {
  characters: Array<{ name: string; description: string }>;
  locations: Array<{ name: string; description: string }>;
  items: Array<{ name: string; description: string }>;
}

export interface ChatConfirmResponse {
  success: boolean;
  extracted_info: ExtractedInfo;
  message?: string;
}

export interface ChatRegenerateResponse {
  success: boolean;
  content?: string;
  message?: string;
}

/**
 * Send a chat message via SSE streaming.
 * Returns an AbortController for cancellation.
 */
export function chatStream(
  storyId: string,
  message: string,
  onChunk: (text: string) => void,
  onDone: () => void,
  onError: (error: Error) => void,
): AbortController {
  const controller = new AbortController();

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

        buffer += decoder.decode(value, { stream: true });
        const lines = buffer.split('\n');
        buffer = lines.pop() || '';

        for (const line of lines) {
          const trimmed = line.trim();
          if (trimmed.startsWith('data: ')) {
            const jsonStr = trimmed.slice(6);
            if (jsonStr === '[DONE]') {
              onDone();
              return;
            }
            try {
              const data = JSON.parse(jsonStr);
              if (data.content) {
                onChunk(data.content);
              }
              if (data.done) {
                onDone();
                return;
              }
            } catch {
              // Skip malformed JSON lines
            }
          }
        }
      }

      onDone();
    })
    .catch((error) => {
      if (error.name !== 'AbortError') {
        onError(error);
      }
    });

  return controller;
}

/**
 * Confirm and save the generated content.
 */
export async function chatConfirm(
  storyId: string,
  content: string,
): Promise<ChatConfirmResponse> {
  const response = await api.post<ChatConfirmResponse>(
    `/stories/${storyId}/chat/confirm`,
    { content },
  );
  return response.data;
}

/**
 * Regenerate the last AI response.
 */
export async function chatRegenerate(
  storyId: string,
): Promise<ChatRegenerateResponse> {
  const response = await api.post<ChatRegenerateResponse>(
    `/stories/${storyId}/chat/regenerate`,
  );
  return response.data;
}
