import './CohortComparisons.css'

function formatValue(value, unit) {
  const digits = unit === 'mg/dL' || unit === 'mmHg' ? 0 : 1
  return `${Number(value).toFixed(digits)} ${unit}`
}

function ComparisonCard({ comparison }) {
  const difference = comparison.difference
  const differenceLabel = difference === 0
    ? 'At the cohort average'
    : `${formatValue(Math.abs(difference), comparison.unit)} ${difference > 0 ? 'above' : 'below'} average`

  return (
    <article className="comparison-card">
      <div className="comparison-card-heading">
        <div>
          <h3>{comparison.label}</h3>
          <span>{comparison.sampleSize.toLocaleString()} reference records</span>
        </div>
        <strong>{differenceLabel}</strong>
      </div>
      <p className="comparison-values">
        You: <b>{formatValue(comparison.userValue, comparison.unit)}</b>
        <span>Average: {formatValue(comparison.average, comparison.unit)}</span>
      </p>
      {comparison.chartImage ? (
        <img
          className="comparison-chart-image"
          src={comparison.chartImage}
          alt={`${comparison.label} distribution generated with Matplotlib. Your value and the cohort average are marked.`}
        />
      ) : (
        <div className="comparison-chart-placeholder">Confirm your data to generate this chart.</div>
      )}
    </article>
  )
}

function CohortComparisons({ comparisons }) {
  if (!comparisons) {
    return (
      <section className="cohort-section" aria-label="Age-group comparison">
        <div className="cohort-heading">
          <div>
            <span className="section-kicker">Reference cohort</span>
            <h2>How your measurements compare</h2>
          </div>
        </div>
        <p className="cohort-placeholder">Confirm your data to compare it with people in the reference age group.</p>
      </section>
    )
  }

  return (
    <section className="cohort-section" aria-label="Age-group comparison">
      <div className="cohort-heading">
        <div>
          <span className="section-kicker">Reference cohort · {comparisons.ageLabel}</span>
          <h2>How your measurements compare</h2>
        </div>
        <div className="cohort-legend"><span className="user-key">You</span><span className="average-key">Cohort average</span></div>
      </div>
      <p className="cohort-disclaimer">
        Each chart shows the distribution of values in the reference group. Your value and the group average are marked for comparison, not diagnosis.
        {comparisons.ageNote && <> {comparisons.ageNote}</>}
      </p>
      <div className="comparison-grid">
        {comparisons.metrics.map((comparison) => <ComparisonCard key={comparison.key} comparison={comparison} />)}
      </div>
    </section>
  )
}

export default CohortComparisons
