"""Low-rate desktop telemetry. No hardware changes. No process or window titles logged."""
import bootstrap
import ctypes as c,os,time,threading,psutil
class Sensors:
    def __init__(self):
        self.p=psutil.Process()
        self.g=None;self.readers=[]
        try:
            import win32pdh as pd
            self.pd=pd;self.q=pd.OpenQuery()
            _,names=pd.EnumObjectItems(None,None,'GPU Adapter Memory',100)
            for n in set(names):self.readers.append(pd.AddCounter(self.q,rf'\GPU Adapter Memory({n})\Shared Usage'))
            self.readers.append(pd.AddCounter(self.q,r'\Memory\Pages/sec'))
            pd.CollectQueryData(self.q)
        except Exception:self.readers=[]
        try:
            n=c.WinDLL(os.path.join(os.environ['SystemRoot'],'System32','nvml.dll'))
            handle=c.c_void_p()
            if n.nvmlInit_v2()==0 and n.nvmlDeviceGetHandleByIndex_v2(0,c.byref(handle))==0:self.g=n;self.handle=handle
        except OSError:pass
        psutil.cpu_percent();self.p.cpu_percent()
    def read(self):
        m=psutil.virtual_memory()
        allprocs=[self.p]
        try:allprocs+=self.p.children(recursive=True)
        except psutil.Error:pass
        rss=0;engine=0
        for p in allprocs:
            try:
                amount=p.memory_info().rss
                rss+=amount
                if 'ollama' in p.name().lower():engine+=amount
            except psutil.Error:continue
        r=dict(free=round(m.available/2**20),used=round((m.total-m.available)/2**20),ram=m.percent,
               cpu=psutil.cpu_percent(),process=round(self.p.memory_info().rss/2**20),tree=round(rss/2**20),engine=round(engine/2**20))
        if self.readers:
            try:
                self.pd.CollectQueryData(self.q)
                a=[self.pd.GetFormattedCounterValue(i,self.pd.PDH_FMT_DOUBLE)[1] for i in self.readers]
                r.update(shared=round(sum(a[:-1])/2**20),pages_s=round(a[-1],1))
            except Exception:pass
        if self.g:
            try:
                v=(c.c_uint*2)();temp=c.c_uint();mem=(c.c_ulonglong*3)()
                if not self.g.nvmlDeviceGetMemoryInfo(self.handle,c.byref(mem)):r.update(vram=round(mem[2]/2**20),vram_total=round(mem[0]/2**20))
                if not self.g.nvmlDeviceGetUtilizationRates(self.handle,c.byref(v)):r['gpu_pct']=v[0]
                if not self.g.nvmlDeviceGetTemperature(self.handle,0,c.byref(temp)):r['temp']=temp.value
            except Exception:pass
        return r
class Manager:
    def __init__(self):
        self.sensors=None;self.level=0;self.changed=0;self.lock=threading.Lock()
    def assess(self,available,now):
        desired=sum(available<x for x in (3200,2250,1300))
        if desired>self.level or (desired<self.level and now-self.changed>25 and available>(0,3600,2600,1650)[self.level]):
            self.changed=now;self.level=desired
        return ('normal','constrained','high','critical')[self.level]
    def update(self,a):
        if not self.lock.acquire(False):return
        try:
            if not self.sensors:self.sensors=Sensors()
            stats=self.sensors.read();old=self.level
            stats['pressure']=self.assess(stats['free'],time.monotonic())
            a.model.keep=a.cfg.get('retention',120) if self.level==0 else 30
            if not a.capturing or a.standby:a.asr.release(a.sleeping or self.level>=2)
            a.model.tick(a.sleeping,self.level>=2)
            a.resources={**stats,'state':a.model.state,'inference':int(a.model.single.locked())}
            if self.level>=2 and not a.busy and a.tts.synth.voice:a.tts.release_idle()
            if old!=self.level:a.emit(a.current,'system.resource_warning',stats['pressure'])
        finally:self.lock.release()
    def check(self,model):
        available=psutil.virtual_memory().available/2**20
        reserve={'qwen3.5:9b-q4_K_M':7800,'qwen3.5:4b-q4_K_M':4500,'lfm2.5:8b-a1b-q4_K_M':5900}.get(model.name,3100)
        if available<1500 or (model.state in ('COLD','SLEEP') and available<reserve):
            raise RuntimeError('Memory is low. Local commands still work. Please retry the question later.')
