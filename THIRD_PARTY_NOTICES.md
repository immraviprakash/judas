# Third-party notices

[GPL-3.0-or-later](README.md#license) covers the original JUDAS source. The [license text](LICENSE) retains the Free Software Foundation's notice for that document. Libraries, engines, weights and artwork retain their own terms. This release supplies integration code, dependency pins, model locations, checksums and configuration. It contains no wheels, engines, private media or model weights.

## Python integrations

See the [43-package inventory](docs/PACKAGES.md) for exact versions and release links. A user installs these dependencies separately.

- **[Piper 1.9.2](https://pypi.org/project/piper-tts/1.9.2/)** declares GPL-3.0-or-later. [voice.py](src/voice.py) imports PiperVoice and SynthesisConfig in process. JUDAS uses compatible copyleft terms for its original integrated code. Preserve [Piper's license](https://github.com/OHF-Voice/piper1-gpl/blob/main/COPYING) and component notices, including g2pW, if redistributing Piper. For a combined binary distribution, provide the required corresponding source, notices and applicable installation information.
- **[PySide6 Essentials](https://pypi.org/project/PySide6-Essentials/6.12.1/) and [Shiboken6](https://pypi.org/project/shiboken6/6.12.1/)** offer LGPL-3.0-only, GPL-2.0-only or GPL-3.0-only. The intended route uses separately installed, replaceable LGPLv3 libraries. The code uses QtCore, QtGui and QtWidgets. Shiboken supports the bindings. No later-version grant is made for Qt. Review [Qt obligations](https://www.qt.io/development/open-source-lgpl-obligations) and each plugin before bundling. Preserve notices, license copies, applicable library source access, replacement and debugging rights.
- **[Faster-Whisper](https://github.com/SYSTRAN/faster-whisper)** and [CTranslate2](https://github.com/OpenNMT/CTranslate2) use MIT terms. PyAV's BSD metadata does not resolve all FFmpeg codec or build terms. Check PortAudio, ONNX Runtime providers, PocketSphinx data, Silero VAD, tokenizers and all native or data components before redistributing a runtime.
- **tqdm** declares MPL-2.0 AND MIT. Preserve both. Covered files retain [MPL obligations](https://www.mozilla.org/en-US/MPL/2.0/FAQ/) if conveyed. For Apache components keep applicable license, attribution, change and NOTICE information. [Apache compatibility guidance](https://www.apache.org/licenses/GPL-compatibility.html) addresses GPLv3 combinations.

## Source and external programs

No vendored third-party source or embedded media was identified in the reviewed application, Godot controllers, scenes or shaders. The project files reference external character resources. Retain all upstream notices if incorporating external work.

| Component | Scope |
|---|---|
| [OpenJarvis](https://github.com/open-jarvis/OpenJarvis/blob/main/LICENSE) | Apache-2.0. Early evaluation only. No runtime import or copied tree identified. |
| [Godot](https://godotengine.org/license/) | MIT engine installed separately. If shipping the engine include its copyright and permission notice and applicable third-party credits. |
| [Ollama](https://github.com/ollama/ollama/blob/main/LICENSE) | Separate MIT runtime accessed locally. Its license does not cover every model it serves. |
| Microsoft Windows | Operating system services including SAPI, accessibility and OCR depend on the installed system. No Windows binaries or voices are supplied. |

## Downloads and private materials

[Model manifest](models/manifest.json) records sources and digests. The historical model list records evaluation metadata only. Check the exact artifact, model card and dataset terms before any redistribution.

| Artifact | Upstream evidence and boundary |
|---|---|
| [Qwen3.5-4B](https://huggingface.co/Qwen/Qwen3.5-4B) | Base model card declares Apache-2.0. Check the [Ollama distribution](https://ollama.com/library/qwen3.5:4b-q4_K_M), quantization, projector and license layers separately. |
| [Whisper small conversion](https://huggingface.co/Systran/faster-whisper-small) | Model card declares MIT. Keep model and tokenizer notices with any future copy. |
| [WeSpeaker ResNet34 LM](https://huggingface.co/hbredin/wespeaker-voxceleb-resnet34-LM) | Checkpoint card declares Apache-2.0. No grant for the underlying VoxCeleb dataset or personal speaker profiles is implied. |
| [Ryan medium](https://huggingface.co/rhasspy/piper-voices/blob/main/en/en_US/ryan/medium/MODEL_CARD) | The repository label is MIT. The voice card lists the [RyanSpeech dataset](https://www.kaggle.com/datasets/roholazandie/ryanspeech) as [CC BY-NC-SA 4.0](https://creativecommons.org/licenses/by-nc-sa/4.0/). Neither the engine license nor that dataset statement alone settles the terms for weights, generated speech or commercial use. Obtain clarification before sharing those assets. |
| Character artwork, animation and sound | The JUDAS character was developed for this project. The runtime pack, editable art, source recordings and external references are excluded from this distribution. |

## README media

[The JUDAS preview](assets/previews/judas.gif) is a silent excerpt from the JUDAS Motion Studio V2 normal gestures recording. Its scripted cues demonstrate listening, thinking, speech and a success gesture. The project owner directed the character’s appearance and personality through written descriptions, AI-assisted image generation, iterative references and custom animation work.

The GPL-3.0-or-later software license excludes the character artwork and preview media unless expressly stated otherwise. No separate reuse license or exclusive rights in AI-generated elements are asserted here.

The Power Mode armor draws on Iron Man’s nanotechnology armor. Third-party rights remain with their respective holders. The [Power Mode preview](assets/previews/power-mode.gif) combines the activation and return sequences from the project's own Motion Studio V2 recording. It illustrates scripted animation cues. Its inclusion grants no rights to third-party designs and implies no affiliation with or endorsement by Marvel or Disney. No film footage, soundtrack or promotional artwork is included.
