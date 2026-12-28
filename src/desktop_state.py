"""Session-only reference resolver. Model proposals never acquire authority."""
import os,re,time,json,ctypes,threading,collections
from dataclasses import dataclass
from windows_tools import gui,identity,windows,norm,private,Denied,Missing
import win32api
from intents102 import clean,route,REGISTRY,NAME,VISUAL
from desktop20 import canonical,matching,eligible
from files20 import Action
from bootstrap import ROOT
now=time.monotonic
WEB={'chatgpt':'https://chatgpt.com/','youtube':'https://www.youtube.com/','github':'https://github.com/','gmail':'https://mail.google.com/','spotify':'https://open.spotify.com/','discord':'https://discord.com/app','google':'https://www.google.com/'}
COMMANDS=json.loads((ROOT/'identity/context21.json').read_text(encoding='utf8'))
def stamp(h):
    if not gui.IsWindow(h):raise Missing('Window unavailable.')
    r=gui.GetWindowRect(h);monitor=win32api.MonitorFromWindow(h,2)
    return (identity(h),r,win32api.GetMonitorInfo(monitor)['Device'],ctypes.windll.user32.GetDpiForWindow(ctypes.c_void_p(h)))
@dataclass(frozen=True)
class Target:
    objective:str
    name:str
    form:str
    hwnd:int
    owner:tuple
    verified:bool
    at:float
    def valid(self):
        return now()-self.at<240 and (not self.hwnd or identity(self.hwnd)==self.owner)
@dataclass(frozen=True)
class Intent:
    action:str
    target:str=''
    form:str=''
    correction:bool=False
    review:bool=False
class Timing:
    def __init__(self):
        self.rows=collections.deque(maxlen=700);self.start=now()
    def mark(self,k,t=None,at=None):
        self.rows.append((round(1000*((at or now())-self.start),2),k,getattr(t,'id','')[:8]))
class World:
    def __init__(self,a):
        self.a=a;self.history=collections.deque(maxlen=18);self.meter=Timing()
        self.pending=None;self.recent=None;self.previous_tab=None;self.tab=None
        self.character={};self.foreground=None;self.open=[];self.transient=None
        self.operation=threading.Lock();self.last_command='';self.last_question=''
    def clear(self):
        self.history.clear();self.pending=self.recent=self.tab=self.previous_tab=self.transient=None
        self.open=[];self.foreground=None;self.last_question=''
    def refresh(self,window=0):
        h=gui.GetForegroundWindow()
        self.open=[(w,n,p) for w,n,p in windows() if p!=os.getpid()][:100]
        self.foreground=next((w for w in self.open if w[0]==h),None)
        self.transient=None
        if window and self.a.scope.handle==window:self.transient=(stamp(window),gui.GetWindowText(window)[:110],bool(gui.IsIconic(window)))
    def record(self,t,op,name,form,h=0,verified=True):
        if t!=self.a.current or t.kill.is_set() or self.a.perm.locked:return
        self.history.append(Target(op,name,form,h,identity(h) if h else (),verified,now()))
        self.meter.mark('verified' if verified else 'unconfirmed',t)
        if form in ('desktop','browser','folder'):
            self.recent=(name,form,now());self.pending=None
    def last(self):
        return next((r for r in reversed(self.history) if r.verified and r.form in ('browser','desktop','folder') and r.valid()),None)
    def context(self):
        a=self.a;r=self.last()
        return ' Session snapshot '+json.dumps(dict(previous=(r.name,r.form) if r else None,character=self.character,mic=a.mic.enabled,window_permission=bool(a.scope.handle or a.task_scope),voice=a.speaker_hint or 'unchecked',model=a.model.name,task=a.taskname,registered=list(REGISTRY)),ensure_ascii=True)[:850]
    def resolve(self,user):
        q=clean(user);x=re.sub(r'^(?:(?:okay|ok|hey|um|uh|please|well|so|alright|'+NAME+r') )+','',q)
        x=re.sub(r'^(?:could|would|can) you (?:please )?','',x).removesuffix(' please')
        if re.search(r"\b(?:don't|never|avoid|do not|dont|would happen|what if|suppose|imagine|if i|explain how)\b",x) and not re.search(r"where are you$|(?:can't|don't|cannot) see you$",x):return
        if x in ('what application did you just open','what app did you just open','what did you just open','which app did you open','what was the last application'):return Intent('recall')
        if re.search(r"(?:where are you|where is judas|where are you on (?:my|the) screen|(?:can't|don't|cannot) see you|where is your character)$",x):return Intent('locate')
        if x in ('show judas','restore judas','restore character','show yourself','show character','show the character'):return Intent('restore')
        if x in ('hide judas','hide yourself','hide character','hide the character'):return Intent('hide')
        if x in ('focus judas','show command bar','bring up judas'):return Intent('focus')
        if m:=re.fullmatch(r'(?:move|go|move yourself|move judas|move the character) (?:to )?(?:the )?(top left|top right|bottom left|bottom right|center|centre)(?: corner)?',x):return Intent('move',m[1])
        if x in ('what mode are you in','what model are you using','what are you doing','what is your status','are you listening','is the microphone on','can you see my screen','are you visible','are you in power mode'):return Intent('status')
        if x in ('refresh apps','refresh installed apps','refresh applications'):return Intent('refresh')
        if x in ('previous tab','the previous tab','no the previous tab','go back to the previous tab','switch to the previous tab','go back a tab'):return Intent('tab')
        if x in ('open the previous one','switch to the previous app','the previous one','the application we were using','the other one','bring back my coding application','the folder i opened'):
            matches=[r for r in reversed(self.history) if r.verified and r.valid() and r.form in ('desktop','folder','browser')]
            if 'coding' in x:matches=[r for r in matches if r.name in ('visual studio code','pycharm','visual studio')]
            elif 'folder' in x:matches=[r for r in matches if r.form=='folder']
            elif matches:matches=[r for r in matches if r.name!=matches[0].name or r.form!=matches[0].form]
            return Intent('switch',matches[0].name,matches[0].form,True) if matches else Intent('ask','Which application do you mean, Sir?')
        # Decompose a command into its subject, medium, optional correction and reference.
        fix=bool(re.match(r'^(?:no |actually |i meant |instead |not that |wait |the (?:browser|desktop|web) )',x))
        x=re.sub(r'^(?:(?:no|actually|wait|instead|i meant|i mean|not that one|not that|okay|please) )+','',x).removesuffix(' instead')
        x=re.sub(r'^(?:open )?(?:um |uh )*actually (?:please )?','',x)
        if x in ('not that one','not that','no not that one'):return Intent('ask','Which one should I use, Sir?')
        if 'juice' in x and re.fullmatch(r'(?:give|bring|add|send|pour|feed) (?:me |us |this |it )?(?:a little |some |more )?juice(?: (?:to|for|on) (?:this|me|yourself|it|judas))?',x):
            return Intent(COMMANDS['juice'])
        if re.fullmatch(r'(?:open |bring up |i need )(?:something|somewhere|an app|a place)(?: i can| to| for)? (?:calculate|write|jot|take notes|do math)\b.*',x):
            return Intent('switch','calculator' if re.search('calculate|math',x) else 'notepad','desktop')
        if re.search(r'\b(?:what|why|how|if|should|could i|tell me|explain|is it)\b',x):return
        verb=re.match(r'^(?:open|launch|start|go to|switch to|focus|bring up|bring back|take me to|pull up) ',x)
        if verb:x=x[verb.end():]
        x=x.removeprefix('the ').removeprefix('my ')
        x=re.sub(r'\b(browser|desktop|web) (?:won|1|ones)$',r'\1 one',x)
        mode=''
        if m:=re.search(r'(?:^| )(?:in (?:the )?|on (?:the )?)?(browser|web|desktop|chrome)(?: one| version| app| application)?$',x):
            if x not in ('chrome','desktop'):
                mode='desktop' if m[1]=='desktop' else 'browser'
                x=x[:m.start()].strip()
        if x in ('it','that','this','that one','the same app') or not x and mode:
            if not self.recent or now()-self.recent[2]>240:return Intent('ask','Which app do you mean, Sir?')
            x=self.recent[0];mode=mode or self.recent[1];fix=True
        key=canonical(x.replace('chat gpt','chatgpt').replace('chat g p t','chatgpt').replace('you tube','youtube'))
        if not (verb or fix or mode):return
        if key in ('desktop','downloads','pictures','documents','browser','preferred browser','my preferred browser') or ' project' in key or ' then ' in key:return
        if key in WEB and (mode=='browser' or not mode and key not in ('chatgpt','spotify','discord')):return Intent('switch',key,'browser',fix)
        if mode=='browser':return Intent('ask','Which web address should I open, Sir?')
        if key in ('chatgpt','chrome','edge','notepad','file explorer','calculator','visual studio code','godot','blender','codex','discord','spotify','settings','task manager') or key in self.a.apps.records:
            if verb and verb[0] in ('focus ','switch to ') and not mode and not fix:return
            return Intent('switch',key,'desktop',fix)
        if fix and not verb and len(key.split())<5:return Intent('ask','Which app or version do you mean, Sir?')
    def semantic(self,t,user):
        # Read-only nomination. Always require a specific review before a proposed launch.
        choices=['none','calculator','notepad','visual studio code','file explorer','chrome']
        schema={'type':'object','properties':{'target':{'type':'string','enum':choices}},'required':['target'],'additionalProperties':False}
        msgs=[dict(role='system',content='Choose a local application only if directly asked to open a suitable app. Questions, hypothetical requests and negations must map to none.'),dict(role='user',content=user[:320])]
        data=json.loads(''.join(self.a.model.stream(msgs,t,45,schema=schema)))
        if type(data)!=dict or set(data)!={'target'} or data['target'] not in choices[1:]:raise Missing('What app would you like to open, Sir?')
        return data['target']
