import { api } from '@/lib/api'
import { request } from '@/lib/http'

export type ChatThread = {
  id: string
  title: string | null
  created_at: string
  updated_at: string
}

export type ChatMessage = {
  id: string
  thread_id: string
  position: number
  role: 'user' | 'assistant'
  content: string
  message_data: Record<string, unknown>
  created_at: string
}

export type Citation = {
  chunk_id: string
  citation_index: number
  quoted_text: string
  citation_label: string
  location_label: string
}

export type CitationSource = Citation & {
  chunk_index: number
  chunk_text: string
  company_name: string
  filing_type: string
  filing_date: string
  page_number: number | null
  section: string | null
  source_url: string
  kind: 'narrative' | 'table'
  table_title: string | null
  table_units: string | null
  row_start: number | null
  row_end: number | null
  source_locator: Record<string, unknown>
  previous_chunks: CitationChunk[]
  next_chunks: CitationChunk[]
}

export type CitationChunk = {
  chunk_id: string
  chunk_index: number
  text: string
  page_number: number | null
  section: string | null
  kind: 'narrative' | 'table'
}

/** Stage identifiers streamed by the backend. Copy is owned by the frontend. */
export const RUN_STAGES = ['routing', 'searching', 'analyzing', 'validating', 'saving'] as const
export type RunStage = (typeof RUN_STAGES)[number]

export const STREAM_ERROR_CODES = [
  'retrieval_failed',
  'grounding_failed',
  'processing_failed',
] as const
export type StreamErrorCode = (typeof STREAM_ERROR_CODES)[number]

/** How the backend answered a turn. Only the RAG routes carry citations. */
export const CHAT_ROUTES = ['instant', 'direct', 'quick_rag', 'deep_rag'] as const
export type ChatRoute = (typeof CHAT_ROUTES)[number]

export function isGroundedRoute(route: ChatRoute | null): boolean {
  return route === 'quick_rag' || route === 'deep_rag'
}

export const chatApi = {
  listThreads: () => api.get<ChatThread[]>('/chat/threads'),
  createThread: (title: string | null) => api.post<ChatThread>('/chat/threads', { title }),
  updateThreadTitle: (threadId: string, title: string) =>
    api.patch<ChatThread>(`/chat/threads/${encodeURIComponent(threadId)}`, { title }),
  deleteThread: (threadId: string) =>
    api.delete<void>(`/chat/threads/${encodeURIComponent(threadId)}`),
  listMessages: (threadId: string) =>
    api.get<ChatMessage[]>(`/chat/threads/${encodeURIComponent(threadId)}/messages`),
  /**
   * Approve or decline a paused research plan. The response is the resumed
   * turn's event stream; reading it to the end means the answer is saved, so
   * callers reload the thread afterwards.
   */
  resolveApproval: (threadId: string, approvalId: string, approved: boolean) =>
    request<string>(
      `/chat/threads/${encodeURIComponent(threadId)}/approvals/${encodeURIComponent(approvalId)}`,
      { method: 'POST', body: { approved }, timeoutMs: 120_000 },
    ),
  getCitationSource: (messageId: string, citationIndex: number) =>
    api.get<CitationSource>(
      `/chat/messages/${encodeURIComponent(messageId)}/citations/${citationIndex}/source`,
    ),
}
