param(
    [Parameter(Mandatory = $true)]
    [string]$RepoUrl,
    [string]$Tag = "v1.1.0"
)

$ErrorActionPreference = "Stop"

if (-not (Get-Command git -ErrorAction SilentlyContinue)) {
    throw "Chua cai Git. Chay: winget install --id Git.Git -e"
}

if (-not (Test-Path ".git")) {
    git init -b main
}

git add .
$hasCommit = $false
try {
    git rev-parse --verify HEAD | Out-Null
    $hasCommit = $true
} catch {
    $hasCommit = $false
}

if ($hasCommit) {
    git commit -m "Update AEC MCP 1-Click Installer $Tag" 2>$null
    if ($LASTEXITCODE -ne 0) {
        Write-Host "Khong co thay doi moi de commit." -ForegroundColor Yellow
    }
} else {
    git commit -m "AEC MCP 1-Click Installer $Tag"
}

$remotes = git remote
if ($remotes -contains "origin") {
    git remote set-url origin $RepoUrl
} else {
    git remote add origin $RepoUrl
}

git push -u origin main
git tag -f $Tag
git push -f origin $Tag

Write-Host ""
Write-Host "Da day ma nguon va tag $Tag len GitHub." -ForegroundColor Green
Write-Host "Mo tab Actions hoac Releases tren repo de tai AEC-MCP-1Click-Installer.exe sau 3-5 phut." -ForegroundColor Cyan
