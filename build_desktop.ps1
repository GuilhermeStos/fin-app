$ErrorActionPreference = "Stop"

$pythonExecutable = if (Test-Path ".\.venv\Scripts\python.exe") {
  ".\.venv\Scripts\python.exe"
} else {
  "python"
}

$iconPath = (Resolve-Path ".\public\icon.svg").Path

& $pythonExecutable -m PyInstaller `
  --noconfirm `
  --clean `
  --windowed `
  --name Fluxo602020 `
  --distpath desktop_dist `
  --workpath desktop_build `
  --specpath desktop_build `
  --add-data "${iconPath};public" `
  fluxo_desktop/main.py
