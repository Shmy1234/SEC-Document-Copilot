import { beforeEach, describe, expect, it, vi } from 'vitest'

const mocks = vi.hoisted(() => ({
  listMessages: vi.fn(),
  sendMessages: vi.fn(),
}))
vi.mock('@/lib/env', () => ({ env: { apiBaseUrl: 'http://localhost' } }))
vi.mock('@/lib/supabase', () => ({ supabase: {} }))
vi.mock('@/lib/chat-api', async (importOriginal) => ({
  ...await importOriginal<typeof import('../src/lib/chat-api')>(),
  chatApi: { listMessages: mocks.listMessages },
}))
vi.mock('@/lib/api', () => ({ api: {} }))
vi.mock('@/lib/chat-stream', () => ({
  createChatTransport: () => ({ sendMessages: mocks.sendMessages }),
}))

import { ChatRegistry } from '../src/lib/chat-registry'

const row = (id: string) => ({
  id, thread_id: 'thread', position: 0, role: 'assistant', content: id,
  message_data: {}, created_at: '',
})

beforeEach(() => vi.resetAllMocks())

describe('history', () => {
  it('replaces cached messages on explicit reload', async () => {
    const registry = new ChatRegistry()
    mocks.listMessages.mockResolvedValueOnce([row('plan')]).mockResolvedValueOnce([row('answer')])
    await registry.loadHistory('thread')
    await registry.reloadHistory('thread')
    expect(registry.chatFor('thread').messages.map((message) => message.id)).toEqual(['answer'])
  })

  it('keeps a running turn when a reload completes', async () => {
    const registry = new ChatRegistry()
    mocks.listMessages.mockResolvedValue([row('plan')])
    await registry.loadHistory('thread')
    let finish!: (stream: ReadableStream) => void
    mocks.sendMessages.mockReturnValue(new Promise((resolve) => { finish = resolve }))
    const send = registry.send('thread', 'question')
    await registry.reloadHistory('thread')
    expect(registry.chatFor('thread').messages.at(-1)?.role).toBe('user')
    finish(new ReadableStream({ start(controller) { controller.close() } }))
    await send
  })

  it('allows retry after history fails', async () => {
    const registry = new ChatRegistry()
    mocks.listMessages.mockRejectedValueOnce(new Error('offline')).mockResolvedValueOnce([row('saved')])
    await expect(registry.loadHistory('thread')).rejects.toThrow('offline')
    expect(registry.isLoaded('thread')).toBe(false)
    await registry.loadHistory('thread')
    expect(registry.isLoaded('thread')).toBe(true)
  })
})

describe('approval continuation', () => {
  it('shares busy state, transport and stop, without appending a question', async () => {
    const registry = new ChatRegistry()
    mocks.listMessages.mockResolvedValue([row('plan')])
    await registry.loadHistory('thread')
    let signal: AbortSignal | undefined
    mocks.sendMessages.mockImplementation((options) => {
      signal = options.abortSignal
      return new Promise((_, reject) => signal?.addEventListener('abort', () => {
        reject(new DOMException('Stopped', 'AbortError'))
      }))
    })
    const run = registry.resolveApproval('thread', 'approval', true)
    expect(registry.runningThreads().has('thread')).toBe(true)
    expect(mocks.sendMessages.mock.calls[0][0].body).toEqual({
      threadId: 'thread', approvalId: 'approval', approved: true,
    })
    expect(registry.chatFor('thread').messages.some((message) => message.role === 'user')).toBe(false)
    await registry.chatFor('thread').stop()
    await run
    expect(signal?.aborted).toBe(true)
    expect(registry.runningThreads().has('thread')).toBe(false)
  })

  it('restores the plan and rejects transport failures so approval can be retried', async () => {
    const registry = new ChatRegistry()
    mocks.listMessages.mockResolvedValue([row('plan')])
    await registry.loadHistory('thread')
    mocks.sendMessages.mockRejectedValue(new Error('offline'))
    await expect(registry.resolveApproval('thread', 'approval', false)).rejects.toThrow('offline')
    expect(registry.chatFor('thread').messages[0].id).toBe('plan')
    expect(registry.runningThreads().size).toBe(0)
  })
})
