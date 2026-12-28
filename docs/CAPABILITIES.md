# Capability matrix

Implemented indicates execution evidence for the stated scope. Partial marks gaps, experimental indicates prototype behavior, and planned indicates no current implementation. Evidence combines installed Windows trials with isolated packaging checks. Synthetic input does not establish live owner accuracy.

| Capability | Status | Evidence and boundary |
|---|---|---|
| Local AI inference | IMPLEMENTED | The isolated model returned text on loopback. |
| Text conversation | IMPLEMENTED | Typed questions and a generated explanation ran in the controller. |
| Speech recognition | PARTIAL | Synthesized tests reached Whisper. Short words can be misheard. |
| Speech synthesis | IMPLEMENTED | Local synthesis, playback and amplitude events observed. |
| Speaker enrollment | PARTIAL | An existing profile was readable and fresh startup was empty. A new owner enrollment needs testing. |
| Speaker verification | EXPERIMENTAL | Embedding shape checked. Short or noisy samples may be rejected. |
| Wake-word recognition | EXPERIMENTAL | Local PocketSphinx decoder initialized. Real wake accuracy is unmeasured. |
| Continuous conversation | PARTIAL | Two paced synthetic turns and mute verified. Real room echo remains untested. |
| Animated character | IMPLEMENTED | Restored renderer reported idle. Headless checks covered pose and transformation transitions. |
| Character state synchronization | PARTIAL | IPC, mouth and listening transitions observed. Audio and display timing can differ. |
| Application launch | IMPLEMENTED | Calculator, ChatGPT and Explorer verified on the installed system. |
| Windows interaction | PARTIAL | A reviewed fixture control changed and one-file recycling succeeded. Not every app exposes actionable controls. |
| Screen understanding | PARTIAL | Local image plus OCR returned a drawn test code. Multi-display accuracy needs manual checks. |
| Visual annotations | PARTIAL | A separate test window was marked and movement invalidated the reference. |
| Contextual follow-ups | PARTIAL | A spoken browser correction worked. Some runs stopped on focus changes or transcription errors. |
| Persistent memory | IMPLEMENTED | Local configuration survived restart. Fresh initialization was checked separately. |
| Multi-step planning | PARTIAL | Restricted sequences and saved project resolution. No unrestricted planner. |
| Interruption | PARTIAL | Stream stop, empty queue and resume observed. Short pause recognition varies. |
| Safety Lock | EXPERIMENTAL | Locked requests were blocked in a fixture. Only an application-level guard. |
| Background operation | PARTIAL | Tray and stop paths exist. All-day stability is unverified. Startup requires a separate opt-in. |
| Broad multi-application planning | PLANNED | Future direction only. |
