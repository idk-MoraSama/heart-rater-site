import './Recommendations.css'

function Recommendations({ recommendations }) {
  const entries = Object.entries(recommendations ?? {})

  return (
    <section className="recommendations-section">
      <div className="section-heading">
        <div>
          <span className="section-kicker">Next best actions</span>
          <h2>Personalized recommendations</h2>
        </div>
        <span className="recommendations-count">
          {entries.length} {entries.length === 1 ? 'recommendation' : 'recommendations'}
        </span>
      </div>
      <div className="recommendations-list">
        {entries.map(([title, description], index) => (
          <article key={title}>
            <span className="rec-number">{String(index + 1).padStart(2, '0')}</span>
            <div>
              <h3>{title}</h3>
              <p>{description}</p>
            </div>
            <span className="rec-arrow">↗</span>
          </article>
        ))}
      </div>
    </section>
  )
}

export default Recommendations
