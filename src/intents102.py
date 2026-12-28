"""Closed, exact normalized phrases. No embedding retrieval or substring actions."""
import re
from windows_tools import CANCEL
REGISTRY={
'activate_power_mode':'give me some juice|give some juice|give me juice|juice up|suit up|get suited up|put on your suit|put on your iron man suit|put on your ironman suit|activate power mode|switch to power mode|turn on power mode|power up|power mode|engage power mode|enable power mode',
'deactivate_power_mode':'suit down|power down|exit power mode|remove your suit|return to normal|back to normal|take off your armor|take off your armour|take off your suit|stand down|turn off power mode|deactivate power mode|disable power mode',
'open_helmet':'open helmet|open your helmet|show your face|take off your helmet|remove your helmet|lift your visor',
'close_helmet':'close helmet|close your helmet|put your helmet back on|put on your helmet|lower your visor',
'activate_safety_lock':'safety lock|activate safety lock|lock yourself|lock judas|enter security mode|engage safety lock|lock',
'verify_owner':'verify my voice|verify owner|verify me|can you recognize my voice|recognize me|test my voice',
'unlock_judas':"unlock|unlock judas|it's just me|it's me|it is me|you can let me in|let me back in|let me in|i'm back|i am back|it's just me you can let me in",
'enter_sleep':'sleep|go to sleep|go to sleep judas|enter sleep mode|deep sleep',
'wake_up':'wake up|wake up judas|are you up|are you there|judas|hey judas|hi judas',
'start_listening':'start listening|listen once|listen to me',
'stop_listening':'stop listening|turn off your microphone|turn off the microphone|mic off|mute yourself|mute mic|end live mode|stop live mode|pause listening|mute microphone|disable microphone|mute the microphone',
'cancel_action':'|'.join(sorted(CANCEL|{'shut up','stop there','stop talking','let me do it','let me handle it','stop looking','cancel action','cancel the action'}))}
VISUAL={'activate_power_mode':('on','Power Mode activated.'),'deactivate_power_mode':('off','Alright, standing down.'),'open_helmet':('open',"I'm listening."),'close_helmet':('close','Helmet closed.')}
NAME=r'(?:judas|judaz|juda|judah|judis|jude us|judith|j u d a s)'
def clean(s):
    return re.sub(r"[^a-z0-9']+",' ',s.casefold().replace('’',"'")).strip()
LOOKUP={clean(x):k for k,v in REGISTRY.items() for x in v.split('|')}
def route(s):
    x=clean(s)
    x=re.sub(r'^(?:(?:hey |hi |okay |ok )?'+NAME+r' |please |(?:can|would|could) you (?:please )?)+','',x)
    x=re.sub(r'^(hey |alright )(?=it|let me)','',x)
    x=x.removesuffix(' please').replace('lock judah','lock judas').replace('the power mode','power mode').replace('the helmet','helmet')
    if x in ('recognize my voice','can you recognize me','recognize me'):return 'verify_owner'
    if x in LOOKUP:return LOOKUP[x]
    if re.search(r'\b(power mode|suit up|safety lock|helmet|iron ?man suit|some juice)\b',x):
        if re.search(r"\b(don't|do not|never|not|dont|avoid)\b",x):return 'no_change'
        if re.match(r'(what|explain|how|would|why|if|suppose|imagine|tell me|describe|could|can)\b',x):return 'explain'
    return None
def explain(s,connected):
    if 'lock' in clean(s):return 'Safety Lock pauses JUDAS until you verify locally. It does not lock Windows.'
    return 'Power Mode deploys my animated suit and helmet. It never changes permissions.' if connected else 'Power Mode needs my character. Show JUDAS in Desktop settings.'
def capabilities(connected,tools):
    names=[n.removeprefix('open_').replace('_',' ').title() for n in tools if n.startswith('open_')]
    return ("I'm JUDAS, your local Windows assistant, Sir. I can talk, check system usage and open "+', '.join(names)+'. '+('My character supports '+', '.join(i.replace('_',' ') for i in VISUAL if i in REGISTRY)+'.' if connected else 'My character is currently unavailable.')+' I can test your voice and use Safety Lock.')
