"""One ordinary local file, explicit approval, no permanent delete fallback."""
import re
from pathlib import Path
import pythoncom
from win32com.shell import shell, shellcon as sc
from win32com.server.util import wrap
from win32com.server.exception import COMException
from windows_tools import Missing,Denied,folder,explorer
from files20 import Action,allowed,version,ordinary
VIDEO={'.mkv','.mp4','.avi','.mov','.webm'}
def title(s):
    return ' '.join(re.findall(r'\w+',s.casefold().replace('_',' ')))
def named_video(s):
    m=re.fullmatch(r'(?:delete|recycle) (?:the )?(?:(?:video|movie)(?: file)? (?:called |named )?(.+?)|(.+?) (?:movie|video)(?: file)?)(?: (?:from|in) (?:my )?downloads)?[.!?]?',s,re.I)
    if not m:return
    name=title(m[1] or m[2])
    base=allowed(folder('downloads'))
    if len(name)<3 or name in ('this','that','the','all','everything') or not explorer(base):
        raise Missing('Open Downloads in Explorer and tell me the exact video title, Sir.')
    matches=[p for p in base.iterdir() if p.suffix.lower() in VIDEO and title(p.stem)==name]
    if len(matches)!=1:raise Missing('I need one exact video match in Downloads. Please give the full filename.')
    p=allowed(matches[0])
    if not p.is_file():raise Denied('Choose one ordinary video file.')
    return Action('recycle',(str(p),),True,stamp=version(p))
def check(p,stamp):
    allowed(p)
    if p.suffix.lower() not in VIDEO:ordinary(p)
    if not p.is_file() or version(p)!=stamp:raise Denied('The file changed. No further action.')
class Guard:
    _com_interfaces_=[shell.IID_IFileOperationProgressSink]
    _public_methods_=['StartOperations','FinishOperations','PreRenameItem','PostRenameItem','PreMoveItem','PostMoveItem','PreCopyItem','PostCopyItem','PreDeleteItem','PostDeleteItem','PreNewItem','PostNewItem','UpdateProgress','ResetTimer','PauseTimer','ResumeTimer']
    def __init__(self,p,stamp,t):
        self.p=p;self.stamp=stamp;self.token=t;self.seen=False;self.ok=False
    def noop(self,*args):pass
    StartOperations=FinishOperations=UpdateProgress=ResetTimer=PauseTimer=ResumeTimer=noop
    PostRenameItem=PostCopyItem=PostNewItem=PostMoveItem=noop
    def abort(self,*args):
        raise COMException(scode=-2147467260,desc='Cancelled. Recycle only.')
    PreMoveItem=PreNewItem=PreCopyItem=PreRenameItem=abort
    def PreDeleteItem(self,flags,item):
        try:
            if self.seen or not flags & sc.TSF_DELETE_RECYCLE_IF_POSSIBLE:self.abort()
            if Path(item.GetDisplayName(0x80058000))!=self.p:self.abort()
            check(self.p,self.stamp)
            self.token.check()
            self.seen=True
        except Exception:self.abort()
    def PostDeleteItem(self,flags,item,hr,new):
        if self.seen and 0<=hr<0x80000000 and new:
            try:
                dst=Path(new.GetDisplayName(0x80058000))
                self.ok=('$recycle.bin' in (part.lower() for part in dst.parts) and dst.is_file() and version(dst)==self.stamp)
            except Exception:self.ok=False
def recycle(step,t):
    if not step.review or step.verb!='recycle' or len(step.args)!=1:raise Denied('Review one file first.')
    p=Path(step.args[0]);check(p,step.stamp)
    guard=Guard(p,step.stamp,t)
    op=pythoncom.CoCreateInstance(shell.CLSID_FileOperation,None,pythoncom.CLSCTX_INPROC_SERVER,shell.IID_IFileOperation)
    # FOFX_RECYCLEONDELETE, FOFX_EARLYFAILURE. Never retry as a permanent delete.
    op.SetOperationFlags(0x80000|0x100000|sc.FOF_WANTNUKEWARNING|sc.FOF_NOERRORUI|sc.FOF_SILENT|sc.FOF_NOCONFIRMATION)
    item=shell.SHCreateItemFromParsingName(str(p),None,shell.IID_IShellItem)
    cookie=op.Advise(wrap(guard))
    op.DeleteItem(item)
    try:t.check();op.PerformOperations()
    finally:op.Unadvise(cookie)
    if not op.GetAnyOperationsAborted() and guard.ok and not p.exists():
        return 'I verified the file in the Recycle Bin, Sir.'
    raise Missing('I could not verify recycling. Check the folder and Recycle Bin. I did not retry.')
