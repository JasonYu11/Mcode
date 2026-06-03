# Create public GitHub repo and publish Mcode v1.0 release
param(
    [string]$RepoName = "Mcode参考",
    [string]$Version = (Get-Content (Join-Path (Split-Path $PSScriptRoot -Parent) "VERSION") -Raw).Trim(),
    [switch]$SkipPackage
)

$ErrorActionPreference = "Stop"
$Root = Split-Path $PSScriptRoot -Parent
$VersionTag = "v$Version"

$env:HTTP_PROXY = ""
$env:HTTPS_PROXY = ""
$env:ALL_PROXY = ""

function Require-Gh {
    if (-not (Get-Command gh -ErrorAction SilentlyContinue)) {
        throw "未找到 gh CLI。请先安装: winget install GitHub.cli"
    }
    gh auth status 2>&1 | Out-Null
    if ($LASTEXITCODE -ne 0) {
        throw @"
未登录 GitHub。网络无法浏览器登录时，请用 Personal Access Token：

  1. 在能访问 GitHub 的设备上创建 Token（Settings → Developer settings → Personal access tokens）
     权限至少勾选: repo
  2. 如有代理，先设置:
       gh config set http_proxy http://127.0.0.1:7890
       gh config set https_proxy http://127.0.0.1:7890
  3. 登录:
       `"YOUR_TOKEN`" | gh auth login --with-token

然后重新运行本脚本。
"@
    }
}

Require-Gh

$Owner = gh api user -q .login
Write-Host "GitHub 账号: $Owner"
Write-Host "目标仓库: $Owner/$RepoName ($VersionTag)"

if (-not $SkipPackage) {
    & (Join-Path $PSScriptRoot "package-release.ps1") -Version $Version
}

$WinZip = Join-Path $Root "releases\Mcode-$VersionTag-windows-x64.zip"
$MacZip = Join-Path $Root "releases\Mcode-$VersionTag-macos-buildkit.zip"
foreach ($asset in @($WinZip, $MacZip)) {
    if (-not (Test-Path $asset)) {
        throw "缺少发布包: $asset"
    }
}

Push-Location $Root
try {
    if (-not (Test-Path ".git")) {
        git init -b main
    }

    git add -A
    $status = git status --porcelain
    if ($status) {
        git commit -m "Mcode $VersionTag: Windows WebView2 desktop + macOS native app source"
    }

    $repoExists = gh repo view "$Owner/$RepoName" 2>$null
    if ($LASTEXITCODE -ne 0) {
        Write-Host "==> Creating public repository $Owner/$RepoName"
        gh repo create $RepoName --public --source=. --remote=origin --description "Mcode 参考实现：AI 编程助手（Windows 桌面版 + macOS 原生 App）"
    } else {
        Write-Host "==> Repository already exists, pushing..."
        git remote get-url origin 2>$null | Out-Null
        if ($LASTEXITCODE -ne 0) {
            git remote add origin "https://github.com/$Owner/$RepoName.git"
        }
        git push -u origin main
    }

    if (-not (git tag -l $VersionTag)) {
        git tag -a $VersionTag -m "Mcode $VersionTag"
    }
    git push origin $VersionTag

    Write-Host "==> Creating GitHub Release $VersionTag"
    $releaseBody = @"
## Mcode $VersionTag

本地优先的 AI 编程助手，支持 Windows 桌面版与 macOS 原生 App。

### 下载

| 平台 | 文件 | 说明 |
|------|------|------|
| Windows 10/11 | ``Mcode-$VersionTag-windows-x64.zip`` | 解压后运行 ``Mcode.exe``（需 WebView2 Runtime） |
| macOS | ``Mcode-$VersionTag-macos-buildkit.zip`` | 在 Mac 上解压后执行 ``macos/build_app.sh`` 构建 ``Mcode.app`` |

### 首次使用

1. 设置 DeepSeek API Key：``set DEEPSEEK_API_KEY=sk-...``（Windows）或 ``export DEEPSEEK_API_KEY=...``（macOS）
2. Windows：解压 zip，双击 ``Mcode.exe``
3. macOS：构建完成后 ``open dist/Mcode.app``

### 从源码运行

见仓库 [README.md](README.md)。
"@

    $existing = gh release view $VersionTag 2>$null
    if ($LASTEXITCODE -eq 0) {
        gh release upload $VersionTag $WinZip $MacZip --clobber
    } else {
        gh release create $VersionTag $WinZip $MacZip `
            --title "Mcode $VersionTag" `
            --notes $releaseBody
    }

    $url = gh repo view "$Owner/$RepoName" --json url -q .url
    $releaseUrl = gh release view $VersionTag --json url -q .url
    Write-Host ""
    Write-Host "完成!"
    Write-Host "  仓库: $url"
    Write-Host "  发布: $releaseUrl"
}
finally {
    Pop-Location
}
