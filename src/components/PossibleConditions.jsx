import './PossibleConditions.css'

function PossibleConditions({ conditions = [] }) {
  const categoryLabels = {
    dyslipidemia: 'Cholesterol topic',
    dysglycemia: 'Blood sugar topic',
    hypertension: 'Blood pressure topic',
    obesity: 'Weight topic',
  }

  return <section className="conditions-section">
    <div className="section-heading">
      <div>
        <span className="section-kicker">Additional review</span>
        <h2>Possible conditions to discuss</h2>
      </div>
      <span className="conditions-count">{conditions.length} flagged</span>
    </div>
    <p className="conditions-disclaimer">This section is currently empty. The local model does not generate condition suggestions.</p>
    {conditions.length ? <div className="conditions-list">
      {conditions.map((condition) => <article className="condition-card" key={condition.name}>
        <div className="condition-card-top">
          <h3>{condition.name}</h3>
          <span className="condition-category">{categoryLabels[condition.category] ?? 'Discussion topic'}</span>
        </div>
        <p>{condition.reason}</p>
        <small>Discuss with a clinician: {condition.next_step}</small></article>)}
      </div> : <div className="conditions-empty">No condition suggestions are available.</div>}
    </section>
}

export default PossibleConditions