import { DefaultChatTransport } from 'ai'

import { env } from '@/lib/env'
import { supabase } from '@/lib/supabase'

export function createChatTransport() {
  return new DefaultChatTransport({
    api: new URL('/chat/stream', `${env.apiBaseUrl}/`).toString(),
    prepareSendMessagesRequest: ({ api, headers, body, messages, id, trigger, messageId }) => {
      if (typeof body?.approvalId === 'string' && typeof body.threadId === 'string') {
        return {
          api: new URL(
            `/chat/threads/${encodeURIComponent(body.threadId)}/approvals/${encodeURIComponent(body.approvalId)}`,
            `${env.apiBaseUrl}/`,
          ).toString(),
          headers,
          body: { approved: body.approved },
        }
      }
      return { api, headers, body: { ...body, id, messages, trigger, messageId } }
    },
    headers: async (): Promise<Record<string, string>> => {
      const { data } = await supabase.auth.getSession()
      if (!data.session?.access_token) return {}
      return { Authorization: `Bearer ${data.session.access_token}` }
    },
  })
}
