# Windows package review

The locked versions below come from installed distribution metadata. Use the linked upstream distribution for full notices, including any embedded codecs, data, compiled extensions and fonts. Classifiers can be incomplete. No wheel contents ship in this tree.

| Distribution | License metadata or summary |
|---|---|
| [anyio 4.16.0](https://pypi.org/project/anyio/4.16.0/) | MIT |
| [av 16.1.0](https://pypi.org/project/av/16.1.0/) | BSD-3-Clause |
| [cffi 2.1.1](https://pypi.org/project/cffi/2.1.1/) | MIT-0 |
| [click 8.5.1](https://pypi.org/project/click/8.5.1/) | BSD-3-Clause |
| [colorama 0.4.6](https://pypi.org/project/colorama/0.4.6/) | BSD License |
| [comtypes 1.5.1](https://pypi.org/project/comtypes/1.5.1/) | MIT |
| [ctranslate2 4.9.4](https://pypi.org/project/ctranslate2/4.9.4/) | MIT |
| [faster-whisper 1.2.1](https://pypi.org/project/faster-whisper/1.2.1/) | MIT |
| [filelock 4.6.2](https://pypi.org/project/filelock/4.6.2/) | MIT |
| [flatbuffers 26.12.11](https://pypi.org/project/flatbuffers/26.12.11/) | Apache 2.0 |
| [fsspec 2026.9.0](https://pypi.org/project/fsspec/2026.9.0/) | BSD-3-Clause |
| [h11 0.16.0](https://pypi.org/project/h11/0.16.0/) | MIT |
| [hf-xet 1.8.2](https://pypi.org/project/hf-xet/1.8.2/) | Apache-2.0 |
| [httpcore2 2.18.1](https://pypi.org/project/httpcore2/2.18.1/) | BSD-3-Clause |
| [httpx2 2.18.1](https://pypi.org/project/httpx2/2.18.1/) | BSD-3-Clause |
| [huggingface-hub 2.8.0](https://pypi.org/project/huggingface-hub/2.8.0/) | Apache-2.0 |
| [idna 3.22](https://pypi.org/project/idna/3.22/) | BSD-3-Clause |
| [numpy 2.5.5](https://pypi.org/project/numpy/2.5.5/) | BSD-3-Clause AND 0BSD AND MIT AND Zlib AND CC0-1.0 |
| [onnxruntime 1.32.0](https://pypi.org/project/onnxruntime/1.32.0/) | MIT License |
| [packaging 26.4](https://pypi.org/project/packaging/26.4/) | Apache-2.0 OR BSD-2-Clause |
| [pathvalidate 3.3.1](https://pypi.org/project/pathvalidate/3.3.1/) | MIT License |
| [piper-tts 1.9.2](https://pypi.org/project/piper-tts/1.9.2/) | GPL-3.0-or-later |
| [pocketsphinx 5.1.1](https://pypi.org/project/pocketsphinx/5.1.1/) | BSD License |
| [protobuf 7.37.0](https://pypi.org/project/protobuf/7.37.0/) | BSD-3-Clause |
| [psutil 7.2.2](https://pypi.org/project/psutil/7.2.2/) | BSD-3-Clause |
| [pycparser 3.12](https://pypi.org/project/pycparser/3.12/) | BSD-3-Clause |
| [pypdf 7.4.2](https://pypi.org/project/pypdf/7.4.2/) | BSD-3-Clause |
| [pyside6-essentials 6.12.1](https://pypi.org/project/pyside6-essentials/6.12.1/) | LGPL-3.0-only OR GPL-2.0-only OR GPL-3.0-only |
| [pywin32 312](https://pypi.org/project/pywin32/312/) | PSF |
| [pyyaml 6.0.5](https://pypi.org/project/pyyaml/6.0.5/) | MIT |
| [shiboken6 6.12.1](https://pypi.org/project/shiboken6/6.12.1/) | LGPL-3.0-only OR GPL-2.0-only OR GPL-3.0-only |
| [sounddevice 0.5.6](https://pypi.org/project/sounddevice/0.5.6/) | MIT |
| [tokenizers 0.23.3](https://pypi.org/project/tokenizers/0.23.3/) | Apache-2.0 ([upstream](https://github.com/huggingface/tokenizers)) |
| [tqdm 4.70.2](https://pypi.org/project/tqdm/4.70.2/) | MPL-2.0 AND MIT |
| [truststore 0.10.5](https://pypi.org/project/truststore/0.10.5/) | MIT |
| [typing-extensions 4.16.0](https://pypi.org/project/typing-extensions/4.16.0/) | PSF-2.0 |
| [winrt-runtime 4.2.1](https://pypi.org/project/winrt-runtime/4.2.1/) | MIT |
| [winrt-windows-foundation 4!10.0.28000.3231](https://pypi.org/project/winrt-windows-foundation/4!10.0.28000.3231/) | MIT |
| [winrt-windows-foundation-collections 4!10.0.28000.3231](https://pypi.org/project/winrt-windows-foundation-collections/4!10.0.28000.3231/) | MIT |
| [winrt-windows-globalization 4!10.0.28000.3231](https://pypi.org/project/winrt-windows-globalization/4!10.0.28000.3231/) | MIT |
| [winrt-windows-graphics-imaging 4!10.0.28000.3231](https://pypi.org/project/winrt-windows-graphics-imaging/4!10.0.28000.3231/) | MIT |
| [winrt-windows-media-ocr 4!10.0.28000.3231](https://pypi.org/project/winrt-windows-media-ocr/4!10.0.28000.3231/) | MIT |
| [winrt-windows-storage-streams 4!10.0.28000.3231](https://pypi.org/project/winrt-windows-storage-streams/4!10.0.28000.3231/) | MIT |

## Integration review

All 43 installed versions were checked against the lockfile. The pinned wheel hashes matched the corresponding PyPI release records. The table describes distribution metadata, including generic classifiers where exact terms were absent. Review bundled files independently before binary distribution.

- Direct external imports across source, setup and tests map to comtypes, faster-whisper, numpy, onnxruntime, piper-tts, pocketsphinx, psutil, pypdf, PySide6 Essentials, pywin32, sounddevice and the WinRT OCR, graphics imaging and storage streams projections. The other pins support these imports or the installation environment. Python itself is installed separately.
- MIT, BSD, PSF and Apache family dependencies retain their own notices. The source-only review found no conflicting grant. Use the LGPLv3 option for separately installed Qt bindings. Keep MPL-covered files under their applicable terms. See [integration boundaries](../THIRD_PARTY_NOTICES.md).
