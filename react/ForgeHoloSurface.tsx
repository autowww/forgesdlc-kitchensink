import type { ReactNode } from 'react'
import { ksVisualAttrs } from './ksVisualAttrs'

export type ForgeHoloSurfaceProps = {
  children: ReactNode
  className?: string
  /** When true, pointer-depth tilt is enabled (requires ks-pointer-depth.js). */
  interactive?: boolean
}

/**
 * Matte holo accent surface for hero KPI tiles (spatial family, operator-safe).
 */
export function ForgeHoloSurface({
  children,
  className = '',
  interactive = true,
}: ForgeHoloSurfaceProps) {
  return (
    <div
      className={`forge-holo-surface${interactive ? ' forge-holo-surface--interactive' : ''} ${className}`.trim()}
      {...ksVisualAttrs('Hol', 'component', 'holo-card')}
      data-holo-depth="subtle"
    >
      <div className="forge-holo-surface__inner">{children}</div>
    </div>
  )
}
