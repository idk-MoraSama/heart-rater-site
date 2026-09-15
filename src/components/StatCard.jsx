import './StatCard.css'

function StatCard({ label, value, unit, note, tone, icon }) {
  return <article className="stat-card"><div className={`stat-icon ${tone}`}>{icon}</div><div><p>{label}</p><div className="stat-value">{value}<small>{unit}</small></div><span className={`stat-note ${tone}`}>{note}</span></div></article>
}

export default StatCard
