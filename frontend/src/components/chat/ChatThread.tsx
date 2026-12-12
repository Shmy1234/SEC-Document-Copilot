import { useChat } from '@ai-sdk/react'
import {
  useCallback,
  useEffect,
  useRef,
  useState,
  useSyncExternalStore,
  type FormEvent,
} from 'react'
import { Link } from 'react-router-dom'

import {
  Conversation,
  ConversationContent,
  ConversationScrollButton,
} from '@/components/ai-elements/conversation'
import {
  PromptInput,
  PromptInputSubmit,
  PromptInputTextarea,
  PromptInputToolbar,
} from '@/components/ai-elements/prompt-input'
import { ApprovalCard } from '@/components/chat/ApprovalCard'
import { AssistantMessage } from '@/components/chat/AssistantMessage'
import { ChatEmptyState } from '@/components/chat/ChatEmptyState'
import { EvidencePanel, type SelectedCitation } from '@/components/chat/EvidencePanel'
import { RunStatus } from '@/components/chat/RunStatus'
import {
  describeError,
  describeStreamError,
  type ErrorDescription,
} from '@/components/chat/chat-errors'
import {
  messageApproval,
  messageCitations,
  messageErrorCode,
  messageId,
  messageRoute,
  messageStages,
  messageText,
} from '@/components/chat/message-format'
import { ErrorNotice } from '@/components/common/ErrorNotice'
import { Button } from '@/components/ui/button'
import { Skeleton } from '@/components/ui/skeleton'
import { chatApi } from '@/lib/chat-api'
import { chatRegistry } from '@/lib/chat-registry'
import { deriveThreadTitle } from '@/lib/format'

type ChatThreadProps = {
  threadId: string
  hasTitle: boolean
  onThreadChanged: () => void | Promise<void>
}

export function ChatThread({ threadId, hasTitle, onThreadChanged }: ChatThreadProps) {
  const [input, setInput] = useState('')
  const [loadingHistory, setLoadingHistory] = useState(true)
  const [historyError, setHistoryError] = useState<ErrorDescription | null>(null)
  const [approvalDecision, setApprovalDecision] = useState(true)
  const [approvalFailure, setApprovalFailure] = useState<ErrorDescription | null>(null)
  const [selected, setSelected] = useState<SelectedCitation | null>(null)
  const [historyToken, setHistoryToken] = useState(0)
  const lastChipRef = useRef<HTMLButtonElement | null>(null)
  const composerRef = useRef<HTMLTextAreaElement>(null)

  // The instance outlives this component, so a run started here keeps streaming
  // while another thread is on screen and is rejoined mid-flight on return.
  const chat = chatRegistry.chatFor(threadId)
  const { messages, status, stop } = useChat({ chat })

  // A send that fails after the reader has moved on still belongs to its thread,
  // so the failure lives in the registry rather than in this component's state.
  useSyncExternalStore(chatRegistry.subscribe, chatRegistry.version, chatRegistry.version)
  const sendFailure = chatRegistry.sendFailure(threadId)

  useEffect(() => {
    let cancelled = false

    async function loadMessages() {
      // Returning to a thread already in memory must not blank it behind a
      // skeleton — least of all while its answer is still streaming in.
      setLoadingHistory(!chatRegistry.isLoaded(threadId))
      setHistoryError(null)
      try {
        await (historyToken === 0
          ? chatRegistry.loadHistory(threadId)
          : chatRegistry.reloadHistory(threadId))
      } catch (unknownError) {
        if (!cancelled) setHistoryError(describeError(unknownError))
      } finally {
        if (!cancelled) setLoadingHistory(false)
      }
    }

    void loadMessages()
    return () => {
      cancelled = true
    }
  }, [threadId, historyToken])

  const busy =
    status === 'streaming' || status === 'submitted' || chatRegistry.runningThreads().has(threadId)
  const historyReady = !loadingHistory && !historyError && chatRegistry.isLoaded(threadId)

  async function send(text: string) {
    setInput('')
    await chatRegistry.send(threadId, text)
    if (chatRegistry.sendFailure(threadId)) return
    try {
      // The thread is named after the question that started it.
      if (!hasTitle) await chatApi.updateThreadTitle(threadId, deriveThreadTitle(text))
      await onThreadChanged()
    } catch {
      // The answer is saved; an unnamed thread in the sidebar is not worth
      // reporting as a failed turn.
    }
  }

  function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    const text = input.trim()
    if (!text || busy || !historyReady) return
    void send(text)
  }

  /** Closing the rail returns focus to the chip that opened it. */
  const closeEvidence = useCallback(() => {
    setSelected(null)
    const chip = lastChipRef.current
    lastChipRef.current = null
    requestAnimationFrame(() => chip?.focus())
  }, [])

  const selectCitation = useCallback(
    (messageId: string, citation: { citation_index: number }, chip: HTMLButtonElement | null) => {
      lastChipRef.current = chip
      setSelected({ messageId, citationIndex: citation.citation_index })
    },
    [],
  )

  const selectedMessage = selected
    ? messages.find((message) => messageId(message) === selected.messageId)
    : undefined
  const selectedCitationIndexes = selectedMessage
    ? messageCitations(selectedMessage).map((citation) => citation.citation_index)
    : []

  const lastMessage = messages.at(-1)
  // Turn failures render beside the turn that failed; only transport and history
  // problems belong at the bottom of the thread.
  const activeError = sendFailure ? describeError(sendFailure.error) : historyError
  const stages = busy && lastMessage?.role === 'assistant' ? messageStages(lastMessage) : []

  function retryLastSend() {
    if (!sendFailure) return
    chatRegistry.clearSendFailure(threadId)
    void send(sendFailure.text)
  }

  /** The question a failed turn was answering, so it can be asked again. */
  function questionBefore(index: number): string | null {
    const previous = messages[index - 1]
    if (previous?.role !== 'user') return null
    return messageText(previous).trim() || null
  }

  return (
    <div className="flex min-h-0 min-w-0 flex-1">
      <div className="flex min-h-0 min-w-0 flex-1 flex-col">
        <Conversation>
          <ConversationContent className="mx-auto w-full max-w-3xl px-5 py-8 sm:px-8">
            {loadingHistory ? (
              <div aria-label="Loading messages" className="space-y-6" role="status">
                <Skeleton className="ml-auto h-9 w-2/5 rounded-xl" />
                <div className="space-y-2">
                  <Skeleton className="h-3 w-16" />
                  <Skeleton className="h-3 w-full" />
                  <Skeleton className="h-3 w-11/12" />
                  <Skeleton className="h-3 w-3/4" />
                </div>
              </div>
            ) : messages.length === 0 && !historyError ? (
              <ChatEmptyState
                onPick={(question) => {
                  setInput(question)
                  composerRef.current?.focus()
                }}
              />
            ) : (
              <div className="space-y-6">
                {messages.map((message, index) => {
                  if (message.role !== 'assistant') {
                    return (
                      <div className="flex justify-end" key={messageId(message)}>
                        <div className="max-w-[85%] rounded-lg border bg-selection px-4 py-3 text-base whitespace-pre-wrap text-foreground [overflow-wrap:anywhere]">
                          {messageText(message)}
                        </div>
                      </div>
                    )
                  }

                  // Only the latest message can still be waiting: once resolved, the
                  // answer is appended after it and the plan becomes history.
                  const approval =
                    index === messages.length - 1 && !busy ? messageApproval(message) : null
                  const errorCode = messageErrorCode(message)
                  const failure = errorCode ? describeStreamError(errorCode) : null
                  const question = failure ? questionBefore(index) : null
                  return (
                    <div className="space-y-3" key={messageId(message)}>
                      {messageText(message) ? (
                        <AssistantMessage
                          message={message}
                          onCitationSelect={selectCitation}
                          selectedCitationIndex={
                            selected?.messageId === messageId(message) ? selected.citationIndex : null
                          }
                          streaming={busy && index === messages.length - 1}
                        />
                      ) : null}
                      {approval ? (
                        <ApprovalCard
                          approval={approval}
                          failure={approvalFailure}
                          retryApproved={approvalDecision}
                          onResolve={async (approved) => {
                            setApprovalFailure(null)
                            setApprovalDecision(approved)
                            try {
                              await chatRegistry.resolveApproval(threadId, approval.approvalId, approved)
                            } catch (error) {
                              setApprovalFailure(describeError(error))
                              throw error
                            }
                            void onThreadChanged()
                          }}
                        />
                      ) : null}
                      {failure ? (
                        <ErrorNotice
                          description={failure.description}
                          onRetry={
                            question && !busy ? () => void send(question) : undefined
                          }
                          title={failure.title}
                          tone={failure.tone}
                        />
                      ) : null}
                    </div>
                  )
                })}

                {busy ? (
                  <RunStatus
                    route={lastMessage?.role === 'assistant' ? messageRoute(lastMessage) : null}
                    stages={stages}
                  />
                ) : null}

                {activeError ? (
                  <ErrorNotice
                    action={
                      activeError.needsSignIn ? (
                        <Button render={<Link to="/sign-in" />} size="sm" variant="outline">
                          Sign in
                        </Button>
                      ) : null
                    }
                    description={activeError.description}
                    onRetry={
                      !activeError.canRetry
                        ? undefined
                        : sendFailure
                          ? retryLastSend
                          : historyError
                            ? () => setHistoryToken((token) => token + 1)
                            : undefined
                    }
                    title={activeError.title}
                    tone={activeError.tone}
                  />
                ) : null}
              </div>
            )}
          </ConversationContent>
          <ConversationScrollButton />
        </Conversation>

        <div className="mx-auto w-full max-w-3xl px-4 pb-4">
          <PromptInput onSubmit={submit}>
            <PromptInputTextarea
              aria-label="Ask about a filing"
              disabled={busy || !historyReady}
              onChange={(event) => setInput(event.target.value)}
              placeholder="Ask about a filing…"
              ref={composerRef}
              value={input}
            />
            <PromptInputToolbar>
              <span className="pl-1.5 text-[0.6875rem] text-muted-foreground">
                Answers cite the filings they come from
              </span>
              <PromptInputSubmit
                disabled={!busy && (!historyReady || !input.trim())}
                onStop={stop}
                status={busy ? 'streaming' : 'ready'}
              />
            </PromptInputToolbar>
          </PromptInput>
        </div>
      </div>

      {selected ? (
        <EvidencePanel
          citationIndexes={selectedCitationIndexes}
          onClose={closeEvidence}
          onNavigate={(citationIndex) =>
            setSelected((current) => (current ? { ...current, citationIndex } : current))
          }
          selection={selected}
        />
      ) : null}
    </div>
  )
}
