<#
.SYNOPSIS
    Package the built Windows x64 Release bundle into a single-click Inno Setup installer.
    Optionally Authenticode-signs the app binaries and final installer when -Sign is passed.

.EXAMPLE
    pwsh -File tools\build-windows-installer.ps1
    pwsh -File tools\build-windows-installer.ps1 -Sign
#>
param(
    [switch]$Sign
)

$ErrorActionPreference = 'Stop'
Set-StrictMode -Version Latest

$Root = Split-Path -Parent $PSScriptRoot
$Pubspec = Get-Content (Join-Path $Root "app\pubspec.yaml") -Raw
if ($Pubspec -notmatch '(?m)^version:\s*([^\s+]+)\+(\d+)') {
    throw "Could not parse version from app\pubspec.yaml"
}
$BuildName = $Matches[1]
$BuildNum  = $Matches[2]

$BundleDir = Join-Path $Root "app\build\windows\x64\runner\Release"
$Exe = Join-Path $BundleDir "StreetGraph.exe"
$Dll = Join-Path $BundleDir "ss_ffi.dll"
if (-not (Test-Path $Exe) -or -not (Test-Path $Dll)) {
    throw "Release bundle missing ($Exe or $Dll). Run tools\build-windows.ps1 first."
}

$IconFile = Join-Path $Root "app\windows\runner\resources\app_icon.ico"
$IssFile  = Join-Path $Root "tools\windows-installer.iss"
$OutDir   = Join-Path $Root "app\build\windows"

# Locate desktop x64 Microsoft.VC143.CRT redistributable DLLs (prefer non-onecore desktop CRT)
$CrtRoots = @(
    "C:\Program Files\Microsoft Visual Studio",
    "C:\Program Files (x86)\Microsoft Visual Studio"
) | Where-Object { Test-Path $_ }
$CrtCandidates = @()
foreach ($CRoot in $CrtRoots) {
    $CrtCandidates += Get-ChildItem $CRoot -Recurse -Filter "vcruntime140.dll" -ErrorAction SilentlyContinue |
        Where-Object { $_.FullName -match '\\x64\\Microsoft\.VC\d+\.CRT\\' }
}
$CrtFile = $CrtCandidates | Where-Object { $_.FullName -notmatch '\\onecore\\' } | Sort-Object FullName -Descending | Select-Object -First 1
if (-not $CrtFile) { $CrtFile = $CrtCandidates | Sort-Object FullName -Descending | Select-Object -First 1 }
$CrtDir = if ($CrtFile) { $CrtFile.DirectoryName } else { "" }

# Locate Inno Setup compiler (ISCC.exe)
$Iscc = @(
    "$env:LOCALAPPDATA\Programs\Inno Setup 6\ISCC.exe",
    "$env:LOCALAPPDATA\Programs\Inno Setup 7\ISCC.exe",
    "C:\Program Files (x86)\Inno Setup 6\ISCC.exe",
    "C:\Program Files\Inno Setup 6\ISCC.exe",
    "C:\Program Files\Inno Setup 7\ISCC.exe"
) | Where-Object { Test-Path $_ } | Select-Object -First 1
if (-not $Iscc) {
    $Cmd = Get-Command ISCC.exe -ErrorAction SilentlyContinue
    if ($Cmd) { $Iscc = $Cmd.Source }
}
if (-not $Iscc) {
    throw "Inno Setup compiler (ISCC.exe) not found."
}

if ($Sign) {
    $BinariesToSign = @($Exe, $Dll) + @(Get-ChildItem $BundleDir -Filter "*_plugin.dll" | Select-Object -ExpandProperty FullName)
    & (Join-Path $Root "tools\sign-windows.ps1") -Files $BinariesToSign
}

Write-Host "== Building StreetGraph Windows x64 1-click installer ($BuildName+$BuildNum)"
$IsccArgs = @(
    "/DMyAppVersion=$BuildName",
    "/DMyAppBuild=$BuildNum",
    "/DSourceDir=$BundleDir",
    "/DIconFile=$IconFile",
    "/DOutputDir=$OutDir"
)
if ($CrtDir) {
    Write-Host "   CRT dir: $CrtDir"
    $IsccArgs += "/DCrtDir=$CrtDir"
} else {
    Write-Host "   CRT dir: (not bundled; relying on Windows system VC++ runtime)"
}
$IsccArgs += $IssFile
& $Iscc @IsccArgs
if ($LASTEXITCODE -ne 0) { throw "ISCC failed with exit code $LASTEXITCODE" }

$SetupExe = Join-Path $OutDir "StreetGraph-Setup-$BuildName-$BuildNum-x64.exe"
if (-not (Test-Path $SetupExe)) { throw "Expected installer not found at $SetupExe" }

if ($Sign) {
    & (Join-Path $Root "tools\sign-windows.ps1") -Files @($SetupExe)
}

$StableExe = Join-Path $OutDir "StreetGraph-Setup.exe"
Copy-Item -Path $SetupExe -Destination $StableExe -Force

$Hash = (Get-FileHash -Path $SetupExe -Algorithm SHA256).Hash.ToLowerInvariant()
Set-Content -Path "$SetupExe.sha256" -Value "$Hash  $(Split-Path -Leaf $SetupExe)" -NoNewline
$Size = (Get-Item $SetupExe).Length
Write-Host "   installer: $SetupExe"
Write-Host "   alias    : $StableExe"
Write-Host "   size     : $Size bytes"
Write-Host "   sha256   : $Hash"