import { lazy, Suspense, useState } from 'react'
import Header from './components/Header.jsx'
import DataSidebar from './components/DataSidebar.jsx'
import ChatSidebar from './components/ChatSidebar.jsx'
import StatCard from './components/StatCard.jsx'
import RiskPanel from './components/RiskPanel.jsx'
import TwinVisualization from './components/TwinVisualization.jsx'
import Recommendations from './components/Recommendations.jsx'
import PossibleConditions from './components/PossibleConditions.jsx'
import { getApiErrorMessage } from './apiErrors.js'

const CohortComparisons = lazy(() => import('./components/CohortComparisons.jsx'))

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

const initialTreatment = {
  medication: 'None',
  therapy: 'None',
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
  const [results, setResults] = useState(initialResults)
  const [requestState, setRequestState] = useState('ready')
  const [requestError, setRequestError] = useState('')
  const comparisons = results.comparisons?.metrics ?? []
  const findComparison = (key) => comparisons.find((comparison) => comparison.key === key)

  function updateDraftProfile(key, value) {
    setDraftProfile((current) => ({ ...current, [key]: value }))
  }

  async function confirmProfile() {
    setRequestState('submitting')
    setRequestError('')
    try {
      const response = await fetch('http://localhost:8000/api/analyze', {
        body: JSON.stringify({ profile: draftProfile, treatment: initialTreatment }),
        headers: { 'Content-Type': 'application/json' },
        method: 'POST',
      })
      if (!response.ok) {
        setRequestError(await getApiErrorMessage(response, 'Analysis request failed'))
        setRequestState(response.status === 422 ? 'validation-error' : 'error')
        return
      }
      setResults(await response.json())
      setConfirmedProfile({ ...draftProfile })
      setRequestState('ready')
    } catch (error) {
      setRequestError(error instanceof Error ? error.message : 'Unable to connect to the analysis service.')
      setRequestState('connection-error')
    }
  }

  return (
    <div className="app-shell">
      <Header />
      <div className="app-layout">
        <DataSidebar profile={draftProfile} onChange={updateDraftProfile} onConfirm={confirmProfile} requestState={requestState} requestError={requestError} />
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
            {Object.entries(results.measurements).map(([key, measurement]) => {
              const positions = key === 'bloodPressure'
                ? [findComparison('systolic'), findComparison('diastolic')].filter(Boolean)
                : [findComparison(key)].filter(Boolean)
              return <StatCard key={measurement.unit} {...measurement} positions={positions} />
            })}
          </section>

          <div className="dashboard-grid">
            <RiskPanel {...results.risk} comparison={findComparison('model_score')} />
            <TwinVisualization {...results.twin} />
          </div>

          <Suspense fallback={<p className="cohort-placeholder">Loading comparison charts...</p>}>
            <CohortComparisons comparisons={results.comparisons} />
          </Suspense>
          <PossibleConditions conditions={results.possibleConditions} />
          <Recommendations recommendations={results.recommendations} />

          <footer className="app-footer">HealthTwin is an educational prototype, not a validated clinical tool or medical advice.</footer>
        </main>
        <ChatSidebar profile={confirmedProfile} results={results} treatment={initialTreatment} />
      </div>
    </div>
  )
}

export default App
