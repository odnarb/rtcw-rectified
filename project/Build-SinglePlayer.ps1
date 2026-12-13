[CmdletBinding()]
param(
    [string]$SourcePath = (Join-Path (Split-Path -Parent $PSScriptRoot) 'iortcw-master\SP'),
    [string]$ToolchainPath = (Join-Path $PSScriptRoot 'tools\w64devkit'),
    [string]$LogPath = (Join-Path $PSScriptRoot 'build-logs\single-player-build.log'),
    [ValidateRange(1, 64)][int]$Jobs = 8
)

$ErrorActionPreference = 'Stop'
$SourcePath = (Resolve-Path -LiteralPath $SourcePath).Path
$toolBin = Join-Path (Resolve-Path -LiteralPath $ToolchainPath).Path 'bin'
$makeExe = Join-Path $toolBin 'make.exe'
$shellExe = (Join-Path $toolBin 'sh.exe').Replace('\', '/')
if (-not (Test-Path -LiteralPath (Join-Path $SourcePath 'Makefile'))) { throw 'SP Makefile is missing.' }
if (-not (Test-Path -LiteralPath $makeExe)) { throw 'Portable compiler is missing. See project/README.md.' }
$LogPath = [IO.Path]::GetFullPath($LogPath)
New-Item -ItemType Directory -Force -Path (Split-Path -Parent $LogPath) | Out-Null

$originalPath = $env:PATH
$originalShell = $env:SHELL
$originalMakeShell = $env:MAKESHELL
try {
    $env:PATH = $toolBin + ';' + $originalPath
    $env:SHELL = $shellExe
    $env:MAKESHELL = $shellExe
    $buildArgs = @(
        '-C', $SourcePath, "-j$Jobs", 'PLATFORM=mingw32', 'ARCH=x86_64',
        'COMPILE_PLATFORM=mingw32', 'COMPILE_ARCH=x86_64',
        'CC=gcc', 'CXX=g++', 'WINDRES=windres', 'TOOLS_CC=gcc', "SHELL=$shellExe",
        'BUILD_CLIENT=1', 'BUILD_GAME_SO=1', 'BUILD_BASEGAME=1',
        'BUILD_RENDERER_REND2=1', 'BUILD_SERVER=0', 'BUILD_GAME_QVM=0'
    )
    & $makeExe @buildArgs > $LogPath 2>&1
    $buildExit = $LASTEXITCODE
    Get-Content -LiteralPath $LogPath -Tail 25
    if ($buildExit -ne 0) { throw "Build failed (exit $buildExit). See $LogPath" }
    $releasePath = Join-Path $SourcePath 'build\release-mingw32-x86_64'
    foreach ($file in @('ioWolfSP.x64.exe', 'renderer_sp_opengl1_x64.dll', 'renderer_sp_rend2_x64.dll', 'SDL264.dll', 'OpenAL64.dll', 'main\cgame_sp_x64.dll', 'main\qagame_sp_x64.dll', 'main\ui_sp_x64.dll')) {
        if (-not (Test-Path -LiteralPath (Join-Path $releasePath $file) -PathType Leaf)) { throw "Expected build output missing: $file" }
    }
    Write-Output "Build succeeded: $releasePath"
    Write-Output "Full log: $LogPath"
} finally {
    $env:PATH = $originalPath
    $env:SHELL = $originalShell
    $env:MAKESHELL = $originalMakeShell
}
