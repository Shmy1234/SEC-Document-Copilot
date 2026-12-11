import { routeMeta } from '@/components/chat/route-meta'
import type { ChatRoute } from '@/lib/chat-api'
import { cn } from '@/lib/utils'

type RouteBadgeProps = {
  route: ChatRoute
  className?: string
}

export function RouteBadge({ route, className }: RouteBadgeProps) {
  const { label, description, icon: Icon, grounded } = routeMeta(route)

  return (
    <span
      aria-label={`Answer path: ${label}. ${description}`}
      className={cn(
        'inline-flex h-6 items-center gap-1 rounded-sm border px-1.5 font-mono text-xs leading-none',
        grounded ? 'border-brand/40 bg-brand-subtle text-foreground' : 'text-muted-foreground',
        className,
      )}
      role="img"
      title={description}
    >
      <Icon aria-hidden className={cn('size-3', grounded && 'text-brand')} />
      {label}
    </span>
  )
}
