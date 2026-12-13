<# Read-only preflight for an original-engine RTCW single-player runtime. #>
[CmdletBinding()]
param(
    [string]$GamePath = (Join-Path (Split-Path -Parent $PSScriptRoot) 'game')
)

$ErrorActionPreference = 'Stop'
Add-Type -AssemblyName System.IO.Compression.FileSystem

if (-not (Test-Path -LiteralPath $GamePath -PathType Container)) {
    Write-Output "Game directory does not exist: $GamePath"
    exit 1
}

$GamePath = (Resolve-Path -LiteralPath $GamePath).Path
$mainPath = Join-Path $GamePath 'Main'
$problems = 0
Write-Output "RTCW single-player preflight: $GamePath"

$requiredFiles = @(
    'WolfSP.exe', 'qagamex86.dll', 'cgamex86.dll', 'uix86.dll',
    'Main/pak0.pk3', 'Main/sp_pak1.pk3', 'Main/sp_pak2.pk3', 'Main/sp_pak3.pk3'
)
foreach ($relativePath in $requiredFiles) {
    $filePath = Join-Path $GamePath $relativePath
    if (Test-Path -LiteralPath $filePath -PathType Leaf) {
        $file = Get-Item -LiteralPath $filePath
        if ($file.Length -gt 0) {
            Write-Output "PRESENT  $relativePath ($($file.Length) bytes)"
        } else {
            Write-Output "EMPTY    $relativePath"
            $problems++
        }
    } else {
        Write-Output "MISSING  $relativePath"
        $problems++
    }
}

$assets = @{}
if (Test-Path -LiteralPath $mainPath -PathType Container) {
    foreach ($pack in (Get-ChildItem -LiteralPath $mainPath -File -Filter '*.pk3' | Where-Object { $_.Name -notlike 'mp_*' })) {
        $archive = $null
        try {
            $archive = [System.IO.Compression.ZipFile]::OpenRead($pack.FullName)
            foreach ($entry in $archive.Entries) {
                $assets[$entry.FullName.Replace('\', '/')] = $pack.Name
            }
        } catch {
            Write-Output "UNREADABLE $($pack.Name): $($_.Exception.Message)"
            $problems++
        } finally {
            if ($null -ne $archive) { $archive.Dispose() }
        }
    }
}

$criticalAssets = @(
    'default.cfg', 'ui/menus.txt', 'ui/main.menu', 'ui/ingame.txt',
    'ui/play.menu', 'ui/load.menu', 'ui/briefing.menu', 'maps/escape1.bsp'
)
foreach ($asset in $criticalAssets) {
    if (Test-Path -LiteralPath (Join-Path $mainPath $asset) -PathType Leaf) {
        Write-Output "ASSET    $asset (loose file)"
    } elseif ($assets.ContainsKey($asset)) {
        Write-Output "ASSET    $asset ($($assets[$asset]))"
    } else {
        Write-Output "NO ASSET $asset"
        $problems++
    }
}

if (Test-Path -LiteralPath (Join-Path $mainPath 'autoexec.cfg') -PathType Leaf) {
    Write-Output 'NOTE     autoexec.cfg is present; a clean baseline should use stock settings.'
}
Write-Output 'This checks presence and archive indexes, not CRCs, binary compatibility, or gameplay.'
if ($problems -gt 0) {
    Write-Output "INCOMPLETE: $problems missing, empty, or unreadable checks. Restore the full SP installation first."
    exit 1
}
Write-Output 'PREFLIGHT PASSED: next verify the main menu and opening campaign level in the game.'
exit 0
