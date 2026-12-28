"""Bounded local duplex input. The capture thread never waits for inference."""
import numpy as np,time,queue,threading,collections,uuid,re,ctypes
from voice import rms,resample,trim
from inference import Token,Stopped
from windows_tools import norm,private
from intents102 import route
from PySide6.QtCore import QObject,Signal,Qt
now=time.monotonic

class Reference:
    """Align a short playback history to capture by normalized cross correlation.
    Subtract the dominant path and suppress strongly correlated residuals."""
    def __init__(self):
        self.buf=collections.deque(maxlen=20);self.last=0.;self.suppressed=0
    def write(self,x,rate):
        self.buf.append(resample(x,rate));self.last=now()
    def filter(self,x):
        if now()-self.last>.55 or not self.buf or rms(x)<.0003:return x
        data=np.concatenate(self.buf.copy())
        if len(data)<len(x):return x
        cross=np.correlate(data,x,'valid')
        power=np.cumsum(np.r_[0.,data.astype('float64')**2])
        e=power[len(x):]-power[:-len(x)]
        ratios=np.abs(cross)/np.sqrt(np.maximum(e,.0001)*max(x@x,1e-6))
        i=int(np.argmax(ratios));r=ratios[i]
        if r<.31:return x
        y=x-data[i:i+len(x)]*float(np.clip(cross[i]/max(e[i],1e-6),-4.,4.))
        if r>.71:
            self.suppressed+=1;return np.zeros_like(x)
        return y.astype('float32')
class Segment:
    def __init__(self,a):
        from faster_whisper.vad import get_vad_model
        self.net=get_vad_model().session;self.a=a
        self.pre=collections.deque(maxlen=11);self.frames=[];self.floor=a.mic.floor
        self.h=np.zeros((1,1,128),'float32');self.c=self.h.copy();self.prev=np.zeros(64,'float32')
        self.hits=self.quiet=0;self.end=0.;self.speaking=False
    def feed(self,x):
        y=x-x.mean()
        v,self.h,self.c=self.net.run(None,{'input':np.r_[self.prev,y][None].astype('float32'),'h':self.h,'c':self.c})
        self.prev=y[-64:].copy()
        e=rms(y);p=float(v.ravel()[0]);active=p>.44 and e>max(.0013,min(.015,self.floor*1.5))
        self.hits=self.hits+1 if active else 0
        if not self.frames:
            self.pre.append(y)
            if p<.12:self.floor=.975*self.floor+.025*min(e,.01)
            if self.hits<(3 if self.a.tts.output else 2):return None
            self.frames=list(self.pre);self.pre.clear();self.end=now();self.quiet=0
            return 'on'
        self.frames.append(y)
        if active:self.quiet=0;self.end=now()
        else:self.quiet+=1
        voiced=len(self.frames)-self.quiet
        wait=16 if voiced<43 else 24 if voiced<135 else 33
        if self.quiet>=wait or len(self.frames)>=780:
            b=np.concatenate(self.frames);self.frames=[];self.hits=0
            return b
        return None

def microphone(a,t,put):
    import sounddevice as sd
    device=a.cfg['input'];rate=int(sd.query_devices(device,'input')['default_samplerate'])
    def cb(indata,n,ts,status):
        if t.kill.is_set() or not a.mic.enabled:raise sd.CallbackAbort
        put(indata[:,0].copy(),rate)
    return sd.InputStream(device=device,samplerate=rate,channels=1,dtype='float32',blocksize=round(rate*.032),callback=cb)
class Duplex(QObject):
    notify=Signal(object)
    def __init__(self,bar):
        super().__init__(bar);self.bar=bar;self.a=bar.a;self.token=None;self.serial=0;self.stream=None
        self.source=microphone;self.ref=Reference();self.a.tts.reference=self.ref
        self.notify.connect(self.receive,Qt.QueuedConnection)
        self.active=False;self.interrupted=None;self.replies=collections.deque(maxlen=4);self.turn=None;self.maxdepth=0
    def stop(self,forget=True):
        self.active=False;self.serial+=1
        if self.token:self.token.stop()
        if self.turn:self.turn.stop()
        self.token=self.turn=None;self.a.tts.duplex=False;self.a.active_voice=False
        if forget:self.interrupted=None;self.replies.clear();self.a.live_history=[]
        self.ref.buf.clear()
        stream=self.stream
        if stream:
            def abort():
                try:stream.abort()
                except Exception:pass
            threading.Thread(target=abort,daemon=True).start()
    def start(self):
        if self.active or self.a.perm.locked or self.a.closed:return
        self.active=True;self.a.tts.duplex=True;self.a.mic.enabled=True
        self.token=t=Token(uuid.uuid4().hex)
        threading.Thread(target=self.capture,args=(t,),daemon=True).start()
    def capture(self,t):
        a=self.a;q=queue.Queue(12);overflow=threading.Event()
        def put(raw,rate):
            if t.kill.is_set():return
            try:q.put_nowait((raw,rate));self.maxdepth=max(self.maxdepth,q.qsize())
            except queue.Full:overflow.set()
        def post(k,v=None):self.notify.emit((t,self.serial,k,v))
        try:
            with a.mic.guard:
                t.check();seg=Segment(a);t.check()
                with self.source(a,t,put) as stream:
                    self.stream=stream;post('ready');last=now()
                    while not t.kill.is_set() and a.mic.enabled and not a.perm.locked:
                        if overflow.is_set():raise RuntimeError('Input overrun')
                        try:raw,rate=q.get(timeout=.16)
                        except queue.Empty:
                            if not stream.active:raise RuntimeError()
                            continue
                        t.check();x=resample(raw,rate)
                        if len(x)!=512:x=np.interp(np.linspace(0,len(x)-1,512),np.arange(len(x)),x).astype('float32')
                        if not a.cfg.get('headphones',False):x=self.ref.filter(x)
                        if now()-last>.1:post('level',min(100,int(1400*rms(x))));last=now()
                        result=seg.feed(x)
                        if result is None:continue
                        if isinstance(result,str):
                            if self.turn:self.turn.stop()
                            self.serial+=1;self.turn=Token(uuid.uuid4().hex)
                            a.world.meter.mark('onset',self.turn)
                            if a.busy or a.tts.active:
                                a.world.meter.mark('interrupt',a.current)
                                a.current.stop();a.tts.cancel()
                            post('onset')
                            continue
                        a.world.meter.mark('speech.end',self.turn,seg.end)
                        post('thinking')
                        threading.Thread(target=self.decode,args=(t,self.turn,self.serial,result),daemon=True).start()
        except Stopped:pass
        except Exception:
            if not t.kill.is_set():post('fault')
        finally:
            if self.token==t or not self.active:self.stream=None
            a.world.meter.mark('capture.closed',t)
    def decode(self,t,turn,seq,b):
        a=self.a
        def send(k,v=None):
            if not t.kill.is_set() and not turn.kill.is_set():self.notify.emit((t,seq,k,v))
        try:
            turn.check();x=trim(b)
            with a.asr.lock:
                turn.check();text=a.asr.decode(x,a.cfg['lang']);turn.check()
                intent=route(text)
                a.world.meter.mark('final',turn)
                if intent in ('cancel_action','stop_listening'):decision='STOP'
                else:decision=a.command_speaker(x)
            turn.check()
            if re.search(r'\b(?:um|uh|and then|open|please|i mean|actually|could you|can you|go to)$',norm(text)) and len(text)>6:
                if turn.kill.wait(.45):return
            send('final',(text,decision))
        except Stopped:pass
        except Exception:send('unclear')
    def remember(self):
        t=self.a.current
        if getattr(t,'subject','') and getattr(t,'generated','') and not private(t.subject):
            spoken=getattr(t,'spoken','')
            if len(spoken)<len(t.generated):
                self.interrupted=(t.subject[:300],spoken[-550:],t.generated[len(spoken):][:1000],getattr(t,'complete',False))
    def receive(self,event):
        t,seq,k,v=event;a=self.a;bar=self.bar
        if t!=self.token or t.kill.is_set() or not self.active or not a.mic.enabled or a.perm.locked or a.closed:return
        if k=='fault':bar.mute_mic();bar.alert('Live input stopped. Check the device or use Push to Talk.');return
        if seq!=self.serial:return
        if k=='level':bar.level.setValue(v);return
        if k=='ready':bar.indicate('Waiting','idle')
        if k=='onset':
            self.remember()
            if self.turn and a.manager.level<2:
                threading.Thread(target=a.prepare_voice,args=(self.turn,),daemon=True).start()
            was=a.busy or a.tts.active
            a.cancel(False);bar.motion=None
            if bar.pending:bar.pending.reject()
            bar.stop_observation(True);bar.marker.hide()
            a.capturing=True;bar.indicate('Interrupted' if was else 'Hearing','listening')
            if was:bar.alert('Listening, Sir.')
        elif k=='thinking':a.capturing=False;bar.indicate('Processing','thinking')
        elif k=='unclear':
            a.capturing=False;bar.indicate('Waiting','idle')
            bar.alert('I missed that. Please try again, Sir.')
        elif k=='final':
            a.capturing=False
            text,decision=v;q=norm(text);intent=route(text)
            if intent=='stop_listening':bar.mute_mic();bar.alert('Microphone off, Sir.');return
            if intent=='cancel_action' or q in ('shut up','stop there','one second','let me think'):
                if q not in ('wait','hold on','one second','let me think'):self.interrupted=None
                a.world.meter.mark('pause' if q in ('wait','hold on','one second','let me think') else 'voice.stop',self.turn)
                bar.stop();bar.indicate('Waiting','idle');return
            if decision=='ANY_SPEAKER' and not a.any_speaker:
                bar.indicate('Waiting','idle');return
            if decision in ('UNKNOWN_SPEAKER','UNCERTAIN_IDENTITY','VERIFICATION_ENGINE_ERROR'):
                bar.indicate('Waiting','idle');bar.alert('Voice unverified. No action taken.');return
            if decision!='OWNER_MATCH' and self.a.tts.last_line and now()-self.ref.last<3. and q in norm(self.a.tts.last_line):
                bar.indicate('Waiting','idle');return
            a.speaker_hint='matched' if decision=='OWNER_MATCH' else ''
            if q in ('okay','yeah','hmm','right','i see','continue','go on','finish what you were saying','where were you') and self.interrupted:
                topic,spoken,rest,complete=self.interrupted;self.interrupted=None
                if rest and complete:
                    nxt=a.new('conversation');nxt.subject=topic;nxt.generated=rest;nxt.complete=True
                    a.reply(nxt,rest);return
                nxt=a.new('conversation');nxt.live=True
                a.world.meter.mark('resume',nxt)
                msgs=[dict(role='system',content='You are JUDAS. Address the owner as Sir. Continue the interrupted explanation in two sentences from the last spoken point without restarting. No actions or tools.'),dict(role='user',content=topic),dict(role='assistant',content=spoken or 'I was interrupted.'),dict(role='user',content='Go on.')]
                threading.Thread(target=a.generate,args=(nxt,msgs,topic),daemon=True).start();return
            elif self.interrupted and decision!='OWNER_MATCH' and len(q.split())<=1 and not intent:
                # A very short unclear interruption is safe to pause on, never to act on.
                a.world.meter.mark('pause.unclear',self.turn)
                bar.stop();bar.indicate('Waiting','idle')
                bar.alert('Paused, Sir. I missed that word. Say “continue” or try again.');return
            elif self.interrupted and re.search(r'\b(?:it|that|differently|explain|simpler|beginner|instead)\b',q):
                topic,spoken,_,_=self.interrupted
                a.live_history=[(topic,spoken)]
                text=re.sub(r'^(?:wait|no|actually)[, ]+','',text,flags=re.I)
                self.interrupted=None
            if q in ('okay','yeah','hmm','right','i see','yes','no'):
                bar.indicate('Waiting','idle');return
            if q in ('open','close','back','next','here','there'):
                bar.alert('Which target, Sir?');bar.indicate('Waiting','idle');return
            text=re.sub(r'^.+?\bactually[, ]+(?=(?:open|switch|go to|show|close) )','',text,flags=re.I)
            if q.startswith(('actually ','actually,','no ','no,','i meant ','instead ')):self.interrupted=None
            a.active_voice=True
            a.submit(text,True,decision=='OWNER_MATCH',live=True)
        bar.controls()
