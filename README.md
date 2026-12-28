# JUDAS

**A Local-First AI Desktop Companion for Windows**

*Experimental · Functional Prototype*

JUDAS is an experimental desktop assistant for Windows. A small animated character reacts to listening, thinking, speaking and task events. The controller can answer questions locally, open applications, resolve some follow-up requests and help with a window you choose.

## Character and availability

The controller and animation code are available for review. Reconstructing the original appearance requires the separately held character pack. The pack is excluded pending redistribution review. A public checkout alone cannot recreate the character.

| Event | Character response |
|---|---|
| Listening or processing a request | Headset pose or thinking expression |
| Speaking | Mouth cues during playback |
| Power Mode | Armor sequence with a return to the hoodie |

## One conversation

| Try saying | What to look for |
|---|---|
| “Open ChatGPT.” | Windows foreground verification, if installed |
| “No, the browser one.” | Recent target reused in Chrome, selected address checked |
| “Go to File Explorer.” | Explorer opened or focused |
| “What application did you just open?” | Most recent verified target |
| “Where are you?” | Character location or recovery attempt |
| “Give me some juice.” / “Back to normal.” | Power Mode animation and reversal |
| “What is written here?” | A window permission prompt |
| “Where should I click?” | An annotation if one accessible target is clear |
| “Stop listening.” | Microphone off after recognition |

Several matching tabs, a changed window or physical input can interrupt an action. Review the target and repeat only if needed. The app never needs a paid inference API. Opening a website still uses the network.

## Restore and run

Start with [RESTORE.md](RESTORE.md). You need Windows 11 x64, CPython 3.13 x64, Godot 4.5.1 standard, Ollama and a verified copy of the private character archive. Use PowerShell as a standard user in a short, writable checkout. The model download switch explicitly authorizes local downloads.

```powershell
.\setup.ps1 -Godot 'C:\Tools\Godot\godot.exe' -CharacterPack 'D:\Backup\JUDAS-character.zip' -DownloadModels
.\start.ps1
.\stop.ps1
```

Run the last command when finished. The reference machine used a Ryzen 7 7435HS, 16 GiB RAM and a 4 GiB RTX 3050 Laptop GPU. Allow 10 GiB of free space beyond installed prerequisites for models, packages and temporary downloads. This is a planning allowance. No minimum hardware benchmark was performed.

## Interaction and privacy

- Drag the transparent companion, resize it or hide it from the tray. Use **Settings → Desktop** for placement options and the emergency shortcut. Exiting from the tray closes the controller and renderer.
- Type a question, select **Push to Talk** and hold **Hold Talk**, or explicitly start **Live Mode**. Say “Wait” or “Continue” during an explanation. Recognition of short turns can be inconsistent. Headphones help with speaker leakage.
- In **Settings → Voice**, select input and output devices. Choose **Enroll voice**, enable the microphone in the enrollment panel and read the five prompts. The first three build the profile and the last two check it. Use **Test my voice**. A clean installation has no enrollment. **Accept commands from any voice** allows nearby people or playback to give commands. It starts off.
- **Settings → Memory → Notebook** stores preferences, project paths and selected notes locally. See the [configuration example](config/owner.example.json) for the optional owner field. Keep personal values private.
- Microphone and observation start off. Choose a harmless window for a screen question. Enable pixels and OCR only when needed. Use **Stop observing** or **Ctrl+Alt+F8** to revoke access. Review consequential operations in their own prompts. App Safety Lock does not lock Windows.

## How it works

```mermaid
flowchart LR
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

| Location | Contents |
|---|---|
| [src](src/) | Python, PySide6, Win32, audio, inference, storage, permissions and perception |
| [character](character/) | Godot scenes, GDScript animation and shaders |
| [identity](identity/) | Public defaults and selected model |
| [models](models/) | [Model manifest](models/manifest.json) and download instructions |
| [scripts](scripts/) and [tests](tests/) | Restoration checks and small local smoke tests |

### Engineering status

| Status | Scope |
|---|---|
| IMPLEMENTED | Local inference, speech synthesis, character rendering, persistent settings and selected app launches |
| PARTIAL | Continuous conversation, screen guidance, spoken corrections and interruption |
| EXPERIMENTAL | Wake phrases, speaker verification and Safety Lock |
| PLANNED | Broader planning across multiple applications |

In a small controlled trial on the reference system, warm Push to Talk took a median 1.75 s from the supplied speech endpoint to playback (two synthetic turns). Two paced Live turns took 2.24 s. Software playback stopped in 195–212 ms in three synthetic interruption runs. Cold model explanations took 11.79–16.25 s to first audio. These observations predate packaging. They do not establish microphone quality or latency on another computer.

The hardest cases remain generalizing follow-ups beyond known tools, understanding rapidly changing layouts and recognizing interruptions over speakers. Further work could evaluate more diverse voices, mixed-DPI screens and a rights-cleared character pack. See [capabilities](docs/CAPABILITIES.md), [limitations](docs/LIMITATIONS.md), [architecture](docs/ARCHITECTURE.md) and [privacy](docs/PRIVACY.md).

## Credits and review

JUDAS builds on Godot, Qt for Python, Ollama, Qwen, faster-whisper, Piper, WeSpeaker and the Windows accessibility stack. OpenJarvis informed the early evaluation. The standalone runtime uses its own controller. See [third-party notices](THIRD_PARTY_NOTICES.md), [asset inventory](ASSET_MANIFEST.md), [model setup](MODEL_SETUP.md), [security](SECURITY.md), [contribution guidance](CONTRIBUTING.md) and [change notes](CHANGELOG.md).

## License

SPDX-License-Identifier: GPL-3.0-or-later

JUDAS is free software. You may redistribute it and modify it under the terms of the GNU General Public License as published by the Free Software Foundation, either version 3 of the License or, at your option, any later version.

JUDAS is distributed in the hope that it will be useful, but **without any warranty**, including the implied warranties of merchantability or fitness for a particular purpose. See the [GNU General Public License](LICENSE) for details. If you did not receive a copy, see [GNU licenses](https://www.gnu.org/licenses/).

This notice applies to the original JUDAS application, launcher and setup scripts, tests, Godot scripts, scenes, shader code and associated original project files in this repository. It also covers original documentation and configuration examples. Existing third-party terms and notices remain in effect. This grant covers only rights held by the respective contributors.

The public release contains source only. It grants no rights to private artwork, recordings, character packs, third-party models or datasets. The current setup requires a separately obtained character pack. See [third-party notices](THIRD_PARTY_NOTICES.md) and the [dependency review](docs/PACKAGES.md).
