import { renderToStaticMarkup } from 'react-dom/server'
import { expect, it, vi } from 'vitest'

vi.mock('@/lib/env', () => ({ env: { apiBaseUrl: 'http://localhost' } }))
vi.mock('@/lib/supabase', () => ({ supabase: {} }))
vi.mock('@/lib/chat-registry', () => ({
  chatRegistry: {
    chatFor: () => ({}), subscribe: () => () => {}, version: () => 0,
    sendFailure: () => null, runningThreads: () => new Set(), isLoaded: () => false,
  },
}))
vi.mock('@ai-sdk/react', () => ({ useChat: () => ({ messages: [], status: 'ready' }) }))
vi.mock('@/lib/api', () => ({ api: {} }))
vi.mock('@/components/ai-elements/conversation', () => ({
  Conversation: ({ children }: { children: React.ReactNode }) => <div>{children}</div>,
  ConversationContent: ({ children }: { children: React.ReactNode }) => <div>{children}</div>,
  ConversationScrollButton: () => null,
}))

import { ApprovalCard } from '../src/components/chat/ApprovalCard'
import { ChatThread } from '../src/components/chat/ChatThread'
import { messageId } from '../src/components/chat/message-format'

it('disables the composer and submission while history is unavailable', () => {
  const html = renderToStaticMarkup(<ChatThread threadId="thread" hasTitle onThreadChanged={() => {}} />)
  expect(html).toMatch(/<textarea[^>]*disabled=""/)
  const send = html.match(/<button[^>]*aria-label="Send message"[^>]*>/)?.[0]
  expect(send).toContain('disabled=""')
})

it('uses saved IDs for fresh citation requests and keys', () => {
  expect(messageId({ id: 'stream-id', role: 'assistant', parts: [], metadata: { savedId: 'saved-uuid' } })).toBe('saved-uuid')
  expect(messageId({ id: 'history-uuid', role: 'assistant', parts: [] })).toBe('history-uuid')
})

it('renders an accessible approval error with a retry action', () => {
  const html = renderToStaticMarkup(<ApprovalCard
    approval={{ approvalId: 'approval', subQueries: ['Revenue?'] }}
    onResolve={async () => {}}
    failure={{ title: 'Offline', description: 'Try again.', tone: 'offline', canRetry: true, needsSignIn: false }}
  />)
  expect(html).toContain('role="alert"')
  expect(html).toContain('Offline')
  expect(html).toContain('Try again')
})
