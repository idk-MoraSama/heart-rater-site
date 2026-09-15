import './Recommendations.css'

function Recommendations({ recommendations }) {
  return <section className="recommendations-section"><div className="section-heading"><div><span className="section-kicker">Next best actions</span><h2>Personalized recommendations</h2></div><span className="recommendations-count">{recommendations.length} signals</span></div><div className="recommendations-list">{recommendations.map(([number, title, body]) => <article key={number}><span className="rec-number">{number}</span><div><h3>{title}</h3><p>{body}</p></div><span className="rec-arrow">↗</span></article>)}</div></section>
}

export default Recommendations
