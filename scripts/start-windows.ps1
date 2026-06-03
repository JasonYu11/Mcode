# Start Mcode Web UI on Windows (backend + frontend dev server)
$ErrorActionPreference = "Stop"
$Root = Split-Path -Parent $PSScriptRoot
Set-Location $Root

$env:HTTP_PROXY = ""
$env:HTTPS_PROXY = ""
$env:ALL_PROXY = ""

if (-not $env:DEEPSEEK_API_KEY) {
    Write-Warning "DEEPSEEK_API_KEY is not set. Set it before chatting with the agent."
}

Write-Host "Installing Python dependencies..."
python -m pip install -r requirements.txt

$frontend = Join-Path $Root "mcode-ui\frontend"
if (-not (Test-Path (Join-Path $frontend "node_modules"))) {
    Write-Host "Installing frontend dependencies..."
    Set-Location $frontend
    npm install
    Set-Location $Root
}

Write-Host "Starting backend on http://127.0.0.1:8008 ..."
Start-Process -FilePath "python" -ArgumentList "-m", "uvicorn", "app:app", "--host", "127.0.0.1", "--port", "8008" -WorkingDirectory (Join-Path $Root "mcode-ui\backend") -WindowStyle Minimized

Start-Sleep -Seconds 2

Write-Host "Starting frontend on http://127.0.0.1:5173 ..."
Set-Location $frontend
npm run dev
