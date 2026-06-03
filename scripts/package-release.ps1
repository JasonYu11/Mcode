# Package Mcode v1.0 release artifacts for GitHub Release
param(
    [string]$Version = (Get-Content (Join-Path (Split-Path $PSScriptRoot -Parent) "VERSION") -Raw).Trim()
)

$ErrorActionPreference = "Stop"
$Root = Split-Path $PSScriptRoot -Parent
$ReleaseDir = Join-Path $Root "releases"
$VersionTag = "v$Version"

Write-Host "==> Packaging Mcode $VersionTag"

if (-not (Test-Path $ReleaseDir)) {
    New-Item -ItemType Directory -Path $ReleaseDir | Out-Null
}

Get-ChildItem $ReleaseDir -Filter "Mcode-$VersionTag-*" | Remove-Item -Force

# Windows desktop app (ready to run)
$WinSrc = Join-Path $Root "mcode-ui\dist\Mcode"
$WinZip = Join-Path $ReleaseDir "Mcode-$VersionTag-windows-x64.zip"
if (-not (Test-Path (Join-Path $WinSrc "Mcode.exe"))) {
    Write-Host "Windows build not found. Running build_app.ps1 ..."
    & (Join-Path $Root "mcode-ui\windows\build_app.ps1")
}
if (-not (Test-Path (Join-Path $WinSrc "Mcode.exe"))) {
    throw "Missing Windows build: $WinSrc\Mcode.exe"
}
Write-Host "Creating $WinZip"
if (Test-Path $WinZip) { Remove-Item $WinZip -Force }
$WinStage = Join-Path $ReleaseDir "_win_stage"
if (Test-Path $WinStage) { Remove-Item $WinStage -Recurse -Force }
New-Item -ItemType Directory -Path $WinStage | Out-Null
robocopy $WinSrc $WinStage /MIR /NFL /NDL /NJH /NJS /NC /NS /NP | Out-Null
if ($LASTEXITCODE -ge 8) { throw "Failed to stage Windows build from $WinSrc" }
Compress-Archive -Path $WinStage -DestinationPath $WinZip -CompressionLevel Optimal
Remove-Item $WinStage -Recurse -Force

# macOS build kit (build on Mac with Xcode CLI tools)
$MacKit = Join-Path $ReleaseDir "Mcode-$VersionTag-macos-buildkit"
$MacZip = Join-Path $ReleaseDir "Mcode-$VersionTag-macos-buildkit.zip"
if (Test-Path $MacKit) { Remove-Item $MacKit -Recurse -Force }
New-Item -ItemType Directory -Path $MacKit | Out-Null
Copy-Item -Recurse (Join-Path $Root "mcode-ui\macos") (Join-Path $MacKit "macos")
Copy-Item -Recurse (Join-Path $Root "mcode-ui\backend") (Join-Path $MacKit "backend")
Copy-Item -Recurse (Join-Path $Root "mcode-ui\frontend") (Join-Path $MacKit "frontend")
Copy-Item -Recurse (Join-Path $Root "mini_agent_lab") (Join-Path $MacKit "mini_agent_lab")
Copy-Item -Recurse (Join-Path $Root "scripts") (Join-Path $MacKit "scripts")
Copy-Item (Join-Path $Root "requirements.txt") (Join-Path $MacKit "requirements.txt")
Copy-Item (Join-Path $Root "mcode-config.example.json") (Join-Path $MacKit "mcode-config.example.json")
Copy-Item (Join-Path $Root "mcode-policy.example.json") (Join-Path $MacKit "mcode-policy.example.json")
$buildDoc = @'
# Mcode macOS Build Kit {0}

在 macOS 上构建原生 App：

  cd macos
  bash build_app.sh
  open ../dist/Mcode.app

前提：Node.js 22+、Python 3.12+、Xcode Command Line Tools
'@ -f $VersionTag
Set-Content -Path (Join-Path $MacKit "BUILD-MACOS.md") -Value $buildDoc -Encoding UTF8
Write-Host "Creating $MacZip"
if (Test-Path $MacZip) { Remove-Item $MacZip -Force }
Compress-Archive -Path $MacKit -DestinationPath $MacZip -CompressionLevel Optimal
Remove-Item $MacKit -Recurse -Force

Write-Host ""
Write-Host "Release artifacts:"
Get-ChildItem $ReleaseDir -Filter "Mcode-$VersionTag-*" | ForEach-Object {
    $sizeMb = [math]::Round($_.Length / 1MB, 1)
    Write-Host ("  {0} ({1} MB)" -f $_.Name, $sizeMb)
}
