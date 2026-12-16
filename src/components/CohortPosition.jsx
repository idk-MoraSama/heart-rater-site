import './CohortPosition.css'

function formatValue(value, unit) {
  const digits = unit === 'mg/dL' || unit === 'mmHg' ? 0 : 1
  return `${Number(value).toFixed(digits)} ${unit}`
}

function CohortPosition({ comparison }) {
  if (!comparison) return null

  const ageRange = comparison.ageLabel.replace(/^Ages\s*/, '')
  const sampleSize = new Intl.NumberFormat(undefined, {
    notation: 'compact',
    maximumFractionDigits: 1,
  }).format(comparison.sampleSize)
  const range = comparison.cohortMaximum - comparison.cohortMinimum
  const padding = Math.max(Math.abs(comparison.cohortMinimum) * 0.05, 0.5)
  const minimum = range > 0 ? comparison.cohortMinimum : comparison.cohortMinimum - padding
  const maximum = range > 0 ? comparison.cohortMaximum : comparison.cohortMaximum + padding
  const position = Math.min(100, Math.max(0, ((comparison.userValue - minimum) / (maximum - minimum)) * 100))
  const averagePosition = Math.min(100, Math.max(0, ((comparison.average - minimum) / (maximum - minimum)) * 100))
  const outsideRange = comparison.userValue < comparison.cohortMinimum
    ? 'Below reference range'
    : comparison.userValue > comparison.cohortMaximum
      ? 'Above reference range'
      : ''

  return (
    <div
      className="cohort-position"
      role="img"
      aria-label={`Your ${comparison.label} is ${formatValue(comparison.userValue, comparison.unit)}. The ${comparison.ageLabel} reference average is ${formatValue(comparison.average, comparison.unit)} across ${comparison.sampleSize.toLocaleString()} people.`}
    >
      <div className="cohort-position-caption">
        <span><b>{comparison.label}</b> · {ageRange} · n={sampleSize}</span>
        {outsideRange && <b>{outsideRange}</b>}
      </div>
      <div className="cohort-position-values">
        <span>You {formatValue(comparison.userValue, comparison.unit)}</span>
        <span>Average {formatValue(comparison.average, comparison.unit)}</span>
      </div>
      <div className="cohort-position-track">
        <span className="cohort-position-average" style={{ left: `${averagePosition}%` }} />
        <span className="cohort-position-marker" style={{ left: `${position}%` }} />
      </div>
      <div className="cohort-position-range">
        <span>{formatValue(comparison.cohortMinimum, comparison.unit)}</span>
        <span>{formatValue(comparison.cohortMaximum, comparison.unit)}</span>
      </div>
    </div>
  )
}

export default CohortPosition
