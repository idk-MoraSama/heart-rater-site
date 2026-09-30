# HealthTwin

## Run locally

Open two PowerShell terminals in this folder.

**Backend**

```powershell
.\.venv\Scripts\python.exe -m pip install -r .\backend\requirements.txt
.\.venv\Scripts\python.exe -m uvicorn backend.main:app --reload --host 127.0.0.1 --port 8000
```

**Frontend**

```powershell
npm.cmd install
npm.cmd run dev
```

Open the URL printed by Vite (normally `http://localhost:5173`).

To check the backend directly, open `http://127.0.0.1:8000/docs` or `http://127.0.0.1:8000/api/health`.

Chat and the optional AI-enhanced analysis need `GEMINI_API_KEY` in the root `.env` file. The normal rule-based analysis works without it.
