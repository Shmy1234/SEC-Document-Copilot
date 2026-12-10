import { Layers, MessageCircle, Search, Zap, type LucideIcon } from 'lucide-react'

import { isGroundedRoute, type ChatRoute } from '@/lib/chat-api'

export type RouteMeta = {
  label: string
  description: string
  icon: LucideIcon
  grounded: boolean
}

const meta: Record<ChatRoute, Omit<RouteMeta, 'grounded'>> = {
  instant: {
    label: 'Instant',
    description: 'Fixed reply for greetings and scope questions, no search',
    icon: Zap,
  },
  direct: {
    label: 'Direct',
    description: 'Product guidance answered by the router, no search',
    icon: MessageCircle,
  },
  quick_rag: {
    label: 'Quick search',
    description: 'Focused question, one corpus search, every claim cited',
    icon: Search,
  },
  deep_rag: {
    label: 'Deep research',
    description: 'Comparison or synthesis, several searches, every claim cited',
    icon: Layers,
  },
}

export function routeMeta(route: ChatRoute): RouteMeta {
  return { ...meta[route], grounded: isGroundedRoute(route) }
}
