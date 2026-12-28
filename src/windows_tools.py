"""A closed vocabulary of requested operations. There is no command interpreter."""
import bootstrap
import re, os, time, datetime, shutil, subprocess, urllib.parse, ctypes, math, json
import win32gui as gui, win32con as wc, win32process, psutil, pythoncom
from dataclasses import dataclass,asdict
from pathlib import Path
from bootstrap import HOME,ROOT,CREATE_NO_WINDOW
from inference import Stopped
from win32com.shell import shell,shellcon

WIN=Path(os.environ["SystemRoot"])
def first(*paths):
    return next((Path(p) for p in paths if Path(p).is_file()),None)
APPS={
 'calculator':WIN/'System32/calc.exe','notepad':WIN/'System32/notepad.exe',
 'chrome':first('C:/Program Files/Google/Chrome/Application/chrome.exe',HOME/'AppData/Local/Google/Chrome/Application/chrome.exe'),
 'edge':first('C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe','C:/Program Files/Microsoft/Edge/Application/msedge.exe'),
 'file explorer':WIN/'explorer.exe'}
IMAGES={'calculator':('calculatorapp.exe','calculator.exe','calc.exe'),'notepad':('notepad.exe',),
 'chrome':('chrome.exe',),'edge':('msedge.exe',),'file explorer':('explorer.exe',)}
FOLDERS={'downloads':'Downloads','desktop':'Desktop','documents':'Documents','pictures':'Pictures'}
SITES={'youtube':'https://www.youtube.com/','wikipedia':'https://www.wikipedia.org/','google':'https://www.google.com/','github':'https://github.com/'}
@dataclass(frozen=True)
class Spec:
    level:int
    description:str
    verify:str
    args:str='none'
    precondition:str='Requested explicitly, unlocked, current task'
    timeout:float=6.
    output:str='Verified, nonempty status string'
    cancellation:str='Check before action and each verification. Never retry a write.'
    error:str='Stop on failure and explain what could not be verified.'
TOOLS={}
def register(name,level,desc,verify,args='none'):
    TOOLS[name]=Spec(level,desc,verify,args)
for name in ('time','date','cpu','memory','gpu','battery','storage','top','apps','pdfs'):
    register(name,1,'Read '+name,'Fresh local result or explicit sensor unavailable')
for name in (*APPS,*FOLDERS):
    register('open_'+name.replace(' ','_'),2,'Open '+name,'Visible process window or canonical Explorer path')
for name in ('focus','minimize','maximize','restore'):
    register(name,2,name+' the last verified window','Same live HWND and process, then check state')
for name in SITES:register('site_'+name,3,'Request '+name,'Browser window only. Page load is unverified.')
register('search',3,'Send a search to the default browser','Browser window only. Results are unverified.','plain query, 1–180 characters')
@dataclass(frozen=True)
class Step:
    name:str
    arg:str=''
class Denied(Exception):pass
class Missing(Exception):pass

def norm(user):
    x=re.sub(r'\s+',' ',user.strip().lower().replace('’',"'")).strip(' .?!,')
    x=re.sub(r'^(?:(?:hey |hi )?judas[, ]+|please |(?:can|could|would) you (?:please )?)+','',x)
    x=re.sub(r'^actually,? (open|start|launch) (.+?) instead$',r'\1 \2',x)
    return x.removesuffix(' please').strip(' ,')
def private(s):
    return bool(re.search(r'password|passcode|secret|credential|access.?token|api[ _-]?key|otp\b|auth(?:entication)? code|one.time|pin\b|bearer |\d{5,}|sk-[a-z0-9_-]{10,}',s,re.I))
def banned(s):
    return private(s) or bool(re.search(r'\b(admin(?:istrator)?|uac|regedit|registry|powershell|shell|cmd(?:\.exe)?|sudo|terminal command|shut ?down|reboot|restart|delete|erase|uninstall|install|remove files?|format drive|kill|terminate|disable antivirus|send (?:an? )?(?:email|message)|transfer money|bypass|elevat\w*|execute|run (a |the )?(script|command|python)|type into|click|invoke|firewall)\b|[;&|<>]|://|[a-z]:\\',s,re.I))
CANCEL={"no, leave it. i'll do it myself","no, leave it","leave it. i'll do it myself","actually, wait","cancel the current action","cancel my request","no, never mind","cancel that","stop that now",'stop','stop speaking','wait','hold on','cancel','cancel that','cancel task','leave it','actually, leave it','let me explain','no, i meant something else',"that's enough",'enough','never mind','nevermind','stop looking at my screen','stop observing'}
QUERIES={
 'time':r"(?:time now|check the time|check the clock|what time is it|what(?:'s| is) (?:the )?(?:current )?time(?: is it)?|time|tell me the time)",
 'date':r"(?:date|what(?:'s| is) (?:today's |the )?date(?: today)?|what day is it)",
 'cpu':r"(?:what(?:'s| is) (?:my |the )?cpu usage|cpu(?: usage)?|how much cpu am i using)",
 'memory':r"(?:check (?:my )?(?:ram|memory) usage|how much (?:ram|memory) (?:am i using|is (?:used|available|in use))|(?:my )?(?:ram|memory)(?: usage)?|what(?:'s| is) my (?:ram|memory) usage)",
 'gpu':r"(?:gpu(?: usage| temperature)?|what(?:'s| is) my gpu usage)",
 'battery':r"(?:(?:check )?battery(?: status)?|is (?:my |the )?(?:laptop|battery) charging|how much battery (?:is )?left)",
 'storage':r"(?:storage|disk space|how much (?:storage|disk space|free space) (?:is available|is left|do i have)(?: on (?:my |the )?(?:laptop|computer))?)",
 'top':r"(?:how's my laptop doing|why is my laptop (?:struggling|slow)|(?:which|what) (?:app(?:lication)?|process) is (?:using|consuming) (?:the )?most (?:ram|memory)|what(?:'s| is) happening with my laptop|find which application is using the most memory)",
 'apps':r"(?:(?:list|show)(?: me)? (?:my )?(?:open|running) (?:windows|apps|applications)|what apps are (?:open|running))",
 'pdfs':r"(?:(?:how many pdf(?:s| files)|count (?:the )?pdfs)(?: are (?:there )?)? ?in (?:my )?downloads(?: folder)?)"}
def plan(user,preferred=''):
    x=norm(user)
    if x in CANCEL:return ()
    if re.fullmatch(r"(?:time kya hua|what time now|what is time now|time now please)",x):return (Step('time'),)
    if re.fullmatch(r"(?:how much memory is in use|show memory consumption|ram kitna use ho raha hai|check ram|check memory)",x):return (Step('memory'),)
    if re.fullmatch(r"(?:what is eating up ram|my laptop is lagging\. which app is using most memory)",x):return (Step('top'),)
    if re.fullmatch(r"(?:show my charge level|how much battery left)",x):return (Step('battery'),)
    if re.fullmatch(r"(?:open downloads and count (?:the )?pdf files|show downloads then tell me how many pdfs are there|open the downloads directory then count all pdf files)",x):return (Step('open_downloads'),Step('pdfs'))
    if x=='count pdfs in downloads and open the folder':return (Step('pdfs'),Step('open_downloads'))
    if x=='calculator open karo':return (Step('open_calculator'),)
    if x=='edge khol do':return (Step('open_edge'),)
    if banned(x):raise Denied("That request is outside my permissions. I haven't run anything.")
    for k,v in QUERIES.items():
        if re.fullmatch(v,x):return (Step(k),)
    if re.fullmatch(r'open (?:my )?downloads(?: folder)?[,]? and (?:tell me how many pdf(?: files|s) (?:are )?(?:there|in it)|count (?:the )?pdf(?: files|s))',x):
        return Step('open_downloads'),Step('pdfs')
    if x in ('open my preferred browser','open my browser','open the preferred browser'):
        if preferred not in ('chrome','edge'):raise Missing('Which browser would you like, Chrome or Edge?')
        return (Step('open_'+preferred),)
    mo=re.fullmatch(r'(?:open|start|launch|show|bring up) (?:my |the )?(.*)',x)
    if mo:
        app=mo[1].removesuffix(' folder')
        app={'chrome browser':'chrome','windows notepad':'notepad','note pad':'notepad','notepad app':'notepad','microsoft edge':'edge','google chrome':'chrome','explorer':'file explorer','calc':'calculator','calculator app':'calculator','download':'downloads','my downloads':'downloads'}.get(app,app)
        if app in (*APPS,*FOLDERS):return (Step('open_'+app.replace(' ','_')),)
        if app in SITES:return (Step('site_'+app),)
        raise Missing('Which approved app or folder? Try Calculator, Notepad, Chrome, Edge or Downloads.')
    if re.fullmatch(r'bring (?:that|the|it)(?: window| app)? back',x):return (Step('restore'),)
    mo=re.fullmatch(r'(minimize|maximize|restore|focus) (?:(?:that|the|this|my) )?(?:application|window|app|it)',x)
    if mo:return (Step(mo[1]),)
    mo=re.fullmatch(r'search (?:the web|google) for (.{1,180})',x)
    if mo:return (Step('search',mo[1]),)
    if re.search(r'\b(?:open|launch|run|close|save|rename|move|type|upload|modify|download|send|write to|install|sign in|turn off|start|search the web)\b',x) and not x.startswith(('explain ','how do ','how can ','what is ')):
        raise Denied("I can only act on an exact supported request. I haven't taken that action.")
    return ()
class Permission:
    def __init__(self):self.locked=False
    def validate(self,step,request,preferred,idx,token,approved=False):
        token.check()
        if self.locked or type(step)!=Step or step.name not in TOOLS:raise Denied('Unknown or locked tool.')
        spec=TOOLS[step.name]
        if type(step.arg)!=str or (step.name!='search' and step.arg) or (step.name=='search' and not re.fullmatch(r'[\w .,+?\'"-]{1,180}',step.arg)):raise Denied('Unsupported arguments.')
        expected=plan(request,preferred)
        if not 0<=idx<len(expected) or step!=expected[idx]:raise Denied('That is outside this request.')
        if spec.level>3 or (spec.level==3 and not approved):raise Denied('Local confirmation required.')
        return spec

def gpu():
    exe=WIN/'System32/nvidia-smi.exe'
    result=subprocess.run([str(exe),'--query-gpu=utilization.gpu,memory.used,memory.total,temperature.gpu','--format=csv,noheader,nounits'],
                          capture_output=True,text=True,timeout=3,creationflags=CREATE_NO_WINDOW,check=True)
    return [int(x) for x in result.stdout.splitlines()[0].split(',')]
def folder(key):
    path=HOME/FOLDERS[key]
    if key!='downloads':
        path=Path(shell.SHGetFolderPath(0,{'desktop':16,'documents':5,'pictures':39}[key],0,0))
    if not path.is_dir() or str(path).startswith('\\\\') or path.is_symlink() or path.is_junction():raise Missing('The local folder is unavailable.')
    return path
def identity(hwnd):
    if not gui.IsWindow(hwnd):return ('',0)
    try:
        pid=win32process.GetWindowThreadProcessId(hwnd)[1]
        return psutil.Process(pid).name().lower(),pid
    except Exception:return ('',0)
def windows():
    found=[]
    def see(h,_):
        if gui.IsWindowVisible(h) and gui.GetWindowTextLength(h)>0 and not gui.GetWindow(h,wc.GW_OWNER):
            n,pid=identity(h)
            if n and (n!='explorer.exe' or gui.GetClassName(h)=='CabinetWClass'):found.append((h,n,pid))
        return True
    gui.EnumWindows(see,None)
    return found
def state_info(k):
    if k=='time':return datetime.datetime.now().strftime("It's %I:%M %p.").replace("It's 0","It's ")
    if k=='date':return datetime.datetime.now().strftime("Today is %A, %B %d, %Y.")
    if k=='memory':
        m=psutil.virtual_memory()
        return f"You're using {(m.total-m.available)/2**30:.1f} of {m.total/2**30:.1f} GiB of RAM."
    if k=='cpu':return f'CPU usage is {psutil.cpu_percent(interval=.12):.0f}%.'
    if k=='battery':
        b=psutil.sensors_battery()
        if b is None:raise Missing("Windows isn't reporting battery status.")
        return f'Battery is at {b.percent:.0f}% and '+('plugged in. Windows does not confirm active charging.' if b.power_plugged else 'running on battery.')
    if k=='storage':
        d=shutil.disk_usage('C:/')
        return f'C drive has {d.free/2**30:.1f} GiB free of {d.total/2**30:.1f} GiB.'
    if k=='gpu':
        u,m,total,temp=gpu()
        return f'GPU usage is {u}%, using {m} of {total} MiB, at {temp} degrees Celsius.'
    if k=='apps':return 'Visible apps include '+', '.join(sorted({n.removesuffix('.exe') for _,n,_ in windows()})[:20])+'.'
    if k=='top':
        totals={}
        for p in psutil.process_iter(['name','memory_info']):
            n=p.info['name'];m=p.info['memory_info']
            if n and m:totals[n]=totals.get(n,0)+m.rss
        if not totals:raise Missing('No process memory counters available.')
        name=max(totals,key=totals.get)
        return f"{name.removesuffix('.exe')} has the largest combined working set at {totals[name]/2**20:.0f} MiB. "+state_info('memory')
    if k=='pdfs':
        count=sum(1 for f in folder('downloads').iterdir() if f.suffix.lower()=='.pdf' and f.is_file())
        return f'{count} PDF files at the top level of Downloads.'
    raise Denied()
def explorer(path):
    from win32com.client import Dispatch
    for w in Dispatch("Shell.Application").Windows():
        try:
            if Path(w.Document.Folder.Self.Path)==path and gui.IsWindowVisible(w.HWND):return int(w.HWND)
        except Exception:pass
def run_step(step,token,last,verify,perform=True):
    """Receive only an already checked step. No shell, arbitrary path or injected input."""
    token.check()
    name=step.name
    if name not in TOOLS:raise Denied()
    spec=TOOLS[name];end=time.monotonic()+spec.timeout
    if spec.level==1:
        s=state_info(name);verify();token.check()
        if not s or time.monotonic()>end:raise Missing('No timely reading.')
        return s,last
    if not perform:raise Denied('Effects disabled in fixture.')
    def wait_for(probe):
        verify()
        while time.monotonic()<end:
            token.check()
            value=probe()
            if value:return value
            token.kill.wait(.09)
        raise Missing("I couldn't verify that window. I won't repeat the action.")
    if name.startswith('open_'):
        k=name[5:].replace('_',' ')
        path=folder(k) if k in FOLDERS else None
        exe=APPS['file explorer' if path else k]
        if not exe or not exe.is_file():raise Missing('That application is not installed in an approved location.')
        token.check()
        subprocess.Popen([str(exe)]+([str(path)] if path else []),cwd=WIN,close_fds=True)
        h=wait_for((lambda:explorer(path)) if path else (lambda:next((h for h,n,p in windows() if n in IMAGES[k] and not gui.IsIconic(h)),None)))
        return k.title()+' is open.',(h,*identity(h))
    if name in ('minimize','restore','focus','maximize'):
        if not last or identity(last[0])!=last[1:]:raise Missing('Which window? Ask me to open an approved app first.')
        h=last[0]
        if not any(last[1] in names for names in IMAGES.values()):raise Denied()
        token.check()
        ctypes.windll.user32.ShowWindowAsync(ctypes.c_void_p(h),{'minimize':6,'restore':9,'focus':9,'maximize':3}[name])
        if name=='focus':
            token.check();gui.SetForegroundWindow(h)
        wait_for(lambda: identity(h)==last[1:] and {'minimize':gui.IsIconic(h),'restore':not gui.IsIconic(h),'maximize':gui.GetWindowPlacement(h)[1]==3,'focus':gui.GetForegroundWindow()==h}[name])
        return {'minimize':'Window minimized.','restore':'Window restored.','maximize':'Window maximized.','focus':'Window focused.'}[name],last
    if spec.level==3:
        url=SITES[name[5:]] if name.startswith('site_') else 'https://www.google.com/search?'+urllib.parse.urlencode({'q':step.arg})
        token.check();os.startfile(url)
        wait_for(lambda:any(n in ('chrome.exe','msedge.exe','firefox.exe','brave.exe') for h,n,p in windows()))
        return 'A browser is open. I cannot verify the page contents.',last
    raise Denied()
