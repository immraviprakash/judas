import bootstrap, sqlite3, json, time, threading, re
import win32crypt, uuid, hashlib
from windows_tools import private
def protect(b):return win32crypt.CryptProtectData(b,'JUDAS local',None,None,None,1)
def reveal(b):return win32crypt.CryptUnprotectData(b,None,None,None,1)[1]
class Memory:
    def __init__(self,path):
        self.volatile=False
        try:
            self.db=sqlite3.connect(str(path),check_same_thread=False,timeout=.65)
            self.db.execute('PRAGMA schema_version').fetchone()
            self.db.execute('BEGIN IMMEDIATE')
            self.db.rollback()
        except sqlite3.Error:
            if hasattr(self,'db'):self.db.close()
            self.db=sqlite3.connect(':memory:',check_same_thread=False);self.volatile=True
        self.lock=threading.RLock()
        self.db.executescript("""
         PRAGMA secure_delete=ON;
         CREATE TABLE IF NOT EXISTS config(k TEXT PRIMARY KEY,v BLOB);
         CREATE TABLE IF NOT EXISTS turns(id INTEGER PRIMARY KEY,ts REAL, pair BLOB);
         CREATE TABLE IF NOT EXISTS tasks(id TEXT PRIMARY KEY,ts REAL,kind TEXT,status TEXT);
         CREATE TABLE IF NOT EXISTS facts(id TEXT PRIMARY KEY,k TEXT UNIQUE,kind TEXT,created REAL,modified REAL,source TEXT,previous TEXT,body BLOB);
         PRAGMA temp_store=MEMORY;
         CREATE VIRTUAL TABLE IF NOT EXISTS temp.search USING fts5(id UNINDEXED,body);
         UPDATE tasks SET status='interrupted' WHERE status='active';
        """);self.db.commit()
        self._index()
    def _index(self):
        with self.lock,self.db:
            self.db.execute('DELETE FROM temp.search')
            for item in self.listing():
                self.db.execute('INSERT INTO temp.search VALUES (?,?)',(item['id'],item['title']+' '+item['text']))
    @staticmethod
    def terms(q):
        ignored=set('how can you tell what my the this that does did with when was and were from about remember which issue for have our me more say just then into make know will please his some there their why now previously'.split())
        return list(dict.fromkeys(w for w in re.findall(r'\w{3,}',q.lower()) if w not in ignored))[:14]
    def listing(self,ids=None):
        with self.lock:
            query='SELECT id,kind,created,modified,source,previous,body FROM facts'
            if ids is not None:query+=' WHERE id IN ('+','.join('?'*len(ids))+')'
            rows=self.db.execute(query+' ORDER BY modified DESC',ids or ()).fetchall()
            return [dict(id=i,kind=k,created=c,modified=m,source=s,previous=prev,**json.loads(reveal(b))) for i,k,c,m,s,prev,b in rows]
    def put(self,kind,title,text,source='owner',**extra):
        title=title.strip();text=text.strip()
        if kind not in ('project','personal','episode','knowledge','procedure','summary') or not title or not text or len(text)>4000 or len(title)>90:raise ValueError('Use a short title and up to 4000 characters.')
        if private(text+' '+title) or re.search(r'[\w.+-]+@[\w.-]+|[A-Za-z0-9_=-]{28,}|\b\d{4,}\b',text+' '+title):raise ValueError('This may contain sensitive information. It was not saved.')
        key=hashlib.sha256((kind+' '+title.casefold()).encode()).hexdigest()
        now=time.time();i=uuid.uuid4().hex
        with self.lock,self.db:
            prev=self.db.execute('SELECT id,created FROM facts WHERE k=?',(key,)).fetchone()
            body=protect(json.dumps(dict(title=title,text=text,**extra)).encode())
            self.db.execute('REPLACE INTO facts VALUES(?,?,?,?,?,?,?,?)',(i,key,kind,prev[1] if prev else now,now,source,prev[0] if prev else None,body))
            if prev:self.db.execute('DELETE FROM temp.search WHERE id=?',(prev[0],))
            self.db.execute('INSERT INTO temp.search VALUES (?,?)',(i,title+' '+text))
        return i
    def forget(self,i):
        with self.lock,self.db:
            self.db.execute('DELETE FROM facts WHERE id=?',(i,))
            self.db.execute('DELETE FROM temp.search WHERE id=?',(i,))
    def lookup(self,kind,title):
        key=hashlib.sha256((kind+' '+title.casefold()).encode()).hexdigest()
        with self.lock:
            r=self.db.execute('SELECT id FROM facts WHERE k=?',(key,)).fetchone()
            return self.listing([r[0]])[0] if r else None
    def recall(self,q,n=4):
        terms=self.terms(q)
        if not terms:return []
        with self.lock:
            ids=[r[0] for r in self.db.execute("SELECT id FROM temp.search WHERE search MATCH ? ORDER BY rank LIMIT 16",(' OR '.join('"'+w+'"' for w in terms),))]
            if not ids:return []
            ranked=self.listing(ids)
            ranked.sort(key=lambda x:(x['kind']=='summary',ids.index(x['id'])))
            ranked=[x for x in ranked if x['kind']!='procedure' and (x['kind']!='summary' or time.time()-x['modified']<86400)]
            projects=[x for x in ranked if x['kind']=='project' and x['text'].split()[0].lower() in terms]
            if projects:ranked=[x for x in ranked if any(p['text'].split()[0].lower() in (x['title']+' '+x['text']).lower() for p in projects)]
            return ranked[:n]
    def set(self,k,x):
        with self.lock,self.db:
            if x is None:self.db.execute('DELETE FROM config WHERE k=?',(k,))
            else:self.db.execute('REPLACE INTO config VALUES (?,?)',(k,protect(json.dumps(x).encode())))
    def get(self,k,default=None):
        with self.lock:
            r=self.db.execute('SELECT v FROM config WHERE k=?',(k,)).fetchone()
            return json.loads(reveal(r[0])) if r else default
    def task(self,i,k,status):
        with self.lock,self.db:
            self.db.execute('REPLACE INTO tasks VALUES (?,?,?,?)',(i,time.time(),k,status))
            self.db.execute('DELETE FROM tasks WHERE id NOT IN (SELECT id FROM tasks ORDER BY ts DESC LIMIT 45)')
    def notes(self):
        with self.lock:return self.db.execute('SELECT kind,status FROM tasks ORDER BY ts DESC LIMIT 8').fetchall()
    def pair(self,q,a):
        if private(q+' '+a) or re.search(r'[\w.+-]+@[\w.-]+|[A-Za-z0-9_=-]{24,}|\b\d{4,}\b',q+a):return
        with self.lock,self.db:
            self.db.execute('INSERT INTO turns(ts,pair) VALUES (?,?)',(time.time(),protect(json.dumps([q[:360],a[:600]]).encode())))
            rows=self.db.execute('SELECT pair FROM turns ORDER BY id DESC LIMIT 1 OFFSET 8').fetchone()
            if rows:
                oq,oa=json.loads(reveal(rows[0]))
                try:self.put('summary','Recent '+hashlib.sha256(oq.encode()).hexdigest()[:10],oq[:105]+' — '+oa[:110],source='rolling')
                except ValueError:pass
                for (i,) in self.db.execute("SELECT id FROM facts WHERE kind='summary' ORDER BY modified DESC LIMIT -1 OFFSET 12").fetchall():self.forget(i)
            self.db.execute('DELETE FROM turns WHERE id NOT IN (SELECT id FROM turns ORDER BY id DESC LIMIT 8)')
    def recent(self,n=4):
        with self.lock:return [json.loads(reveal(r[0])) for r in self.db.execute('SELECT pair FROM turns ORDER BY id DESC LIMIT ?',(n,)).fetchall()][::-1]
    def clear(self,history=False):
        with self.lock,self.db:
            self.db.execute('DELETE FROM tasks' if history else 'DELETE FROM turns')
            if not history:
                for (i,) in self.db.execute("SELECT id FROM facts WHERE kind='summary'").fetchall():self.forget(i)
    def close(self):
        with self.lock:self.db.close()
