"""Desktop tasks originate in user turns. No model or observed content may create actions."""
import bootstrap
from bootstrap import GODOT,ROOT
import os,ctypes,time,re,subprocess,pythoncom,psutil,urllib.parse,winreg
import win32gui as gui,win32con as wc,win32api
from win32com.client import Dispatch
from windows_tools import APPS,IMAGES,SITES,WIN,TOOLS,norm,banned,private,identity,windows,Missing,Denied,Step,plan,run_step,state_info
from files20 import Action,safe
import files20
from inference import Stopped
from pathlib import Path
ALIASES={'vs code':'visual studio code','vscode':'visual studio code','code':'visual studio code','visual studio code':'visual studio code','calc':'calculator','explorer':'file explorer','google chrome':'chrome','chrome browser':'chrome','microsoft edge':'edge','note pad':'notepad','windows notepad':'notepad','taskmanager':'task manager','windows settings':'settings','chat gpt':'chatgpt','godot engine':'godot','discord app':'discord','spotify music':'spotify'}
PROC={'chrome':'chrome','edge':'msedge','notepad':'notepad','file explorer':'explorer','calculator':'calculatorapp','visual studio code':'code','settings':'systemsettings','task manager':'taskmgr','godot':GODOT.stem.lower()}
BLOCK=re.compile(r'(?i)(?:powershell|terminal|(?:^|\W)(?:cmd|pwsh|regedit|regsvr32|wscript|cscript|mshta|runas|rundll32|mmc|control|mstsc|shutdown|diskpart|conhost|wsl|bash|ssh|msiexec|pythonw?|node|javaw?|wt|lsass|winlogon|logonui|consent|credentialuibroker|lockapp|taskhostw|svchost|services|csrss|wininit|dwm|system|securityhealthsystray)(?:\W|$)|uninstall|installer|setup|command prompt|administrator|bitwarden|keepass|1password|lastpass|password|authenticator|remote desktop|judas)')
def canonical(k):
    k=k.lower().strip().removeprefix('the ').removeprefix('my ')
    return ALIASES.get(k,k)
def eligible(h):
    n,p=identity(h)
    return bool(n and p!=os.getpid() and not BLOCK.search(n) and not gui.GetWindowText(h).lower().startswith('judas'))
def focus(h,t):
    t.check()
    if not eligible(h):raise Denied('Protected or unavailable window.')
    if gui.IsIconic(h):ctypes.windll.user32.ShowWindowAsync(ctypes.c_void_p(h),9)
    try:gui.SetForegroundWindow(h)
    except Exception:pass
    for _ in range(12):
        t.check()
        if gui.GetForegroundWindow()==h:return
        time.sleep(.05)
    try:
        import comtypes.client as client
        mod=client.GetModule('UIAutomationCore.dll')
        u=client.CreateObject(mod.CUIAutomation,interface=mod.IUIAutomation)
        t.check();u.ElementFromHandle(h).SetFocus()
        for _ in range(14):
            t.check()
            if gui.GetForegroundWindow()==h:return
            time.sleep(.045)
    except Exception:t.check()
    raise Missing('Windows kept another window in front. Focus the requested app manually and retry.')
def startup_path():
    from win32com.shell import shell
    return Path(shell.SHGetFolderPath(0,7,0,0))/'JUDAS.lnk'
def startup(on):
    import sys
    p=startup_path()
    exe=Path(sys.executable).with_name('pythonw.exe')
    args='"'+str(ROOT/'src/main.py')+'" --tray'
    w=Dispatch('WScript.Shell')
    if p.exists():
        old=w.CreateShortcut(str(p))
        if Path(old.TargetPath)!=exe or old.Arguments!=args:raise Denied('A different shortcut uses that name. No change made.')
        if not on:p.unlink()
    elif on:
        s=w.CreateShortcut(str(p));s.TargetPath=str(exe);s.Arguments=args;s.WorkingDirectory=str(ROOT);s.Description='JUDAS · mic and screen off';s.Save()
    if p.exists()!=on:raise Missing('Windows did not confirm this change.')
class ApplicationRegistry:
    def __init__(self):self.records={};self.updated=0
    def update(self,t):
        if time.monotonic()-self.updated<90 and self.records:return
        records={}
        def add(name,value):
            k=canonical(name)
            if k and not BLOCK.search(k) and not BLOCK.search(Path(value).stem):records.setdefault(k,set()).add(value)
        for root in (winreg.HKEY_CURRENT_USER,winreg.HKEY_LOCAL_MACHINE):
            try:
                with winreg.OpenKey(root,r'Software\Microsoft\Windows\CurrentVersion\App Paths') as key:
                    for i in range(winreg.QueryInfoKey(key)[0]):
                        t.check()
                        try:
                            n=winreg.EnumKey(key,i);value=winreg.QueryValue(key,n).strip('"')
                            if value.lower().endswith('.exe') and value.lower().startswith('c:\\') and Path(value).is_file():add(Path(n).stem,value)
                        except OSError:continue
            except OSError:pass
        try:
            for item in Dispatch('Shell.Application').NameSpace('shell:AppsFolder').Items():
                t.check()
                try:
                    name=str(item.Name);path=str(item.Path)
                    if re.fullmatch(r'[\w.-]+_[\w]+![\w.-]+',path):add(name,'app:'+path)
                    elif path.lower().startswith('c:\\') and path.lower().endswith('.exe') and Path(path).is_file():add(name,path)
                    elif path.lower().endswith('.lnk'):
                        link=Dispatch('WScript.Shell').CreateShortcut(path)
                        if not link.Arguments and link.TargetPath.lower().endswith('.exe') and link.TargetPath.lower().startswith('c:\\'):add(name,link.TargetPath)
                except Exception:pass
        except Stopped:raise
        except Exception:pass
        shell=Dispatch('WScript.Shell')
        for root in (Path(os.environ['APPDATA']),Path(os.environ['PROGRAMDATA'])):
            start=root/'Microsoft/Windows/Start Menu/Programs'
            for link in start.rglob('*.lnk'):
                t.check()
                if 'Startup' in link.parts or link.is_symlink():continue
                try:
                    shortcut=shell.CreateShortcut(str(link))
                    dest=shortcut.TargetPath
                    if shortcut.Arguments or not dest.lower().startswith('c:\\') or not dest.lower().endswith('.exe') or not Path(dest).is_file():continue
                    add(link.stem,dest)
                    if re.fullmatch(r'blender [0-9.]+',link.stem,re.I):add('blender',dest)
                except Exception:continue
        if 'chatgpt' in records and any('openai.codex_' in v.lower() for v in records['chatgpt']):records['codex']=records['chatgpt'].copy()
        for n,path in {**APPS,'godot':GODOT,'task manager':WIN/'System32/taskmgr.exe','visual studio code':Path(os.environ['LOCALAPPDATA'])/'Programs/Microsoft VS Code/Code.exe'}.items():
            if path and path.is_file():records[n]={str(path)}
        records['settings']={'ms-settings:'}
        self.records=records;self.updated=time.monotonic()
    def resolve(self,name,t):
        k=canonical(name)
        if BLOCK.search(k):raise Denied('Open sensitive or command-line apps manually.')
        self.update(t)
        opts=self.records.get(k,set())
        if not opts:raise Missing('No exact application match. Try “List installed apps” or the full Start menu name.')
        if len(opts)>1:raise Missing('Several installations match. Open the intended one manually.')
        return next(iter(opts))
def matching(name,exe=None):
    k=canonical(name);names=set(IMAGES.get(k,()))|{PROC.get(k,k)+'.exe'}
    if exe and exe.lower().endswith('.exe'):names.add(Path(exe).name.lower())
    if exe and 'openai.codex_' in exe.lower():names.update(('chatgpt.exe','codex.exe'))
    if k=='blender':names.discard('blender-launcher.exe')
    return [(h,n,p) for h,n,p in windows() if n in names and eligible(h)]
def target(a,name):
    if name in ('it','that','this window','that window','window','the window','the application','this app','the app','that app','the active window','active window'):
        if not a.last_window or identity(a.last_window[0])!=a.last_window[1:]:raise Missing('Name the target app first.')
        w=a.last_window
    else:
        choices=matching(name)
        if len(choices)!=1:raise Missing('I need exactly one matching window. Use the window picker for guidance.')
        w=choices[0]
    if not eligible(w[0]):raise Denied('Protected window.')
    return w
def wait(t,fn,seconds=4):
    end=time.monotonic()+seconds
    while time.monotonic()<end:
        t.check();result=fn()
        if result:return result
        time.sleep(.12)
    raise Missing('Windows did not confirm the result. I stopped without repeating the action.')
def monitor(a,op,term,t):
    if op=='temperature':
        stats=a.resources
        if 'temp' not in stats:return state_info('gpu')+' No CPU temperature sensor is available.'
        return f"GPU temperature is {stats['temp']} °C. CPU temperature is unavailable."
    if op=='gpu_apps':
        import win32pdh as pd
        q=pd.OpenQuery();counts=[]
        try:
            for n in set(pd.EnumObjectItems(None,None,'GPU Engine',100)[1]):
                if m:=re.match('pid_([0-9]+)_',n):
                    try:counts.append((int(m[1]),pd.AddCounter(q,rf'\GPU Engine({n})\Utilization Percentage')))
                    except Exception:pass
            pd.CollectQueryData(q);t.kill.wait(.45);t.check();pd.CollectQueryData(q)
            by={}
            for pid,c in counts:
                try:
                    n=psutil.Process(pid).name();v=pd.GetFormattedCounterValue(c,pd.PDH_FMT_DOUBLE)[1]
                    if v>.1:by[n]=max(by.get(n,0),v)
                except Exception:pass
            if by:return 'Busiest GPU engines by app, Sir. '+', '.join(f'{k} {v:.1f}%' for k,v in sorted(by.items(),key=lambda x:-x[1])[:4])
            return 'No per-app GPU activity resolved. '+state_info('gpu')
        finally:pd.CloseQuery(q)
    if op=='app_ram':
        n=PROC.get(canonical(term),canonical(term)).removesuffix('.exe')+'.exe'
        values=[p.info['memory_info'].rss for p in psutil.process_iter(['name','memory_info']) if p.info['memory_info'] and (p.info['name'] or '').lower()==n]
        if not values:raise Missing('No matching running processes.')
        return f'{term} has {sum(values)/2**20:.0f} MiB combined working set across {len(values)} processes.'
    procs=[]
    for p in psutil.process_iter():
        try:
            if p.pid:procs.append((p,p.name()));p.cpu_percent()
        except psutil.Error:pass
    t.kill.wait(.35);t.check();totals={}
    for p,n in procs:
        try:totals[n]=totals.get(n,0)+p.cpu_percent()/(os.cpu_count() or 1)
        except psutil.Error:pass
    text='CPU sample, Sir. '+', '.join(f'{n} {v:.1f}%' for n,v in sorted(totals.items(),key=lambda x:-x[1])[:3])
    if op=='slow':text+='. '+state_info('top')+' Consider closing unused tabs after saving your work. This sample cannot establish the cause.'
    return text
def parse_one(a,user):
    s=re.sub(r'^(?:(?:hey )?judas[ ,]+|please |(?:can|could|would) you (?:please )?|actually[, ]+)+','',user.strip(),flags=re.I)
    s=re.sub(r' instead[.!?]*$','',s,flags=re.I)
    q=norm(s)
    if re.match(r"^(?:don't|do not|never|if |suppose |imagine |explain |what would|how (?:to|do|can))",q):return
    if q in ('lock windows','lock my pc','lock my computer','lock the computer','lock this pc','lock my laptop','lock workstation'):return Action('lock_windows',(),True)
    if q in ('list installed applications','list installed apps','show installed apps','what apps can you open'):return Action('installed_apps')
    if q in ('what is using the most cpu','what is using my cpu','what is using most cpu','which app is using the most cpu'):return Action('cpu_apps')
    if q in ('what is using my gpu',"what's using my gpu",'which apps are using my gpu'):return Action('gpu_apps')
    if q in ('what is my current temperature','what is my temperature','gpu temperature','cpu temperature','what is the temperature'):return Action('temperature')
    if q in ('why is my laptop slowing down','why is my laptop slow','can you help me reduce background usage','help me reduce background usage'):return Action('slow')
    if q=='which applications are running':return Action('status',('apps',))
    if q=='how much storage is left':return Action('status',('storage',))
    if q=='is my battery charging':return Action('status',('battery',))
    if q in ('what went wrong','what failed'):return Action('last_error')
    if m:=re.fullmatch('how much (?:memory|ram) (?:is|does) (.+?) (?:using|consuming|use)',q):return Action('app_ram',(m[1],))
    if q in ('where did we leave off','what was interrupted'):return Action('interrupted')
    if q in ('continue the previous task','continue previous task','resume the previous task'):
        item=a.db.get('paused20',{})
        if not item.get('repeat'):raise Missing('Please give the exact request again. Sensitive tasks cannot resume automatically.')
        return Action('resume',(item['repeat'],),True)
    if q.startswith(('organize ','open ','show ','register ','save ','remember ','read ','find ','locate ','search for ','summar','create ','make ','move ','rename ','copy ','recycle ','delete ')):
        if q.startswith(('delete ','recycle ')):
            from recycle21 import named_video
            video=named_video(s)
            if video:return video
        file=files20.parse(a.db,s)
        if file:return file
    if q.startswith('start ') and a.db.lookup('procedure',q):return
    if re.fullmatch(r'(?:open|show|launch|start) (?:my )?(?:preferred browser|browser|desktop|downloads|documents|pictures|download)(?: folder)?',q) or 'pdf' in q and 'download' in q:return
    if m:=re.fullmatch(r'(?:open|visit|navigate to) (?:my )?([\w.-]+) (?:github )?(?:repository|repo)',q):
        record=a.db.lookup('project',m[1]+' repository')
        if not record or not re.fullmatch(r'https://github\.com/[\w.-]+/[\w.-]+/?',record['text']):raise Missing('Save the exact GitHub URL as a Project entry titled '+m[1]+' repository.')
        return Action('browse',(record['text'],),True,True)
    if m:=re.fullmatch(r'(?:open|visit|navigate to|go to) (?:my )?(youtube|github|google|wikipedia|gmail|https://[\w./-]+|[\w.-]+/[\w.-]+ (?:on github|repository))',q):
        key=m[1]
        if ' ' in key:url='https://github.com/'+key.split()[0]
        else:url={**SITES,'gmail':'https://mail.google.com/'}.get(key,s.rstrip('.').split()[-1])
        if not re.fullmatch(r'https://[a-zA-Z0-9.-]+(?:/[\w./-]*)?',url) or '.' not in url.split('/')[2]:raise Denied('Use a full public HTTPS destination.')
        return Action('browse',(url,),True,True)
    if m:=re.fullmatch(r'(?:search (?:the web |google )?for|google) (.{1,180})',q):return Action('browse',('https://www.google.com/search?'+urllib.parse.urlencode({'q':safe(m[1])}),),True,True)
    if m:=re.fullmatch(r'(move|resize) (.+?) to (-?\d{1,4})(?:, ?| by | x | )(-?\d{1,4})',q):
        return Action(m[1]+'_window',(*target(a,m[2]),int(m[3]),int(m[4])),True)
    if m:=re.fullmatch(r'(focus|bring up|switch to|minimi[sz]e|maximi[sz]e|restore|close) (.+)',q):
        op={'bring up':'focus','switch to':'focus'}.get(m[1],m[1]).replace('ise','ize')
        w=target(a,m[2])
        if op=='close' and w[1] in ('taskmgr.exe','systemsettings.exe','applicationframehost.exe','explorer.exe'):raise Denied('Close this system window manually.')
        return Action(op+'_window',w,op=='close')
    if m:=re.fullmatch(r'(?:open|start|launch|bring up) (?:the |my )?([\w .+()-]{1,65})',q):
        k=canonical(m[1])
        if k in ('judas',):raise Denied('JUDAS is already open.')
        if k in ('settings','task manager','godot',*APPS,'visual studio code','blender','chatgpt','codex','spotify','discord') or not BLOCK.search(k):
            return Action('open_app',(k,),k not in (*APPS,'settings','task manager','godot'))
        raise Denied('Handle sensitive or administrative applications manually.')
def make_plan(a,user):
    if re.match(r"^(?:if |imagine |what |why |explain |never |do not |don't |suppose |how would )",norm(user)):
        item=parse_one(a,user)
        return (item,) if item else ()
    # Resolve both steps against a user-saved project and bind review to one file version.
    match=re.fullmatch(r'(?:judas[, ]+)?(?:please )?open (?:my |the )?([\w -]{1,55}?) project (?:and |and then |then )(?:open|read|show|find|locate) (?:me )?(?:its |the )?([\w -]{1,55}(?:\.(?:md|txt|rst|pdf|docx))?)[.!]?',user.strip(),re.I)
    if match:
        base=files20.project(a.db,match[1].strip().lower()+' project')
        leaf=match[2].strip()
        choices=[files20.allowed(base/(leaf+ext)) for ext in ([''] if '.' in leaf else ['.md','.txt','.rst','.pdf','.docx'])]
        found=[p for p in choices if p.is_file()]
        if len(found)!=1:raise Missing('Which file in the project root, Sir? Include its extension.')
        return (Action('folder',(str(base),)),Action('read',(str(found[0]),),True,stamp=files20.version(found[0])))
    parts=re.split(r'\s+(?:and then|then)\s+',user,flags=re.I)
    if len(parts)>4:raise Denied('Use up to four steps.')
    if len(parts)==1:
        x=parse_one(a,user)
        return (x,) if x else ()
    if 'pdf' in user.lower() and 'download' in user.lower():return ()
    result=[]
    for part in parts:
        x=parse_one(a,part)
        if not x:
            p=plan(part)
            if len(p)!=1 or TOOLS[p[0].name].level!=1:raise Denied('Split this into separate requests.')
            x=Action('status',(p[0].name,))
        if x.verb not in ('status','open_app','folder','cpu_apps','app_ram','temperature','slow','gpu_apps','code_project'):raise Denied('Use separate requests for sensitive actions.')
        result.append(x)
    return tuple(result)
def run(a,x,t):
    args=x.args;op=x.verb
    t.check()
    if a.perm.locked:raise Denied('JUDAS is locked.')
    if op=='recycle':
        from recycle21 import recycle
        return recycle(x,t)
    if op=='web_tab':
        from tabs21 import switch
        return switch(a,t,args[0])
    if op=='status':return state_info(args[0])
    if op=='installed_apps':
        a.apps.update(t);return 'Installed apps, Sir\n'+', '.join(sorted(a.apps.records))[:3000]
    if op=='last_error':return a.last_error or 'No recent tool error was recorded.'
    if op=='interrupted':return 'Last interrupted task was '+a.db.get('paused20',{}).get('kind','unavailable')+'.'
    if op=='resume':
        if args[0]!=a.db.get('paused20',{}).get('repeat'):raise Denied('The interruption note changed.')
        seq=make_plan(a,args[0])
        if len(seq)!=1 or seq[0].verb!='open_app':raise Denied('Please restate this task.')
        return run(a,seq[0],t)
    if op=='lock_windows':
        t.check()
        if not ctypes.windll.user32.LockWorkStation():raise Missing('Windows declined the lock request.')
        return 'Windows received the lock request. Session security remains with Windows.'
    if op in ('slow','temperature','cpu_apps','gpu_apps','app_ram'):return monitor(a,op,args[0] if args else '',t)
    if op=='browse':
        t.check();os.startfile(args[0])
        wait(t,lambda:any(n in ('chrome.exe','msedge.exe','firefox.exe','brave.exe','opera.exe') for h,n,p in windows()))
        return 'The browser is open. Page content remains unverified until you grant observation.'
    if op in ('open_app','code_project'):
        key='visual studio code' if op=='code_project' else args[0]
        value=a.apps.resolve(key,t)
        def detect():
            results=matching(key,value)
            if op=='code_project':results=[w for w in results if Path(args[0]).name.casefold() in gui.GetWindowText(w[0]).casefold()]
            return results[0] if results else None
        w=detect()
        if not w or op=='code_project':
            t.check()
            if value.startswith('app:'):os.startfile('shell:AppsFolder\\'+value[4:])
            elif value=='ms-settings:':os.startfile(value)
            else:
                if op=='code_project' and (Path(value).name.lower()!='code.exe' or not files20.allowed(Path(args[0])).is_dir()):raise Denied('Verify the project path and VS Code installation.')
                subprocess.Popen([value]+([args[0]] if op=='code_project' else []),cwd=WIN)
            w=wait(t,detect,8)
        t.check()
        if identity(w[0])!=w[1:]:raise Denied('The application changed.')
        focus(w[0],t);t.check();a.last_window=w
        if hasattr(a,'world'):a.world.record(t,op,key,'desktop',w[0])
        return (key.title()+' is in front.' if op=='open_app' else 'VS Code shows '+Path(args[0]).name+' in its window title. Check the full folder path before editing.')
    if op.endswith('_window'):
        h,n,pid=args[:3];t.check()
        if identity(h)!=(n,pid) or not eligible(h):raise Denied('The target window changed.')
        if op=='focus_window':focus(h,t)
        elif op=='close_window':
            if re.search(r'\*|unsaved|modified|●',gui.GetWindowText(h),re.I):raise Denied('That window indicates unsaved work. Review it first.')
            gui.PostMessage(h,wc.WM_CLOSE,0,0)
            wait(t,lambda:not gui.IsWindow(h))
            return 'The window closed.'
        elif op in ('move_window','resize_window'):
            x1,y1,x2,y2=gui.GetWindowRect(h);w=x2-x1;ht=y2-y1
            if op=='move_window':x1,y1=args[3:]
            else:w,ht=args[3:]
            if not (150<=w<=9000 and 100<=ht<=5000 and win32api.MonitorFromPoint((x1+w//2,y1+20),0)):raise Denied('Use visible desktop bounds.')
            gui.SetWindowPos(h,0,x1,y1,w,ht,wc.SWP_NOZORDER|wc.SWP_NOACTIVATE|wc.SWP_ASYNCWINDOWPOS)
            wait(t,lambda:gui.GetWindowRect(h)==(x1,y1,x1+w,y1+ht))
        else:
            ctypes.windll.user32.ShowWindowAsync(ctypes.c_void_p(h),{'minimize_window':6,'maximize_window':3,'restore_window':9}[op])
            wait(t,lambda:gui.GetWindowPlacement(h)[1]=={'minimize_window':2,'maximize_window':3,'restore_window':1}[op] or (op=='minimize_window' and gui.IsIconic(h)))
        t.check();a.last_window=(h,n,pid)
        if hasattr(a,'world') and op=='focus_window':a.world.record(t,op,n.removesuffix('.exe'),'desktop',h)
        return 'Verified the window change.'
    if op=='read' and x.stamp and files20.version(files20.allowed(Path(args[0])))!=x.stamp:raise Denied('The file changed. Please request it again.')
    return files20.run(a,x,t)
