import { useState } from 'react'
import Header from './components/Header.jsx'
import DataSidebar from './components/DataSidebar.jsx'
import ChatSidebar from './components/ChatSidebar.jsx'
import StatCard from './components/StatCard.jsx'
import RiskPanel from './components/RiskPanel.jsx'
import TwinVisualization from './components/TwinVisualization.jsx'
import TreatmentSimulator from './components/TreatmentSimulator.jsx'
import RiskTrend from './components/RiskTrend.jsx'
import Recommendations from './components/Recommendations.jsx'
import PossibleConditions from './components/PossibleConditions.jsx'

const initialProfile = {
  age: 35,
  gender: 'Female',
  familyHistory: 'No',
  glucose: 90,
  cholesterol: 180,
  height: 170,
  weight: 70,
  systolic: 120,
  diastolic: 80,
  exerciseDays: 3,
  smoker: 'Non-smoker',
}

const initialResults = {
  measurements: {
    bmi: { value: '24.2', unit: 'BMI', note: 'Within healthy range', tone: 'green', icon: '◒' },
    bloodPressure: { value: '120/80', unit: 'mmHg', note: 'Optimal range', tone: 'green', icon: '⌁' },
    glucose: { value: '90', unit: 'mg/dL', note: 'Healthy baseline', tone: 'green', icon: '◈' },
  },
  risk: {
    score: 8,
    label: 'Low risk',
    tone: 'low',
    meterWidth: '8%',
    confidence: '94%',
    explanation: 'Your digital twin currently shows a low risk profile based on the signals you have shared.',
  },
  twin: { heartRate: 72, balance: 92, signalQuality: 'Excellent', updatedAt: '09:42:18' },
  treatment: { simulatedRisk: 8, changeLabel: '± 0.0', changeTone: '', messageIcon: '→', message: 'Choose an intervention to see its projected effect.' },
  trend: { noIntervention: [8, 10, 12, 14, 16, 18], withTreatment: [8, 8, 8, 8, 8, 8] },
  recommendations: [['02', 'Move a little more', 'Adding one active day this week is a simple place to start.']],
  possibleConditions: [],
}

function App() {
  const [draftProfile, setDraftProfile] = useState(initialProfile)
  const [confirmedProfile, setConfirmedProfile] = useState(initialProfile)
  const [treatment, setTreatment] = useState({ medication: 'None', therapy: 'None' })
  const [results, setResults] = useState(initialResults)
  const [requestState, setRequestState] = useState('ready')

  function updateDraftProfile(key, value) {
    setDraftProfile((current) => ({ ...current, [key]: value }))
  }

  async function confirmProfile() {
    setRequestState('submitting')
    try {
      const response = await fetch('http://localhost:8000/api/analyze', {
        body: JSON.stringify({ profile: draftProfile, treatment }),
        headers: { 'Content-Type': 'application/json' },
        method: 'POST',
      })
      if (!response.ok) throw new Error('The analysis request failed.')
      setResults(await response.json())
      setConfirmedProfile({ ...draftProfile })
      setRequestState('ready')
    } catch {
      setRequestState('error')
    }
  }

  return (
    <div className="app-shell">
      <Header />
      <div className="app-layout">
        <DataSidebar profile={draftProfile} onChange={updateDraftProfile} onConfirm={confirmProfile} requestState={requestState} />
        <main className="main-content">
          <section className="page-intro">
            <div>
              <p className="eyebrow">Patient overview <span>•</span> Live twin model</p>
              <h1>Your health, <em>modeled.</em></h1>
              <p className="intro-copy">A continuously updated picture of your health signals, built to make decisions feel more visible.</p>
            </div>
            <div className="sync-pill"><span className="sync-dot" /> Twin synced 2 min ago</div>
          </section>

          <section className="stats-grid" aria-label="Current measurements">
            {Object.values(results.measurements).map((measurement) => <StatCard key={measurement.unit} {...measurement} />)}
          </section>

          <div className="dashboard-grid">
            <RiskPanel {...results.risk} />
            <TwinVisualization {...results.twin} />
          </div>

          <PossibleConditions conditions={results.possibleConditions} />
          <TreatmentSimulator treatment={treatment} onChange={setTreatment} prediction={results.treatment} />
          <RiskTrend {...results.trend} />
          <Recommendations recommendations={results.recommendations} />

          <footer className="app-footer">HealthTwin is an educational prototype, not a validated clinical tool or medical advice.</footer>
        </main>
        <ChatSidebar profile={confirmedProfile} treatment={treatment} results={results} />
      </div>
    </div>
  )
}

export default App
