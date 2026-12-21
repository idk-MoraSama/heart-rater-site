import './DataSidebar.css'

const fields = [
  { key: 'age', label: 'Age', type: 'range', min: 18, max: 90, suffix: 'years' },
  { key: 'gender', label: 'Gender', type: 'select', options: ['Female', 'Male', 'Other'] },
  { key: 'glucose', label: 'Fasting glucose', type: 'range', min: 60, max: 300, suffix: 'mg/dL' },
  { key: 'cholesterol', label: 'Cholesterol', type: 'range', min: 100, max: 350, suffix: 'mg/dL' },
  { key: 'height', label: 'Height', type: 'number', suffix: 'cm' },
  { key: 'weight', label: 'Weight', type: 'number', suffix: 'kg' },
  { key: 'systolic', label: 'Systolic pressure', type: 'range', min: 80, max: 200, suffix: 'mmHg' },
  { key: 'diastolic', label: 'Diastolic pressure', type: 'range', min: 50, max: 130, suffix: 'mmHg' },
  { key: 'exerciseDays', label: 'Exercise frequency', type: 'range', min: 0, max: 7, suffix: 'days / week' },
  { key: 'smoker', label: 'Smoking status', type: 'select', options: ['Non-smoker', 'Smoker'] },
]

function Field({ field, value, onChange }) {
  if (field.type === 'select') return <label className="field"><span>{field.label}</span><select value={value} onChange={(event) => onChange(field.key, event.target.value)}>{field.options.map((option) => <option key={option}>{option}</option>)}</select></label>
  return <label className="field"><span>{field.label}<b>{value} <small>{field.suffix}</small></b></span><input type={field.type} min={field.min} max={field.max} value={value} onChange={(event) => onChange(field.key, Number(event.target.value))} /></label>
}

function DataSidebar({ profile, onChange, onConfirm, requestState, requestError }) {
  const buttonLabel = requestState === 'submitting' ? 'Calculating...' : 'Confirm data'
  const statusLabel = requestState === 'connection-error' ? 'Backend unavailable' : requestState === 'validation-error' ? 'Some submitted data needs attention' : requestState === 'error' ? 'Analysis request failed' : requestState === 'submitting' ? 'Waiting for response' : 'Ready to refresh model'
  return <aside className="data-sidebar">
    <div className="sidebar-heading">
      <span className="section-kicker">Data inputs</span>
      <h2>Feed the twin</h2>
      <p>Adjust the signals, then confirm to calculate local results.</p>
      </div>
      <section className="input-group">
        <h3>
          <span>01</span> 
          Personal details
        </h3>
        {fields.slice(0, 2).map((field) => <Field key={field.key} field={field} value={profile[field.key]} onChange={onChange} />)}
      </section>
      <section className="input-group">
        <h3>
          <span>02</span> 
          Blood test results
        </h3>
        {fields.slice(2, 4).map((field) => <Field key={field.key} field={field} value={profile[field.key]} onChange={onChange} />)}
      </section>
      <section className="input-group">
        <h3>
          <span>03</span> 
          Body measurements
        </h3>
        {fields.slice(4, 8).map((field) => <Field key={field.key} field={field} value={profile[field.key]} onChange={onChange} />)}
      </section>
      <section className="input-group">
        <h3>
          <span>04</span>
          Lifestyle
        </h3>
        {fields.slice(8).map((field) => <Field key={field.key} field={field} value={profile[field.key]} onChange={onChange} />)}
      </section>
      <button className="confirm-data-button" disabled={requestState === 'submitting'} type="button" onClick={onConfirm}>
        <span>✓</span> 
        {buttonLabel}
      </button>
      {requestError && <p className="request-error" role="alert">{requestError}</p>}
      <div className={`sidebar-status${requestError ? ' has-error' : ''}`}>
        <span className="status-check">
          {requestError ? '!' : '✓'}
        </span>
        <span>
          <b>
            {requestError ? 'Analysis failed' : 'Data stream active'}
          </b>
          <small>
            {statusLabel}
          </small>
        </span>
      </div>
    </aside>
}

export default DataSidebar
