import bootstrap
from bootstrap import ROOT,GODOT,CREATE_NO_WINDOW
import json,os,time,subprocess,secrets

class Character:
    def __init__(self,settings):
        self.proc=None
        self.packet=dict(pose='idle',amp=0.,stamp=0,seq=0,cue=0,**{k:settings[k] for k in ('size','top','eco','x','y') if k in settings})
        self.clicks=0;self.last=0;self.status={}
        self.path=ROOT/'data'/('live-'+secrets.token_hex(12))
        self.out=self.path.with_suffix('.out')
    def start(self):
        if self.proc and self.proc.poll() is None:return
        self.packet.pop('armor',None);self.packet.pop('frame',None);self.status={}
        self.packet['quit']=False
        self.clicks=0
        self.out.unlink(missing_ok=True)
        self.send()
        self.proc=subprocess.Popen([str(GODOT),'--path',str(ROOT/'character'),'--log-file',str(ROOT/'data/character.log'),'res://live.tscn','--','--desktop'],
            env=dict(os.environ,JUDAS_CHANNEL=str(self.path)),cwd=ROOT/'character',stdin=subprocess.DEVNULL,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,creationflags=CREATE_NO_WINDOW)
    def send(self,pose=None,amp=0.,armor=None):
        if pose and self.packet['pose']!=pose:
            self.packet['stamp']+=1
            self.packet['pose']=pose
        if armor:self.packet.update(armor=armor,cue=self.packet['cue']+1)
        self.packet['amp']=round(amp,3)
        self.packet['seq']+=1
        self.last=time.monotonic()
        tmp=self.path.with_suffix('.tmp')
        try:
            tmp.write_text(json.dumps(self.packet),encoding='utf8')
            os.replace(tmp,self.path)
        except OSError:self.last=0
    def poll(self):
        if not self.proc:return False
        if self.proc.poll() is not None:
            self.proc=None
            raise RuntimeError('Character unavailable. Text and voice still work.')
        if time.monotonic()-self.last>3:self.send(amp=self.packet['amp'])
        try:
            self.status=json.loads(self.out.read_text())
            for k in ('x','y','size'):self.packet[k]=int(self.status[k])
            click=self.status['click']!=self.clicks
            self.clicks=self.status['click']
            return click
        except (OSError,ValueError,KeyError):return False
    def snapshot(self):
        self.packet['frame']=self.packet.get('frame',0)+1
        self.send()
        return self.packet['frame']
    def reached(self,cue,op):
        s=self.status
        if s.get('cue')!=cue or s.get('locked') or s.get('mode')!='':return False
        return (s.get('suit'),s.get('seal'))=={'on':(1,1),'close':(1,1),'off':(0,0),'open':(1,0)}[op]
    def hide(self):
        if self.proc:
            self.packet['quit']=True;self.send()
            try:self.proc.wait(.75)
            except subprocess.TimeoutExpired:return
            self.proc=None
    def close(self):
        self.hide()
        for f in (self.path,self.out,self.path.with_suffix('.png'),self.path.with_suffix('.tmp')):
            try:f.unlink(missing_ok=True)
            except OSError:pass
