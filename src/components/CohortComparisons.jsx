import {
  Bar,
  BarChart,
  CartesianGrid,
  ReferenceLine,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts'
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
        <strong>
          {differenceLabel}
        </strong>
      </div>
      <p className="comparison-values">
        You: <b>{formatValue(comparison.userValue, comparison.unit)}</b>
        <span>Average: {formatValue(comparison.average, comparison.unit)}</span>
      </p>
      <div className="comparison-chart" role="img" aria-label={`${comparison.label} distribution, with your value and the cohort average marked`}>
        <ResponsiveContainer width="100%" height={190}>
          <BarChart data={comparison.bins} margin={{ top: 20, right: 12, bottom: 4, left: -18 }}>
            <CartesianGrid stroke="#1b414d" strokeDasharray="3 3" vertical={false} />
            <XAxis
              dataKey="value"
              type="number"
              domain={[comparison.minimum, comparison.maximum]}
              tick={{ fill: '#7798a1', fontSize: 10 }}
              tickFormatter={(value) => Number(value).toFixed(comparison.unit === 'mg/dL' || comparison.unit === 'mmHg' ? 0 : 1)}
              axisLine={{ stroke: '#285563' }}
              tickLine={false}
            />
            <YAxis
              allowDecimals={false}
              tick={{ fill: '#7798a1', fontSize: 10 }}
              axisLine={false}
              tickLine={false}
            />
            <Tooltip
              labelFormatter={(value) => formatValue(value, comparison.unit)}
              formatter={(value) => [value, 'Reference records']}
              contentStyle={{ background: '#0b2738', border: '1px solid #285563', borderRadius: 6, color: '#dce9ee', fontSize: 11 }}
            />
            <Bar dataKey="count" fill="#3f8f83" radius={[3, 3, 0, 0]} maxBarSize={24} />
            <ReferenceLine
              x={comparison.average}
              stroke="#f3b759"
              strokeDasharray="4 3"
              label={{ value: 'Average', position: 'insideTop', fill: '#f3b759', fontSize: 9 }}
            />
            <ReferenceLine
              x={comparison.userValue}
              stroke="#5de1b2"
              strokeWidth={2}
              label={{ value: 'You', position: 'insideTop', fill: '#5de1b2', fontSize: 9 }}
            />
          </BarChart>
        </ResponsiveContainer>
      </div>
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
        Model scores are outputs of the local model on reference records, not validated medical probabilities.
        {comparisons.ageNote && <> {comparisons.ageNote}</>}
      </p>
      <div className="comparison-grid">
        {comparisons.metrics.map((comparison) => <ComparisonCard key={comparison.key} comparison={comparison} />)}
      </div>
    </section>
  )
}

export default CohortComparisons
