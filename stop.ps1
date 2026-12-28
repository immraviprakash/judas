$ErrorActionPreference='Stop'
$lock="$PSScriptRoot\data\running.lock"
if (!(Test-Path $lock)) { Write-Output 'JUDAS is already stopped.'; return }
& "$PSScriptRoot\.venv\Scripts\python.exe" -I -B "$PSScriptRoot\src\stop.py"
foreach ($attempt in 1..100) {
    Start-Sleep -Milliseconds 150
    if (!(Test-Path $lock)) { Write-Output 'JUDAS stopped.'; return }
}
throw 'No shutdown acknowledgement. Use Exit JUDAS in the tray.'
