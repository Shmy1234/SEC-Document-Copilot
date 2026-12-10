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
        'inline-flex h-5 items-center gap-1 rounded-sm border px-1.5 font-mono text-[0.6875rem] leading-none',
        grounded ? 'border-brand/40 bg-brand/10 text-brand' : 'text-muted-foreground',
        className,
      )}
      role="img"
      title={description}
    >
      <Icon aria-hidden className="size-3" />
      {label}
    </span>
  )
}
