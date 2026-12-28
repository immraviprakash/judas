"""Local file operations. No shell expansion or implicit overwrite."""
from windows_tools import HOME,ROOT,folder,Denied,Missing,private,explorer,WIN
from pathlib import Path
import os,re,shutil,subprocess,time,stat
from dataclasses import dataclass
@dataclass(frozen=True)
class Action:
    verb:str
    args:tuple=()
    review:bool=False
    external:bool=False
    stamp:tuple=()
    def describe(self):
        if self.verb=='organize':return 'Organize only these files\n'+'\n'.join(a+' → '+b for a,b in self.args)
        return self.verb.replace('_',' ').capitalize()+'  '+ '  →  '.join(map(str,self.args))
def safe(s):
    if private(s) or re.search(r'(?i)(?:\b(?:bearer|password|secret|token|login|credential|authenticator|passphrase|recovery code|private key|verification code|otp)\b|[\w-]{32,}|\b\d{4,8}\b)',s):raise Denied('That may contain private credentials. Handle it manually.')
    return s
def libraries():
    d={}
    for name in ('downloads','desktop','documents','pictures'):
        try:d[name]=folder(name)
        except Missing:pass
    return d
def allowed(p):
    if not p.is_absolute() or p.drive.lower()!='c:' or any(x in str(p)[2:] for x in ':*?"<>|~') or '..' in p.parts:raise Denied('Use a local C drive path without wildcards.')
    if not any(p.is_relative_to(r) for r in [*libraries().values(),Path('C:/Projects'),Path('C:/workspace')]):raise Denied('Choose a local library or a folder under C:\\Projects or C:\\workspace.')
    if p.is_relative_to(ROOT) or any(x.startswith('.') or x!=x.strip(' .') or x.lower() in ('appdata','node_modules','startup','windows','programdata','venv','__pycache__','local storage','user data','extensions','system volume information') or re.search(r'(?i)credential|password|secret|token|cookies|login data|wallet|keychain|^id_(rsa|ed25519)|^auth\.|^ntuser|^desktop\.ini',x) for x in p.parts[1:]):raise Denied('Protected location.')
    for item in [*reversed(p.parents),p]:
        if not item.name:continue
        if item.is_reserved() or item.is_symlink() or item.is_junction():raise Denied('Reserved name or linked location.')
        if item.exists():
            st=item.lstat()
            if st.st_file_attributes & (stat.FILE_ATTRIBUTE_REPARSE_POINT|stat.FILE_ATTRIBUTE_SYSTEM|stat.FILE_ATTRIBUTE_HIDDEN) or item.is_file() and st.st_nlink>1:raise Denied('Hidden or linked location.')
    if p.resolve()!=p:raise Denied('Path changed.')
    return p
def project(db,key):
    key=re.sub('^(my |the )','',key.strip(),flags=re.I)
    for label in dict.fromkeys([key,key.removesuffix(' project')]):
        item=db.lookup('project',label)
        if item and re.match(r'(?i)^c:[\\/]',item['text']):
            p=allowed(Path(item['text']))
            if not p.is_dir():raise Missing('Saved project folder is unavailable.')
            return p
    raise Missing('Save the project name and its full folder path in Settings → Memory → Notebook → Project.')
def path(db,s):
    s=s.strip().strip('"')
    if re.match(r'(?i)^c:[\\/]',s):return allowed(Path(s))
    name,_,rest=s.replace('\\','/').partition('/')
    key=name.lower().removeprefix('my ').removesuffix(' folder')
    base=libraries().get(key)
    if base is None:base=project(db,name)
    if rest.startswith('/') or ':' in rest:raise Denied('Use a relative name.')
    return allowed(base/rest)
def version(p):
    stat=p.stat()
    return (stat.st_ino,stat.st_size,stat.st_mtime_ns)
def parse(db,line):
    def m(pattern):return re.fullmatch(pattern,line,re.I)
    if r:=m(r'organize (.+?)(?: by (?:type|extension))?'):
        base=path(db,r[1]);moves=[];versions=[]
        for entry in sorted(base.iterdir(),key=lambda p:p.name):
            try:ordinary(entry);allowed(entry)
            except (Denied,OSError):continue
            if not entry.is_file():continue
            dst=allowed(base/entry.suffix[1:].upper()/entry.name)
            if dst.exists():raise Denied('An organized filename already exists. No changes.')
            moves.append((str(entry),str(dst)));versions.append(version(entry))
            if len(moves)>12:raise Denied('Choose a smaller folder with at most twelve supported files.')
        if not moves:raise Missing('No supported loose documents or media files.')
        return Action('organize',tuple(moves),True,stamp=tuple(versions))
    if r:=m(r'(?:remember|register|save) (?:my )?(?:project )?([\w -]{1,50}?) (?:project )?(?:at|is at|as|in) (["]?C:[\\/].+)'):
        p=path(db,r[2])
        if not p.is_dir():raise Missing('That project directory is unavailable.')
        return Action('register_project',(r[1],str(p)),True)
    if r:=m(r'open (?:my )?(.+?) project in (?:vs code|visual studio code)|open (?:vs code|visual studio code) and (?:show me|load|open) (?:my )?(.+?) project'):
        return Action('code_project',(str(project(db,r[1] or r[2])),),True)
    if r:=m(r'(?:open|show) (?:my )?(?:project )?(.+?) project'):
        return Action('folder',(str(project(db,r[1]+' project')),))
    if r:=m(r'(?:open|show) (?:the )?folder (.+)|open (["]?c:[\\/].+)|open ((?:documents|downloads|pictures|desktop)[\\/].+)'):
        return Action('folder',(str(path(db,next(x for x in r.groups() if x))),))
    if r:=m(r'(read|summari[sz]e) (?:the )?(?:file |document )?((?:["]?c:|downloads|desktop|documents|pictures)[\\/].+)'):
        return Action('read' if r[1].lower()=='read' else 'summarize',(str(path(db,r[2])),),True)
    if r:=m(r'(?:find|locate|search for) (?:my )?(file|document|folder|project) (.+?)(?: in (.+))?'):
        return Action('find',(r[1].lower(),r[2],str(path(db,r[3])) if r[3] else ''))
    if r:=m(r'(?:find|show|list) (?:the )?(?:largest|large) files in (.+)'):return Action('largest',(str(path(db,r[1])),))
    if r:=m(r'(?:create|make) (?:a )?(?:new )?(folder|file) (?:named |called )?(.+?)(?: in (.+?))?(?: with (?:text |content )?(.+))?'):
        name=r[2].strip('"')
        if r[3] and (Path(name).name!=name or ':' in name):raise Denied('Use a single filename.')
        p=allowed(path(db,r[3])/name) if r[3] else path(db,name)
        return Action('create_'+r[1].lower(),(str(p),safe(r[4] or '')),True)
    if r:=m(r'(move|rename|copy) (?:the )?(?:file )?(.+?) to (.+)'):
        src=path(db,r[2]);dest=r[3].strip('"')
        if r[1].lower()=='rename':
            if Path(dest).name!=dest or ':' in dest:raise Denied('Use a new filename only.')
            dst=allowed(src.parent/dest)
        else:
            dst=path(db,dest)
            if dst.is_dir():dst=allowed(dst/src.name)
        return Action(r[1].lower(),(str(src),str(dst)),True,stamp=version(src))
    if r:=m(r'(?:recycle|delete) (?:the )?file (.+)'):return Action('recycle',(str(path(db,r[1])),),True,stamp=version(path(db,r[1])))
def scan(roots,t):
    end=time.monotonic()+4;count=0
    for base in roots:
        for d,dirs,files in os.walk(allowed(base)):
            t.check()
            try:allowed(Path(d))
            except (OSError,Denied):dirs.clear();continue
            if time.monotonic()>end or count>10000:return
            dirs[:]=[x for x in dirs if not x.startswith('.') and x.lower() not in ('node_modules','venv','__pycache__','user data','appdata') and not (Path(d)/x).is_junction() and not (Path(d)/x).is_symlink() and not (Path(d)/x).is_relative_to(ROOT)]
            for name in dirs+files:
                count+=1
                if count%40==0:t.check()
                if count>10000:return
                yield Path(d)/name
def document(p):
    if not p.is_file() or p.stat().st_size>8_000_000:raise Missing('Select a local document up to 8 MB.')
    ext=p.suffix.lower()
    if ext=='.pdf':
        from pypdf import PdfReader
        reader=PdfReader(p)
        if reader.is_encrypted:raise Denied('Open protected documents manually.')
        text='\n'.join(page.extract_text() or '' for page in reader.pages[:4])
    elif ext=='.docx':
        import zipfile,xml.etree.ElementTree as et
        with zipfile.ZipFile(p) as z:
            if z.getinfo('word/document.xml').file_size>5_000_000:raise Missing('Document is too large.')
            text=' '.join(et.fromstring(z.read('word/document.xml')).itertext())
    elif ext in ('.txt','.md','.csv','.py','.js','.gd','.json','.log','.rst'):
        with p.open(encoding='utf-8-sig') as stream:text=stream.read(5000)
    else:raise Missing('Use a text, code, PDF or DOCX file.')
    if not text.strip():raise Missing('No readable text was found.')
    return safe(text[:4500])
def ordinary(p):
    if p.suffix.lower() not in '.md .txt .csv .pdf .docx .xlsx .pptx .jpg .jpeg .png .webp .bmp .gif .wav .mp3 .mp4 .avi .mov .blend .glb .webm'.split():raise Denied('Use an ordinary document or media file.')
def run(a,step,t):
    op=step.verb;args=step.args
    if op=='register_project':
        name,s=args
        if not allowed(Path(s)).is_dir():raise Missing('Folder unavailable.')
        t.check();a.db.put('project',name,s);return 'Saved '+name+' in the notebook.'
    if op in ('find','largest'):
        if op=='find':kind,term,where=args
        else:kind,term,where='file','',args[0]
        found=[]
        for p in scan([Path(where)] if where else libraries().values(),t):
            if term.casefold() not in p.name.casefold() or p.is_dir()!=(kind in ('project','folder')):continue
            try:
                allowed(p);found.append((p.stat().st_size,str(p)))
            except (OSError,Denied):continue
            if op=='find' and len(found)==8:break
        if not found:return 'No matching items in the bounded search.'
        return 'Search results, Sir\n'+'\n'.join((f'{n/2**20:.1f} MiB  ' if op=='largest' else '')+s for n,s in sorted(found,reverse=True)[:8])
    if op=='organize':
        count=0
        for i,(src,dst) in enumerate(args):
            p=allowed(Path(src));dest=allowed(Path(dst));t.check()
            if dest.exists() or version(p)!=step.stamp[i]:raise Denied(f'Folder changed after {count} moves. Check it manually.')
            dest.parent.mkdir(exist_ok=True);allowed(dest);t.check();p.rename(dest)
            if version(dest)!=step.stamp[i] or p.exists():raise Missing('Move unverified. Check the folder.')
            count+=1
        return f'Organized and checked {count} files by extension.'
    p=allowed(Path(args[0]));t.check()
    if step.stamp and version(p)!=step.stamp:raise Denied('The file changed after review.')
    if op=='folder':
        if not p.is_dir():raise Missing('That directory is unavailable.')
        subprocess.Popen([str(WIN/'explorer.exe'),str(p)])
        for _ in range(32):
            t.check()
            if explorer(p):return 'Verified the open folder.'
            time.sleep(.15)
        raise Missing('Requested the folder. Explorer did not confirm its location.')
    if op in ('read','summarize'):return document(p)
    if op=='create_folder':
        if args[1]:raise Missing('Folders cannot have text content.')
        p.mkdir()
        if p.is_dir():return 'Created '+p.name+'.'
    elif op=='create_file':
        if p.suffix.lower() not in ('.txt','.md','.csv'):raise Denied('Create a .txt, .md or .csv file.')
        with p.open('x',encoding='utf8') as f:f.write(args[1])
        if p.read_text(encoding='utf8')==args[1]:return 'Created and checked '+p.name+'.'
    else:
        ordinary(p)
        if not p.is_file():raise Missing('Select one existing file.')
        if op=='recycle':
            from win32com.shell import shell,shellcon as sc
            flags=sc.FOF_ALLOWUNDO|sc.FOF_NOERRORUI
            t.check();rc,cancel=shell.SHFileOperation((0,sc.FO_DELETE,str(p)+'\0',None,flags,None,None))
            if not rc and not cancel and not p.exists():return 'Removed the file using Windows with undo requested.'
        else:
            dst=allowed(Path(args[1]));ordinary(dst)
            if dst.exists() or dst.suffix.lower()!=p.suffix.lower():raise Denied('Use a new name with the original extension. Overwrite is disabled.')
            size=p.stat().st_size;t.check()
            if op=='copy':
                with p.open('rb') as src,dst.open('xb') as output:
                    while True:
                        t.check();b=src.read(1048576)
                        if not b:break
                        output.write(b)
            elif op in ('move','rename'):p.rename(dst)
            else:raise Denied('Unknown file request.')
            if dst.is_file() and dst.stat().st_size==size and (op=='copy' or not p.exists()):return 'Verified '+dst.name+'.'
    raise Missing('Could not verify the file operation. Check the folder before retrying.')
