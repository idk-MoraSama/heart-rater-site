import './PossibleConditions.css'

function PossibleConditions({ conditions = [] }) {
  return <section className="conditions-section">
    <div className="section-heading">
      <div>
        <span className="section-kicker">AI-assisted review</span>
        <h2>Possible conditions to discuss</h2>
      </div>
      <span className="conditions-count">{conditions.length} flagged</span>
    </div>
    <p className="conditions-disclaimer">These are non-diagnostic model relevance estimates based on the available inputs. 
      They do not mean that you have these conditions.</p>
    {conditions.length ? <div className="conditions-list">
      {conditions.map((condition) => <article className="condition-card" key={condition.name}>
        <div className="condition-card-top">
          <h3>{condition.name}</h3>
          <strong>{condition.percentage}%</strong>
        </div>
        <div className="condition-meter">
          <span style={{ width: `${condition.percentage}%` }} />
        </div>
        <p>{condition.reason}</p>
        <small>Discuss with a clinician: {condition.next_step}</small></article>)}
      </div> : <div className="conditions-empty">No possible conditions were returned for this profile. Confirm your data again after reviewing any new measurements.</div>}
    </section>
}

export default PossibleConditions