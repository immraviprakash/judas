# Restore JUDAS on Windows

A full restore needs the source tree **and JUDAS-character.zip**. Obtain the original private archive through the owner's approved channel. Do not put it in the repository. Its 85 checked entries are listed in [config/character.json](config/character.json). Without it, setup stops before installing packages. Access to the prior computer, a prebuilt virtual environment, an enrolled speaker or an old notebook is unnecessary when all pinned downloads and the pack are available.

## 1. Prepare a clean machine

Use standard-user Windows 11 x64, a local writable NTFS folder and PowerShell 5.1 or later. The reference build used CPython 3.13.15, Godot 4.5.1 stable standard x64, Ollama 0.40.26 and the locked wheels. Use PowerShell 7 for the tested path. Install [Python 3.13 x64 with pip](https://www.python.org/downloads/windows/), [Git for Windows](https://git-scm.com/download/win), [Godot standard](https://godotengine.org/download/archive/4.5.1-stable/) and [Ollama for Windows](https://ollama.com/download/windows). Keep each runtime's accompanying libraries. A current [Visual C++ x64 runtime](https://learn.microsoft.com/en-us/cpp/windows/latest-supported-vc-redist) may be needed for native imports. Install the English OCR language capability in Windows for English pixel reading. Chrome and referenced desktop apps are optional and must be installed separately.

Use a real approved remote once one exists. No repository URL is hardcoded.

```powershell
$remote = Read-Host 'Approved repository URL'
git clone -- $remote JUDAS
Set-Location .\JUDAS
git rev-parse HEAD
```

Compare the revision with the approved release. Check the private archive against the independently saved SHA256SUMS.txt with `Get-FileHash -Algorithm SHA256 'D:\Backup\JUDAS-character.zip'`. Keep the original backup on another device. Avoid cloud-synced or shared checkouts because local state lives under the checkout.

## 2. Set up

```powershell
.\setup.ps1 -Godot 'C:\Tools\Godot\godot.exe' -CharacterPack 'D:\Backup\JUDAS-character.zip' -DownloadModels
```

Substitute your executable paths. Setup detects a local venv, Python launcher or Python on PATH, Godot on PATH and Ollama on PATH or in the usual local installation. Use `-Python` and `-Ollama` for other absolute executable paths. Do not run elevated. Follow your local execution policy for reviewed scripts.

Setup checks the engine versions, validates the archive against the entry allowlist, creates a CPython 3.13 venv, installs binary wheels using SHA-256 pins, runs pip check and imports the runtime dependencies. It stores local paths in ignored data/runtime.json, verifies every required model, builds short speech caches, initializes a fresh database and imports and tests the Godot project. Model transfers require **-DownloadModels**. Package installation uses PyPI. See [MODEL_SETUP.md](MODEL_SETUP.md) for pre-existing files. Re-running setup preserves an existing database. Exit this checkout before setup.

**Local settings.** The initial settings and empty enrollment are created in data/life.sqlite3. Use the UI to change devices, language, voice, global shortcut and model retention. The optional owner field in identity/core.json is blank. If personalizing a private working copy, change only that field and never commit the edit. The [example](config/owner.example.json) illustrates values and is not loaded automatically. No API keys or .env file are needed.

## 3. Verify before using personal data

```powershell
.\.venv\Scripts\python.exe -I -B .\tests\smoke.py
.\start.ps1
Get-Content .\data\ready.json
```

Expect a responsive JUDAS window, an idle character, the selected 4B model, and false mic, observing, any_speaker and enrolled fields on first run. Confirm that data/check.log reports zero failures. Ask “Where are you?” and check Power Mode followed by “Back to normal”. Ask a short open-ended question. Select a harmless window for a one-time question, revoke and confirm access stops. Opt into the microphone only when ready. Test enrollment and both speech modes with your own devices. Try a harmless action correction and cancel a review. Confirm the emergency shortcut mutes. Then run

```powershell
.\stop.ps1
Test-Path .\data\running.lock
git status --short
```

Expect False and no new tracked changes. Do not copy a venv between machines. If a model hash differs, preserve the old files and review the source revision. For a failed import, inspect data/import.log and data/check.log and confirm the Godot version. For startup failures, inspect data/errors.log and run the virtual environment's python.exe with `-I -B .\src\main.py` from the root. Keep logs private.

## 4. Preservation and acceptance

| Category | Scope |
|---|---|
| Fully preserved locally | Controller and scripts, scenes, shaders, locked metadata, runtime character pack and archived editable sources. Keep both private archives intact. |
| Reproducible through downloading | Interpreter, engine, Ollama runtime, package pins, selected model and speech assets, subject to availability and checksums. |
| Requires manual reconfiguration | Runtime paths, audio, optional apps, monitor placement, enrollment and optional app PIN on another computer. |
| Requires separate private backup | Character art and audio, Blender history, personal memory, settings and profile. The private SQLite backup is Windows-account protected and is not a portable credential export. |
| Not yet verified | Full online installation from an empty computer, future published clone, cross-machine private recovery, physical speech and long sessions on that computer. |

An isolated Windows test used the candidate code, private archive, a new empty database, a separate venv populated from installed distributions and copied pinned weights. It verified hashes, dependencies, 257 character assertions, speech round-trip, speaker output shape, one local model reply, both launch scripts and clean shutdown. It reused the installed engines. The original personal profile was excluded.

**Do not remove the originals on this evidence.** After separate publication approval, repeat sections 1–3 on a second clean Windows installation using only the published revision, approved external prerequisites, downloads and independently verified private pack. Record the commit, logs and manual results. Open an archived Blender source and check its linked textures separately. Verify personal recovery or explicitly choose fresh enrollment and memory. Keep independent backups. Any failed or skipped required check blocks removal.

## Local publication rehearsal

Keep a clean copy of the proposed publication files unchanged and run setup in a second writable copy. Supply JUDAS-character.zip from 02-Character-Runtime on private storage. Keep the pack outside the checkout. Compare the starting files against the private 01-Source/source-hashes.json before setup. Reusing cached packages or models tests local integration only. Repeat with the actual published clone and freshly acquired dependencies before retiring any existing installation.
