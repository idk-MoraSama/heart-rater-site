# HealthTwin Project Status

Last updated: 2026-09-13

This document is the handoff record for the HealthTwin React and FastAPI prototype.

## 1. Original Prototype

- The original `App.py` was a Streamlit prototype named HealthTwin.
- It collected medical history, lab results, body measurements, wearable data, and treatment selections.
- It calculated BMI, a rule-based risk score, treatment effects, five-year trends, and recommendations.
- It displayed a CSS/Three.js-style digital twin concept and an educational disclaimer.

## 2. React Frontend Migration

- Replaced the Streamlit presentation with a Vite React frontend.
- Kept components separate from `App.jsx`.
- Each major component has its own JSX and CSS file.
- Added the following frontend areas:
  - Header and HealthTwin branding
  - Left input sidebar
  - Center results dashboard
  - Measurement cards
  - Risk assessment panel
  - Digital twin visualization placeholder
  - Treatment simulator
  - Five-year trend chart
  - Personalized recommendations
  - Right-side chatbot panel

## 3. Layout and UI Work

- Added a three-column desktop layout:
  - Left: input fields
  - Center: results
  - Right: chatbot
- Fixed the chatbot width at approximately 320px on desktop.
- Made the center results area scroll independently.
- Made the input sidebar independently scrollable.
- Kept the chatbot panel fixed in the viewport on desktop.
- Added responsive stacking behavior for smaller screens.
- Styled all scrollbars to match the dark teal interface.

## 4. Confirm Data Workflow

- Split input state into draft values and confirmed values.
- Added a `Confirm data` button to the input sidebar.
- Results remain unchanged while inputs are being edited.
- Confirming data submits the complete profile and updates the displayed results.
- The chatbot receives the last confirmed profile rather than unsaved edits.

## 5. Frontend Calculation Removal

Removed health and treatment calculations from React, including:

- BMI calculation
- Risk score calculation
- Risk category calculation
- Treatment effect calculation
- Five-year trend calculation
- Recommendation selection logic
- Twin balance calculation

The frontend now renders a backend-shaped results object.

## 6. Formula-Based Backend Calculations

The backend now calculates results in `backend/main.py` using transparent Python formulas.

- BMI from height and weight
- Blood pressure display and status tone
- Glucose display and status tone
- Cholesterol contribution to the risk score
- Age contribution to the risk score
- BMI contribution to the risk score
- Blood pressure contribution to the risk score
- Glucose contribution to the risk score
- Smoking contribution to the risk score
- Family-history contribution to the risk score
- Exercise contribution to the risk score
- Bounded risk score from 0 to 100
- Low, moderate, and high risk labels
- Treatment scenario profile changes
- Simulated treatment risk score
- Five-year trend arrays
- Personalized recommendations and drivers
- Digital twin balance derived from the current risk score

The model is explicitly an educational prototype and is not a validated clinical calculator.

## 7. FastAPI Backend

Added:

- `backend/main.py`
- `backend/requirements.txt`

Current endpoints:

```text
GET  /api/health
POST /api/analyze
POST /api/chat
```

`POST /api/analyze`:

- Validates profile and treatment input with Pydantic.
- Returns fixed result values.
- Performs no health calculations yet.

The React `Confirm data` action sends data to this endpoint.

## 8. Gemini Chat Integration

- Added a backend-only Gemini proxy at `POST /api/chat`.
- The Gemini key is never sent to the browser.
- Chat requests include:
  - The confirmed user profile
  - Treatment selection
  - Current dashboard results
  - Recent conversation history
  - The user’s question
- Added detailed HealthTwin site context to the Gemini system prompt.
- Gemini can answer HealthTwin questions, general questions, and partially related questions.
- Medical safety instructions remain in the system prompt.
- Gemini responses are forwarded from all returned text parts.
- Generation capacity was increased to 1200 tokens.
- The backend now loads the project `.env` automatically with `python-dotenv`.

## 9. Chatbot UX

- Added Gemini loading state with `Ready` and `Thinking` status.
- Disabled the message input, send button, and quick prompts while Gemini responds.
- Added automatic scrolling to the newest message.
- Added Markdown rendering with `react-markdown`.
- Gemini output now supports:
  - Bold text
  - Headings
  - Lists
  - Code blocks
  - Inline code
  - Links
  - Multiline paragraphs
- Raw HTML is not enabled in Markdown rendering.

## 10. Environment and Security

- `.env` exists locally with:
  - `GEMINI_API_KEY`
  - `GEMINI_MODEL`
- `.env` is ignored by `.gitignore`.
- Secret values were not added to project files or printed during setup.
- The configured Gemini model was verified as `gemini-3.6-flash`.
- A live Gemini request returned HTTP 200 during verification.
- The workspace is not currently a Git repository.

## 11. Current Run Commands

Install frontend dependencies:

```powershell
npm.cmd install
```

Start the React frontend:

```powershell
npm.cmd run dev
```

Start the FastAPI backend with the configured Python environment:

```powershell
C:/Python314/python.exe -m uvicorn backend.main:app --host 127.0.0.1 --port 8000
```

Build the frontend:

```powershell
npm.cmd run build
```

Install backend dependencies if needed:

```powershell
C:/Python314/python.exe -m pip install -r backend/requirements.txt
```

## 12. Validation Completed

- React production build passes.
- FastAPI source compiles successfully.
- FastAPI diagnostics report no errors.
- Frontend diagnostics report no errors in the edited app and chatbot files.
- `/api/health` returned HTTP 200.
- `/api/analyze` accepted the full profile and treatment payload and returned fixed values.
- `/api/chat` returned a live Gemini response with the configured `.env`.
- Markdown rendering was verified in the browser with headings, bold text, and lists.
- Composer disabled state was verified during response generation.
- Default profile calculation returns risk score `8.0`.
- Elevated profile calculation returns BMI `31.1` and risk score `100`.
- Treated elevated profile returns simulated risk score `85.0`.
- Live `/api/analyze` endpoint returns calculated values and five recommendations for an elevated profile.
- `/api/analyze` asks Gemini for up to three structured, non-diagnostic possible-condition discussion prompts.
- Possible-condition output was verified with an elevated profile and returned structured names, percentages, reasons, and next steps.
- Gemini now also generates validated educational outputs for the treatment scenario, five-year trend, and personalized recommendations.
- Formula-based outputs remain the fallback if Gemini is unavailable or returns invalid structured data.

## 14. NHANES Data Pipeline

Added a reproducible cleaner at `data/prepare_nhanes.py` for NHANES 2007-2018 joined to the CDC
2019 public-use linked mortality files. It downloads official XPT and fixed-width source files into
ignored raw-data folders, retains only mortality-eligible adults, and writes one compact, complete-case
dataset whose predictors match the HealthTwin web inputs where NHANES has a compatible field.

The final dataset contains age, gender, glucose, cholesterol, height, weight, systolic and diastolic
pressure, exercise days, smoking status, derived BMI and pulse pressure, and the crucial `died`/survival
outcome plus examination follow-up months. The web app's generic family-history field is not fabricated,
because the downloaded NHANES modules do not provide a compatible generic measure.

Run it with:

```powershell
C:/Python314/python.exe -m pip install -r data/requirements.txt
C:/Python314/python.exe data/prepare_nhanes.py
```

The pipeline documentation is in `data/README.md`. Raw and generated data are excluded by `.gitignore`.

## 15. Ordered Remaining Work

The following is the planned order for continuing the project:

1. Run an epidemiological review of the cleaned NHANES cohort and decide the mortality modeling target.
2. Add backend tests for input validation, calculations, treatment scenarios, Gemini fallbacks, and response shape.
3. Train and validate a mortality-risk model with survey-aware splits and calibration; do not connect it to users yet.
4. Replace the CSS wireframe digital twin with a real 3D human or skeleton model.
5. Add model controls driven by confirmed backend/user data:
   - Height and overall scale
   - Weight and body proportions
   - Age-related appearance or posture
   - Gender presentation if supported by the selected model
6. Add a real heart-rate input or a backend-provided heart-rate value.
7. Add the rotating 3D model and red pulsing heart marker using Three.js.
8. Connect the 3D heart pulse frequency to the backend heart-rate value.
9. Improve Gemini context once the 3D model and expanded backend metadata exist.
10. Add production configuration, deployment setup, and secure environment management.
11. Add authentication, persistence, and database storage only if the project requires saved users or historical profiles.

## Current State

The project is a working React frontend connected to a FastAPI backend and Gemini chatbot. The backend now validates inputs and calculates the educational dashboard results with explicit formulas. The next direct implementation task is backend test coverage, followed by the 3D digital twin.
