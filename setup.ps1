#requires -Version 5.1
[CmdletBinding()]
param(
    [string]$Python, [string]$Godot, [string]$Ollama,
    [string]$CharacterPack, [string]$SpeechBundle, [string]$ModelStore,
    [switch]$DownloadModels, [switch]$UseInstalledPackages
)
$ErrorActionPreference = 'Stop'
if ($env:OS -ne 'Windows_NT' -or -not [Environment]::Is64BitOperatingSystem) { throw 'Use Windows 11 x64.' }
if ([int](Get-ItemProperty 'HKLM:\SOFTWARE\Microsoft\Windows NT\CurrentVersion').CurrentBuildNumber -lt 22000) { throw 'Windows 11 is required.' }
if (Test-Path "$PSScriptRoot\data\running.lock") { throw 'Stop this checkout before setup.' }
function Find-JudasExecutable($Path,$Name,$Hint) {
    if ($Path) {
        if (Test-Path -LiteralPath $Path -PathType Leaf) { return (Resolve-Path -LiteralPath $Path).Path }
    } else {
        $command = Get-Command $Name -CommandType Application -ErrorAction SilentlyContinue | Select-Object -First 1
        if ($command) { return $command.Source }
    }
    throw "Cannot locate $Name. $Hint"
}
$Godot = Find-JudasExecutable $Godot 'godot.exe' 'Download Godot 4.5.1 standard from https://godotengine.org/download/archive/4.5.1-stable/ and supply -Godot.'
if (!$Ollama -and (Test-Path "$env:LOCALAPPDATA\Programs\Ollama\ollama.exe")) { $Ollama = "$env:LOCALAPPDATA\Programs\Ollama\ollama.exe" }
$Ollama = Find-JudasExecutable $Ollama 'ollama.exe' 'Install from https://ollama.com/download/windows or supply -Ollama.'
$py = "$PSScriptRoot\.venv\Scripts\python.exe"
if (Test-Path $py) { $Python=$py }
if (!$Python -and (Get-Command py.exe -ErrorAction SilentlyContinue)) { $Python = & py.exe -3.13 -c "import sys;print(sys.executable)" }
$Python=Find-JudasExecutable $Python 'python.exe' 'Install CPython 3.13 x64 from https://www.python.org/downloads/windows/ and pass -Python.'
& $Python -I -c "import sys,platform;sys.exit(0 if sys.version_info[:2]==(3,13) and platform.machine().upper()=='AMD64' and sys.maxsize>2**32 else 1)"
if ($LASTEXITCODE) { throw 'Requires CPython 3.13 x64. Use a clean checkout if the venv is incompatible.' }
$version = (& $Godot --version | Out-String).Trim()
if ($version -notmatch '^4\.5\.1\b') { throw "Expected Godot 4.5.1, got $version" }
$ov = & $Python -I -c "import subprocess,sys; print(subprocess.run([sys.argv[1],'--version'],stderr=subprocess.STDOUT,stdout=subprocess.PIPE,text=True,timeout=15).stdout)" $Ollama
if (($ov -join ' ') -notmatch '(\d+\.\d+\.\d+)') { throw 'Could not verify Ollama CLI. Use the tested 0.40.26 version.' }
if ([version]$Matches[1] -lt [version]'0.40.26') { throw 'Ollama 0.40.26 or later required.' }
if ($Matches[1] -ne '0.40.26') { Write-Warning 'Different Ollama version. Verify inference after setup.' }
$more = @()
if ($CharacterPack) { $more += @('--pack',(Resolve-Path -LiteralPath $CharacterPack).Path) }
& $Python -I -B "$PSScriptRoot\scripts\restore.py" --assets-only @more
if ($LASTEXITCODE) { throw 'Character verification failed.' }
if (!(Test-Path $py)) {
    if ($UseInstalledPackages) { throw 'No isolated venv. Omit -UseInstalledPackages.' }
    & $Python -I -m venv "$PSScriptRoot\.venv"
    if ($LASTEXITCODE) { throw 'Virtual environment creation failed.' }
}
if (!$UseInstalledPackages) {
    & $py -I -m pip --isolated install --only-binary=:all: --require-hashes -r "$PSScriptRoot\requirements.lock"
    if ($LASTEXITCODE) { throw 'Pinned Windows wheel installation failed. Check PyPI access and CPython architecture.' }
}
& $py -I -m pip check
if ($LASTEXITCODE) { throw 'The isolated environment has missing or conflicting packages.' }
if (!$ModelStore) { $ModelStore="$PSScriptRoot\models\ollama" } else { $ModelStore=(Resolve-Path -LiteralPath $ModelStore).Path }
if ($SpeechBundle) { $more += @('--speech',(Resolve-Path -LiteralPath $SpeechBundle).Path) }
if ($DownloadModels) { $more += '--download' }
foreach ($dir in @('data','character\evidence\qa')) { [void][IO.Directory]::CreateDirectory("$PSScriptRoot\$dir") }
$config = @{godot=$Godot;ollama=$Ollama;store=$ModelStore} | ConvertTo-Json
[IO.File]::WriteAllText("$PSScriptRoot\data\runtime.json",$config,[Text.UTF8Encoding]::new($false))
& $py -I -B "$PSScriptRoot\scripts\restore.py" @more
if ($LASTEXITCODE) { throw 'Local setup incomplete. See the error above and RESTORE.md.' }
& $Godot --headless --path "$PSScriptRoot\character" --editor --quit-after 120 --single-threaded-scene --log-file "$PSScriptRoot\data\import.log" | Out-Null
if ($LASTEXITCODE -or (Select-String -LiteralPath "$PSScriptRoot\data\import.log" -Pattern 'SCRIPT ERROR|^ERROR:|CrashHandlerException')) { throw 'Godot import failed. Check data\import.log.' }
& $Godot --headless --path "$PSScriptRoot\character" --script res://verify.gd --log-file "$PSScriptRoot\data\check.log" | Out-Null
if ($LASTEXITCODE -or !(Select-String -LiteralPath "$PSScriptRoot\data\check.log" -Pattern 'CHECKS [1-9][0-9]* FAILURES 0') -or (Select-String -LiteralPath "$PSScriptRoot\data\check.log" -Pattern 'SCRIPT ERROR|^ERROR:|CrashHandlerException')) { throw 'Character verification failed. Check data\check.log.' }
Write-Output 'Setup complete. Run .\start.ps1'
