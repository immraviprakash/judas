# Model setup

The complete [manifest](models/manifest.json) records the selected tag, registry digest, ordered layer hashes and byte counts plus exact speech revisions, HTTPS file URLs, sizes and SHA-256 checksums. Setup runs locally. Supply **-DownloadModels** to authorize missing speech files and a project-local Ollama pull. It starts a temporary loopback server for the pull. The assistant itself never pulls weights.

| Component | Format and footprint | Source |
|---|---|---|
| Primary conversation, reasoning and image questions | qwen3.5:4b-q4_K_M, GGUF Q4_K_M with vision projector, 3.32 GB | [Ollama tag](https://ollama.com/library/qwen3.5:4b-q4_K_M) |
| English/auto speech recognition | CTranslate2 small, int8 CPU execution, about 486 MB | [Systran](https://huggingface.co/Systran/faster-whisper-small) |
| Local voice | en_US-ryan-medium, Piper ONNX 22.05 kHz, 63 MB | [Voice card](https://huggingface.co/rhasspy/piper-voices/blob/main/en/en_US/ryan/medium/MODEL_CARD) |
| Speaker comparison | WeSpeaker VoxCeleb ResNet34 LM ONNX, 26.5 MB | [Distribution](https://huggingface.co/hbredin/wespeaker-voxceleb-resnet34-LM) |
| Voice activity and wake phrase | Silero ONNX bundled with faster-whisper 1.2.1 and English PocketSphinx data in 5.1.1 | [Wheel hashes](requirements.lock) |

Setup requires the complete default set even if you intend to type only. Windows SAPI voices depend on your OS. Published ONNX documents do not uniformly specify quantization, so no precision is assumed. The 4B model uses a 4096-token context here. On 4 GiB VRAM the system may offload parts to RAM. Expect cold-start delays and possible misinterpretation of small screen text.

### Use an existing verified store

```powershell
.\setup.ps1 -Godot 'C:\Tools\Godot\godot.exe' -CharacterPack 'D:\Backup\JUDAS-character.zip' -ModelStore 'D:\Models\ollama' -SpeechBundle 'D:\Models\speech'
```

Point **-ModelStore** at the directory containing manifests and blobs. It is used in place, must stay available and must contain the pinned tag. Omit it to use models/ollama inside the checkout. A local speech bundle is a folder containing the exact relative paths under files in the manifest, including whisper/config.json, whisper/model.bin, whisper/tokenizer.json, whisper/vocabulary.txt, both Ryan files, MODEL_CARD and speaker-embedding.onnx. They are copied after hash validation. Supply the complete bundle or omit the flag. Only use **-UseInstalledPackages** on an already populated isolated environment with the exact locked versions. No downloads are needed for a matching setup. A changed Ollama tag will fail verification. Preserve a verified copy of the pinned manifests and referenced blobs if offline reproducibility matters.

### Historical models

The 2B and 9B Qwen builds, LFM and Nemotron were evaluation alternatives. They are outside the supported restore set. No extra model selection or download is required. See [historical fingerprints](models/historical.json).
