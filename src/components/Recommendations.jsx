import './Recommendations.css'

function Recommendations({ recommendations }) {
  const categoryLabels = {
    blood_glucose: 'Blood glucose',
    blood_pressure: 'Blood pressure',
    cholesterol: 'Cholesterol',
    general: 'General',
    physical_activity: 'Physical activity',
    routine_care: 'Routine care',
    smoking: 'Smoking',
    weight: 'Weight',
  }

  return <section className="recommendations-section"><div className="section-heading"><div><span className="section-kicker">Next best actions</span><h2>Personalized recommendations</h2></div><span className="recommendations-count">{recommendations.length} signals</span></div><div className="recommendations-list">{recommendations.map(([number, title, body, category]) => <article key={number}><span className="rec-number">{number}</span><div>{category && <span className="recommendation-category">{categoryLabels[category] ?? 'General'}</span>}<h3>{title}</h3><p>{body}</p></div><span className="rec-arrow">↗</span></article>)}</div></section>
}

export default Recommendations
