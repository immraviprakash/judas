"""Local paths shared by launcher, voice services and desktop tools."""
import os,sys,json
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
HOME=Path.home()
config=ROOT/'data/runtime.json'
runtime=json.loads(config.read_text(encoding='utf8')) if config.exists() else {}
GODOT=Path(runtime.get('godot','godot.exe'))
OLLAMA=Path(runtime.get('ollama','ollama.exe'))
STORE=Path(runtime.get('store',ROOT/'models/ollama'))
WHISPER=ROOT/'models/whisper'
MODEL=json.loads((ROOT/'identity/primary.json').read_text())['model']
CREATE_NO_WINDOW=0x08000000
sys.dont_write_bytecode=True
os.environ.update(HF_HUB_OFFLINE="1", TRANSFORMERS_OFFLINE="1", HF_HUB_DISABLE_TELEMETRY="1", OMP_NUM_THREADS="3", OPENBLAS_NUM_THREADS="1",TOKENIZERS_PARALLELISM="false")
