import './RiskTrend.css'

function RiskTrend({ noIntervention, withTreatment }) {
  const years = ['Now', '+1y', '+2y', '+3y', '+4y', '+5y']
  const toPoints = (values) => values.map((value, index) => `${index * 20},${100 - value}`).join(' ')
  return <section className="trend-section"><div className="trend-heading"><div><span className="section-kicker">Forward projection</span><h2>Five-year risk trend</h2></div><div className="chart-legend"><span><i className="red" /> No intervention</span><span><i className="green" /> With plan</span></div></div><div className="chart-wrap"><div className="y-axis"><span>100</span><span>50</span><span>0</span></div><div className="chart"><div className="grid-line one" /><div className="grid-line two" /><div className="grid-line three" /><svg viewBox="0 0 100 100" preserveAspectRatio="none"><polyline points={toPoints(noIntervention)} fill="none" stroke="#f26668" strokeWidth="1.4" vectorEffect="non-scaling-stroke" /><polyline points={toPoints(withTreatment)} fill="none" stroke="#5de1b2" strokeWidth="1.4" vectorEffect="non-scaling-stroke" />{noIntervention.map((value, index) => <circle key={`red-${index}`} cx={index * 20} cy={100 - value} r="1.8" fill="#f26668" vectorEffect="non-scaling-stroke" />)}{withTreatment.map((value, index) => <circle key={`green-${index}`} cx={index * 20} cy={100 - value} r="1.8" fill="#5de1b2" vectorEffect="non-scaling-stroke" />)}</svg><div className="x-axis">{years.map((year) => <span key={year}>{year === 'Now' ? year : `Now ${year}`}</span>)}</div></div></div></section>
}

export default RiskTrend
