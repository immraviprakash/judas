"""Bounded access to an explicitly chosen foreground window. Read-only."""
import bootstrap, time, ctypes, base64, threading, os, re, pythoncom
from windows_tools import identity,Missing,Denied,private
import win32gui as gui
from PySide6.QtCore import QBuffer,QIODevice,Qt
from PySide6.QtGui import QImage
class Scope:
    def __init__(self):
        self.handle=0;self.deadline=0;self.task='';self.used=False
    def allow(self,task,hwnd,during=False):
        self.handle=hwnd;self.owner=identity(hwnd);self.task=task
        self.deadline=time.monotonic()+(65 if during else 12);self.used=False;self.during=during
    def revoke(self):self.handle=0;self.task='';self.deadline=0
    def check(self,t):
        t.check()
        if not self.handle or t.id!=self.task or time.monotonic()>self.deadline:raise Denied('Observation is off.')
        if identity(self.handle)!=self.owner or not gui.IsWindowVisible(self.handle) or gui.IsIconic(self.handle):
            raise Denied('The chosen window changed. Observation stopped.')
        if not self.owner[0]:raise Denied('Unknown or protected window.')
        if self.owner[0] in ('consent.exe','credentialuibroker.exe','logonui.exe','lockapp.exe','keepass.exe','1password.exe','bitwarden.exe','lsass.exe'):
            raise Denied('Protected windows cannot be observed.')
    def read(self,t,query,visual=False):
        self.check(t)
        if self.used and not self.during:raise Denied('One observation has already been used.')
        self.used=True
        h=self.handle
        label=self.owner[0].removesuffix('.exe')
        if re.search('what app|which app|identify application',query,re.I):return label,[],None,None
        rect=gui.GetWindowRect(h)
        if not valid(rect,rect):raise Missing('The window is too small.')
        items=[];password=False
        try:
            import comtypes.client as client
            from comtypes import CoInitialize,CoUninitialize
            CoInitialize()
            try:
                mod=client.GetModule('UIAutomationCore.dll')
                uia=client.CreateObject(mod.CUIAutomation,interface=mod.IUIAutomation)
                top=uia.ElementFromHandle(h)
                walker=uia.ControlViewWalker
                nodes=[top];visited=0;end=time.monotonic()+2
                while nodes and visited<130 and time.monotonic()<end:
                    self.check(t);node=nodes.pop(0);visited+=1
                    try:
                        if node.CurrentIsPassword:password=True;continue
                        if not node.CurrentIsOffscreen:
                            rc=node.CurrentBoundingRectangle
                            bounds=(rc.left,rc.top,rc.right,rc.bottom)
                            name=(node.CurrentName or '').strip()[:140]
                            if name and not private(name) and valid(bounds,rect):items.append((name,bounds))
                        ch=walker.GetFirstChildElement(node);limit=0
                        while ch and len(nodes)<150 and limit<50:
                            nodes.append(ch);ch=walker.GetNextSiblingElement(ch);limit+=1
                    except Exception:continue
            finally:CoUninitialize()
        except (Denied,Missing):raise
        except Exception:pass
        self.check(t)
        q=re.search(r'(?:where is|highlight|locate|find|point to) (?:the )?(.+?)(?: button| control)?[?.!]*$',query.lower())
        match=None
        if q:
            target=q[1].strip()
            candidates=[(n,b) for n,b in items if target in n.lower() and (b[2]-b[0])*(b[3]-b[1])<(rect[2]-rect[0])*(rect[3]-rect[1])*.8]
            if candidates:match=min(candidates,key=lambda pair:len(pair[0]))
        img=None
        if visual and not match and not password:
            # Print only the selected window, including non-client region. Never copy the full desktop.
            self.check(t)
            if gui.GetForegroundWindow()!=h:raise Denied('Focus changed before the snapshot.')
            img=window_image(h,rect)
            self.check(t)
        if gui.GetWindowRect(h)!=rect:raise Missing('That window moved. Request another observation.')
        return label,items,match,img

def valid(box,parent):
    x,y,r,b=box;l,t,u,v=parent
    return l<=x<r<=u and t<=y<b<=v and r-x>=3 and b-y>=3
def window_image(h,rect):
    import win32ui
    x,y,r,b=rect;w=r-x;ht=b-y
    if w*ht>12000000:raise Missing('Reduce the window size before observing.')
    dc=gui.GetWindowDC(h);src=win32ui.CreateDCFromHandle(dc);mem=src.CreateCompatibleDC()
    bmp=win32ui.CreateBitmap();bmp.CreateCompatibleBitmap(src,w,ht);old=mem.SelectObject(bmp)
    try:
        if not ctypes.windll.user32.PrintWindow(ctypes.c_void_p(h),ctypes.c_void_p(mem.GetSafeHdc()),2):return None
        data=bmp.GetBitmapBits(True)
        image=QImage(data,w,ht,w*4,QImage.Format_RGB32).scaled(960,740,Qt.KeepAspectRatio,Qt.SmoothTransformation)
        buf=QBuffer();buf.open(QIODevice.WriteOnly)
        if not image.save(buf,'PNG'):return None
        return base64.b64encode(buf.data()).decode()
    finally:
        mem.SelectObject(old);gui.DeleteObject(bmp.GetHandle());mem.DeleteDC();src.DeleteDC();gui.ReleaseDC(h,dc)
