# Build Mcode Windows desktop app (PyInstaller + WebView2)
$ErrorActionPreference = "Stop"

$WindowsDir = Split-Path -Parent $MyInvocation.MyCommand.Path
$Root = Split-Path -Parent (Split-Path -Parent $WindowsDir)
$Frontend = Join-Path $Root "mcode-ui\frontend"
$Staging = Join-Path $WindowsDir "staging"
$Dist = Join-Path $Root "mcode-ui\dist\Mcode"

$env:HTTP_PROXY = ""
$env:HTTPS_PROXY = ""
$env:ALL_PROXY = ""
$env:npm_config_cache = Join-Path $Root ".npm-cache"

Write-Host "==> Installing Python build dependencies"
python -m pip install -r (Join-Path $Root "requirements.txt")
python -m pip install -r (Join-Path $WindowsDir "requirements-build.txt")

Write-Host "==> Building frontend"
Push-Location $Frontend
if (-not (Test-Path "node_modules")) {
    npm install --registry https://registry.npmjs.org
}
npm run build
Pop-Location

Write-Host "==> Preparing bundle staging"
if (Test-Path $Staging) {
    Remove-Item $Staging -Recurse -Force
}
New-Item -ItemType Directory -Path $Staging | Out-Null

function Copy-Tree($Source, $Dest) {
    robocopy $Source $Dest /MIR /NFL /NDL /NJH /NJS /NC /NS /NP | Out-Null
    if ($LASTEXITCODE -ge 8) {
        throw "Failed to copy $Source -> $Dest (robocopy exit $LASTEXITCODE)"
    }
}

Copy-Tree (Join-Path $Root "mcode-ui\backend") (Join-Path $Staging "backend")
Copy-Tree (Join-Path $Frontend "dist") (Join-Path $Staging "frontend-dist")
Copy-Tree (Join-Path $Root "mini_agent_lab") (Join-Path $Staging "mini_agent_lab")
Copy-Tree (Join-Path $Root "scripts") (Join-Path $Staging "scripts")

Write-Host "==> Running PyInstaller"
$env:PYWEBVIEW_GUI = "edgechromium"
Push-Location $WindowsDir
if (Test-Path (Join-Path $Root "mcode-ui\dist")) {
    Remove-Item (Join-Path $Root "mcode-ui\dist\build") -Recurse -Force -ErrorAction SilentlyContinue
}
python -m PyInstaller --noconfirm --clean --distpath (Join-Path $Root "mcode-ui\dist") --workpath (Join-Path $Root "mcode-ui\dist\build") mcode.spec
Pop-Location

$ExePath = Join-Path $Dist "Mcode.exe"
if (-not (Test-Path $ExePath)) {
    throw "Build failed: $ExePath not found"
}

Write-Host ""
Write-Host "Build complete:"
Write-Host "  $ExePath"
Write-Host ""
Write-Host "Run the desktop app:"
Write-Host "  & `"$ExePath`""
