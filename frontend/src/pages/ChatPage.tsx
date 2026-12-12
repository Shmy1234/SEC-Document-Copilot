import { MessagesSquare, PanelLeft } from 'lucide-react'
import { useCallback, useEffect, useState, useSyncExternalStore } from 'react'
import { useNavigate, useParams } from 'react-router-dom'

import { useAuth } from '@/auth/auth-context'
import { AppSidebar } from '@/components/app/AppSidebar'
import { ChatThread } from '@/components/chat/ChatThread'
import { describeError, type ErrorDescription } from '@/components/chat/chat-errors'
import { EmptyState } from '@/components/common/EmptyState'
import { ErrorNotice } from '@/components/common/ErrorNotice'
import { Button } from '@/components/ui/button'
import { SidebarInset, SidebarProvider, SidebarTrigger } from '@/components/ui/sidebar'
import { chatApi, type ChatThread as ChatThreadRecord } from '@/lib/chat-api'
import { chatRegistry } from '@/lib/chat-registry'

export function ChatPage() {
  const { threadId } = useParams()
  const navigate = useNavigate()
  const { user } = useAuth()
  const [threads, setThreads] = useState<ChatThreadRecord[]>([])
  const [loading, setLoading] = useState(true)
  const [creating, setCreating] = useState(false)
  const [error, setError] = useState<ErrorDescription | null>(null)

  const running = useSyncExternalStore(
    chatRegistry.subscribe,
    chatRegistry.runningThreads,
    chatRegistry.runningThreads,
  )

  // Chats are cached for the whole session, so a different account must never
  // inherit the previous one's threads.
  const userId = user?.id
  useEffect(() => {
    if (userId) chatRegistry.setOwner(userId)
  }, [userId])

  const refreshThreads = useCallback(async () => {
    try {
      setThreads(await chatApi.listThreads())
      setError(null)
    } catch (unknownError) {
      setError(describeError(unknownError))
    }
  }, [])

  useEffect(() => {
    let cancelled = false

    async function loadInitialThreads() {
      try {
        const loaded = await chatApi.listThreads()
        if (cancelled) return
        setThreads(loaded)
        setError(null)
      } catch (unknownError) {
        if (!cancelled) setError(describeError(unknownError))
      } finally {
        if (!cancelled) setLoading(false)
      }
    }

    void loadInitialThreads()
    return () => {
      cancelled = true
    }
  }, [])

  async function createThread() {
    setCreating(true)
    try {
      const thread = await chatApi.createThread(null)
      setThreads((current) => [thread, ...current])
      setError(null)
      navigate(`/app/chats/${thread.id}`)
    } catch (unknownError) {
      setError(describeError(unknownError))
    } finally {
      setCreating(false)
    }
  }

  async function deleteThread(id: string) {
    try {
      await chatApi.deleteThread(id)
      chatRegistry.forget(id)
      setThreads((current) => current.filter((thread) => thread.id !== id))
      setError(null)
      if (id === threadId) navigate('/app')
    } catch (unknownError) {
      setError(describeError(unknownError))
    }
  }

  const activeThread = threads.find((thread) => thread.id === threadId)

  return (
    <SidebarProvider className="h-dvh min-h-0 overflow-hidden">
      <a className="sr-only fixed top-2 left-2 z-50 rounded bg-primary px-4 py-2 text-primary-foreground focus:not-sr-only" href="#chat-main">Skip to chat</a>
      <AppSidebar
        creating={creating}
        loading={loading}
        onCreateThread={() => void createThread()}
        onDeleteThread={(id) => void deleteThread(id)}
        runningThreadIds={running}
        threads={threads}
      />
      <SidebarInset className="min-h-0 min-w-0 overflow-hidden" id="chat-main" tabIndex={-1}>
        <header className="flex min-h-14 shrink-0 items-center gap-2 border-b bg-card px-3 sm:px-4">
          <SidebarTrigger />
          <h1 className="min-w-0 flex-1 truncate font-semibold">
            {activeThread?.title || (threadId ? 'New chat' : 'Document Copilot')}
          </h1>
          <span className="shrink-0 rounded-md bg-brand-subtle px-2 py-1 text-xs font-medium">Live workspace</span>
        </header>

        {error ? (
          <div className="mx-auto w-full max-w-md p-6">
            <ErrorNotice
              description={error.description}
              onRetry={error.canRetry ? () => void refreshThreads() : undefined}
              title={error.title}
              tone={error.tone}
            />
          </div>
        ) : null}

        {threadId ? (
          // Remounting per thread keeps drafts, citation selection, and history
          // state from leaking across chats. The runs themselves live in the
          // registry, so they survive the unmount.
          <ChatThread
            hasTitle={Boolean(activeThread?.title)}
            key={threadId}
            onThreadChanged={refreshThreads}
            threadId={threadId}
          />
        ) : loading ? (
          <p className="mx-auto px-4 py-6 text-muted-foreground" role="status">Loading chats...</p>
        ) : !error ? (
          <div className="flex min-h-0 flex-1 items-center justify-center">
            <EmptyState
              description="Pick a conversation from the sidebar, or start a new one to ask about the filing corpus."
              icon={threads.length ? MessagesSquare : PanelLeft}
              title={threads.length ? 'Select a chat' : 'No chats yet'}
            >
              <Button disabled={creating} onClick={() => void createThread()}>
                New chat
              </Button>
            </EmptyState>
          </div>
        ) : null}
      </SidebarInset>
    </SidebarProvider>
  )
}
