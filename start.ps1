$ErrorActionPreference='Stop'
$py="$PSScriptRoot\.venv\Scripts\pythonw.exe"
if (!(Test-Path $py) -or !(Test-Path "$PSScriptRoot\data\runtime.json") -or !(Test-Path "$PSScriptRoot\character\.godot")) { throw 'Run setup.ps1 first.' }
$p=Start-Process -FilePath $py -WorkingDirectory $PSScriptRoot -ArgumentList '-I -B "src\main.py"' -PassThru
foreach ($attempt in 1..100) {
    Start-Sleep -Milliseconds 200
    if ((Test-Path "$PSScriptRoot\data\ready.json") -and (Test-Path "$PSScriptRoot\data\running.lock")) {
        $state=Get-Content -Raw "$PSScriptRoot\data\ready.json" | ConvertFrom-Json
        if (Get-Process -Id $state.pid -ErrorAction SilentlyContinue) { Write-Output 'JUDAS controller ready'; return }
    }
    if ($p.HasExited -and $p.ExitCode) { break }
}
throw 'JUDAS did not report ready. Check data\errors.log and run setup.ps1.'
