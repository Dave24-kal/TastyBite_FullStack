import { useState } from 'react'

// Drawn at roughly the size it's shown, so text isn't scaled up.
const WIDTH = 1040
const HEIGHT = 260
const MARGIN = { top: 24, right: 12, bottom: 28, left: 56 }
const GAP = 2 // surface gap between adjacent bars

// "Nice" upper bound and 4 gridline steps for the y axis.
function niceScale(max) {
  if (max <= 0) return { top: 4, ticks: [0, 1, 2, 3, 4] }
  const rough = max / 4
  const magnitude = 10 ** Math.floor(Math.log10(rough))
  const step = [1, 2, 2.5, 5, 10].map((m) => m * magnitude).find((s) => s >= rough)
  return { top: step * 4, ticks: [0, 1, 2, 3, 4].map((i) => i * step) }
}

// Bar with 4px rounded top corners, square at the baseline.
function barPath(x, y, width, height) {
  const r = Math.min(4, width / 2, height)
  return `M${x},${y + height} V${y + r} Q${x},${y} ${x + r},${y} H${x + width - r} Q${x + width},${y} ${x + width},${y + r} V${y + height} Z`
}

/**
 * Single-series vertical bar chart (one measure, one color, no legend).
 * data: [{ key, label, value }]. Hover or focus a bar for its exact value;
 * the highest bar is labeled directly.
 */
function BarChart({ data, formatValue, formatTick = formatValue, ariaLabel, emptyText = 'Nothing to show for this period.' }) {
  const [active, setActive] = useState(null)

  // All zeros: say so instead of drawing empty axes with a made-up scale.
  if (!data.some((d) => d.value > 0)) {
    return <p className="bar-chart-empty">{emptyText}</p>
  }


  const max = Math.max(0, ...data.map((d) => d.value))
  const { top, ticks } = niceScale(max)
  const plotWidth = WIDTH - MARGIN.left - MARGIN.right
  const plotHeight = HEIGHT - MARGIN.top - MARGIN.bottom
  const slot = plotWidth / Math.max(1, data.length)
  const barWidth = Math.max(1, slot - GAP)
  const y = (value) => MARGIN.top + plotHeight - (value / top) * plotHeight
  const peakIndex = max > 0 ? data.findIndex((d) => d.value === max) : -1
  // Label about 6 dates along the axis, whatever the period length.
  const labelEvery = Math.max(1, Math.ceil(data.length / 6))

  const activeItem = active != null ? data[active] : null
  const tooltipLeft = active != null ? ((MARGIN.left + slot * active + slot / 2) / WIDTH) * 100 : 0

  return (
    <div className="bar-chart" onMouseLeave={() => setActive(null)}>
      <svg viewBox={`0 0 ${WIDTH} ${HEIGHT}`} role="img" aria-label={ariaLabel}>
        {ticks.map((tick) => (
          <g key={tick}>
            <line
              x1={MARGIN.left}
              x2={WIDTH - MARGIN.right}
              y1={y(tick)}
              y2={y(tick)}
              className={tick === 0 ? 'bar-chart-baseline' : 'bar-chart-grid'}
            />
            <text x={MARGIN.left - 8} y={y(tick)} className="bar-chart-tick" textAnchor="end" dominantBaseline="middle">
              {formatTick(tick)}
            </text>
          </g>
        ))}

        {data.map((d, index) => {
          const x = MARGIN.left + slot * index + GAP / 2
          const barTop = y(d.value)
          const height = MARGIN.top + plotHeight - barTop
          return (
            <g key={d.key}>
              {height > 0 && (
                <path
                  d={barPath(x, barTop, barWidth, height)}
                  className={`bar-chart-bar${active === index ? ' is-active' : ''}`}
                />
              )}

              {index === peakIndex && (
                <text x={x + barWidth / 2} y={barTop - 6} textAnchor="middle" className="bar-chart-value">
                  {formatValue(d.value)}
                </text>
              )}

              {index % labelEvery === 0 && (
                <text x={x + barWidth / 2} y={HEIGHT - 8} textAnchor="middle" className="bar-chart-tick">
                  {d.label}
                </text>
              )}

              {/* Hit target: the whole column, bigger than the bar. */}
              <rect
                x={MARGIN.left + slot * index}
                y={MARGIN.top}
                width={slot}
                height={plotHeight}
                fill="transparent"
                tabIndex={0}
                aria-label={`${d.label}: ${formatValue(d.value)}`}
                onMouseEnter={() => setActive(index)}
                onFocus={() => setActive(index)}
                onBlur={() => setActive(null)}
              />
            </g>
          )
        })}
      </svg>

      {activeItem && (
        <div className="bar-chart-tooltip" style={{ left: `${tooltipLeft}%` }}>
          <span>{activeItem.label}</span>
          <strong>{formatValue(activeItem.value)}</strong>
        </div>
      )}
    </div>
  )
}

export default BarChart
