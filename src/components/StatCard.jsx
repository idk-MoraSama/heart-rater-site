import './StatCard.css'
import CohortPosition from './CohortPosition.jsx'

function StatCard({ label, value, unit, note, tone, icon, positions = [] }) {
  return <article className="stat-card"><div className={`stat-icon ${tone}`}>{icon}</div><div className="stat-card-content"><p>{label}</p><div className="stat-value">{value}<small>{unit}</small></div><span className={`stat-note ${tone}`}>{note}</span>{positions.map((comparison) => <CohortPosition key={comparison.key} comparison={comparison} />)}</div></article>
}

export default StatCard
