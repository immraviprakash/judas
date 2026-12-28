import sys,os,time,threading,json,uuid,traceback
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
import bootstrap
from bootstrap import ROOT
from widgets import *
from assistant import Assistant,Event,work
from bridge import Character
from duplex21 import Duplex
import sight20 as sight,displays21
import win32api,win32process
from desktop_state import stamp
from windows_tools import identity,state_info
from intents102 import VISUAL
from verification102 import Check
from windows_tools import gpu,psutil,gui,private
from inference import Stopped

class Bar(QWidget):
    received=Signal(object)
    def __init__(self,test=False):
        super().__init__(None,Qt.Tool|Qt.FramelessWindowHint|Qt.WindowStaysOnTopHint)
        self.setWindowTitle('JUDAS');self.setAttribute(Qt.WA_TranslucentBackground)
        self.test=test;self.quitting=False;self.expanded=True;self.pending=None;self.enrollment=None
        self.marker=Marker();self.drag=None;self.anim='idle';self.next_standby=0;self.verified=False;self.observing=False
        self.received.connect(self.handle,Qt.QueuedConnection)
        self.a=a=Assistant(self.received.emit,ROOT/'data/test.sqlite3' if test else None)
        self.pet=Character(a.cfg)
        self.monitor_grant=None;self.screen_deadline=0;self.next_scan=0;self.foreground=None;self.test_history=[];self.demo=None;self.panel=None;self.motion=None;self.auto_close=False;self.settings_dialog=None
        a.connected=lambda:bool(self.pet.proc and self.pet.proc.poll() is None and self.pet.status)
        self.live=Duplex(self)
        self.wts=ctypes.windll.wtsapi32.WTSRegisterSessionNotification(ctypes.c_void_p(int(self.winId())),0)
        self.hot=Hotkey(self.mute_mic);QApplication.instance().installNativeEventFilter(self.hot)
        key=a.cfg['hotkey']
        self.key_ok=not test and self.hot.register(key)
        self.icon=QIcon(str(ROOT/'character/art/Judas.ico'));self.setWindowIcon(self.icon)
        self.tray=QSystemTrayIcon(self.icon,self)
        menu=QMenu(self);self.menu=menu
        for name,fn in [('Show JUDAS',self.show_bar),('Stop now',self.stop),('Mute microphone',self.mute_mic),('Show or hide character',self.character),('Settings',self.settings),('Exit JUDAS',self.exit_app)]:
            menu.addAction(name,fn)
        self.tray.setContextMenu(menu)
        self.tray.activated.connect(lambda why:self.show_bar() if why==QSystemTrayIcon.Trigger else None)
        if not test:self.tray.show()
        self.setFixedWidth(427)
        outer=QVBoxLayout(self);outer.setContentsMargins(0,0,0,0);self.surface=QFrame();self.surface.setObjectName('surface');outer.addWidget(self.surface)
        v=QVBoxLayout(self.surface);v.setContentsMargins(17,14,17,14);v.setSpacing(10)
        avatar=label('');avatar.setPixmap(self.icon.pixmap(36,36))
        self.status=label('Ready','live')
        self.fold=button('⌃',self.expand,'bare','Collapse or expand');self.fold.setFixedWidth(26)
        self.sound=button('Voice on',self.toggle_speech,'bare','Toggle speech output')
        gear=button('⚙',self.settings,'bare','Settings');gear.setStyleSheet('font-size:21px;padding:1px 4px')
        hide=button('—',self.hide_bar,'bare','Hide to tray')
        v.addLayout(row(avatar,label('JUDAS','title'),self.status,None,self.sound,gear,hide))
        self.content=QWidget();box=QVBoxLayout(self.content);box.setContentsMargins(1,0,1,0);box.setSpacing(6)
        self.question=label('LOCAL   /   JUDAS','sub');self.question.setTextInteractionFlags(Qt.TextSelectableByMouse)
        self.answer=QPlainTextEdit();self.answer.setObjectName('answer');self.answer.setReadOnly(True);self.answer.setFixedHeight(84);self.answer.setFrameShape(QFrame.NoFrame)
        self.answer.setPlainText('Ready, Sir. Ask me a question, open an app, or select Screen off to review a window. The microphone starts off.')
        box.addWidget(self.question);box.addWidget(self.answer);v.addWidget(self.content)
        self.input=QLineEdit();self.input.setPlaceholderText('Ask JUDAS…');self.input.setMaxLength(1800);self.input.returnPressed.connect(self.send)
        self.input.setClearButtonEnabled(True)
        go=button('Send',self.send,'mint');go.setMinimumHeight(38)
        v.addLayout(row(self.input,go))
        self.modes=QComboBox();self.modes.addItems(['Mic Off','Push to Talk','Wake Word','Live Conversation'])
        self.modes.activated.connect(self.choose_mode)
        self.live_button=button('LIVE MODE',lambda:self.choose_mode(0 if self.live.active else 3),'mint')
        self.badge=button('●  LIVE   ·   Mute',self.mute_mic,'stop')
        self.badge.setWindowFlags(Qt.Tool|Qt.FramelessWindowHint|Qt.WindowStaysOnTopHint)
        self.badge.setAttribute(Qt.WA_ShowWithoutActivating)
        self.badge.adjustSize();self.badge.move(QApplication.primaryScreen().availableGeometry().right()-self.badge.width()-12,12)
        v.addLayout(row(self.modes,None,self.live_button))
        self.enable=button('Enable mic',self.toggle_mic)
        self.talk=button('Hold Talk',None,'','Hold while speaking, then release');self.talk.pressed.connect(self.ptt);self.talk.released.connect(self.end_ptt)
        self.once=button('Listen once',self.once_listen)
        self.stop_btn=button('Stop',self.stop,'stop','Emergency stop')
        v.addLayout(row(self.enable,self.talk,self.once,None,self.stop_btn))
        self.level=QProgressBar();self.level.setRange(0,100);self.level.setFixedHeight(4);self.level.setTextVisible(False);v.addWidget(self.level)
        self.flags=label('Mic off','sub');self.screen=button('Screen off',self.ask_screen,'bare','Observe a window with permission')
        self.lockbtn=button('Lock',self.lock,'bare');v.addLayout(row(self.flags,None,self.screen,self.lockbtn,self.fold))
        self.hint=label('','sub');v.addWidget(self.hint)
        self.indicate('Ready');self.controls()
        self.adjustSize()
        frame=QApplication.primaryScreen().availableGeometry()
        self.move(max(frame.left()+5,frame.right()-self.width()-294),max(frame.top()+5,frame.bottom()-self.height()-27))
        self.recover_after=0;self.last_pose='';self.pending_self=None
        self.clock=QTimer(self);self.clock.timeout.connect(self.poll);self.clock.start(90)
        self.measure=QTimer(self);self.measure.timeout.connect(self.measurement);self.measure.start(12000);self.measurement()
        if a.cfg['show']:self.start_pet()
        self.hot_hint()
        if a.db.volatile:self.alert('Local memory unavailable. This session is temporary. Nothing will persist.')
    def hot_hint(self):
        self.hint.setText(('Stop   '+self.a.cfg['hotkey'] if self.key_ok else 'Shortcut busy · choose another in Settings')+'     ·     On this PC')
    def start_pet(self):
        try:self.pet.start()
        except Exception:self.alert('Character unavailable. Text and voice still work.')
    def avatar(self):
        p=self.pet;data={'visible':False,'mode':'hidden'}
        if p.proc and p.proc.poll() is None:
            wins=[]
            def collect(h,_):
                if win32process.GetWindowThreadProcessId(h)[1]==p.proc.pid and gui.IsWindowVisible(h):wins.append(h)
                return True
            gui.EnumWindows(collect,None)
            if wins:
                h=max(wins,key=lambda h:gui.GetWindowRect(h)[2]-gui.GetWindowRect(h)[0])
                l,u,r,b=gui.GetWindowRect(h)
                monitor=win32api.MonitorFromWindow(h,2);info=win32api.GetMonitorInfo(monitor)
                x,y,X,Y=info['Work'];dx=((l+r)*.5-x)/(X-x);dy=((u+b)*.5-y)/(Y-y)
                spot=('top' if dy<.36 else 'bottom' if dy>.64 else 'center')+' '+('left' if dx<.36 else 'right' if dx>.64 else 'center')
                data.update(hwnd=h,visible=not gui.IsIconic(h) and 0<dx<1 and 0<dy<1,position=spot.replace('center center','center'),bounds=(l,u,r,b),display=info['Device'][-1],mode=('Power Mode' if p.status.get('suit')==1 else p.status.get('state','starting')),helmet=p.status.get('seal'))
        self.a.world.character={k:v for k,v in data.items() if k!='hwnd'}
        return data
    def own(self,t,ctx,attempt=0):
        a=self.a
        if a.current!=t or t.kill.is_set() or a.perm.locked or self.quitting:return
        try:
            if ctx.action=='focus':self.show_bar();a.reply(t,'Here I am.');return
            info=self.avatar()
            if ctx.action=='status':
                a.reply(t,f"Sir, my character is {info['mode']}. Mic {'enabled' if a.mic.enabled else 'off'}, screen access {'on' if self.observing else 'off'}. Model {a.model.name}.");return
            if ctx.action=='hide':
                if self.pet.proc:self.character()
                a.reply(t,'My character is hidden.' if not self.avatar()['visible'] else 'My character is still visible.');return
            if not info.get('hwnd'):
                if not attempt:
                    a.cfg['show']=True;self.start_pet();a.save()
                if attempt>=50:raise RuntimeError()
                QTimer.singleShot(160,lambda:self.own(t,ctx,attempt+1));return
            h=info['hwnd']
            if not info['visible'] or ctx.action=='move':
                ctypes.windll.user32.ShowWindowAsync(ctypes.c_void_p(h),9)
                x,y,X,Y=win32api.GetMonitorInfo(win32api.MonitorFromWindow(int(self.winId()),2))['Work']
                l,u,r,b=info['bounds'];w=r-l;ht=b-u;where=ctx.target or 'bottom right'
                left=x+12 if 'left' in where else X-w-12 if 'right' in where else (X+x-w)//2
                top=y+12 if 'top' in where else Y-ht-12 if 'bottom' in where else (Y+y-ht)//2
                gui.SetWindowPos(h,0,left,top,w,ht,0x0010|0x0004)
                info=self.avatar()
            if not info['visible']:raise RuntimeError()
            a.reply(t,"I'm at the "+info['position']+' of display '+str(info['display'])+', Sir.')
        except Exception:a.reply(t,'I could not verify the character window.','failed')
    def character(self):
        if self.a.perm.locked:return
        if self.pet.proc:self.pet.hide();self.a.cfg['show']=False
        else:self.start_pet();self.a.cfg['show']=True
        self.a.save()
    def show_bar(self):
        if self.a.perm.locked:return self.lock()
        self.badge.hide();self.show();self.raise_();self.activateWindow();self.input.setFocus()
    def hide_bar(self):
        if self.live.active:
            if self.observing:self.stop()
            self.badge.show()
        elif self.a.mic.enabled or self.observing:self.mute_mic()
        self.hide()
    def closeEvent(self,e):
        if self.quitting:e.accept()
        else:e.ignore();self.hide_bar()
    def mousePressEvent(self,e):
        if e.button()==Qt.LeftButton:self.drag=e.globalPosition().toPoint()-self.pos()
    def mouseMoveEvent(self,e):
        if self.drag is not None and e.buttons()&Qt.LeftButton:self.move(e.globalPosition().toPoint()-self.drag)
    def mouseReleaseEvent(self,e):self.drag=None
    def expand(self):
        bottom=self.y()+self.height()
        self.expanded=not self.expanded;self.content.setVisible(self.expanded);self.fold.setText('⌃' if self.expanded else '⌄')
        self.adjustSize();self.move(self.x(),max(0,bottom-self.height()))
    def indicate(self,state,pose=None,amp=0.):
        self.status.setText(state)
        self.a.world.meter.mark('ui.'+state,self.a.current)
        if pose:
            self.anim=pose;self.pet.send(pose,amp)
    def alert(self,s):self.answer.setPlainText(s)
    def controls(self):
        a=self.a;c=a.cfg;enabled=a.mic.enabled;locked=a.perm.locked
        if self.live.active and (locked or not enabled or a.sleeping):self.live.stop()
        self.modes.setCurrentIndex(3 if self.live.active else 2 if a.standby and enabled else int(enabled))
        self.live_button.setText('●  LIVE  ·  Mute' if self.live.active else 'LIVE MODE')
        self.live_button.setEnabled(not locked);self.modes.setEnabled(not locked)
        if not self.live.active:self.badge.hide()
        self.enable.setText('Mute mic' if enabled else 'Enable mic')
        self.enable.setEnabled(not locked)
        for b in (self.talk,self.once):b.setEnabled(enabled and not locked and not a.sleeping)
        self.talk.setToolTip('Hold to interrupt and speak' if enabled else 'Enable mic first')
        self.sound.setText('Voice on' if c['out_loud'] else 'Muted')
        self.lockbtn.setText('Unlock' if locked else 'Lock')
        self.screen.setText('Stop observing' if self.observing else 'Screen off')
        self.screen.setEnabled(not locked)
        mic='Mic off' if not enabled else ('Mic live' if a.capturing else 'Mic ready')
        if self.live.active:mic='● LIVE  ·  '+('hearing' if a.capturing else 'mic on')
        elif enabled and a.converse:mic+=' · follow-up'
        elif enabled and a.standby:mic+=' · standby'
        if a.any_speaker:
            mic=('● LIVE' if self.live.active else 'Wake' if a.standby and enabled else 'Mic on' if enabled else 'Mic off')+' · Any voice'
        elif enabled and a.speaker_hint and not a.capturing and a.busy:mic+=' · '+a.speaker_hint
        badge='● LIVE · Any voice · Mute' if a.any_speaker else '● LIVE · Mute'
        if self.badge.text()!=badge:
            self.badge.setText(badge);self.badge.adjustSize()
            self.badge.move(QApplication.primaryScreen().availableGeometry().right()-self.badge.width()-12,12)
        self.flags.setText(mic);self.flags.setStyleSheet('color:#ffbf91' if enabled else 'color:#bcb4ce')
        self.tray.setToolTip('JUDAS  ·  '+mic+('  ·  Observing' if self.observing else ''))
        if not a.capturing and not self.live.active:self.level.setValue(0)
        self.hot_hint()
        if self.observing:self.hint.setText('Window access active   ·   Stop to revoke');self.hint.setStyleSheet('color:#ffbd89')
        else:self.hint.setStyleSheet('')
    def send(self):
        text=self.input.text().strip()
        if not text:return
        self.input.clear();self.stop_observation(True)
        if not self.expanded:self.expand()
        self.a.submit(text);self.controls()
    def toggle_speech(self):
        if self.a.perm.locked:return
        self.a.cfg['out_loud']=not self.a.cfg['out_loud']
        if not self.a.cfg['out_loud']:self.stop()
        self.a.save();self.controls()
    def choose_mode(self,mode):
        if self.a.perm.locked:return
        self.mute_mic()
        if not mode:return
        if not self.wts:
            self.alert('Windows session monitoring is unavailable. Microphone remains off.');return
        a=self.a;a.sleeping=False;a.mic.enabled=True
        if mode==2:
            a.standby=True;self.next_standby=0;self.alert('Say Judas to wake me. Listening locally.')
        elif mode==3:
            self.live.start()
            self.alert('Any nearby voice can give commands. Say “Stop listening” to mute.' if a.any_speaker else 'Live microphone on. Speak naturally. Say “Stop listening” to mute.')
        else:self.alert('Hold Talk while speaking or click Listen once.')
        self.indicate('Waiting' if mode==3 else 'Ready','idle');self.controls()
    def mute_mic(self):
        self.live.stop();self.a.mic.mute();self.a.speaker_hint='';self.stop()
    def toggle_mic(self):
        if self.a.mic.enabled:self.mute_mic();return
        if self.a.perm.locked:return
        self.stop();self.a.sleeping=False;self.a.mic.enabled=True
        self.indicate('Ready','idle');self.alert('Mic ready. Hold Talk to speak, or use Listen once. For a voice check, open Settings → Voice → Test my voice.')
        self.controls()
    def ptt(self):
        if self.a.perm.locked:return
        if self.live.active:self.live.remember();self.choose_mode(1)
        if self.a.mic.enabled:
            self.stop_observation(True);self.a.listen();self.controls()
    def end_ptt(self):self.a.release.set()
    def once_listen(self):self.ptt()
    def stop_observation(self,keep=False):
        if not keep:self.a.task_scope=None;self.monitor_grant=None;self.screen_deadline=0;self.a.mark=None;self.a.world.transient=None
        self.a.scope.revoke();self.observing=bool(self.a.task_scope or self.monitor_grant);self.marker.hide()
    def stop(self):
        if self.quitting:return
        for panel in (self.demo,self.panel):
            if panel:panel.cancel_capture()
        self.motion=None;self.auto_close=False
        if self.live.active:
            self.live.serial+=1
            if self.live.turn:self.live.turn.stop()
        self.a.cancel();self.stop_observation()
        self.verified=False
        if self.pending:self.pending.reject()
        if self.enrollment:self.enrollment.refresh()
        self.alert('Stopped, Sir.');self.indicate('Stopped','safety' if self.a.perm.locked else ('sleeping' if self.a.sleeping else 'idle'));self.controls()
    def lock(self):
        if self.a.perm.locked:
            if self.demo:self.demo.show();self.demo.raise_();self.demo.activateWindow()
            return
        self.stop_observation();self.a.submit('safety lock');self.controls()
    def settings(self):
        if self.a.perm.locked:return self.lock()
        if self.live.active:self.mute_mic()
        dlg=self.settings_dialog=Settings(self);dlg.exec();dlg.timer.stop();dlg.deleteLater();self.settings_dialog=None;self.controls()
    def voice_check(self,parent=None):
        if self.a.perm.locked or self.panel:return
        self.mute_mic()
        self.panel=Check(parent or self,self);self.panel.exec();self.panel.deleteLater();self.panel=None;self.controls()
    def unlock_reaction(self,voice):
        self.demo.deleteLater();self.demo=None
        a=self.a;a.mic.mute();a.sleeping=False
        t=a.new('verification')
        self.indicate('Verified','success');self.alert('Welcome back, Sir.');self.controls()
        def ready():
            if self.quitting or a.perm.locked:return
            if not a.cfg['show']:self.pet.hide()
            if t!=a.current or t.kill.is_set():return
            self.indicate('Ready','idle')
            a.reply(t,'Voice recognized. Welcome back, Sir.' if voice else 'Welcome back, Sir.')
        QTimer.singleShot(1150,ready)
    def enroll_voice(self):
        if self.a.perm.locked or self.a.owner_available or self.a.db.get('profile') is not None:return
        self.stop();self.enrollment=Enroll(self);self.enrollment.exec();self.enrollment.deleteLater();self.enrollment=None
    def ask_screen(self):
        if self.a.perm.locked:return
        if self.observing:self.stop();return
        q=self.input.text().strip() or 'Describe the visible window and its main controls.'
        self.input.clear()
        t=self.a.new('observation');self.a.request_screen(t,q)
    def confirm_file(self,ev,step):
        a=self.a;t=a.current
        d=QDialog(self);d.setWindowTitle('JUDAS   ·   Recycle one file')
        d.setFixedWidth(530);v=QVBoxLayout(d);v.setContentsMargins(22,20,22,20);v.setSpacing(14)
        title='Are you sure you want to delete this file, Sir?'
        v.addWidget(label(title,'section'))
        path=note(step.args[0],'live');path.setTextFormat(Qt.PlainText);path.setTextInteractionFlags(Qt.TextSelectableByMouse)
        v.addWidget(path)
        v.addWidget(note(f'{step.stamp[1]:,} bytes   ·   Move only this file to the Recycle Bin.'))
        status=note('Choose Yes or No. Background speech cannot confirm this request.','warning');v.addWidget(status)
        no=button('No',d.reject);yes=button('Yes · Recycle',d.accept,'stop')
        voice=button('Hold to say yes',None,'mint')
        for b in (yes,voice,no):b.setAutoDefault(False)
        no.setDefault(True);no.setFocus()
        v.addLayout(row(no,None,voice,yes))
        self.pending=d;self.release_yes=threading.Event();release=self.release_yes
        until=time.monotonic()+45
        def ready():
            return self.pending==d and d.isVisible() and a.current==t and not t.kill.is_set() and not a.perm.locked and time.monotonic()<until
        def hear():
            from voice import trim
            try:
                b=a.mic.record(t,a.cfg['input'],release,lambda *args:None)
                t.check()
                if not release.wait(.6) or not 2500<=len(b)<=48000:raise ValueError()
                with a.asr.lock:
                    t.check()
                    ans=a.asr.decode(trim(b),'en',partial=True).casefold().strip(' .!,?')
                a.emit(t,'file.answer',ans=='yes')
            except Exception:a.emit(t,'file.answer',False)
        def press():
            if not ready() or not d.isActiveWindow() or not a.mic.enabled or a.tts.active:return
            if self.live.active:self.live.stop()
            a.standby=a.converse=False
            self.controls();yes.setEnabled(False);status.setText('Listening for one answer. Release when finished.')
            self.indicate('Listening','listening');work(hear)
        def finish():
            release.set();voice.setEnabled(False);status.setText('Checking your answer…')
        voice.pressed.connect(press);voice.released.connect(finish)
        voice.setVisible(a.mic.enabled)
        if a.mic.enabled:status.setText('Hold the voice button and say “yes” for this file only. This switches to Push to Talk.')
        spoken=a.cfg['out_loud'] and a.cfg['volume']>0
        yes.setEnabled(not spoken);voice.setEnabled(not spoken)
        d.voice_button=voice;d.yes_button=yes;d.no_button=no;d.file_path=path
        if spoken:
            a.say(t,title);a.tts.queue(t,None,a.cfg)
        timer=QTimer(d);timer.setSingleShot(True);timer.timeout.connect(d.reject);timer.start(45000)
        accepted=d.exec()==QDialog.Accepted
        timer.stop();release.set();self.pending=None;d.deleteLater()
        ok=accepted and time.monotonic()<until and a.current==t and not a.perm.locked and not t.kill.is_set()
        a.approve(ev.task,ok)
        if not ok and t.kill.is_set() and not self.quitting and not a.perm.locked and a.taskname=='recycle':
            self.stop_observation();self.indicate('Stopped','idle');self.alert('Cancelled, Sir.');self.controls()
    def permission(self,ev):
        pending=self.a.desktop_pending
        if pending and pending[0].id==ev.task and len(pending[2])==1 and pending[2][0].verb=='recycle':
            self.confirm_file(ev,pending[2][0]);return
        d=QMessageBox(self);self.pending=d;d.setTextFormat(Qt.PlainText)
        d.setWindowTitle('JUDAS   ·   Review action')
        data=ev.payload
        d.setText(data['request']+'\n\n'+'\n'.join(data['actions']))
        info='This opens the exact address in your normal browser. Continue once?' if data['external'] else 'Confirm this request once. Voice matching never approves an action.'
        if any(line.startswith('Close window') for line in data['actions']):info='Save any work first. Windows may ask about unsaved changes. JUDAS will never dismiss that prompt.'
        if any(line.startswith('Recycle') for line in data['actions']):info='Windows will be asked to recycle this file. Verify your backup first. Recovery depends on Windows and disk settings.'
        if any(line.startswith('Lock windows') for line in data['actions']):info='This locks your Windows session. Use your normal Windows sign-in to return.'
        d.setInformativeText(info)
        d.setStandardButtons(QMessageBox.Ok|QMessageBox.Cancel);d.setDefaultButton(QMessageBox.Cancel)
        ok=d.exec()==QMessageBox.Ok;self.pending=None
        self.a.approve(ev.task,ok)
        if not ok and not self.quitting and not self.a.perm.locked:self.stop_observation();self.indicate('Stopped','idle');self.alert('Stopped, Sir.');self.controls()
    def screen_permission(self,ev):
        a=self.a;t=a.current;question,cmd=ev.payload
        ref=a.mark if cmd and cmd.text in ('it','that','this','that button') else None
        if cmd and cmd.text in ('it','that','this','that button') and (not ref or ref[4]<time.monotonic()):
            a.reply(t,'Highlight a control first. The previous reference expired.','failed');return
        choices=sight.choices()
        self.foreground=choices[0] if choices else None
        if not cmd and self.monitor_grant:
            self.observing=True;self.controls()
            displays21.capture(self,t,self.monitor_grant,question);return
        if cmd:self.monitor_grant=None
        if ref:choices=[w for w in choices if w[0]==ref[0] and w[1:]==ref[1]]
        if cmd and not choices:a.reply(t,'No eligible visible window. Restore the target and try again.','failed');return
        if a.task_scope and not cmd:
            window,until,use_image=a.task_scope
            if window in choices and time.monotonic()<until and 'monitor' not in question.lower():
                self.observing=True;self.controls();self.indicate('Observing','thinking')
                a.observe(t,window[0],question,True,use_image);return
            a.task_scope=None
        d=QDialog(self);d.setWindowTitle('JUDAS   ·   Review window');d.setFixedWidth(476)
        v=QVBoxLayout(d);v.setSpacing(12);v.setContentsMargins(20,18,20,18)
        v.addWidget(label('Review one action' if cmd else 'Choose a window','section'))
        box=QComboBox();box.setFixedWidth(432);v.addWidget(box)
        recent=a.world.last()
        if recent and any(w[0]==recent.hwnd for w in choices) and (cmd or 'that' in question.lower()):self.foreground=next(w for w in choices if w[0]==recent.hwnd)
        for i,(h,n,pid) in enumerate(choices):
            title=gui.GetWindowText(h)
            box.addItem(n+'    ·    '+('Private title' if private(title) else title[:56]))
            if self.foreground==(h,n,pid):box.setCurrentIndex(i)
        if not cmd:
            for i,s in enumerate(QApplication.screens()):
                box.addItem(f'Entire display {i+1}  ·  {s.geometry().width()} × {s.geometry().height()}',s.name())
            box.addItem('All displays  ·  visible windows and desktop','all')
            if 'second monitor' in question.lower():
                if len(QApplication.screens())<2:a.reply(t,'Windows reports only one display.','failed');return
                box.setCurrentIndex(len(choices)+1)
        if cmd:
            v.addWidget(note(cmd.summary()+('   ·   '+ref[2] if ref else ''),'live'))
            v.addWidget(note('Approving focuses this window, reads its controls and attempts this action once. Use only ordinary controls. Verify unsaved work and any consequences before approving.','warning'))
        else:v.addWidget(note('Read visible controls and selected text locally. This task allows follow-up screen questions for up to 65 seconds in this window. Stop observing ends access.'))
        visual=QCheckBox('Allow local image and OCR for this window');v.addWidget(visual)
        v.addWidget(note('Never select a sign-in, financial or private window. Some apps do not mark sensitive content. No capture is saved.'))
        if not cmd:
            v.addWidget(note('Continuous access refreshes window or display metadata until stopped. Images are taken only for questions. Entire displays require the image checkbox.'))
            v.addWidget(button('Continuous access until stopped',lambda:d.done(3)))
        v.addLayout(row(button('Cancel',d.reject),None,None if cmd else button('This task',lambda:d.done(2)),button('Approve once' if cmd else 'Observe once',d.accept,'mint')))
        self.pending=d;action=d.exec();self.pending=None
        if t!=a.current or t.kill.is_set() or a.perm.locked:return
        if not action:self.stop();return
        until=float('inf') if action==3 else time.monotonic()+65
        self.screen_deadline=until
        if not cmd and box.currentIndex()>=len(choices):
            if not visual.isChecked():
                self.stop_observation();a.reply(t,'Select the image checkbox to allow entire display access.','failed');return
            grant=(box.currentData(),displays21.signature(),until)
            self.monitor_grant=grant if action!=1 else None
            a.task_scope=None;self.observing=True;self.controls();self.indicate('Observing','thinking')
            displays21.capture(self,t,grant,question);return
        w=choices[box.currentIndex()];h=w[0]
        if identity(h)!=w[1:]:a.reply(t,'That window changed.','failed');return
        self.observing=True;self.controls();self.indicate('Acting' if cmd else 'Observing','working' if cmd else 'thinking')
        self.alert('Checking '+w[1]+' locally. Press Stop to cancel.')
        if cmd:a.mark=None
        a.task_scope=(w,until,visual.isChecked()) if action in (2,3) else None
        use_image=visual.isChecked()
        def inspect():
            if a.current==t and not t.kill.is_set() and not a.perm.locked and identity(h)==w[1:]:
                a.observe(t,h,question,action!=1,use_image,cmd,ref)
            elif a.current==t:self.stop()
        QTimer.singleShot(95 if cmd else 0,inspect)
    def poll(self):
        if self.quitting:return
        try:
            if self.pet.poll():self.show_bar()
        except Exception as e:
            self.alert(str(e));self.a.world.character={'visible':False}
            if self.a.cfg['show'] and time.monotonic()>self.recover_after:
                self.recover_after=time.monotonic()+45;self.start_pet()
        if self.pet.proc and self.pet.status:
            if self.last_pose!=self.pet.status.get('state'):
                self.last_pose=self.pet.status.get('state');self.a.world.meter.mark('actor.'+self.last_pose,self.a.current)
            if self.a.world.character.get('mode')!=self.last_pose:
                self.a.world.character.update(mode=self.last_pose,suit=self.pet.status.get('suit'),position=(self.pet.status.get('x'),self.pet.status.get('y')))
        if self.marker.isVisible() and hasattr(self.marker,'anchor'):
            h,r=self.marker.anchor
            if not gui.IsWindow(h) or gui.GetWindowRect(h)!=r or gui.IsIconic(h):self.marker.hide()
        if self.observing and self.screen_deadline and time.monotonic()>self.screen_deadline:self.stop();return
        if self.observing and time.monotonic()>self.next_scan:
            self.next_scan=time.monotonic()+1.1
            if self.monitor_grant and self.monitor_grant[1]!=displays21.signature():self.stop();return
            if self.a.task_scope:
                w=self.a.task_scope[0]
                if not gui.IsWindow(w[0]) or identity(w[0])!=w[1:] or gui.IsIconic(w[0]) or sight.AUTH.search(gui.GetWindowText(w[0])):self.stop();return
                self.a.world.transient=(stamp(w[0]),gui.GetWindowText(w[0])[:100])
        if self.a.mark and self.marker.isVisible() and (not gui.IsWindow(self.a.mark[0]) or stamp(self.a.mark[0])!=self.a.mark[7] or win32api.GetLastInputInfo()!=self.mark_input):self.marker.hide()
        if self.motion:
            t,cue,op,line,deadline=self.motion
            if t!=self.a.current or t.kill.is_set() or self.a.perm.locked:self.motion=None
            elif self.a.connected() and self.pet.reached(cue,op):
                self.motion=None;self.a.world.record(t,op,'character','appearance');self.a.reply(t,line)
            elif not self.pet.proc or time.monotonic()>deadline:
                self.motion=None;self.a.reply(t,'I couldn’t confirm the character change.','failed')
        if self.observing and self.a.scope.handle and time.monotonic()>self.a.scope.deadline:self.stop()
        a=self.a
        if self.live.active and (a.sleeping or not a.mic.enabled or a.perm.locked):self.live.stop();self.controls()
        if not self.live.active and not a.perm.locked and not self.panel and not self.settings_dialog and (a.standby or a.converse) and a.mic.enabled and not a.busy and not a.tts.active and time.monotonic()>self.next_standby:
            if a.converse and time.monotonic()>=a.follow_until:
                a.converse=False;self.controls()
                if not a.standby:return
            a.listen(standby=not a.converse);self.controls()
    def measurement(self):
        work(self.a.manager.update,self.a)
    def handle(self,ev):
        a=self.a
        if self.quitting or ev.session!=a.session or ev.task!=a.current.id or a.current.kill.is_set():return
        k=ev.kind;d=ev.payload;t=a.current
        if a.perm.locked and k not in ('locked','show.lock'):return
        if k=='task.created':
            if d=='verification':return
            if d in ('speech','standby','enrollment'):a.speaker_hint=''
            self.verified=False;self.marker.hide()
            self.indicate('Ready' if d=='standby' else 'Thinking','idle' if d=='standby' else 'thinking')
        elif k=='conversation.started':
            self.question.setText(self.question.fontMetrics().elidedText('You   ·   '+d,Qt.ElideRight,375))
            self.answer.clear()
        elif k=='response':self.answer.setPlainText(d)
        elif k=='cleared':self.question.setText('LOCAL   /   JUDAS')
        elif k=='inference.started':self.answer.clear();self.indicate('Thinking','thinking')
        elif k=='inference.retry':self.hint.setText('Reasoning limit reached · retrying with a direct answer')
        elif k=='inference.token':
            from PySide6.QtGui import QTextCursor
            self.answer.moveCursor(QTextCursor.End);self.answer.insertPlainText(d);self.answer.ensureCursorVisible()
        elif k=='inference.completed':self.hint.setText(f"First token {d['first_ms']:.0f} ms  ·  {d['tok_s']} tokens/s")
        elif k=='desktop.plan':a.schedule(t,*d)
        elif k=='task.awaiting_confirmation':self.indicate('Review','idle');self.permission(ev)
        elif k=='task.executing':self.indicate('Working','working');self.alert(d+'…')
        elif k=='task.verifying':self.indicate('Checking','working')
        elif k=='verified':self.verified=True;self.indicate('Done','success')
        elif k=='task.failed':self.indicate('Check','error')
        elif k=='stop.requested':self.stop();self.alert('Stopped, Sir.')
        elif k=='task.cancelled':
            if self.anim not in ('sleeping','safety'):self.question.setText('STOPPED   /   LOCAL')
            self.hint.setText(d);self.controls()
        elif k=='self.request':self.own(t,d)
        elif k=='live.review':
            dlg=QMessageBox(self);dlg.setTextFormat(Qt.PlainText);dlg.setWindowTitle('JUDAS   ·   Check voice request')
            dlg.setText('Voice not verified. Use this request once?\n\n'+('[Private request]' if private(d) or sight.SECRET.search(d) else d))
            dlg.setStandardButtons(QMessageBox.Ok|QMessageBox.Cancel);dlg.setDefaultButton(QMessageBox.Cancel)
            self.pending=dlg;answer=dlg.exec();self.pending=None
            if t==a.current and not t.kill.is_set() and self.live.active:
                if answer==QMessageBox.Ok and not private(d) and not sight.SECRET.search(d):a.submit(d,True,True,live=True)
                else:self.stop()
        elif k=='nomination':
            a.proposal=d[1]
            self.permission(Event(time.time(),'review',a.session,t.id,dict(request=d[0],actions=['Open '+d[1]],external=False)))
        elif k=='active.app':
            candidates=sight.choices();w=candidates[0] if candidates else None
            a.reply(t,'The frontmost eligible application is '+w[1].removesuffix('.exe')+'.' if w and identity(w[0])==w[1:] else 'No foreground application verified.')
        elif k=='character.visible':
            if bool(self.pet.proc)!=d:self.character()
            a.reply(t,'Character visibility requested.' if d else 'Character hide requested.')
        elif k=='screen.mark':self.mark_input=win32api.GetLastInputInfo();self.marker.point(*d)
        elif k=='screen.request':self.screen_permission(ev)
        elif k=='screen.box':self.marker.point(*d)
        elif k=='character.request':
            self.auto_close=False
            op,line=VISUAL[d]
            if not self.pet.proc and a.cfg['show']:self.start_pet()
            if not self.pet.proc:
                a.reply(t,'Show the character first in Settings.','failed');return
            if op in ('open','close') and self.pet.status.get('suit',0)<.99:
                a.reply(t,'Activate Power Mode first.','failed');return
            self.indicate({'on':'Suiting up','off':'Standing down','open':'Opening','close':'Closing'}[op],'idle')
            self.pet.send('idle',armor=op)
            self.motion=(t,self.pet.packet['cue'],op,line,time.monotonic()+14)
        elif k=='show.lock':self.lock()
        elif k=='voice.panel':self.voice_check()
        elif k=='listen.once':self.ptt()
        elif k=='attention':
            if a.standby and a.mic.enabled:a.converse=True;a.follow_until=time.monotonic()+12
            self.indicate('Here','listening')
            if self.pet.status.get('seal',0)>.95:self.auto_close=True;self.pet.send('listening',armor='open')
        elif k=='speech.started':self.indicate('Speaking','speaking')
        elif k=='speech.amplitude':self.pet.send('speaking',d)
        elif k=='speech.failed':self.indicate('Text only','idle');self.alert(self.answer.toPlainText()+'\nAudio unavailable. Check the output in Settings.')
        elif k=='turn.complete':
            self.a.tts.queue(t,None,self.a.cfg)
        elif k=='file.answer':
            d=self.pending
            if d and hasattr(d,'voice_button'):
                if d.isActiveWindow() and a.mic.enabled and self.release_yes.is_set() and ev.payload is True:
                    a.world.meter.mark('file.yes',t);d.accept()
                else:d.reject()
        elif k=='speech.completed':
            if self.pending and hasattr(self.pending,'voice_button'):
                self.pending.voice_button.setEnabled(True);self.pending.yes_button.setEnabled(True)
                self.indicate('Review','idle');return
            if getattr(t,'live',False) and getattr(t,'subject','') and not private(t.subject) and not sight.SECRET.search(t.subject):
                heard=getattr(t,'spoken','') if a.cfg['out_loud'] else getattr(t,'generated','')
                a.live_history=(a.live_history+[(t.subject[:240],heard[-450:])])[-4:]
            a.busy=False;self.next_standby=time.monotonic()+.65
            if a.converse:a.follow_until=time.monotonic()+(12 if a.standby else 25)
            if a.sleeping:self.indicate('Asleep','sleeping')
            elif a.perm.locked:self.indicate('Locked','safety')
            else:
                self.indicate('Waiting' if self.live.active else 'Ready','idle' if self.anim not in ('error','success') else self.anim)
                if self.auto_close:self.auto_close=False;self.pet.send('idle',armor='close')
            self.controls()
        elif k in ('task.completed','task.ended'):
            if a.taskname not in ('observation','interaction','speech','standby'):
                if a.task_scope and a.task_scope[1]!=float('inf'):a.task_scope=None
                if self.monitor_grant and self.monitor_grant[2]!=float('inf'):self.monitor_grant=None
            self.observing=bool(a.task_scope or self.monitor_grant);
            if not self.observing:a.world.transient=None
            self.controls()
            if not a.tts.active and self.anim not in ('error','success','safety','sleeping','speaking','listening'):self.indicate('Ready','idle')
        elif k=='assistant.sleeping':self.stop_observation();self.indicate('Asleep','sleeping');self.controls()
        elif k=='locked':
            self.stop_observation();self.motion=None;self.auto_close=False;self.verified=False
            if self.pending:self.pending.reject()
            if self.panel:self.panel.reject()
            if self.settings_dialog:self.settings_dialog.reject()
            if not self.pet.proc:self.start_pet()
            self.pet.packet.pop('armor',None)
            self.alert(d);self.indicate('Locked','safety');self.controls()
            self.demo=Check(self,self,True);self.demo.show();self.demo.raise_()
            if a.cfg['out_loud'] and a.cfg['volume']>0:
                a.tts.queue(t,d,a.cfg);a.tts.queue(t,None,a.cfg)
        elif k=='microphone.capturing':self.indicate('Standby' if d else 'Listening','idle' if d else 'listening');self.controls()
        elif k in ('voice.wake','voice.activity_started'):self.indicate('Listening','listening')
        elif k=='voice.level':self.level.setValue(int(100*d))
        elif k=='voice.transcription_partial':self.question.setText('Hearing   ·   '+('[Private request]' if private(d) else d[:44]))
        elif k=='voice.activity_ended':a.capturing=False;self.indicate('Decoding','thinking');self.controls()
        elif k=='speaker.result':
            a.speaker_hint={'ANY_SPEAKER':'','OWNER_MATCH':'matched','UNKNOWN_SPEAKER':'unknown','INSUFFICIENT_SPEECH':'','PROFILE_UNAVAILABLE':'no profile'}.get(d,'unverified')
            self.controls()
        elif k.startswith('speaker.'):
            a.speaker_hint={'speaker.recognized':'matched','speaker.unknown':'unknown','speaker.verification_failed':'too short'}[k]
            self.controls()
        elif k in ('voice.transcription_complete','enroll.sample','voice.error'):
            a.capturing=False;a.busy=False
            a.db.task(t.id,a.taskname,'failed' if k=='voice.error' else 'done')
            if k=='voice.transcription_complete':
                self.stop_observation(True);text,matched,ms=d
                if a.standby:a.converse=True;a.follow_until=time.monotonic()+12
                self.a.submit(text,True,matched)
                self.hint.setText(f'Heard in {ms} ms')
                self.question.setToolTip('' if private(text) else text)
                if not self.expanded:self.expand()
            elif k=='enroll.sample':
                self.indicate('Ready','idle')
                if self.enrollment:self.enrollment.receive(d)
            else:
                if a.converse and 'No speech' in d:
                    self.indicate('Ready','idle');self.next_standby=time.monotonic()+.15;self.controls();return
                self.indicate('Retry','error');self.next_standby=time.monotonic()+.8
                if self.enrollment:self.enrollment.info.setText(d);self.enrollment.refresh()
                else:self.alert(d)
            self.controls()
        elif k=='system.resource_warning':
            self.pet.packet['eco']=d!='normal' or a.cfg['eco'];self.pet.send()
            if d!='normal' and a.cfg.get('warnings',False):
                try:self.tray.showMessage('Low memory · '+d,state_info('top')+' Save work and close unused tabs. Model retention reduced.')
                except Exception:pass
            self.hint.setText('Resources normal' if d=='normal' else 'Memory '+d+' · reduced motion and shorter model retention')
    def exit_app(self):
        if self.quitting:return
        self.quitting=True
        self.live.stop();self.badge.hide()
        if self.wts:ctypes.windll.wtsapi32.WTSUnRegisterSessionNotification(ctypes.c_void_p(int(self.winId())))
        for panel in (self.demo,self.panel):
            if panel:panel.cancel_capture();panel.hide()
        self.clock.stop();self.measure.stop();self.hot.close()
        self.tray.hide();self.marker.hide()
        self.a.cfg.update({k:self.pet.packet[k] for k in ('x','y','size') if k in self.pet.packet})
        self.a.save();self.hide();self.a.cancel(False);self.a.mic.mute();self.pet.close()
        self.a.close();QApplication.quit()

def launch():
    from PySide6.QtCore import QLockFile
    app=QApplication(sys.argv);app.setApplicationName('JUDAS');app.setStyle('Fusion');app.setStyleSheet(STYLE);app.setQuitOnLastWindowClosed(False)
    if ctypes.windll.shell32.IsUserAnAdmin():
        QMessageBox.warning(None,'JUDAS','Open JUDAS as a standard user. Elevated sessions are disabled.');return 1
    lock=QLockFile(str(ROOT/'data/running.lock'))
    if not lock.tryLock(30):
        (ROOT/'data/show.request').touch();return 0
    (ROOT/'data/stop.request').unlink(missing_ok=True)
    bar=Bar();bar.setAttribute(Qt.WA_ShowWithoutActivating)
    if '--tray' not in sys.argv or not QSystemTrayIcon.isSystemTrayAvailable():bar.show()
    def requests():
        for file,fn in [('show.request',bar.show_bar),('stop.request',bar.exit_app)]:
            p=ROOT/'data'/file
            if p.exists():p.unlink(missing_ok=True);fn()
    bar.clock.timeout.connect(requests)
    (ROOT/'data/ready.json').write_text(json.dumps(dict(pid=os.getpid(),mic=bar.a.mic.enabled,observing=bar.observing,hotkey=bar.hot.code,version='2.1',any_speaker=bar.a.any_speaker,model=bar.a.model.name,enrolled=bar.a.owner_available,locked=bar.a.perm.locked)),encoding='utf8')
    app.aboutToQuit.connect(bar.exit_app)
    code=app.exec();(ROOT/'data/ready.json').unlink(missing_ok=True);lock.unlock();return code
if __name__=='__main__':
    def crash(typ,e,tb):
        with (ROOT/'data/errors.log').open('a',encoding='utf8') as f:
            f.write(typ.__name__+'\n'+''.join(traceback.format_tb(tb)))
        if sys.stderr:sys.__excepthook__(typ,e,tb)
    sys.excepthook=crash
    sys.exit(launch())
