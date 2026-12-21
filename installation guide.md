# HealthTwin Installation and Run Guide

This guide walks through downloading HealthTwin from GitHub, installing its frontend and backend, starting the app, and fixing common setup problems. These instructions are for Windows 10/11 and PowerShell.

## What you are setting up

HealthTwin runs as two local programs:

- **Frontend:** React and Vite, normally available at `http://localhost:5173`.
- **Backend:** FastAPI and a local machine-learning model, available at `http://127.0.0.1:8000`.

Both programs must be running at the same time for the dashboard to analyze a profile. Normal app use does not require an API key, database, or download of the research dataset.

## 1. Install the required software

Install these before downloading the project:

1. **Git for Windows** — needed to clone the repository and get updates: <https://git-scm.com/download/win>
2. **Python 3.13 (64-bit)** — the saved model uses scikit-learn 1.8.0, which is pinned in the backend requirements: <https://www.python.org/downloads/windows/>
   - In the Python installer, enable the Python launcher if the option is shown.
   - You do not need to install Python 3.14 for this project; use Python 3.13 for the backend environment.
3. **Node.js LTS (64-bit)** — includes npm, which installs and runs the frontend: <https://nodejs.org/>

After installing, close and reopen PowerShell. Check that the programs are available:

```powershell
git --version
py -3.13 --version
node --version
npm.cmd --version
```

Each command should print a version. The Python command should report Python 3.13.x. If any command is not recognized, see [Common problems and fixes](#common-problems-and-fixes).

## 2. Download the project from GitHub

### Recommended: clone with Git

Open PowerShell and choose a folder where you want the project saved. For example:

```powershell
Set-Location "$HOME\Documents"
git clone https://github.com/idk-MoraSama/heart-rater-site.git
Set-Location .\heart-rater-site
```

Confirm that you are in the project root. These files should be present:

```powershell
Test-Path .\package.json
Test-Path .\backend\requirements.txt
Test-Path .\model\death_risk_model_sklearn.joblib
```

All three commands should print `True`.

### Alternative: download a ZIP from GitHub

1. Open <https://github.com/idk-MoraSama/heart-rater-site>.
2. Select **Code**, then **Download ZIP**.
3. In File Explorer, right-click the ZIP and choose **Extract All**.
4. Open PowerShell in the extracted project folder. Depending on the extraction location, it may be named `heart-rater-site-main` rather than `heart-rater-site`.
5. Check that `package.json`, `backend\requirements.txt`, and `model\death_risk_model_sklearn.joblib` are inside the current folder. If not, move into the inner project folder with `Set-Location`.

The ZIP method is fine for a one-time download, but it does not include Git history and cannot use `git pull` to update the project.

## 3. Install and start the backend

Open a PowerShell terminal in the project root—the folder containing `package.json`—and run:

```powershell
py -3.13 -m venv .venv313
.\.venv313\Scripts\python.exe -m pip install --upgrade pip
.\.venv313\Scripts\python.exe -m pip install -r .\backend\requirements.txt
```

The first command creates a private Python environment for this project. The next commands install the backend packages into that environment; they do not install them globally.

Start the backend from the **same project root**:

```powershell
.\.venv313\Scripts\python.exe -m uvicorn backend.main:app --reload --host 127.0.0.1 --port 8000
```

Leave this terminal open while using the app. You should see Uvicorn report that it is running on `http://127.0.0.1:8000`.

Check the backend in a browser:

- Health check: <http://127.0.0.1:8000/api/health> — should show `{"status":"ok"}`.
- API documentation: <http://127.0.0.1:8000/docs>.

## 4. Install and start the frontend

Open a **second** PowerShell terminal in the same project root. Install the exact frontend dependencies recorded in the lock file:

```powershell
npm.cmd ci
```

Start the development server:

```powershell
npm.cmd run dev
```

Leave this terminal open too. Open the URL Vite prints—normally <http://localhost:5173>—in your browser.

> In PowerShell, use `npm.cmd` rather than `npm` if script execution is restricted. This avoids changing PowerShell's execution policy.

## 5. Try the app

1. Confirm both terminals are still running and neither shows an error.
2. Open the Vite URL in your browser.
3. Enter profile values in the dashboard and select **Confirm data**.
4. The frontend sends the profile to the backend running on your own computer.

The app is an educational prototype, not a medical device or validated clinical tool. Do not use its score to diagnose a condition, make treatment decisions, or change medication.

## 6. Stop the app

When finished, select each terminal and press **Ctrl+C**. Stop both the frontend and backend.

To run it again later, open two terminals in the project root:

- Backend terminal: run the Uvicorn command from step 3.
- Frontend terminal: run `npm.cmd run dev`.

The virtual environment and frontend packages normally remain installed, so you do not need to repeat the install commands unless dependencies change or you intentionally remove those folders.

## 7. Updating a Git clone

Stop both running servers first. In PowerShell, go to the repository folder and pull the latest version:

```powershell
Set-Location "$HOME\Documents\heart-rater-site"
git pull
npm.cmd ci
.\.venv313\Scripts\python.exe -m pip install -r .\backend\requirements.txt
```

If you cloned the repository into another location, use that location instead. If `git pull` says there are local changes, do not discard them blindly; review them or ask the person who made them before updating.

## 8. What `.gitignore` does

The repository's `.gitignore` intentionally excludes local or generated files such as:

- `.env` files, where private local settings could be stored.
- Python virtual environments (`.venv*`) and Python bytecode/cache files.
- `node_modules` and the Vite production build folder `dist`.
- Downloaded research source data in `data\raw`, generated research data in `data\processed`, and the default generated analysis file `data\generated_nhanes_analysis_qwen3_4b.jsonl`.

These ignored folders are not expected to arrive through Git, and you should not need them to start the dashboard. The required runtime files are tracked in the repository, including `model\death_risk_model_sklearn.joblib`, `data\nhanes_reference_scores.csv`, and `data\recommendation lib.csv`. Do not add virtual environments, dependency folders, secrets, or raw/generated research data to a commit.

If Git reports a file as ignored, you can check which rule applies with:

```powershell
git check-ignore -v .\.venv313
git check-ignore -v .\node_modules
```

An ignored file can still exist on your computer; ignore rules only prevent Git from adding it to a commit by default.

## Common problems and fixes

### `git`, `py`, `node`, or `npm.cmd` is not recognized

- Check that the relevant program is installed.
- Close and reopen PowerShell after installation so it reloads the updated PATH.
- Check Python specifically with `py -0p`. If Python 3.13 is not listed, install Python 3.13 and enable its launcher.
- Check Node.js and npm with `node --version` and `npm.cmd --version`.

### `py -3.13` says no matching Python installation was found

The Python launcher is installed, but Python 3.13 is missing or not registered. Install Python 3.13 (64-bit), reopen PowerShell, and retry:

```powershell
py -3.13 --version
```

Do not silently substitute another Python version; the backend pins scikit-learn 1.8.0 to match the saved model.

### `npm` is blocked by a PowerShell execution-policy error

PowerShell may try to run `npm.ps1`, which can be blocked by local policy. Use the Windows command shim instead:

```powershell
npm.cmd ci
npm.cmd run dev
```

You do not need to lower the machine's execution policy for this project.

### `npm.cmd ci` reports a network or download error

- Confirm the computer is online and retry.
- If you are on a school or company network, its proxy or firewall may block npm downloads; ask the network administrator whether access to the npm registry is allowed.
- Run the command from the project root, where both `package.json` and `package-lock.json` are present.
- If the lock file and package manifest were edited locally and no longer match, review those changes before using `npm.cmd install`; do not overwrite project dependency files just to hide the error.

### `pip` reports that a package could not be installed

- Confirm you ran the command from the project root and used the project's Python:

  ```powershell
  .\.venv313\Scripts\python.exe --version
  ```

- It should report Python 3.13.x. If the virtual environment was created using another Python version, remove only the project-local `.venv313` folder in File Explorer, then recreate it with `py -3.13 -m venv .venv313` and repeat the install commands.
- Check your internet connection. If pip cannot download packages behind a school/company network, ask the network administrator about the Python package index.
- Read the first package-specific error in the pip output. Do not try to solve a network or compiler error by randomly upgrading pinned packages.

### `No module named uvicorn`, `fastapi`, or another backend package

The packages were either not installed or were installed into a different Python environment. From the project root, run:

```powershell
.\.venv313\Scripts\python.exe -m pip install -r .\backend\requirements.txt
```

Then start Uvicorn using the same `.venv313\Scripts\python.exe` path.

### Backend says it cannot find the model, reference data, or recommendation library

1. Make sure the files exist:

   ```powershell
   Test-Path .\model\death_risk_model_sklearn.joblib
   Test-Path .\data\nhanes_reference_scores.csv
   Test-Path '.\data\recommendation lib.csv'
   ```

2. Each command should print `True`. If one prints `False`, you may be in the wrong folder or have an incomplete download; return to step 2 and verify the project root or download the repository again.
3. Start Uvicorn from the project root, not from inside `backend`.

You do not need to generate the research dataset to fix a missing tracked runtime file.

### The browser opens, but profile analysis fails

- Make sure the backend terminal is still running.
- Visit <http://127.0.0.1:8000/api/health>. If it does not return `{"status":"ok"}`, resolve the backend terminal error first.
- Keep the Vite frontend on its normal URL, `http://localhost:5173` or `http://127.0.0.1:5173`; those are the local origins allowed by the backend.
- Check that you started the backend from the project root and that its startup log has no missing-file or dependency error.

### Port 5173 or 8000 is already in use

Stop the other project or process using that port with **Ctrl+C** in its terminal, then retry. The frontend and backend use different ports and both must remain available.

### A command says a file or folder does not exist

Check the current directory:

```powershell
Get-Location
Test-Path .\package.json
```

If `package.json` is missing, use `Set-Location` to move to the project root and retry the command. Do not run project commands from a parent folder or from inside `backend`.

### I deleted `node_modules`, `.venv313`, or `dist` and now the app will not start

Those are local dependency/build folders and are intentionally excluded from Git. Recreate them by following steps 3 and 4. You do not need to restore them from GitHub.

## Optional: build the frontend and run backend tests

From the project root, build the frontend to confirm it can produce a production bundle:

```powershell
npm.cmd run build
```

Run the backend's automated tests:

```powershell
.\.venv313\Scripts\python.exe -m unittest discover -s backend -p "test_*.py"
```

The production build is written to the ignored `dist` folder. Test or build output is not required for normal local development.
