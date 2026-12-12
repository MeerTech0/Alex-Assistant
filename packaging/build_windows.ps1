param(
    [switch]$SkipDependencyInstall,
    [string]$CertificatePath = "",
    [string]$CertificatePassword = ""
)
$ErrorActionPreference = "Stop"
$root = (Resolve-Path "$PSScriptRoot\..").Path
Set-Location $root

function Assert-LastExitCode($Message) {
    if ($LASTEXITCODE -ne 0) { throw "$Message (exit $LASTEXITCODE)" }
}

function Sign-IfConfigured([string]$FilePath) {
    if (-not $CertificatePath) { return }
    $signtool = Get-ChildItem "${env:ProgramFiles(x86)}\Windows Kits\10\bin" -Recurse -Filter signtool.exe |
        Where-Object { $_.FullName -match "\\x64\\" } | Sort-Object FullName -Descending | Select-Object -First 1
    if (-not $signtool) { throw "signtool.exe not found" }
    & $signtool.FullName sign /fd SHA256 /td SHA256 /tr "http://timestamp.digicert.com" `
        /f $CertificatePath /p $CertificatePassword $FilePath
    Assert-LastExitCode "Code signing failed"
    & $signtool.FullName verify /pa /v $FilePath
    Assert-LastExitCode "Signature verification failed"
}

if (-not $SkipDependencyInstall) {
    if (-not (Test-Path ".venv")) { py -3.12 -m venv .venv; Assert-LastExitCode "venv creation failed" }
    $python = "$root\.venv\Scripts\python.exe"
    & $python -m pip install --upgrade pip
    & $python -m pip install -r requirements-build.txt
    Assert-LastExitCode "Dependency installation failed"
} else {
    $python = (Get-Command python).Source
}

Write-Host "==> Unit tests"
& $python -m unittest discover -s tests -v
Assert-LastExitCode "Unit tests failed"
New-Item -ItemType Directory -Force -Path release | Out-Null

Write-Host "==> Source runtime smoke test"
& $python main.py --smoke-test --smoke-report release\source-smoke.json
Assert-LastExitCode "Source smoke test failed"

Write-Host "==> PyInstaller onedir bundle"
& $python -m PyInstaller --noconfirm --clean packaging\AlexAI.spec
Assert-LastExitCode "PyInstaller failed"
$bundleExe = "$root\dist\AlexAI\AlexAI.exe"
$bundleReport = '"{0}"' -f "$root\release\bundle-smoke.json"
$bundleProcess = Start-Process $bundleExe -ArgumentList @("--smoke-test", "--smoke-report", $bundleReport) -Wait -PassThru -WindowStyle Hidden
if ($bundleProcess.ExitCode -ne 0) { throw "Bundle smoke test failed" }
Sign-IfConfigured $bundleExe

$isccCandidates = @(
    "${env:ProgramFiles(x86)}\Inno Setup 6\ISCC.exe",
    "${env:ProgramFiles}\Inno Setup 6\ISCC.exe",
    "${env:LOCALAPPDATA}\Programs\Inno Setup 6\ISCC.exe"
)
$iscc = $isccCandidates | Where-Object { Test-Path $_ } | Select-Object -First 1
if (-not $iscc) { $iscc = (Get-Command ISCC.exe -ErrorAction Stop).Source }

Write-Host "==> Inno Setup installer"
& $iscc /Qp packaging\installer.iss
Assert-LastExitCode "Inno Setup compilation failed"
Sign-IfConfigured "$root\release\AlexAI-Setup.exe"

Write-Host "==> End-to-end installer verification"
& powershell.exe -NoProfile -ExecutionPolicy Bypass -File packaging\verify_installer.ps1
Assert-LastExitCode "Installer verification failed"
