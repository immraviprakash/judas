"""Chrome UIA chrome only. Never traverse a web document, read page text or use debugging."""
import time,subprocess,re,urllib.parse,ctypes
from desktop20 import matching,focus,gui,Missing,Denied,identity,win32api
from desktop_state import WEB,stamp
from windows_tools import APPS
def controls(h,t):
    import comtypes.client as client
    mod=client.GetModule('UIAutomationCore.dll')
    u=client.CreateObject(mod.CUIAutomation,interface=mod.IUIAutomation)
    nodes=[u.ElementFromHandle(h)];walk=u.ControlViewWalker;tabs=[];domain='';n=0
    while nodes and n<240:
        t.check();o=nodes.pop(0);n+=1
        try:
            k=o.CurrentControlType
            if k==50030 or o.CurrentIsPassword:continue
            if k==50019:
                p=o.GetCurrentPattern(10010).QueryInterface(mod.IUIAutomationSelectionItemPattern)
                tabs.append((tuple(o.GetRuntimeId()),(o.CurrentName or '')[:120],p,bool(p.CurrentIsSelected)))
                continue
            if k==50004:
                if re.search('address|omnibox',o.CurrentName or '',re.I) or 'omnibox' in o.CurrentClassName.lower():
                    val=o.GetCurrentPattern(10002).QueryInterface(mod.IUIAutomationValuePattern).CurrentValue
                    domain=urllib.parse.urlsplit(val if '://' in val else '//'+val).hostname or ''
                continue
            ch=walk.GetFirstChildElement(o)
            while ch and len(nodes)<260:nodes.append(ch);ch=walk.GetNextSiblingElement(ch)
        except Exception:continue
    return tabs,domain
def switch(a,t,key):
    state=a.world
    if key and key not in WEB:raise Denied('Unknown site.')
    url=WEB[key] if key else '';host=urllib.parse.urlsplit(url).hostname
    old=state.previous_tab;found=[];origin=None;available=matching('chrome')
    if not key and (not old or time.monotonic()-old[2]>180):raise Missing('There is no recent verified tab to return to.')
    last=win32api.GetLastInputInfo()
    for h,n,pid in available:
        t.check()
        if not key and (h!=old[0] or identity(h)!=old[3]):continue
        rows,domain=controls(h,t)
        for rid,label,pat,active in rows:
            hit=bool(re.search(r'(?<![a-z0-9])'+re.escape(key)+r'(?![a-z0-9])',label,re.I)) if key else rid==old[1]
            if active and origin is None:origin=(h,rid,time.monotonic(),(n,pid))
            if active and key and domain in (host,host.removeprefix('www.')):hit=True
            if hit:found.append((h,rid,(n,pid),label))
    if len(found)>1:raise Missing('Several Chrome tabs match. Select one in Chrome, Sir.')
    if win32api.GetLastInputInfo()!=last:raise Denied('Input changed. I stopped before switching tabs.')
    if found:
        h,rid,owner,label=found[0]
        if identity(h)!=owner:raise Missing('Chrome changed windows. Please retry.')
        focus(h,t)
        frame=stamp(h)
        rows,domain=controls(h,t)
        row=next((z for z in rows if z[0]==rid),None)
        if win32api.GetLastInputInfo()!=last:raise Denied('Input changed while focusing Chrome. I stopped.')
        if identity(h)!=owner or gui.GetForegroundWindow()!=h or frame!=stamp(h):raise Missing('Chrome moved or lost focus. Please retry.')
        # Chrome can reconstruct accessibility nodes on restore. If the verified
        # destination is already selected there is no further input to send.
        active=[z for z in rows if z[3]]
        if key and len(active)==1 and domain in (host,host.removeprefix('www.'),'www.'+host):
            rid=active[0][0]
        elif not row or label!=row[1]:raise Missing('The tab identity changed. Please retry.')
        elif not row[3]:
            t.check()
            if not row[2].CurrentIsSelected:
                if gui.GetForegroundWindow()!=h or frame!=stamp(h) or win32api.GetLastInputInfo()!=last:raise Denied('The target changed. I stopped.')
                t.check();row[2].Select()
    else:
        if not key:raise Missing('That previous tab is no longer accessible.')
        if not APPS['chrome']:raise Missing('Chrome is unavailable.')
        if available and not origin:raise Missing('Chrome is not exposing its tabs. Restore the window before trying again.')
        t.check();subprocess.Popen([str(APPS['chrome']),url])
        h=0;rid=None
    for i in range(18):
        t.kill.wait(.18);t.check()
        for w,n,pid in matching('chrome'):
            if h and h!=w:continue
            rows,domain=controls(w,t)
            current=next((row for row in rows if row[3]),None)
            if not current or rid and current[0]!=rid:continue
            if key and domain not in (host,host.removeprefix('www.'), 'www.'+host):continue
            if gui.GetForegroundWindow()!=w:
                if win32api.GetLastInputInfo()!=last:raise Missing('Focus changed. Check the active tab.')
                focus(w,t)
                continue
            if identity(w)!=(n,pid) or win32api.GetLastInputInfo()!=last:raise Missing('The window or input changed. I stopped.')
            t.check()
            if origin and origin[:2]!=(w,current[0]):state.previous_tab=origin
            state.tab=(w,current[0],time.monotonic(),(n,pid));a.last_window=(w,n,pid)
            state.record(t,'activate_tab',key or 'previous tab','browser',w)
            return ('Switched to '+key+' in Chrome, Sir.' if key else 'Back on the previous tab, Sir.')
    raise Missing('Chrome did not confirm the requested tab and address. I stopped after one attempt.')
