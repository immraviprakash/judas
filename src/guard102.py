import hashlib,hmac,secrets,time,re
from enum import Enum,auto
import numpy as np
from voice import trim,rms
from intents102 import clean
class State(Enum):
    UNLOCKED=auto();LOCKING=auto();LOCKED=auto();WAITING_FOR_VERIFICATION=auto()
    CAPTURING_VOICE=auto();VERIFYING_VOICE=auto();VOICE_REJECTED=auto()
    PIN_ENTRY=auto();PIN_REJECTED=auto();VERIFICATION_SUCCESS=auto()
    UNLOCKING=auto();RECOVERY=auto();ERROR=auto()

THRESHOLD=.48
MINIMUM=2.0
def profile(db):
    try:
        ref=np.asarray(db.get('profile'),dtype=np.float32)
        if ref.shape==(256,) and np.isfinite(ref).all() and abs(np.linalg.norm(ref)-1)<.005:return ref
    except Exception:pass
    return None
def challenge():
    return ' '.join(secrets.choice(group.split()) for group in (
        'silver amber purple golden quiet sunny orange velvet','river mountain garden forest valley ocean meadow window',
        'bright winter summer gentle yellow happy copper violet','lantern morning rainbow sparrow thunder flower music pencil'))
def phrase(s):
    return re.sub(r'[^a-z]+',' ',s.lower()).strip()
def compare(x,ref,speaker):
    if ref is None:return 'PROFILE_UNAVAILABLE',None
    if len(x)<16000*MINIMUM:return 'INSUFFICIENT_SPEECH',None
    try:
        v=speaker.vector(x)
        if v.shape!=(256,) or not np.isfinite(v).all() or abs(np.linalg.norm(v)-1)>.005:raise ValueError()
        score=float(v@ref)
        if not np.isfinite(score):raise ValueError()
        return ('OWNER_MATCH' if score>THRESHOLD else 'UNKNOWN_SPEAKER' if score<.36 else 'UNCERTAIN_IDENTITY'),score
    except Exception:return 'VERIFICATION_ENGINE_ERROR',None
REASONS={'OWNER_MATCH':'Speaker matched.','INSUFFICIENT_SPEECH':'Please speak for a little longer. Use at least two seconds of speech.',
'EXCESSIVE_BACKGROUND_NOISE':'Background noise is too high. Try a quieter location.',
'UNKNOWN_SPEAKER':"I heard you, but your voice did not match.",'UNCERTAIN_IDENTITY':"I heard you, but couldn’t verify your identity.",
'MICROPHONE_UNAVAILABLE':'Microphone unavailable. Check the selected input.', 'PROFILE_UNAVAILABLE':'Your voice profile is unavailable.',
'VERIFICATION_ENGINE_ERROR':'Voice verification failed. No access granted.'}

class Gate:
    def __init__(self,perm,db):
        self.perm=perm;self.db=db;self.state=State.UNLOCKED
        self.session='';self.attempt='';self.challenge='';self.failures=0;self.until=0
    def lock(self):
        self.perm.locked=True
        self.state=State.LOCKING;self.session=secrets.token_hex(16);self.attempt=''
    def ready(self):
        self.state=State.LOCKED;self.state=State.WAITING_FOR_VERIFICATION
    def invalidate(self):
        self.attempt='';self.challenge=''
        if self.perm.locked:self.state=State.WAITING_FOR_VERIFICATION
    def begin(self,words):
        if not self.perm.locked:raise ValueError()
        self.challenge=words;self.attempt=secrets.token_hex(16)
        self.state=State.CAPTURING_VOICE
        return (self.session,self.attempt)
    def current(self,key):
        return bool(self.perm.locked and self.attempt and key==(self.session,self.attempt))
    def complete(self,key,result):
        if not self.current(key) or self.state!=State.VERIFYING_VOICE:return False
        self.attempt=''
        if result.get('decision')=='OWNER_MATCH' and (not self.challenge or result.get('challenge_ok') is True):
            self.state=State.VERIFICATION_SUCCESS;return True
        self.state=State.ERROR if result.get('decision') in ('PROFILE_UNAVAILABLE','VERIFICATION_ENGINE_ERROR','MICROPHONE_UNAVAILABLE') else State.VOICE_REJECTED
        return False
    def unlock(self):
        if not self.perm.locked or self.state!=State.VERIFICATION_SUCCESS:return False
        self.state=State.UNLOCKING;self.session='';self.attempt='';self.perm.locked=False
        self.state=State.UNLOCKED;return True
    @staticmethod
    def derive(code,salt):
        return hashlib.pbkdf2_hmac('sha256',code.encode('ascii'),salt,600000)
    def configured(self):return self.db.get('demo_pin') is not None
    def test_code(self,code):
        if time.monotonic()<self.until:raise ValueError('Please wait before retrying.')
        rec=self.db.get('demo_pin')
        if not rec:raise ValueError('Set a backup PIN in Settings → Voice before locking.')
        if not re.fullmatch('[0-9]{3}',code) or not hmac.compare_digest(self.derive(code,bytes.fromhex(rec['salt'])),bytes.fromhex(rec['check'])):
            self.failures+=1;delay=min(30,2**min(5,self.failures-1));self.until=time.monotonic()+delay
            raise ValueError(f'Incorrect PIN. Wait {delay} seconds.')
        self.failures=0;self.until=0
    def setup(self,code,again,old=''):
        if self.perm.locked or self.db.volatile:raise ValueError('Setup unavailable.')
        if not re.fullmatch('[0-9]{3}',code) or code!=again:raise ValueError('Enter the same three digits twice.')
        if self.configured():self.test_code(old)
        salt=secrets.token_bytes(16)
        self.db.set('demo_pin',dict(salt=salt.hex(),check=self.derive(code,salt).hex()))
    def pin(self,session,code):
        if not self.perm.locked or session!=self.session or self.state not in (State.PIN_ENTRY,State.PIN_REJECTED):return False
        try:self.test_code(code)
        except Exception:self.state=State.PIN_REJECTED;raise
        self.state=State.VERIFICATION_SUCCESS;return True
