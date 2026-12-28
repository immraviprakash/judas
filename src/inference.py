import bootstrap
import json, http.client, os, threading, socket, time, subprocess
from bootstrap import MODEL, OLLAMA, STORE, ROOT, CREATE_NO_WINDOW

class Stopped(Exception): pass

class Token:
    def __init__(self, id):
        self.id=id
        self.kill=threading.Event()
        self.sock=None
    def check(self):
        if self.kill.is_set(): raise Stopped()
    def stop(self):
        self.kill.set()
        try:
            if self.sock: self.sock.shutdown(socket.SHUT_RDWR)
        except OSError: pass

TAGS={MODEL:json.loads((ROOT/'models/manifest.json').read_text())['ollama']['sha256']}
def selected():
    try:
        desired=json.loads((ROOT/'identity/primary.json').read_text())['model']
        if desired in TAGS and (STORE/'manifests/registry.ollama.ai/library'/desired.replace(':','/')).is_file():return desired
    except (KeyError,ValueError,OSError):pass
    return MODEL

class LocalModel:
    def __init__(self,name=None,ctx=4096):
        self.name=name or selected()
        if self.name not in (MODEL,*TAGS):raise ValueError('Unknown model.')
        self.store=STORE
        self.ctx=ctx;self.keep=120;self.state='COLD';self.touch=0
        self.port=0
        self.child=None
        self.lock=threading.Lock()
        self.single=threading.Lock()
        self.closed=False
        self.meta={}
        self.last={}
    def _post(self, path, params=None, timeout=3):
        c=http.client.HTTPConnection("127.0.0.1", self.port, timeout=timeout)
        try:
            c.request('POST' if params else 'GET','/api/'+path,json.dumps(params) if params else None,{'Content-Type':'application/json'})
            resp=c.getresponse()
            if resp.status!=200: raise RuntimeError(f"Local inference returned {resp.status}.")
            return json.load(resp)
        finally:c.close()
    def start(self, token):
        with self.lock:
            token.check()
            if self.closed:raise Stopped()
            if self.child and self.child.poll() is not None:self.child=None
            try:
                if not self.child:raise ConnectionError()
                tags=self._post('tags',timeout=.7)
            except (OSError,http.client.HTTPException):
                if not self.child:
                    # Dedicated child uses a free loopback address. No inherited proxy or cloud settings.
                    with socket.socket() as probe:
                        probe.bind(('127.0.0.1',0))
                        self.port=probe.getsockname()[1]
                    env={k:v for k,v in os.environ.items() if not k.upper().startswith('OLLAMA_') and not k.upper().endswith('_PROXY')}
                    env.update(OLLAMA_HOST=f'127.0.0.1:{self.port}',OLLAMA_MODELS=str(self.store),OLLAMA_NO_CLOUD='1',
                               OLLAMA_MAX_LOADED_MODELS='1',OLLAMA_NUM_PARALLEL='1',OLLAMA_KEEP_ALIVE='120s',OLLAMA_CONTEXT_LENGTH='4096',
                               OLLAMA_FLASH_ATTENTION='1',OLLAMA_NOHISTORY='1')
                    self.child=subprocess.Popen([str(OLLAMA),'serve'],env=env,cwd=ROOT,creationflags=CREATE_NO_WINDOW,
                                                stdin=subprocess.DEVNULL,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
                for _ in range(90):
                    token.check()
                    if self.closed:raise Stopped()
                    try:tags=self._post('tags',timeout=.55);break
                    except OSError:time.sleep(.12)
                else:raise RuntimeError('The offline Ollama engine did not start.')
            entry=next((x for x in tags['models'] if x['name'].lower()==self.name.lower()),None)
            if not entry:raise RuntimeError('The installed local model is unavailable. No download was attempted.')
            # Only accept the installed local manifest. Do not select remote aliases.
            import hashlib
            manifest=self.store/'manifests/registry.ollama.ai/library'/self.name.replace(':','/')
            digests={hashlib.sha256(manifest.read_bytes()).hexdigest()}
            digests.update(x['digest'].removeprefix('sha256:') for x in json.loads(manifest.read_bytes())['layers'] if 'manifest' in x['mediaType'])
            if self.name in TAGS and not any(v.startswith(TAGS[self.name]) for v in digests):raise RuntimeError('Unverified release.')
            if entry['digest'] not in digests:raise RuntimeError('Local model manifest mismatch.')
            if not self.meta:
                info=self._post('show',{'model':self.name},10)
                self.meta={'name':self.name,'digest':entry['digest'],'capabilities':info.get('capabilities',[]),'version':self._post('version')['version'],'details':entry['details'],'size':entry['size']}
    def stream(self, messages, token, limit=220, schema=None, reasoning=False):
        begin=time.monotonic()
        while not self.single.acquire(timeout=.06):token.check()
        conn=None
        self.state='WARMING' if self.state in ('COLD','SLEEP') else 'ACTIVE'
        self.last={}
        try:
            self.start(token)
            token.check()
            if any(x.get('images') for x in messages) and 'vision' not in self.meta['capabilities']:
                raise RuntimeError('This model has no local image input.')
            body=dict(model=self.name,messages=messages,stream=True,keep_alive=f'{self.keep}s',
                      options=dict(temperature=.25,num_ctx=self.ctx,num_predict=limit,seed=17))
            if 'thinking' in self.meta['capabilities']:body['think']=reasoning
            if schema:body['format']=schema
            conn=http.client.HTTPConnection('127.0.0.1', self.port, timeout=95)
            conn.connect()
            token.sock=conn.sock
            token.check()
            conn.request('POST','/api/chat',json.dumps(body),{'Content-Type':'application/json'})
            resp=conn.getresponse()
            if resp.status!=200: raise RuntimeError('Local inference could not process this input.')
            first=None
            hiding=False
            for line in resp:
                token.check()
                part=json.loads(line)
                if 'error' in part:raise RuntimeError('Local inference was interrupted.')
                piece=part.get('message',{}).get('content','')
                # Some alternate runners put a private thinking block inside content.
                if '<think>' in piece:hiding=True
                if hiding:
                    if '</think>' in piece:
                        piece=piece.split('</think>',1)[1];hiding=False
                    else:piece=''
                if piece:
                    if first is None:first=time.monotonic();self.state='ACTIVE'
                    yield piece
                if part.get('done'):
                    if first is None:raise RuntimeError('No complete answer within the local limit. Try a shorter question.')
                    self.last={'first_ms':round(1000*(first-begin),1),'total_ms':round((time.monotonic()-begin)*1000,1),
                               'input':part.get('prompt_eval_count',0),'prompt_ms':round(part.get('prompt_eval_duration',0)/1e6,2),
                               'generation_ms':round(part.get('eval_duration',0)/1e6,2),
                               'prompt_tps':round(part.get('prompt_eval_count',0)*1e9/max(1,part.get('prompt_eval_duration',1)),1),
                               'load_ms':round(part.get('load_duration',0)/1e6,1),'tokens':part.get('eval_count',0),
                               'tok_s':round(part.get('eval_count',0)*1e9/max(1,part.get('eval_duration',1)),1)}
                    return
            token.check()
            raise RuntimeError('Local response ended early.')
        finally:
            token.sock=None
            if conn:conn.close()
            self.touch=time.monotonic()
            self.state='READY' if self.last else 'IDLE'
            self.single.release()
    def tick(self,sleep=False,pressure=False):
        elapsed=time.monotonic()-self.touch
        if self.state=='READY' and elapsed>12:self.state='IDLE'
        if self.state in ('IDLE','READY') and (sleep or pressure or elapsed>self.keep):self.unload()
        if sleep and self.state=='COLD':self.state='SLEEP'
        if self.state in ('SLEEP','COLD') and (sleep or elapsed>240):self.release_server()
    def release_server(self):
        if not self.single.acquire(False):return
        try:
            with self.lock:
                if self.state in ('SLEEP','COLD') and self.child and self.child.poll() is None:
                    self.child.terminate();self.child.wait(3);self.child=None
        except (OSError,subprocess.TimeoutExpired):pass
        finally:self.single.release()
    def unload(self):
        if self.child and self.child.poll() is None and self.single.acquire(False):
            try:self._post('generate',dict(model=self.name,keep_alive=0),8);self.state='COLD'
            except Exception:pass
            finally:self.single.release()
    def close(self):
        self.closed=True
        with self.lock:
            self.unload()
            if self.child and self.child.poll() is None:
                self.child.terminate()
                try:self.child.wait(3)
                except subprocess.TimeoutExpired:pass
