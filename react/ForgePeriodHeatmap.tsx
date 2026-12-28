import { ksReactPrimitiveAttrs } from './ksVisualAttrs'

export type ForgePeriodHeatmapMonth = {
  month: number
  key: string
  coverage_pct: number
  unit_done?: number
  unit_total?: number
  in_scope?: boolean
}

export type ForgePeriodHeatmapYear = {
  year: number
  months: ForgePeriodHeatmapMonth[]
}

export type ForgePeriodHeatmapProps = {
  years: ForgePeriodHeatmapYear[]
  unit?: 'hours' | 'days' | string | null
  loading?: boolean
  className?: string
}

const MONTH_LABELS = ['J', 'F', 'M', 'A', 'M', 'J', 'J', 'A', 'S', 'O', 'N', 'D']

function cellColor(pct: number, inScope = true): string {
  if (!inScope) {
    return 'color-mix(in srgb, #94a3b8 35%, transparent)'
  }
  const clamped = Math.min(100, Math.max(0, pct))
  return `color-mix(in srgb, #22c55e ${clamped}%, #94a3b8 ${100 - clamped}%)`
}

export function ForgePeriodHeatmap({
  years,
  unit,
  loading = false,
  className = '',
}: ForgePeriodHeatmapProps) {
  if (loading) {
    return (
      <div
        className={`ks-fe-period-heatmap ks-fe-period-heatmap--loading ${className}`.trim()}
        aria-busy="true"
        {...ksReactPrimitiveAttrs('ForgePeriodHeatmap')}
      >
        <span className="ks-fe-period-heatmap__loading-bar" />
      </div>
    )
  }

  if (!years.length) {
    return null
  }

  const unitLabel = unit === 'hours' ? 'hours' : unit === 'days' ? 'days' : 'periods'

  return (
    <div
      className={`ks-fe-period-heatmap ${className}`.trim()}
      role="img"
      aria-label={`Monthly ingest coverage by ${unitLabel}`}
      {...ksReactPrimitiveAttrs('ForgePeriodHeatmap')}
    >
      <div className="ks-fe-period-heatmap__track">
        {years.map((yearRow, yearIndex) => (
          <div key={yearRow.year} className="ks-fe-period-heatmap__year" data-year={yearRow.year}>
            <span className="ks-fe-period-heatmap__year-label" aria-hidden="true">
              {yearRow.year}
            </span>
            <div className="ks-fe-period-heatmap__months">
              {yearRow.months.map((monthRow) => {
                const pct = monthRow.coverage_pct ?? 0
                const inScope = monthRow.in_scope !== false
                const title = inScope
                  ? `${monthRow.key}: ${pct}% (${monthRow.unit_done ?? 0}/${monthRow.unit_total ?? 0} ${unitLabel})`
                  : `${monthRow.key}: out of harvest window`
                return (
                  <span
                    key={monthRow.key}
                    className={`ks-fe-period-heatmap__cell${inScope ? '' : ' ks-fe-period-heatmap__cell--out-scope'}`}
                    style={{ backgroundColor: cellColor(pct, inScope) }}
                    title={title}
                    aria-label={title}
                  >
                    <span className="ks-fe-period-heatmap__cell-month" aria-hidden="true">
                      {MONTH_LABELS[(monthRow.month - 1) % 12]}
                    </span>
                  </span>
                )
              })}
            </div>
            {yearIndex < years.length - 1 ? (
              <span className="ks-fe-period-heatmap__year-gap" aria-hidden="true" />
            ) : null}
          </div>
        ))}
      </div>
    </div>
  )
}
