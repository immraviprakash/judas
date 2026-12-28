"""Session-scoped voice checks. No microphone on panel open. No audio or scores persisted."""
from widgets import *
from guard102 import State,profile,compare,MINIMUM,THRESHOLD,challenge,phrase,REASONS
from voice import rms,trim
from inference import Token,Stopped
from PySide6.QtCore import QRegularExpression
from PySide6.QtGui import QRegularExpressionValidator
import time,uuid,threading,numpy as np
def secret_field(hint):
    w=QLineEdit();w.setEchoMode(QLineEdit.Password);w.setPlaceholderText(hint);w.setMaxLength(3)
    w.setValidator(QRegularExpressionValidator(QRegularExpression('[0-9]{0,3}'),w))
    w.setContextMenuPolicy(Qt.NoContextMenu)
    return w
def pin_setup(parent,a):
    d=QDialog(parent);d.setWindowTitle('JUDAS   ·   Backup PIN');d.setFixedWidth(372)
    v=QVBoxLayout(d);v.setSpacing(12);v.setContentsMargins(22,20,22,21)
    v.addWidget(label('Backup PIN','section'))
    v.addWidget(note('Experimental three-digit app PIN. Choose a separate code. Never enter your Windows PIN.'))
    old=secret_field('Current backup PIN');new=secret_field('New backup PIN');again=secret_field('Confirm backup PIN')
    if a.gate.configured():v.addWidget(old)
    msg=note('');v.addWidget(new);v.addWidget(again);v.addWidget(msg)
    def save():
        try:
            a.gate.setup(new.text(),again.text(),old.text());d.accept()
        except ValueError as e:msg.setText(str(e))
        except Exception:msg.setText('Could not save the backup PIN.')
        finally:
            for w in (old,new,again):w.clear()
    again.returnPressed.connect(save)
    v.addLayout(row(button('Cancel',d.reject),None,button('Save PIN',save,'mint')))
    d.exec();d.deleteLater()
def device(a):
    try:
        import sounddevice as sd
        d=sd.query_devices(a.cfg['input'],'input')
        return ('Default · ' if a.cfg['input'] is None else '')+d['name']+' · '+str(int(d['default_samplerate']))+' Hz → 16 kHz mono'
    except Exception:return 'Microphone unavailable'
def dbfs(r):return f'{20*np.log10(max(r,1.e-6)):.0f} dBFS'
def process(a,t,b,words):
    start=time.monotonic();r=dict(decision='VERIFICATION_ENGINE_ERROR',duration=0.,score=None,quality='Unchecked',transcript='Not required',challenge_ok=False)
    def end(key,msg=None):
        r.update(decision=key,reason=msg or REASONS[key],ms=round(1000*(time.monotonic()-start)))
        return r
    if not len(b) or b.ndim!=1 or not np.isfinite(b).all():return end('INSUFFICIENT_SPEECH','Invalid audio input.')
    r['quality']='Level '+dbfs(rms(b))
    if np.mean(np.abs(b)>.99)>.018:return end('EXCESSIVE_BACKGROUND_NOISE','Audio is clipping. Move farther from the microphone.')
    try:x=trim(b)
    except ValueError as e:return end('EXCESSIVE_BACKGROUND_NOISE' if 'noise' in str(e) else 'INSUFFICIENT_SPEECH',str(e))
    r['duration']=len(x)/16000
    if len(x)<MINIMUM*16000:return end('INSUFFICIENT_SPEECH')
    levels=np.mean(x[:len(x)//320*320].reshape(-1,320)**2,axis=1)
    if np.percentile(levels,87)<7*max(np.percentile(levels,10),1e-7):return end('EXCESSIVE_BACKGROUND_NOISE')
    r['quality']+=' · usable'
    with a.asr.lock:
        t.check()
        key,r['score']=compare(x,profile(a.db),a.asr.speaker)
        a.asr.last=time.monotonic()
        if words:
            t.check()
            try:
                r['challenge_ok']=phrase(a.asr.decode(x))==phrase(words)
                r['transcript']='Phrase matched' if r['challenge_ok'] else 'Phrase mismatch'
            except Exception:r['transcript']='Could not transcribe challenge'
            if key=='OWNER_MATCH' and not r['challenge_ok']:return end(key,'Speaker matched. Phrase not confirmed. Try again.')
    return end(key)

class Check(QDialog):
    update_signal=Signal(object)
    def __init__(self,parent,bar,locked=False):
        super().__init__(parent,Qt.Dialog|Qt.WindowStaysOnTopHint)
        self.bar=bar;self.a=a=bar.a;self.locked=locked;self.g=a.gate;self.session=self.g.session
        self.token=None;self.done_ok=False;self.frame=None;self.round=None;self.words='';self.timer=QTimer(self)
        self.update_signal.connect(self.observe,Qt.QueuedConnection)
        self.setWindowTitle('JUDAS   ·   '+('Application lock demo' if locked else 'Test my voice'))
        self.setFixedWidth(468);self.setModal(True)
        v=QVBoxLayout(self);v.setContentsMargins(22,16,22,17);v.setSpacing(9)
        v.setSizeConstraint(QVBoxLayout.SetFixedSize)
        head=label('JUDAS   /   SAFETY LOCK' if locked else 'Test my voice','section')
        head.setFixedWidth(424);self.title=head
        if locked:
            head.setAlignment(Qt.AlignCenter);v.addWidget(head)
            caption=note('Application demo only   ·   Windows stays accessible');caption.setAlignment(Qt.AlignCenter);v.addWidget(caption)
            self.portrait=label('');self.portrait.setAlignment(Qt.AlignCenter);self.portrait.setFixedHeight(207)
            self.portrait.setPixmap(bar.icon.pixmap(124,124));v.addWidget(self.portrait)
            self.timer.timeout.connect(self.draw_actor);self.timer.start(90)
        else:
            v.addWidget(head)
            v.addWidget(note(('Enrolled' if profile(a.db) is not None else 'Profile unavailable')+'   ·   WeSpeaker ResNet34 LM   ·   ONNX CPU\nCosine threshold > 0.48   ·   Two seconds of speech minimum'))
            v.addWidget(note(device(a)))
        self.status=note('Waiting for identity verification.' if locked else 'Speak a new sentence for 3–6 seconds. This test never unlocks JUDAS or changes enrollment.','live')
        self.status.setAlignment(Qt.AlignCenter);v.addWidget(self.status)
        self.prompt=note('');v.addWidget(self.prompt);self.prompt.hide()
        self.level=QProgressBar();self.level.setTextVisible(False);self.level.setFixedHeight(6);v.addWidget(self.level)
        self.live=label('Mic off   ·   No capture','sub');v.addWidget(self.live)
        self.start_btn=button('Verify my voice' if locked else 'Start test',lambda:self.start('natural'),'mint')
        self.challenge_btn=button('Challenge mode' if locked else 'Test challenge mode',self.prepare_challenge)
        v.addLayout(row(self.start_btn,self.challenge_btn))
        self.mute=button('Mute mic',self.cancel_capture)
        if locked:
            self.pinbtn=button('Enter backup PIN',self.pin_mode)
            v.addLayout(row(self.pinbtn,self.mute))
            self.pin=secret_field('Three digits · press Enter')
            self.pin.returnPressed.connect(self.submit_pin);v.addWidget(self.pin);self.pin.hide()
            v.addWidget(note('Verify starts a single mic capture. No replay protection is guaranteed. Exit closes JUDAS.'))
            v.addWidget(button('Exit demonstration',self.reject,'bare'))
        else:
            self.details=note('Speech duration —   ·   Quality —\nTranscription off   ·   Similarity —   ·   Processing —')
            v.addWidget(self.details);v.addLayout(row(button('Recalibrate microphone',self.calibration),self.mute))
            v.addWidget(note('Previous tests · decisions only, held for this session. No recordings or transcripts saved.'))
            self.history=QPlainTextEdit();self.history.setReadOnly(True);self.history.setFixedHeight(75);v.addWidget(self.history);self.refresh()
            v.addLayout(row(button('Clear history',self.clear_history),button('Manage enrollment',self.manage),None,button('Done',self.accept)))
            v.addWidget(note('Start test enables one mic capture. Challenge checks both voice and the exact displayed phrase. Scores are not probabilities.'))
    def refresh(self):self.history.setPlainText('\n'.join(self.bar.test_history[-10:][::-1]))
    def clear_history(self):self.bar.test_history.clear();self.refresh()
    def manage(self):
        self.cancel_capture()
        if profile(self.a.db) is not None:self.status.setText('Enrollment protected. Testing cannot replace it. No re-enrollment needed.')
        else:self.bar.enroll_voice()
    def draw_actor(self):
        pet=self.bar.pet
        if not pet.proc:return
        if not self.frame and pet.status.get('locked') and pet.status.get('state')=='safety' and pet.status.get('suit')==0 and pet.status.get('settled'):
            self.frame=pet.snapshot()
        if self.frame and pet.status.get('frame')==self.frame:
            p=QPixmap()
            try:data=pet.path.with_suffix('.png').read_bytes()
            except OSError:return
            if p.loadFromData(data):
                self.portrait.setPixmap(p.scaledToHeight(207,Qt.SmoothTransformation));self.timer.stop()
    def cancel_capture(self):
        if self.token:self.token.stop()
        self.token=None;self.a.mic.mute()
        if self.locked and self.g.session==self.session:self.g.invalidate()
        self.live.setText('Mic off   ·   No capture');self.level.setValue(0)
        self.start_btn.setEnabled(True);self.challenge_btn.setEnabled(True)
        self.challenge_btn.setText('Challenge mode' if self.locked else 'Test challenge mode')
        self.words='';self.prompt.hide();self.status.setText('Microphone off.')
        if self.locked:self.pin.clear();self.pin.hide()
    def calibration(self):
        self.cancel_capture();self.start('calibrate')
    def prepare_challenge(self):
        if self.words:self.start('challenge');return
        self.cancel_capture();self.words=challenge()
        self.prompt.setText('Read slowly after clicking Record challenge\n“'+self.words+'”');self.prompt.show()
        self.status.setText('Fresh phrase ready.');self.challenge_btn.setText('Record challenge')
    def start(self,mode):
        if self.token or self.a.closed or self.locked!=self.g.perm.locked:return
        if self.locked and self.g.session!=self.session:return
        if self.locked:
            self.a.current.stop()
            self.a.tts.cancel()
        if self.a.tts.active:self.status.setText('Wait for playback to finish.');return
        if mode!='challenge':self.words='';self.prompt.hide()
        words=self.words
        if self.locked:
            self.pin.clear();self.pin.hide()
            self.round=self.g.begin(words)
        t=Token(uuid.uuid4().hex);self.token=t
        self.a.mic.enabled=True
        self.live.setText('Mic starting…');self.status.setText('Stay quiet for two seconds.' if mode=='calibrate' else 'Speak now. Pause when finished.')
        self.start_btn.setEnabled(False);self.challenge_btn.setEnabled(False)
        work(self.worker,t,mode,words)
    def worker(self,t,mode,words):
        def post(k,v=None):
            if not t.kill.is_set() and k!='voice.partial_buffer':self.update_signal.emit((t,k,v))
        try:
            b=self.a.mic.record(t,self.a.cfg['input'],threading.Event(),post,calibrate=mode=='calibrate')
            t.check();post('verifying')
            if mode=='calibrate':
                floor=float(np.median([rms(x) for x in np.array_split(b,30)]))
                post('calibration',floor);return
            try:result=process(self.a,t,b,words)
            except Stopped:return
            except Exception:result=dict(decision='VERIFICATION_ENGINE_ERROR',reason=REASONS['VERIFICATION_ENGINE_ERROR'])
            post('result',result)
        except Stopped:pass
        except Exception:post('result',dict(decision='MICROPHONE_UNAVAILABLE',reason=REASONS['MICROPHONE_UNAVAILABLE']))
    def observe(self,data):
        t,k,r=data
        if self.token is not t or t.kill.is_set() or self.a.closed:return
        if self.locked and not self.g.current(self.round):return
        if k=='microphone.capturing':self.live.setText('Mic live · waiting for speech')
        if k=='voice.level':self.level.setValue(int(100*r))
        if k=='meter':self.live.setText(('Mic live · speech' if r[0] else 'Mic live · quiet')+'   ·   Floor '+dbfs(r[1]))
        if k=='verifying':
            self.a.mic.mute();self.live.setText('Mic off · processing');self.status.setText('Verifying your voice…')
            if self.locked:self.g.state=State.VERIFYING_VOICE
        if k not in ('result','calibration'):return
        self.a.mic.mute();self.token=None;self.level.setValue(0);self.live.setText('Mic off · capture ended')
        self.start_btn.setEnabled(True);self.start_btn.setText('Retry verification' if self.locked else 'Test another sentence')
        self.challenge_btn.setEnabled(True);self.challenge_btn.setText('Challenge mode' if self.locked else 'Test challenge mode')
        self.prompt.hide();self.words=''
        if k=='calibration':
            if not np.isfinite(r) or r>.018 or r<.000001:self.status.setText('No reliable quiet baseline. Check the input and retry.');return
            self.a.mic.floor=max(.001,min(.008,r));self.a.cfg['noise_floor']=self.a.mic.floor;self.a.save()
            self.status.setText('Quiet baseline saved · '+dbfs(r));return
        self.status.setText(r['reason'])
        if self.locked:
            if self.g.state==State.CAPTURING_VOICE and r.get('decision')=='MICROPHONE_UNAVAILABLE':self.g.state=State.VERIFYING_VOICE
            if self.g.complete(self.round,r):self.success(True)
            return
        score='—' if r.get('score') is None else f"{r['score']:.3f}"
        self.details.setText(f"{r['decision']}   ·   Speech {r.get('duration',0):.2f} s   ·   {r.get('quality','—')}\nTranscription {r.get('transcript','—')}   ·   Cosine {score}   ·   {r.get('ms',0)} ms")
        self.bar.test_history.append(r['decision']+'   ·   '+r['reason']);del self.bar.test_history[:-10];self.refresh()
    def pin_mode(self):
        self.cancel_capture()
        if not self.g.configured():self.status.setText('Set up your backup PIN under Settings → Voice before locking.');return
        self.g.state=State.PIN_ENTRY;self.pin.show();self.pin.setFocus();self.status.setText('Backup PIN · press Enter to submit.')
    def submit_pin(self):
        if not self.pin.hasFocus():return
        code=self.pin.text();self.pin.clear()
        try:
            if self.g.pin(self.session,code):self.success(False)
        except ValueError as e:self.status.setText(str(e))
        except Exception:self.status.setText('Verification failed. Try again.')
    def success(self,voice):
        if not self.g.unlock():return
        self.done_ok=True;self.accept();self.bar.unlock_reaction(voice)
    def done(self,result):
        self.timer.stop();self.cancel_capture()
        super().done(result)
        if self.locked and not self.done_ok and not self.bar.quitting:
            self.g.state=State.RECOVERY;self.bar.exit_app()
