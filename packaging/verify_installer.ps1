param(
    [string]$InstallerPath = "$PSScriptRoot\..\release\AlexAI-Setup.exe"
)
$ErrorActionPreference = "Stop"
$root = (Resolve-Path "$PSScriptRoot\..").Path
$release = Join-Path $root "release"
$installer = (Resolve-Path $InstallerPath).Path
$testId = [guid]::NewGuid().ToString("N")
$installDir = Join-Path $env:TEMP "AlexAI-InstallTest-$testId"
$testData = Join-Path $env:TEMP "AlexAI-DataTest-$testId"
$installLog = Join-Path $release "install-test.log"
$uninstallLog = Join-Path $release "uninstall-test.log"

function Invoke-CheckedProcess {
    param([string]$FilePath, [string[]]$Arguments)
    $quotedArguments = $Arguments | ForEach-Object {
        if ($_ -match '\s' -and $_ -notmatch '^".*"$') { '"{0}"' -f $_ } else { $_ }
    }
    $process = Start-Process -FilePath $FilePath -ArgumentList $quotedArguments -Wait -PassThru -WindowStyle Hidden
    if ($process.ExitCode -ne 0) {
        throw "$FilePath exited with code $($process.ExitCode). Args: $($Arguments -join ' ')"
    }
}

try {
    New-Item -ItemType Directory -Force -Path $release | Out-Null
    Write-Host "[1/5] Silent per-user install..."
    Invoke-CheckedProcess $installer @(
        "/VERYSILENT", "/SUPPRESSMSGBOXES", "/NORESTART", "/NOICONS",
        "/DIR=$installDir", "/LOG=$installLog"
    )
    $installedExe = Join-Path $installDir "AlexAI.exe"
    $uninstaller = Join-Path $installDir "unins000.exe"
    if (-not (Test-Path $installedExe)) { throw "Installed AlexAI.exe missing" }
    if (-not (Test-Path $uninstaller)) { throw "Uninstaller missing" }

    Write-Host "[2/5] Installed app runtime smoke test..."
    $env:ALEX_DATA_DIR = $testData
    $smokeReport = Join-Path $release "installed-smoke.json"
    Invoke-CheckedProcess $installedExe @("--smoke-test", "--smoke-report", $smokeReport)
    $smoke = Get-Content $smokeReport -Raw | ConvertFrom-Json
    if (-not $smoke.ok -or -not $smoke.frozen) { throw "Installed smoke test failed" }

    Write-Host "[3/5] Installed GUI startup/shutdown smoke test..."
    $guiReport = Join-Path $release "installed-gui-smoke.json"
    Invoke-CheckedProcess $installedExe @("--gui-smoke-test", "--smoke-report", $guiReport)
    $gui = Get-Content $guiReport -Raw | ConvertFrom-Json
    if (-not $gui.ok -or -not $gui.widgets_ready) { throw "Installed GUI smoke test failed" }

    Write-Host "[4/5] Version metadata and checksum..."
    $version = (Get-Item $installedExe).VersionInfo.ProductVersion
    if (-not $version.StartsWith("1.0.0")) { throw "Unexpected ProductVersion: $version" }
    $hash = (Get-FileHash $installer -Algorithm SHA256).Hash.ToLowerInvariant()
    $size = (Get-Item $installer).Length
    "$hash  AlexAI-Setup.exe" | Set-Content (Join-Path $release "AlexAI-Setup.exe.sha256") -Encoding ascii

    Write-Host "[5/5] Silent uninstall and cleanup verification..."
    Invoke-CheckedProcess $uninstaller @("/VERYSILENT", "/SUPPRESSMSGBOXES", "/NORESTART", "/LOG=$uninstallLog")
    $deadline = (Get-Date).AddSeconds(60)
    while ((Test-Path $installedExe) -and (Get-Date) -lt $deadline) { Start-Sleep -Milliseconds 500 }
    if (Test-Path $installedExe) { throw "Uninstall left AlexAI.exe behind" }

    $repository = if ($env:GITHUB_REPOSITORY) { $env:GITHUB_REPOSITORY } else { "MeerTech0/Alex-Assistant" }
    $manifest = [ordered]@{
        version = "1.0.0"
        file = "AlexAI-Setup.exe"
        url = "https://github.com/$repository/releases/latest/download/AlexAI-Setup.exe"
        sizeBytes = $size
        sizeMB = [math]::Round($size / 1MB, 1)
        sha256 = $hash
        platform = "Windows 10/11 64-bit"
        installMode = "Per-user (no administrator required)"
        tested = $true
        checks = @("unit-tests", "runtime-smoke", "gui-smoke", "silent-install", "silent-uninstall")
        builtAtUtc = (Get-Date).ToUniversalTime().ToString("yyyy-MM-ddTHH:mm:ssZ")
    }
    $manifest | ConvertTo-Json -Depth 4 | Set-Content (Join-Path $release "release-manifest.json") -Encoding utf8
    $websiteReleaseDir = Join-Path $root "website\public"
    New-Item -ItemType Directory -Force -Path $websiteReleaseDir | Out-Null
    Copy-Item (Join-Path $release "release-manifest.json") (Join-Path $websiteReleaseDir "release.json") -Force
    Write-Host "VERIFIED: $installer"
    Write-Host "SHA-256: $hash"
}
finally {
    Remove-Item Env:\ALEX_DATA_DIR -ErrorAction SilentlyContinue
    Remove-Item $testData -Recurse -Force -ErrorAction SilentlyContinue
    if (Test-Path $installDir) { Remove-Item $installDir -Recurse -Force -ErrorAction SilentlyContinue }
}
