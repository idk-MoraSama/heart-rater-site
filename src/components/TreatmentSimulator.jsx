import './TreatmentSimulator.css'

const medications = ['None', 'Metformin', 'Statin', 'Antihypertensive']
const therapies = ['None', 'Structured Exercise Therapy', 'Dietary / Nutrition Therapy', 'Smoking Cessation Program']

function TreatmentSimulator({ treatment, onChange, prediction }) {
  return <section className="treatment-section"><div className="section-heading"><div><span className="section-kicker">Virtual testing ground</span><h2>Try a treatment scenario</h2></div><span className="experiment-mark">✧</span></div><p className="section-description">Explore how an intervention might change the twin's projected risk before making a real-world decision.</p><div className="treatment-controls"><label><span>Medication</span><select value={treatment.medication} onChange={(event) => onChange({ ...treatment, medication: event.target.value })}>{medications.map((item) => <option key={item}>{item}</option>)}</select></label><label><span>Therapy program</span><select value={treatment.therapy} onChange={(event) => onChange({ ...treatment, therapy: event.target.value })}>{therapies.map((item) => <option key={item}>{item}</option>)}</select></label><div className={`prediction ${prediction.changeTone}`}><span>Predicted change</span><strong>{prediction.changeLabel} <small>points</small></strong></div></div><div className="prediction-message"><span className="message-icon">{prediction.messageIcon}</span><span>{prediction.message}</span><b>{prediction.simulatedRisk}/100</b></div></section>
}

export default TreatmentSimulator
