$ErrorActionPreference = 'Stop'
python "$PSScriptRoot\prepare.py"
if ($LASTEXITCODE) { throw 'Preparing the diagnostic source failed.' }
$project = Split-Path -Parent $PSScriptRoot
$game = Join-Path (Split-Path -Parent $project) 'game-sp'
$source = Join-Path $project 'test-runtime\freeze-build'
& "$project\Build-SinglePlayer.ps1" -SourcePath $source -LogPath "$project\build-logs\freeze-check.log"
$bin = Join-Path $PSScriptRoot 'bin'
New-Item -ItemType Directory -Force -Path $bin | Out-Null
Copy-Item -LiteralPath "$source\build\release-mingw32-x86_64\ioWolfSP.x64.exe" -Destination "$bin\FreezeCheck.exe"
Copy-Item -LiteralPath "$game\SDL264.dll","$game\OpenAL64.dll" -Destination $bin
