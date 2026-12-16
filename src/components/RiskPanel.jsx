import './RiskPanel.css'
import CohortPosition from './CohortPosition.jsx'

function RiskPanel({ score, label, tone, meterWidth, confidence, explanation, comparison }) {
  return <article className="risk-panel"><div className="panel-top"><div><span className="section-kicker">Current twin state</span><h2>Risk assessment</h2></div><span className={`risk-badge ${tone}`}>{label}</span></div><div className="risk-score"><strong>{score}</strong><span>/ 100</span></div><div className="risk-meter"><span style={{ width: meterWidth }} /></div><div className="meter-labels"><span>Low</span><span>Moderate</span><span>High</span></div><p className="risk-explanation">{explanation}</p><CohortPosition comparison={comparison} /><div className="assessment-foot"><span>Model confidence</span><b>{confidence}</b></div></article>
}

export default RiskPanel
