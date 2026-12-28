"""Offline checks by default. Only --download permits model retrieval."""
import argparse, hashlib, json, os, shutil, subprocess, sys, tempfile, time, urllib.request, zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/'src'))
from bootstrap import GODOT, OLLAMA, STORE, MODEL
models = json.loads((ROOT/'models/manifest.json').read_bytes())

def digest(path):
    with path.open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()

def check(path, sha, size):
    return path.is_file() and path.stat().st_size == size and digest(path) == sha

def acquire(path, spec, source, download):
    if check(path, spec['sha256'], spec['bytes']):
        return
    if path.exists():
        raise ValueError(f'Checksum mismatch at {path}. Preserve it separately before retrying.')
    if not source and not download:
        raise FileNotFoundError(f'Missing {path}. Supply the local model files or rerun setup with -DownloadModels.')
    path.parent.mkdir(parents=True, exist_ok=True)
    temp=path.with_suffix(path.suffix+'.partial')
    print('Preparing',path.name,flush=True)
    if source and not check(source,spec['sha256'],spec['bytes']):
        raise ValueError(f'Invalid local input {source}')
    with (source.open('rb') if source else urllib.request.urlopen(spec['url'], timeout=90)) as response:
        if not source and not response.geturl().startswith('https://'):
            raise ValueError('HTTPS required')
        with temp.open('wb') as sink:
            shutil.copyfileobj(response,sink,1024*1024)
    if not check(temp,spec['sha256'],spec['bytes']):
        raise ValueError(f'Source checksum mismatch at {temp}. Review upstream revision.')
    temp.rename(path)

def character(pack):
    expected=json.loads((ROOT/'config/character.json').read_bytes())
    if pack:
        with zipfile.ZipFile(pack) as z:
            if sorted(z.namelist())!=sorted(expected):
                raise ValueError('Unexpected character archive contents.')
            for name,spec in expected.items():
                dest=ROOT/name
                if dest.exists(): continue
                if z.getinfo(name).file_size!=spec['bytes']:raise ValueError(name)
                data=z.read(name)
                if hashlib.sha256(data).hexdigest()!=spec['sha256']:raise ValueError(name)
                dest.parent.mkdir(parents=True,exist_ok=True)
                with dest.open('xb') as f:f.write(data)
    bad=[p for p,s in expected.items() if not check(ROOT/p,s['sha256'],s['bytes'])]
    if bad:raise ValueError(f'{len(bad)} character files missing or changed, including {bad[:3]}. Supply -CharacterPack. See ASSET_MANIFEST.md.')
    print(len(expected),'character files verified.')

def ollama(download):
    lock=models['ollama']
    if MODEL!=lock['name']:raise ValueError('Unpinned model selection.')
    path=STORE/'manifests/registry.ollama.ai/library'/MODEL.replace(':','/')
    if not path.is_file():
        if not download:raise FileNotFoundError(f'{MODEL} missing from {STORE}. Use -DownloadModels or -ModelStore.')
        if STORE.resolve()!=(ROOT/'models/ollama').resolve():
            raise ValueError('Downloads only go into the project model store. Omit -ModelStore.')
        import socket
        with socket.socket() as sock:
            sock.bind(('127.0.0.1',0))
            host='127.0.0.1:'+str(sock.getsockname()[1])
        env={k:v for k,v in os.environ.items() if not k.upper().startswith('OLLAMA_')}
        env.update(OLLAMA_HOST=host,OLLAMA_MODELS=str(STORE),OLLAMA_NO_CLOUD='1')
        child=subprocess.Popen([str(OLLAMA),'serve'],env=env,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
        try:
            for _ in range(100):
                if child.poll() is not None:raise RuntimeError('Ollama failed to start.')
                try:
                    with urllib.request.urlopen('http://'+host+'/api/version',timeout=.5):break
                except OSError:time.sleep(.15)
            else:raise RuntimeError('Ollama timed out.')
            subprocess.run([str(OLLAMA),'pull',MODEL],env=env,check=True)
        finally:
            if child.poll() is None:child.terminate()
            child.wait(timeout=15)
    manifest=json.loads(path.read_bytes())
    layers=manifest['layers']
    if digest(path)!=lock['sha256']:
        nested=[x for x in layers if x['digest']=='sha256:'+lock['sha256'] and 'manifest' in x['mediaType']]
        if len(nested)!=1 or [x for x in layers if x not in nested]!=lock['manifest']['layers'] or manifest['config']!=lock['manifest']['config']:
            raise ValueError('Upstream model revision changed. Use the pinned local store and review the tag.')
    for part in [manifest['config'],*layers]:
        name=part['digest'].replace(':','-')
        if not check(STORE/'blobs'/name,part['digest'][7:],part['size']):
            raise ValueError('Missing or changed Ollama layer '+name)
    print(MODEL,'and all layer hashes verified.')

def run():
    parser=argparse.ArgumentParser()
    parser.add_argument('--pack',type=Path)
    parser.add_argument('--speech',type=Path)
    parser.add_argument('--download',action='store_true')
    parser.add_argument('--assets-only',action='store_true')
    args=parser.parse_args()
    character(args.pack)
    if args.assets_only:return
    import main, win32api, winrt.windows.media.ocr, comtypes.client, pypdf
    import faster_whisper, pocketsphinx, piper_tts, onnxruntime, sounddevice
    from memory import Memory
    for item in models['files']:
        acquire(ROOT/'models'/item['path'], item, args.speech/item['path'] if args.speech else None, args.download)
    ollama(args.download)
    from voice import Synth, Wake
    from personality import CORE
    import numpy as np
    voice=Synth()
    for i,line in enumerate(CORE['ack']):
        file=ROOT/'models'/f'sir-{i}.npy'
        if not file.exists():
            data,rate=voice.make(line)
            if rate!=22050:raise RuntimeError('Unexpected TTS rate')
            np.save(file,data,allow_pickle=False)
    Wake()
    store=ROOT/'data/life.sqlite3'
    if not store.exists():
        db=Memory(store)
        if db.volatile or db.get('profile') is not None:raise RuntimeError('Fresh database initialization failed')
        db.set('settings',{'any_speaker':False,'lang':'en'})
        db.close()
    print('Local configuration and dependencies checked.')

if __name__=='__main__':
    try:run()
    except Exception as exc:sys.exit(f'Restore failed ({type(exc).__name__}) {exc}')
