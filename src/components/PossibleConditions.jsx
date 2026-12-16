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
        <span className="section-kicker">AI-assisted review</span>
        <h2>Possible conditions to discuss</h2>
      </div>
      <span className="conditions-count">{conditions.length} flagged</span>
    </div>
    <p className="conditions-disclaimer">These AI-generated discussion topics are educational, not diagnoses or predictions. They do not mean that you have these conditions.</p>
    {conditions.length ? <div className="conditions-list">
      {conditions.map((condition) => <article className="condition-card" key={condition.name}>
        <div className="condition-card-top">
          <h3>{condition.name}</h3>
          <span className="condition-category">{categoryLabels[condition.category] ?? 'Discussion topic'}</span>
        </div>
        <p>{condition.reason}</p>
        <small>Discuss with a clinician: {condition.next_step}</small></article>)}
      </div> : <div className="conditions-empty">No possible conditions were returned for this profile. Confirm your data again after reviewing any new measurements.</div>}
    </section>
}

export default PossibleConditions