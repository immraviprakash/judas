"""Offline, diskless audio. Only explicit permission allows input."""
import bootstrap
import threading, queue, time, re, gc, collections
from bootstrap import ROOT, WHISPER
from inference import Stopped
import numpy as np

def rms(a):return float(np.sqrt(np.mean(a*a))) if len(a) else 0.
def resample(a,src,dst=16000):
    if src==dst:return a
    return np.interp(np.arange(int(len(a)*dst/src))*src/dst,np.arange(len(a)),a).astype('float32')
def trim(a,enroll=False):
    if a.ndim!=1 or not len(a) or not np.isfinite(a).all():raise ValueError('Invalid microphone audio.')
    if rms(a)<.00012:raise ValueError('No speech detected.')
    if rms(a)<.0012:raise ValueError('Your microphone is too quiet.')
    if len(a)<(4500 if enroll else 1500):raise ValueError('Please speak for a little longer.')
    if np.mean(np.abs(a)>.99)>.018:raise ValueError('Audio is clipping. Move a little farther away.')
    from faster_whisper.vad import get_speech_timestamps
    a=a.astype(np.float32)
    if not enroll and len(a)<8000:a=np.pad(a,(900,2400))
    a=a*min(10.,.83/max(.001,float(np.max(abs(a)))))
    parts=get_speech_timestamps(a,threshold=.43,min_speech_duration_ms=145 if enroll else 94,min_silence_duration_ms=350,speech_pad_ms=115)
    if not parts:
        if rms(a)>.07:raise ValueError('Background noise is too high or speech is unclear.')
        raise ValueError('No speech detected. Check the selected microphone.')
    x=np.concatenate([a[r['start']:r['end']] for r in parts])
    if enroll:
        if len(x)<21000:raise ValueError('Please say the whole phrase at a natural pace.')
        e=np.mean(x[:len(x)//320*320].reshape(-1,320)**2,axis=1)
        if np.percentile(e,87)<7*max(np.percentile(e,10),1.e-7):raise ValueError('Too much background noise. Try a quieter room.')
    return x
class Voiceprint:
    """80-band Kaldi-style log mel features for WeSpeaker ResNet34 LM."""
    def __init__(self):self.net=None
    def vector(self,x):
        if self.net is None:
            import onnxruntime as rt
            opts=rt.SessionOptions();opts.intra_op_num_threads=3;opts.inter_op_num_threads=1
            self.net=rt.InferenceSession(str(ROOT/'models/speaker-embedding.onnx'),opts,providers=['CPUExecutionProvider'])
        frames=np.lib.stride_tricks.sliding_window_view(x*32768,400)[::160].copy()
        frames-=frames.mean(axis=1,keepdims=True)
        frames[:,1:]-=.97*frames[:,:-1].copy();frames[:,0]*=.03
        spec=np.abs(np.fft.rfft(frames*np.hanning(400)**.85,512))**2
        bins=np.linspace(np.log1p(20/700),np.log1p(8000/700),82)
        m=np.log1p(np.linspace(0,8000,257)/700)
        filters=np.maximum(0,1-np.abs(m[:,None]-bins[1:-1])/(bins[1]-bins[0]))
        f=np.log(np.maximum(spec@filters,1.e-7))
        f=(f-f.mean(axis=0)).astype('float32')
        v=self.net.run(None,{'feats':f[None]})[0].reshape(-1)
        if v.size!=256 or not np.isfinite(v).all() or np.linalg.norm(v)<1.e-6:raise ValueError('Unusable speaker sample.')
        return v/np.linalg.norm(v)
    @staticmethod
    def centroid(vectors):
        a=np.mean(vectors,axis=0)
        return a/max(1.e-8,np.linalg.norm(a))
    @staticmethod
    def match(v,ref):return bool(float(v@ref)>.48)
PHRASES=['Judas, please tell me what time it is this morning.',
         'The sunlight is coming through the window this morning.',
         'Could you check how much memory my laptop is using?',
         'Let us take a short break and come back in a minute.',
         'The blue notebook is next to the window today.']
class Recognizer:
    def __init__(self):
        self.whisper=None;self.speaker=Voiceprint();self.lock=threading.Lock();self.last=0
    def prepare(self):
        if self.whisper is None:
            from faster_whisper import WhisperModel
            if not all((WHISPER/k).is_file() for k in ('config.json','model.bin','tokenizer.json')):raise RuntimeError('Local Whisper Small files missing.')
            self.whisper=WhisperModel(str(WHISPER),device='cpu',compute_type='int8',cpu_threads=7,num_workers=1,local_files_only=True)
        self.last=time.monotonic()
    def decode(self,a,lang='en',partial=False):
        self.prepare()
        short=not partial and len(a)<20600 and lang=='en'
        parts,_=self.whisper.transcribe(a,language=lang or None,beam_size=2 if short else 1,temperature=0.,without_timestamps=True,
                    condition_on_previous_text=False,vad_filter=False,no_speech_threshold=.52,
                    initial_prompt='Stop. Wait. Continue. Hold on. Stop listening. No, the browser one. Yes. Cancel. Back. Next.' if short else None,
                    hotwords=None if short else "Judas Chrome Notepad Calculator Windows RAM CPU API GitHub")
        text=' '.join(p.text.strip() for p in parts if p.no_speech_prob<.75 and p.avg_logprob> -1.45).strip()
        if not text and not partial:raise ValueError('No clear words. Please try again.')
        return text
    def release(self,now=False):
        if self.whisper is None and self.speaker.net is None:return
        if (now or time.monotonic()-self.last>110) and self.lock.acquire(False):
            try:self.whisper=None;self.speaker.net=None;gc.collect()
            finally:self.lock.release()

class Boundary:
    def __init__(self):
        self.floor=.002;self.hot=0;self.active=False;self.silence=0
    def feed(self,frame):
        e=rms(frame)
        loud=e>max(.0026,min(.022,self.floor*2.65))
        self.hot=self.hot+1 if loud else max(0,self.hot-1)
        if self.hot>=3:self.active=True
        if not loud and not self.active:self.floor=.88*self.floor+.12*e
        self.silence=0 if loud else self.silence+1
        return self.active and self.silence>=27
class Wake:
    def __init__(self):
        from pocketsphinx import Decoder
        self.d=Decoder(lm=None,keyphrase='judas',kws_threshold=1e-34,loglevel='ERROR',samprate=16000)
        self.d.start_utt()
    def feed(self,a):
        self.d.process_raw((np.clip(a,-1,1)*32767).astype('<i2').tobytes(),False,False)
        return bool(self.d.hyp())
    def finish(self):
        self.d.end_utt()
        return bool(self.d.hyp())
class Microphone:
    def __init__(self):
        self.floor=.002;self.enabled=False;self.stream=None;self.guard=threading.Lock();self.cancel=threading.Event()
    def mute(self):
        self.enabled=False;self.cancel.set()
        stream=self.stream
        if stream is not None:
            def abort():
                try:stream.abort()
                except Exception:pass
            threading.Thread(target=abort,daemon=True).start()
    def record(self,token,device,release,notify,standby=False,backend=None,calibrate=False):
        if not self.enabled:raise PermissionError('Enable the microphone first.')
        if not self.guard.acquire(timeout=.45):raise ValueError('Microphone is still closing. Try again.')
        self.cancel.clear()
        try:
            if not self.enabled:raise Stopped()
            if backend is None:import sounddevice as backend
            token.check()
            q=queue.Queue(80)
            def callback(indata,frames,t,status):
                if not self.enabled or token.kill.is_set() or self.cancel.is_set():raise backend.CallbackAbort
                try:q.put_nowait(indata[:,0].copy())
                except queue.Full:pass
            hot=Wake() if standby else None
            rate=int(backend.query_devices(device,'input')['default_samplerate'])
            boundary=Boundary();boundary.floor=self.floor;ring=collections.deque(maxlen=47);samples=[];started=False;opened=time.monotonic()
            token.check()
            if not self.enabled:raise Stopped()
            with backend.InputStream(device=device,channels=1,samplerate=rate,blocksize=int(rate*.03),dtype='float32',callback=callback) as stream:
                self.stream=stream
                notify('microphone.capturing',standby)
                while self.enabled and not self.cancel.is_set():
                    token.check()
                    if release.is_set() and not hot:break
                    try:chunk=resample(q.get(timeout=.28),rate)
                    except queue.Empty:
                        if not self.enabled:raise Stopped()
                        if not stream.active or time.monotonic()-opened>1:raise RuntimeError('Microphone disconnected. Reconnect and enable it again.')
                        continue
                    if hot:
                        ring.append(chunk)
                        if not hot.feed(chunk):continue
                        hot.finish();hot=None;notify('voice.wake',True);samples=list(ring)[:-1];boundary.active=True
                        opened=time.monotonic()
                    samples.append(chunk)
                    done=boundary.feed(chunk)
                    if boundary.active and not started:started=True;notify('voice.activity_started',True)
                    if len(samples)%4==0:notify('voice.level',min(1.,rms(chunk)*13))
                    if len(samples)==215:notify('voice.partial_buffer',np.concatenate(samples))
                    if len(samples)%4==0:notify('meter',(boundary.active,float(boundary.floor)))
                    if calibrate:
                        if len(samples)>=70:break
                        continue
                    if done or len(samples)>1000 or (not started and time.monotonic()-opened>5.5):break
            token.check()
            if not self.enabled or self.cancel.is_set():raise Stopped()
            if not samples:raise ValueError("Hold Talk while you speak.")
            return np.concatenate(samples)
        finally:
            self.stream=None
            self.guard.release()

_CLOCK = re.compile(r'(?<![\d:])(?P<h>0?[1-9]|1[0-2]):(?P<m>[0-5]\d)\s*(?P<period>am|pm)\b', re.I)
_SMALL = "zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen sixteen seventeen eighteen nineteen".split()

def _cardinal(n):
    if n < 20: return _SMALL[n]
    tens = ("", "", "twenty", "thirty", "forty", "fifty")[n // 10]
    return tens + (" " + _SMALL[n % 10] if n % 10 else "")

def spoken_time(text):
    """Speak 12:08 as 'twelve eight' while leaving the displayed clock intact."""
    def read(match):
        h, m = int(match['h']), int(match['m'])
        period = match['period'].upper()
        return _cardinal(h) + (" " + _cardinal(m) if m else "") + " " + period[0] + " M"
    return _CLOCK.sub(read, text)

class Synth:
    def __init__(self):self.voice=None;self.last=0
    def make(self,text,rate=1.,engine='Ryan'):
        text=re.sub(r'[*#_~\x60]','',text)[:700]
        text=spoken_time(text)
        self.last=time.monotonic()
        if engine!='Ryan':
            from win32com.client import Dispatch
            import pythoncom
            pythoncom.CoInitialize()
            try:
                v=Dispatch('SAPI.SpVoice');s=Dispatch('SAPI.SpMemoryStream')
                fmt=s.Format;fmt.Type=22;s.Format=fmt
                v.AudioOutputStream=s
                for choice in v.GetVoices():
                    if engine in choice.GetDescription():v.Voice=choice;break
                v.Rate=round((rate-1)*9);v.Speak(text,16)
                return np.frombuffer(bytes(s.GetData()),dtype='<i2').astype('float32')/32768.,22050
            finally:pythoncom.CoUninitialize()
        if rate==1.:
            from personality import CORE
            if text in CORE['ack']:
                p=ROOT/'models'/('sir-'+str(CORE['ack'].index(text))+'.npy')
                if p.is_file():return np.load(p,allow_pickle=False),22050
        from piper_tts import PiperVoice,SynthesisConfig
        if self.voice is None:self.voice=PiperVoice.load(ROOT/'models/en_US-ryan-medium.onnx')
        chunks=list(self.voice.synthesize(text,SynthesisConfig(length_scale=1./rate,noise_scale=.46,noise_w_scale=.29)))
        if not chunks:raise ValueError('Empty speech')
        return np.concatenate([c.audio_float_array for c in chunks]),chunks[0].sample_rate
class Speaker:
    def __init__(self,emit):
        self.emit=emit;self.synth=Synth();self.jobs=queue.Queue(36);self.output=None;self.active=False
        self.duplex=False;self.reference=None;self.last_line='';self.silenced=0.
        self.thread=threading.Thread(target=self.worker,daemon=True);self.thread.start()
    def queue(self,tok,text,settings):
        if tok.kill.is_set():return
        try:self.jobs.put_nowait((tok,text,dict(settings)))
        except queue.Full:
            self.cancel();self.emit(tok,'speech.failed','Playback backlog');self.emit(tok,'speech.completed')
    def release_idle(self):self.jobs.put('release')
    def cancel(self):
        while True:
            try:self.jobs.get_nowait()
            except queue.Empty:break
        stream=self.output
        if stream:
            def abort():
                try:stream.abort()
                except Exception:pass
            threading.Thread(target=abort,daemon=True).start()
    def worker(self):
        while True:
            try:item=self.jobs.get(timeout=25)
            except queue.Empty:
                if self.synth.voice and time.monotonic()-self.synth.last>100:self.synth.voice=None;gc.collect()
                continue
            if item is None:return
            if item=='release':
                self.synth.voice=None;gc.collect();continue
            tok,text,settings=item
            if tok.kill.is_set():continue
            if text is None:self.emit(tok,'speech.completed',None);continue
            try:
                self.active=True;tok.check()
                start=time.monotonic()
                try:x,sr=self.synth.make(text,settings.get('rate',1.),settings.get('voice','Ryan'))
                except Exception:x,sr=self.synth.make(text,settings.get('rate',1.),'David')
                tok.check()
                self.emit(tok,'speech.generated',round((time.monotonic()-start)*1000))
                tok.synthesized=getattr(tok,'synthesized','')+text
                self.last_line=text
                self.play(tok,x,sr,settings)
                tok.spoken=getattr(tok,'before_line','')+text
            except Stopped:pass
            except Exception as e:
                if not tok.kill.is_set():self.emit(tok,'speech.failed',type(e).__name__)
            finally:self.output=None;self.active=False;self.silenced=time.monotonic()
    def play(self,tok,x,sr,settings):
        import sounddevice as sd
        device=settings.get('output')
        info=sd.query_devices(device,'output')
        rate=int(info['default_samplerate'])
        frames=resample(x,sr,rate)*settings.get('volume',.8)
        frames=np.clip(frames,-1.,1.).astype('float32')
        tok.check()
        with sd.OutputStream(samplerate=rate,device=device,channels=1,dtype='float32',latency='low',blocksize=0) as stream:
            self.output=stream
            tok.before_line=getattr(tok,'spoken','')
            step=int(rate*.032)
            for i in range(0,len(frames),step):
                tok.check()
                b=frames[i:i+step]
                if self.duplex and self.reference:self.reference.write(b,rate)
                stream.write(b)
                done=max(0,i+len(b)-int(stream.latency*rate))
                tok.play_samples=(done,len(frames))
                count=int(len(self.last_line)*done/max(1,len(frames)))
                tok.spoken=tok.before_line+self.last_line[:max(0,self.last_line.rfind(' ',0,count))]
                if i==0:
                    if tok.kill.wait(min(.09,stream.latency)):raise Stopped()
                    self.active=True;self.emit(tok,'speech.started',None)
                self.emit(tok,'speech.amplitude',round(min(1.,rms(b)*7.2),3))
        self.emit(tok,'speech.amplitude',0.)
    def close(self):
        self.cancel();self.jobs.put(None)
