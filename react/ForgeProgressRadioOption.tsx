import { useId } from 'react'
import { ksReactPrimitiveAttrs } from './ksVisualAttrs'

export type ForgeProgressRadioOptionProps = {
  name: string
  value: string
  checked: boolean
  onChange: () => void
  title: string
  subtitle?: string
  meta?: string
  coveragePct?: number
  disabled?: boolean
  testId?: string
  className?: string
}

/**
 * Radio option with a background fill showing period coverage (0–100%).
 */
export function ForgeProgressRadioOption({
  name,
  value,
  checked,
  onChange,
  title,
  subtitle,
  meta,
  coveragePct = 0,
  disabled = false,
  testId,
  className = '',
}: ForgeProgressRadioOptionProps) {
  const inputId = useId()
  const pct = Math.min(100, Math.max(0, coveragePct))

  return (
    <label
      htmlFor={inputId}
      className={`ks-fe-progress-radio${checked ? ' ks-fe-progress-radio--active' : ''}${disabled ? ' ks-fe-progress-radio--disabled' : ''} ${className}`.trim()}
      data-testid={testId}
      {...ksReactPrimitiveAttrs('ForgeProgressRadioOption')}
    >
      <span
        className="ks-fe-progress-radio__fill"
        style={{ width: `${pct}%` }}
        aria-hidden="true"
      />
      <span className="ks-fe-progress-radio__content">
        <input
          id={inputId}
          type="radio"
          name={name}
          value={value}
          checked={checked}
          disabled={disabled}
          onChange={onChange}
          className="ks-fe-progress-radio__input"
        />
        <span className="ks-fe-progress-radio__text">
          <span className="ks-fe-progress-radio__title-row">
            <strong className="ks-fe-progress-radio__title">{title}</strong>
            <span className="ks-fe-progress-radio__pct">{pct % 1 === 0 ? pct.toFixed(0) : pct.toFixed(1)}%</span>
          </span>
          {subtitle ? <span className="ks-fe-progress-radio__subtitle">{subtitle}</span> : null}
          {meta ? <span className="ks-fe-progress-radio__meta">{meta}</span> : null}
        </span>
      </span>
    </label>
  )
}
