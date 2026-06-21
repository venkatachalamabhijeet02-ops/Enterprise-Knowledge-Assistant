import { apiClient } from "./client";

export interface Citation {
  document_id: string;
  original_filename: string;
  chunk_index: number;
  text: string;
  score: number;
  page_number?: number | null;
}

export interface ChatMessage {
  id: string;
  role: "user" | "assistant";
  content: string;
  citations?: Citation[] | null;
  created_at: string;
}

export interface ChatSessionSummary {
  id: string;
  title: string;
  created_at: string;
  updated_at: string;
  message_count: number;
}

export interface ChatSessionDetail {
  id: string;
  title: string;
  created_at: string;
  updated_at: string;
  messages: ChatMessage[];
}

export interface SendMessageResponse {
  session_id: string;
  user_message: ChatMessage;
  assistant_message: ChatMessage;
}

export async function listChatSessions(): Promise<ChatSessionSummary[]> {
  const { data } = await apiClient.get<ChatSessionSummary[]>("/api/v1/chat/sessions");
  return data;
}

export async function createChatSession(title?: string): Promise<ChatSessionSummary> {
  const { data } = await apiClient.post<ChatSessionSummary>("/api/v1/chat/sessions", {
    title: title ?? null,
  });
  return data;
}

export async function getChatSession(sessionId: string): Promise<ChatSessionDetail> {
  const { data } = await apiClient.get<ChatSessionDetail>(
    `/api/v1/chat/sessions/${sessionId}`
  );
  return data;
}

export async function sendChatMessage(
  sessionId: string,
  content: string,
  topK = 5
): Promise<SendMessageResponse> {
  const { data } = await apiClient.post<SendMessageResponse>(
    `/api/v1/chat/sessions/${sessionId}/messages`,
    { content, top_k: topK }
  );
  return data;
}

export async function deleteChatSession(sessionId: string): Promise<void> {
  await apiClient.delete(`/api/v1/chat/sessions/${sessionId}`);
}
