import { afterEach, expect, it, vi } from 'vitest'

vi.mock('@/lib/env', () => ({ env: { apiBaseUrl: 'https://backend.example' } }))
vi.mock('@/lib/supabase', () => ({
  supabase: { auth: { getSession: async () => ({ data: { session: { access_token: 'token' } } }) } },
}))

import { createChatTransport } from '../src/lib/chat-stream'

afterEach(() => vi.unstubAllGlobals())

it('routes approval decisions through the authenticated streaming transport', async () => {
  const fetch = vi.fn().mockResolvedValue(new Response(
    'data: {"type":"start","messageId":"run-id"}\n\ndata: {"type":"finish","finishReason":"stop"}\n\n',
    { headers: { 'Content-Type': 'text/event-stream' } },
  ))
  vi.stubGlobal('fetch', fetch)
  const controller = new AbortController()
  const stream = await createChatTransport().sendMessages({
    chatId: 'thread', messages: [], trigger: 'regenerate-message',
    body: { threadId: 'thread', approvalId: 'approval', approved: false },
    abortSignal: controller.signal,
  })
  expect(fetch.mock.calls[0][0]).toBe('https://backend.example/chat/threads/thread/approvals/approval')
  const options = fetch.mock.calls[0][1]
  expect(JSON.parse(options.body)).toEqual({ approved: false })
  expect(new Headers(options.headers).get('Authorization')).toBe('Bearer token')
  expect(options.signal).toBe(controller.signal)
  const reader = stream.getReader()
  expect((await reader.read()).value).toEqual({ type: 'start', messageId: 'run-id' })
  await reader.cancel()
})
