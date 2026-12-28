<h1 align="center">JUDAS</h1>

<p align="center">
  <strong>A Local-First AI Desktop Companion for Windows</strong><br>
  <em>Experimental · Functional Prototype</em>
</p>

<p align="center">
  <img src="assets/previews/judas.gif" width="288" alt="JUDAS adjusts his headphones, pauses to think, speaks and gives a salute">
</p>

JUDAS is a local-first AI desktop companion for Windows that combines conversational intelligence, voice interaction, contextual memory and desktop automation within an animated character interface.

Designed to make everyday computer interactions feel more natural, JUDAS explores how local intelligence can work alongside a responsive, expressive desktop companion.

## Meet JUDAS

The loop shows the Godot character responding to scripted listening, thinking, speaking and success events. In the desktop app, the controller sends those cues as a request progresses.

| Try this | What happens |
|---|---|
| “Open ChatGPT.” → “No, the browser one.” | JUDAS uses the recent target to try Chrome and checks the selected address. |
| “What application did you just open?” | He recalls the most recent verified target. |
| “What is written here?” | You choose which window he can inspect. |
| “Where should I click?” | When one accessible target is clear, he can mark it on screen. |
| “Stop listening.” | The microphone turns off once the command is recognized. |

Ambiguous tabs, a focus change or physical input can interrupt a task. Websites still use the network.

### Power Mode

> **You:** Judas, give me some juice.
>
> **JUDAS:** Power Mode activated, Sir.

<p align="center">
  <img src="assets/previews/power-mode.gif"
       width="320"
       alt="JUDAS Power Mode armor transformation">
</p>

Inspired by Iron Man's nanotechnology armor, Power Mode transforms JUDAS from his everyday hoodie into an armored companion. Saying “Back to normal” reverses the transformation.

Power Mode changes the character's appearance while preserving the assistant's existing Windows permissions.

*Illustrative interaction. Voice recognition and command interpretation remain experimental.*

## Architecture

```mermaid
flowchart TD
    UI[Qt controller] --> Turn[Current request]
    Audio[Local voice and ASR] --> Turn
    Turn --> Context[Intent and recent targets]
    Context --> Policy[Checks and approvals]
    Policy --> Tools[Windows tools]
    Policy --> Window[Selected window or display]
    Window --> Model[Local Ollama]
    Context --> Model
    Memory[Local SQLite] --> Context
    Model --> Reply[Reply and local speech]
    Tools --> Verify[Outcome verification]
    Verify --> Reply
    Reply --> UI
    UI --> Godot[Character and mouth cues]
    Godot --> UI
```

## Technology stack

| Location | Contents |
|---|---|
| [src](src/) | Python, PySide6, Win32, audio, inference, storage, permissions and perception |
| [character](character/) | Godot scenes, GDScript animation and shaders |
| [identity](identity/) | Public defaults and selected model |
| [models](models/) | [Model manifest](models/manifest.json) and download instructions |
| [scripts](scripts/) and [tests](tests/) | Restoration checks and small local smoke tests |

## Installation and restoration

**The full character pack is private and required for setup.** The GIF is a display preview only.

Start with [RESTORE.md](RESTORE.md). You need Windows 11 x64, CPython 3.13 x64, Godot 4.5.1 standard, Ollama and a verified copy of that pack. Use PowerShell as a standard user in a short, writable checkout. The model download switch explicitly authorizes local downloads.

```powershell
.\setup.ps1 -Godot 'C:\Tools\Godot\godot.exe' -CharacterPack 'D:\Backup\JUDAS-character.zip' -DownloadModels
.\start.ps1
.\stop.ps1
```

Run the last command when finished. The reference machine used a Ryzen 7 7435HS, 16 GiB RAM and a 4 GiB RTX 3050 Laptop GPU. Allow 10 GiB of free space beyond installed prerequisites for models, packages and temporary downloads. This is a planning allowance. No minimum hardware benchmark was performed.

## Configuration and privacy

- Drag the transparent companion, resize it or hide it from the tray. Use **Settings → Desktop** for placement options and the emergency shortcut. Exiting from the tray closes the controller and renderer.
- Type a question, select **Push to Talk** and hold **Hold Talk**, or explicitly start **Live Mode**. Say “Wait” or “Continue” during an explanation. Recognition of short turns can be inconsistent. Headphones help with speaker leakage.
- In **Settings → Voice**, select input and output devices. Choose **Enroll voice**, enable the microphone in the enrollment panel and read the five prompts. The first three build the profile and the last two check it. Use **Test my voice**. A clean installation has no enrollment. **Accept commands from any voice** allows nearby people or playback to give commands. It starts off.
- **Settings → Memory → Notebook** stores preferences, project paths and selected notes locally. See the [configuration example](config/owner.example.json) for the optional owner field. Keep personal values private.
- Microphone and observation start off. Choose a harmless window for a screen question. Enable pixels and OCR only when needed. Use **Stop observing** or **Ctrl+Alt+F8** to revoke access. Review consequential operations in their own prompts. App Safety Lock does not lock Windows.

## Engineering status

| Status | Scope |
|---|---|
| IMPLEMENTED | Local inference, speech synthesis, character rendering, persistent settings and selected app launches |
| PARTIAL | Continuous conversation, screen guidance, spoken corrections and interruption |
| EXPERIMENTAL | Wake phrases, speaker verification and Safety Lock |
| PLANNED | Broader planning across multiple applications |

### Performance observations

In a small controlled trial on the reference system, warm Push to Talk took a median 1.75 s from the supplied speech endpoint to playback (two synthetic turns). Two paced Live turns took 2.24 s. Software playback stopped in 195–212 ms in three synthetic interruption runs. Cold model explanations took 11.79–16.25 s to first audio. These observations predate packaging. They do not establish microphone quality or latency on another computer.

### Known limitations

Short spoken corrections can be missed, and rapidly changing windows can invalidate guidance. A noisy room or speaker echo can interfere with interruption. See the [capability matrix](docs/CAPABILITIES.md), [limitations](docs/LIMITATIONS.md), [architecture](docs/ARCHITECTURE.md) and [privacy guide](docs/PRIVACY.md).

### Future work

Test more voices and mixed-DPI displays, improve follow-up handling across applications and explore a redistributable character pack.

## Credits and acknowledgements

JUDAS builds on Godot, Qt for Python, Ollama, Qwen, faster-whisper, Piper, WeSpeaker and the Windows accessibility stack. OpenJarvis informed the early evaluation. The standalone runtime uses its own controller. See [third-party notices](THIRD_PARTY_NOTICES.md), [asset inventory](ASSET_MANIFEST.md), [model setup](MODEL_SETUP.md), [security](SECURITY.md), [contribution guidance](CONTRIBUTING.md) and [change notes](CHANGELOG.md).

### Character Design

JUDAS was developed specifically for this project through original creative direction, AI-assisted character design, iterative visual development and custom animation integration.

His turquoise highlights, headphones and hoodie give him a consistent silhouette. His expressions and gestures show when he’s listening, thinking or responding.

Power Mode takes creative inspiration from Iron Man's nanotechnology armor. JUDAS is an independent personal engineering project and is not affiliated with or endorsed by Marvel or Disney.

## License

SPDX-License-Identifier: GPL-3.0-or-later

JUDAS is free software. You may redistribute it and modify it under the terms of the GNU General Public License as published by the Free Software Foundation, either version 3 of the License or, at your option, any later version.

JUDAS is distributed in the hope that it will be useful, but **without any warranty**, including the implied warranties of merchantability or fitness for a particular purpose. See the [GNU General Public License](LICENSE) for details. If you did not receive a copy, see [GNU licenses](https://www.gnu.org/licenses/).

This notice applies to the original JUDAS application, launcher and setup scripts, tests, Godot scripts, scenes, shader code and associated original project files in this repository. It also covers original documentation and configuration examples. Existing third-party terms and notices remain in effect. This grant covers only rights held by the respective contributors.

The GPL-3.0-or-later license applies to the original application source code and associated software components as described above. Character artwork, animated previews and separately maintained creative assets are excluded from this software license unless otherwise stated.

The visual previews demonstrate the project's character design and animation implementation. Third-party intellectual property remains subject to its respective rights.

The current setup requires a separately obtained character pack. See [third-party notices](THIRD_PARTY_NOTICES.md) and the [dependency review](docs/PACKAGES.md).
