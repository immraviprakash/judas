import bootstrap
from bootstrap import ROOT
from PySide6.QtCore import Qt,QTimer,Signal,QPoint,QRect,QSize,QAbstractNativeEventFilter
from PySide6.QtGui import QPainter,QColor,QPen,QIcon,QPixmap,QFont,QCursor
from PySide6.QtWidgets import (QWidget,QDialog,QLabel,QPushButton,QVBoxLayout,QHBoxLayout,
    QLineEdit,QPlainTextEdit,QApplication,QMenu,QSystemTrayIcon,QTabWidget,QComboBox,
    QCheckBox,QSpinBox,QSlider,QFrame,QMessageBox,QProgressBar,QFormLayout,QDialogButtonBox)
import ctypes,ctypes.wintypes as wt
import win32gui as gui
from notebook import open_book
from assistant import PHRASES,Voiceprint,work
from voice import np
STYLE="""
QWidget{color:#f6f3ff;font-family:'Segoe UI';font-size:14px;}
QDialog,QMenu,QTabWidget::pane,QWidget#panel{background:#1c1929;}
QFrame#surface{background:#1c1929;border:1px solid #484154;border-radius:19px;}
QLabel{background:transparent;}
QLabel#title{font-size:19px;font-weight:700;letter-spacing:2px;}
QLabel#sub{color:#bcb4ce;font-size:12px;}
QLabel#live{color:#82e7c8;font-size:12px;font-weight:600;}
QLabel#warning{color:#ffbc94;font-size:13px;}
QLabel#section{font-size:17px;font-weight:600;}
QPushButton,QComboBox,QSpinBox{border:1px solid #433c55;border-radius:9px;background:#302b41;padding:7px 11px;font-weight:500;}
QPushButton:hover,QMenu::item:selected{background:#49405e;}
QPushButton:pressed{background:#5b4a74;}
QPushButton:disabled{color:#89819d;background:#262235;}
QPushButton#mint{background:#85ebcc;color:#102821;border-color:#85ebcc;font-weight:650;}
QPushButton#mint:disabled{background:#373343;color:#918a9f;border-color:#4a4456;}
QPushButton#mint:hover{background:#a8fce3;}
QPushButton#mint:pressed{background:#50c7a9;}
QPushButton#stop{color:#ffb6bc;background:#432935;border-color:#633745;}
QPushButton#stop:hover{background:#663046;}
QPushButton#bare{background:transparent;border:none;color:#c6bbdb;padding:5px;}
QPushButton#bare:hover{background:#383247;}
QLineEdit,QPlainTextEdit{background:#13121f;border:1px solid #453e57;border-radius:10px;color:#f4f1ff;padding:9px;selection-background-color:#276959;}
QLineEdit:focus{border:1px solid #7fdfc8;}
QPlainTextEdit#answer{background:transparent;border:none;padding:0px;font-size:15px;}
QMenu{border:1px solid #514866;padding:6px;}
QMenu::item{padding:7px 20px;border-radius:5px;}
QProgressBar{background:#3f3750;border:none;border-radius:2px;}
QProgressBar::chunk{background:#74e9c2;border-radius:2px;}
QTabWidget::pane{border:0px;}
QTabBar::tab{background:#242033;padding:9px 17px;color:#bfb6d4;}
QTabBar::tab:selected{color:#8df4d4;border-bottom:2px solid #8df4d4;}
QComboBox QAbstractItemView{background:#2b263b;selection-background-color:#514868;}
QCheckBox{spacing:10px;padding:5px 0px;}
QCheckBox::indicator{width:17px;height:17px;border:1px solid #77698c;border-radius:6px;}
QCheckBox::indicator:checked{background:#83e9ca;border:3px solid #326e60;}
QToolTip{background:#302b41;color:white;padding:5px;border:none;}
QScrollBar:vertical{background:transparent;width:7px;}
QScrollBar::handle:vertical{background:#625875;border-radius:3px;}
QScrollBar::add-line:vertical,QScrollBar::sub-line:vertical{height:0px;}
"""
def label(text,style=''):
    w=QLabel(text);w.setTextFormat(Qt.PlainText);w.setObjectName(style);return w
def button(text,fn=None,style='',tip=''):
    w=QPushButton(text);w.setObjectName(style);w.setCursor(Qt.PointingHandCursor);w.setAutoDefault(False)
    if fn:w.clicked.connect(lambda _=False:fn())
    if tip:w.setToolTip(tip)
    return w
def row(*items):
    box=QHBoxLayout();box.setSpacing(8)
    for item in items:
        if item is None:box.addStretch(1)
        else:box.addWidget(item)
    return box
def note(text,style='sub'):
    w=label(text,style);w.setWordWrap(True);return w
class Hotkey(QAbstractNativeEventFilter):
    def __init__(self,stop):super().__init__();self.stop=stop;self.code=0
    def register(self,value):
        n=int(value.split('F')[-1]);id=5020+n
        if id==self.code:return True
        if not ctypes.windll.user32.RegisterHotKey(None,id,0x4003,111+n):return False
        self.close();self.code=id
        return True
    def close(self):
        if self.code:ctypes.windll.user32.UnregisterHotKey(None,self.code)
        self.code=0
    def nativeEventFilter(self,kind,msg):
        if kind in (b'windows_generic_MSG',b'windows_dispatcher_MSG'):
            m=wt.MSG.from_address(int(msg))
            if m.message==0x02B1 and m.wParam in (7,2,4):
                self.stop();return False,0
            if m.message==0x312 and m.wParam==self.code:
                QTimer.singleShot(0,self.stop);return True,0
        return False,0
class Marker(QWidget):
    def __init__(self):
        super().__init__(None,Qt.Tool|Qt.FramelessWindowHint|Qt.WindowStaysOnTopHint|Qt.WindowTransparentForInput|Qt.WindowDoesNotAcceptFocus)
        self.setAttribute(Qt.WA_TranslucentBackground);self.setAttribute(Qt.WA_ShowWithoutActivating)
        self.expire=QTimer(self);self.expire.setSingleShot(True);self.expire.timeout.connect(self.hide)
    def point(self,h,box,name='',style='box',rect=None):
        from perception import valid
        if not gui.IsWindow(h) or not valid(box,gui.GetWindowRect(h)):return
        self.anchor=(h,rect or gui.GetWindowRect(h));self.kind=style;self.caption=name[:32]
        x,y,r,b=box;self.show()
        gui.SetWindowPos(int(self.winId()),-1,x-12,y-44,max(240,r-x+30),b-y+60,0x0010)
        f=self.devicePixelRatioF();self.box=QRect(round(9/f),round(41/f),round((r-x+6)/f),round((b-y+6)/f))
        self.update();self.expire.start(5500)
    def paintEvent(self,e):
        if not hasattr(self,'box'):return
        p=QPainter(self);p.setRenderHint(QPainter.Antialiasing);p.setPen(QPen(QColor('#64ffd9'),3));p.setBrush(QColor(80,235,200,26))
        r=self.box
        if self.kind=='circle':p.drawEllipse(r)
        else:p.drawRoundedRect(r,6,6)
        if self.kind in ('arrow','point'):
            x=r.center().x();y=r.top()
            p.drawLine(x+16,y-16,x,y);p.drawLine(x,y,x,y-10);p.drawLine(x,y,x+10,y)
        p.setPen(Qt.NoPen);p.setBrush(QColor('#102b2b'));p.drawRoundedRect(6,2,178,21,5,5)
        p.setPen(QColor('#8cffe1'));p.drawText(12,18,p.fontMetrics().elidedText(('1   ' if self.kind=='mark' else '')+self.caption,Qt.ElideRight,162))

class Enroll(QDialog):
    def __init__(self,bar):
        super().__init__(bar);self.bar=bar;self.a=bar.a;self.samples=[];self.setWindowTitle('JUDAS  ·  Voice profile')
        self.setFixedWidth(438);v=QVBoxLayout(self);v.setContentsMargins(22,21,22,22);v.setSpacing(13)
        v.addWidget(label('Teach JUDAS your voice','section'))
        v.addWidget(note('Read five short lines. Use a normal voice, then vary pace and volume. Three samples build the profile and two check it. Raw audio stays in memory. Only a Windows-protected voice embedding is saved after both checks pass.'))
        v.addWidget(note('Voice matches are estimates. They never change permissions. Use a quiet room and pause between lines.','warning'))
        self.phase=label('','live');self.sentence=note('','section');self.info=note('')
        for w in (self.phase,self.sentence,self.info):v.addWidget(w)
        self.mic=button('Enable microphone',self.enable);self.take=button('Record phrase',self.start,'mint')
        v.addLayout(row(self.mic,self.take))
        v.addLayout(row(button('Start over',self.restart,'bare'),None,button('Close',self.reject)))
        self.refresh()
    def enable(self):
        self.bar.toggle_mic();self.refresh()
    def refresh(self):
        enabled=self.a.mic.enabled;n=len(self.samples)
        self.mic.setText('Mute microphone' if enabled else 'Enable microphone')
        self.take.setEnabled(enabled and n<len(PHRASES))
        self.phase.setText(f'{"Build" if n<3 else "Check"}   ·   {min(n+1,5)} of 5')
        self.sentence.setText(PHRASES[n] if n<5 else 'Voice profile saved on this PC.')
    def restart(self):
        self.bar.stop();self.samples=[];self.info.setText('');self.refresh()
    def start(self):
        self.take.setEnabled(False);self.info.setText('Listening… stop speaking when finished.')
        self.a.listen(enroll=True)
    def receive(self,v):
        if not self.isVisible():return
        if self.samples and not Voiceprint.match(v,Voiceprint.centroid(self.samples[:3])):
            self.info.setText('This sample differed too much. Please retry the same line.');self.refresh();return
        self.samples.append(v);self.info.setText('Sample accepted.')
        if len(self.samples)==5:
            if self.a.perm.locked or self.a.db.get('profile') is not None:return
            self.a.db.set('profile',Voiceprint.centroid(self.samples[:3]).tolist())
            self.a.owner_available=True
            self.info.setText('Both held-out checks passed. This profile does not authorize actions.')
            self.bar.mute_mic()
        self.refresh()
    def done(self,n):
        self.bar.mute_mic();self.samples.clear();super().done(n)

class Settings(QDialog):
    def __init__(self,bar):
        super().__init__(bar);self.bar=bar;self.a=bar.a;c=self.a.cfg
        self.setWindowTitle('JUDAS  ·  Settings');self.setFixedWidth(485)
        v=QVBoxLayout(self);v.setContentsMargins(17,17,17,17);tabs=QTabWidget();v.addWidget(tabs)
        def page(title):
            w=QWidget();p=QVBoxLayout(w);p.setSpacing(10);p.setContentsMargins(8,17,8,10);tabs.addTab(w,title);return p
        def change(k,val):
            if k=='hotkey' and not bar.hot.register(val):bar.alert('Shortcut in use. The previous key remains active.');return
            if k=='hotkey':bar.key_ok=True
            if k=='out_loud' and not val:bar.stop()
            if k=='any_speaker':
                if self.a.perm.locked:return
                self.wake.setChecked(False)
                bar.mute_mic()
            c[k]=val;self.a.save()
            if k=='retention':self.a.model.keep=val
            if k in ('input','output','lang'):bar.mute_mic()
            if k in ('size','top','eco'):
                bar.pet.packet[k]=val;bar.pet.send()
            bar.controls()
        def check(p,title,k):
            w=QCheckBox(title);w.setChecked(c.get(k,False));w.toggled.connect(lambda val:change(k,val));p.addWidget(w)
        def combo(p,title,k,options):
            w=QComboBox();w.setMinimumWidth(250);w.setMaximumWidth(286)
            for text,val in options:w.addItem(text,val)
            w.setCurrentIndex(max(0,w.findData(c[k])))
            w.currentIndexChanged.connect(lambda _:change(k,w.currentData()))
            p.addLayout(row(label(title),None,w));return w
        voice=page('Voice')
        check(voice,'Accept commands from any voice','any_speaker')
        voice.addWidget(note('Nearby people and recordings can give commands. Safety Lock and action approvals still apply. Changing this turns the mic off.'))
        try:
            import sounddevice as sd
            devices=sd.query_devices()
        except Exception:devices=[]
        for key,title in [('input','Microphone'),('output','Speaker')]:
            options=[('System default',None)]+[(str(d['name'])[:35],i) for i,d in enumerate(devices) if d['max_'+key+'_channels'] and d['hostapi']==0]
            combo(voice,title,key,options)
        combo(voice,'Speech language','lang',[('English','en'),('Auto · experimental','')])
        combo(voice,'Voice','voice',[('Ryan · Piper','Ryan'),('David · Windows','David'),('Zira · Windows','Zira')])
        combo(voice,'Speed','rate',[(str(k)+'×',k) for k in (.8,.9,1.,1.1,1.2,1.3)])
        combo(voice,'Volume','volume',[(str(round(k*100))+'%',k) for k in (.15,.35,.5,.73,.9,1.)])
        check(voice,'Read responses aloud','out_loud')
        self.wake=QCheckBox('Experimental standby · “Judas”');self.wake.setChecked(self.a.standby);voice.addWidget(self.wake)
        self.wake.clicked.connect(self.standby)
        voice.addWidget(note('Enable the microphone before standby. Say “Judas” to wake me.'))
        self.profile=label('','live');voice.addWidget(self.profile);self.profile_status()
        from verification102 import pin_setup
        def test_voice():
            self.wake.setChecked(False);self.bar.voice_check(self);self.profile_status()
        def setup_pin():
            self.wake.setChecked(False);self.bar.mute_mic();pin_setup(self,self.a)
        voice.addLayout(row(button('Test my voice',test_voice,'mint'),button('Backup PIN',setup_pin)))
        if self.a.db.get('profile') is None:voice.addWidget(button('Enroll voice',self.enroll))
        desk=page('Desktop')
        desk.addWidget(label('Companion','section'));check(desk,'Always on top','top');check(desk,'Reduce motion to 30 FPS','eco')
        combo(desk,'Height','size',[(str(i)+' px',i) for i in (170,210,264,315,380,440)])
        desk.addWidget(button('Show or hide JUDAS',bar.character))
        desk.addWidget(label('Emergency stop','section'))
        combo(desk,'Global shortcut','hotkey',[(f'Ctrl+Alt+F{i}',f'Ctrl+Alt+F{i}') for i in (8,7,6,10,11)])
        desk.addWidget(note('Stops playback, listening, observation and pending actions, even during model generation. A disabled or conflicting shortcut is reported.'))
        desk.addLayout(row(button('Sleep',lambda:self.a.submit('sleep')),button('Wake',lambda:self.a.submit('wake up')),button('Safety lock',bar.lock)))
        desk.addLayout(row(button('Power mode',lambda:self.a.submit('power up')),button('Suit off',lambda:self.a.submit('stand down'))))
        combo(desk,'Keep warm','retention',[(str(i)+' minutes',60*i) for i in (2,5,10,15)])
        self.stats=note('Reading system usage…');desk.addWidget(self.stats)
        desk.addStretch(1)
        daily=page('Daily use')
        from desktop20 import startup_path,startup
        daily.addWidget(label('Windows sign-in','section'))
        start=QCheckBox('Start with Windows · current user only')
        start.setChecked(startup_path().is_file());daily.addWidget(start)
        def change_start(enabled):
            try:
                if self.a.perm.locked:raise ValueError('Unlock JUDAS first.')
                startup(enabled)
            except Exception as e:
                start.setChecked(startup_path().is_file());QMessageBox.warning(self,'Startup',str(e)[:140])
        start.clicked.connect(change_start)
        daily.addWidget(note('Creates a visible shortcut in your Startup folder. The microphone and screen start off. Uncheck to remove the shortcut.'))
        check(daily,'Notify me about low memory','warnings')
        daily.addWidget(label('Conversation','section'))
        check(daily,'Using headphones · bypass echo subtraction','headphones')
        daily.addWidget(note('Live Mode stays on until muted. Headphones improve interruption accuracy. Use Push to Talk if speaker leakage triggers interruptions.'))
        daily.addWidget(note('Enable the mic first. The optional timed mode waits 25 seconds for a follow-up. Live Mode is separate. Stop cancels listening. Standby uses a local wake phrase.'))
        daily.addLayout(row(button('Start conversation',lambda:(self.accept(),bar.a.submit('start conversation')),'mint'),button('Stop listening',bar.mute_mic)))
        daily.addWidget(label('Desktop access','section'))
        daily.addWidget(note('Choose Screen off to review one window. Local OCR and image analysis require the image checkbox. Each click or draft requires separate approval. Use a non-sensitive window.'))
        daily.addStretch(1)
        privacy=page('Memory')
        privacy.addWidget(label('On this PC','section'));privacy.addWidget(note('Stores up to eight recent text exchanges and 45 task status notes. User preferences and the voice profile use Windows account protection. Do not dictate secrets. Screen answers are excluded.'))
        privacy.addLayout(row(button('Notebook',lambda:open_book(self,self.a),'mint'),button('Show preferences',lambda:self.a.submit('show what you remember'))))
        combo(privacy,'Conversation','tone',[(i.title(),i) for i in ('casual','technical','focus','urgent','supportive')])
        privacy.addWidget(button('Forget browser preference',lambda:self.a.submit('forget my browser preference')))
        privacy.addLayout(row(button('Clear conversation',lambda:self.a.submit('clear conversation')),button('Clear task history',lambda:self.a.submit('clear task history'))))
        privacy.addWidget(label('Recent tasks','section'))
        hist=QPlainTextEdit();hist.setReadOnly(True);hist.setMaximumHeight(105);privacy.addWidget(hist)
        def refresh():
            s='\n'.join(f'{n}   ·   {v}' for n,v in self.a.db.notes()) or 'No recent tasks'
            if s!=hist.toPlainText():hist.setPlainText(s)
            r=self.a.resources
            if r:self.stats.setText(f"{self.a.model.name}  ·  {self.a.model.state}  ·  {r.get('pressure')}\n{r.get('free')} MiB free  ·  JUDAS tree {r.get('tree')} MiB\nSystem CPU {r.get('cpu')}%   GPU {r.get('gpu_pct','—')}%   VRAM {r.get('vram','—')} MiB")
        refresh();self.timer=QTimer(self);self.timer.timeout.connect(refresh);self.timer.start(900)
        privacy.addWidget(note('Use Project with a name and full folder path. Screen access is scoped to one window. File changes and input require review. Never enter credentials.'))
        privacy.addStretch(1)
        v.addLayout(row(button('Exit JUDAS',bar.exit_app,'bare'),None,button('Done',self.accept,'mint')))
    def profile_status(self):self.profile.setText('Voice profile saved' if self.a.db.get('profile') else 'Voice profile not set up')
    def standby(self,enabled):
        if enabled and (not self.a.mic.enabled or self.a.sleeping or self.a.perm.locked):
            self.wake.setChecked(False);QMessageBox.information(self,'Microphone off','Enable the microphone on the command bar first.');return
        self.bar.stop();self.a.standby=enabled
        if enabled:self.a.listen(standby=True)
    def enroll(self):
        self.wake.setChecked(False);self.bar.enroll_voice();self.profile_status()
