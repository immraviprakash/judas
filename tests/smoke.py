"""Run from the restored checkout. No microphone, desktop capture or external API."""
import json, sys, runpy, sqlite3
from pathlib import Path
from importlib.metadata import version
root=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root/'src'))
import main
from inference import LocalModel, Token
from voice import Synth, Recognizer, resample, trim
from intents102 import route
from windows_tools import norm
from guard102 import profile
from memory import Memory
from desktop_state import World
for item in (root/'requirements.lock').read_text().splitlines():
    name,pin=item.split()[0].split('==')
    assert version(name)==pin, name
assert sys.flags.isolated and sys.prefix!=sys.base_prefix
runpy.run_path(str(root/'tests/test_time.py'))
assert route('Give me some juice.')=='activate_power_mode'
assert route('Stop listening.')=='stop_listening'
w=World(None)
assert w.resolve('No, the browser one.').action=='ask'
db=Memory(':memory:')
assert profile(db) is None
db.close()
print('Pins, empty profile, commands, ambiguity and spoken clock passed.',flush=True)
r=Recognizer()
audio=trim(resample(*Synth().make('What time is it?')))
assert 'time' in norm(r.decode(audio,'en'))
assert r.speaker.vector(audio).shape==(256,)
r.release(True)
print('Local synthesis, ASR and speaker embedding passed.',flush=True)
engine=LocalModel()
try:
    answer=''.join(engine.stream([dict(role='user',content='Reply with one short greeting.')],Token('smoke'),45))
    assert answer.strip() and engine.name=='qwen3.5:4b-q4_K_M'
    print('Local model returned text.')
finally:
    engine.close()
