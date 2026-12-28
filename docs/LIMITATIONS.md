# Limits and manual checks

- Windows 11 x64 is the only tested platform. GPU memory, Windows audio drivers, available voices, OCR language packs and app accessibility affect results. Model loading can take several seconds. A small local model can misread text, lose context or produce incorrect answers.
- Recognized commands and a limited app selector cover a subset of natural language. Recent target references expire. A browser title is ambiguous when several tabs match. Ask explicitly and inspect the result.
- Screen answers can combine OCR and model interpretation. Never rely on them for sensitive decisions. Mixed DPI, scrolling, changed layouts and foreground switches may invalidate an annotation. Test secondary displays manually.
- Short speech, accents and playback leakage can affect activation, transcription and stop recognition. Test with headphones first. Voice matching has false accepts and rejects. An unclear interruption can pause an explanation even when the exact word is missed.
- Rendering and audio run in separate processes. Mouth position is amplitude-driven, and resumed speech uses a playback estimate. Idle timing and power use vary with the GPU.
- Use disposable files and reversible actions during validation. A submitted OS operation can complete before a cancellation reaches it. Windows can refuse a foreground request or a recycle operation. The emergency shortcut may be unavailable if already registered.
- The character pack is private pending a rights review. Broad external redistribution, arbitrary task execution and unattended reliability have not been established.
