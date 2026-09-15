import './TwinVisualization.css'

function TwinVisualization({ heartRate, balance, signalQuality, updatedAt }) {
  return <article className="twin-panel"><div className="twin-header"><div><span className="section-kicker">Biometric visualization</span><h2>Digital twin</h2></div><span className="live-label"><i /> Live model</span></div><div className="twin-stage"><div className="scan-ring ring-one" /><div className="scan-ring ring-two" /><div className="body-wire"><div className="body-head" /><div className="body-neck" /><div className="body-torso" /><div className="body-arm left" /><div className="body-arm right" /><div className="body-leg left" /><div className="body-leg right" /><span className="body-pulse" /></div><span className="callout callout-heart">heart rate <b>{heartRate} bpm</b></span><span className="callout callout-balance">system balance <b>{balance}%</b></span><span className="axis axis-x">X</span><span className="axis axis-y">Y</span></div><div className="twin-meta"><span><i className="meta-dot green" /> Signal quality <b>{signalQuality}</b></span><span>Model updated <b>{updatedAt}</b></span></div></article>
}

export default TwinVisualization
