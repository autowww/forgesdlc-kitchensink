import type { ReactNode } from 'react'
import { ksReactPrimitiveAttrs } from './ksVisualAttrs'

export type ForgeStudioAppNavItem = {
  key: string
  label: string
  /** Purpose line — shown as native tooltip on the link. */
  title?: string
}

export type ForgeStudioAppNavLinkRenderProps = {
  item: ForgeStudioAppNavItem
  className: string
  'aria-current'?: 'page' | undefined
}

export type ForgeStudioAppNavProps = {
  items: ForgeStudioAppNavItem[]
  /** Consumer supplies router-aware links (e.g. react-router NavLink). */
  renderLink: (props: ForgeStudioAppNavLinkRenderProps) => ReactNode
  className?: string
  'aria-label'?: string
  'data-testid'?: string
}

/**
 * Horizontal primary navigation for Forge Studio SPAs (shell lane).
 */
export function ForgeStudioAppNav({
  items,
  renderLink,
  className = '',
  'aria-label': ariaLabel = 'Studio navigation',
  'data-testid': testId = 'studio-app-nav',
}: ForgeStudioAppNavProps) {
  return (
    <nav
      className={`forge-studio-app-nav ${className}`.trim()}
      aria-label={ariaLabel}
      data-testid={testId}
      {...ksReactPrimitiveAttrs('ForgeStudioAppNav')}
    >
      <div className="forge-studio-app-nav__scroller">
        <div className="forge-studio-app-nav__track" role="list">
          {items.map((item) =>
            renderLink({
              item,
              className: 'forge-studio-app-nav__link',
            }),
          )}
        </div>
      </div>
    </nav>
  )
}
