extends RefCounted
# This object only animates. It has no access to a security or execution service.
const EVENTS={
 "character.idle":"idle","user.speech_started":"listening","user.speech_finished":"returning",
 "assistant.thinking":"thinking","assistant.speech_started":"speaking","assistant.speech_finished":"idle",
 "assistant.interrupted":"interrupt","task.started":"working","task.progress":"working",
 "task.completed":"success","task.failed":"error","power.requested":"request",
 "power.authorized":"power","power.denied":"denied","power.deactivated":"down",
 "helmet.open":"open","helmet.close":"close","helmet.call":"call",
 "safety.locked":"lock","safety.unlocked":"unlock","thermal.warning":"hot","thermal.recovered":"idle",
 "character.sleep":"sleeping","character.wake":"waking"}
const FEEL=["neutral","happy","curious","confident","focused","confused","embarrassed","serious","sleepy","surprised","mischievous"]
const MOODS={"listening":"curious","returning":"happy","thinking":"focused","working":"focused","error":"embarrassed","success":"happy","safety":"serious","hot":"surprised","sleeping":"sleepy","waking":"sleepy","speaking":"confident"}
var actor
var session="demo-session"
var phrases=JSON.parse_string(FileAccess.get_file_as_string("res://phrases.json"))
var appearance="normal"
var helmet="retracted"
var emotion="neutral"
var locked=false
var requested=false
var failed=false
var mode=""
var age=0.
var start_body=0.
var start_mask=0.
var start_reach=0.
var endpoint=4.5
var queued=""
var line=-1
var intensity=1.
var expr=""
var follow=""
var delay=0.
var response=false
var quiet=0.
var progress=0.
func _init(a):
 actor=a
func phrase(s:String)->String:
 for event in phrases:
  for pattern in phrases[event]:
   if s.strip_edges().to_lower().trim_suffix(".").trim_suffix("?").trim_suffix("!")==pattern.to_lower().trim_suffix(".").trim_suffix("?").trim_suffix("!"):return event
 return ""
func dispatch(e:Dictionary)->bool:
 if typeof(e.get("version")) not in [TYPE_INT,TYPE_FLOAT] or e.version!=1 or e.get("session_id")!=session:return false
 if typeof(e.get("event"))!=TYPE_STRING or not EVENTS.has(e.event):return false
 var f=e.get("intensity",1.)
 if typeof(f) not in [TYPE_INT,TYPE_FLOAT] or !is_finite(f) or f<0. or f>1.:return false
 if e.has("expression") and not e.expression in FEEL:return false
 if e.has("line") and (typeof(e.line)!=TYPE_INT or e.line<0 or e.line>4):return false
 var op=EVENTS[e.event]
 if locked and op not in ["unlock","lock"]:return false
 if op=="unlock" and not locked:return false
 if op=="power" and !requested:return false
 if op=="success" and failed:return false
 if op=="request":
  requested=true
  return true
 if op=="denied":
  requested=false
  return true
 if op=="power":requested=false
 if op=="error":failed=true
 if e.event=="task.started":failed=false
 if e.event=="task.progress":
  if failed:return false
  progress=f
  if actor.state=="working":return true
 line=e.get("line",-1)
 intensity=f
 expr=e.get("expression","")
 return command(op)
func sim(op:String,idx=-1,level=1.):
 # UI-only source of synthetic controller events.
 if locked and op!="unlock":return
 if op in ["tap","ignite","deploy","assemble","power"]:
  dispatch({"version":1,"session_id":session,"event":"power.requested"})
  if !dispatch({"version":1,"session_id":session,"event":"power.authorized"}):return
  endpoint={"tap":.865,"ignite":1.15,"deploy":3.30,"assemble":4.5,"power":4.5}[op]
  if op=="assemble":age=3.30
  if op=="deploy":age=1.15
  if op=="ignite":age=.865
  return
 if op=="success" and failed:
  # A separate successful test task, never a completion of the failed one.
  sim("working")
 for ev in EVENTS:
  if EVENTS[ev]==op:
   var data={"event":ev,"session_id":session,"version":1,"intensity":level}
   if idx>=0:data.line=idx
   dispatch(data)
   return
 command(op)

func pose(s:String):
 emotion=expr if expr!="" else MOODS.get(s,"neutral")
 var e={"state":s,"restart":true,"expression":emotion,"intensity":intensity}
 if s=="speaking":e.line=line if line>=0 else (actor.line+1)%4
 actor.accept_event(e)
 actor.emotion=emotion

func reset():
 if locked:return
 response=false
 quiet=0.
 mode=""
 requested=false
 queued=""
 follow=""
 actor.forge=0.
 actor.seal=0.
 actor.flash=0.
 actor.tap=-1.
 actor.lift=0.
 actor.relay=false
 actor.think=0.
 actor.salute=0.
 actor.reaction=0.
 actor.reaction_id=""
 actor.manual_lids=-1.
 actor.blend.clear()
 actor.blend.idle=1.
 intensity=1.
 expr=""
 line=-1
 pose("idle")
 appearance="normal"
 helmet="retracted"

func begin(what:String):
 mode=what
 age=0.
 start_body=actor.forge
 start_mask=actor.seal
 start_reach=actor.lift

func command(op:String)->bool:
 if locked and op!="unlock":return false
 if op=="unlock":
  locked=false
  reset()
  return true
 if op=="lock":
  requested=false
  var was_suited=actor.forge
  var listening_reach=actor.lift
  var face_cover=actor.seal
  reset()
  actor.forge=was_suited
  actor.lift=listening_reach
  actor.seal=face_cover
  if was_suited>0. or face_cover>0.:begin("down")
  locked=true
  pose("safety")
  return true
 # Only a call or an explicit inspection control opens a settled shell.
 if mode=="down" and op in ["open","close","call"]:return false
 if op in ["open","close","call"] and actor.forge<.99999:return false
 if op=="down" and mode=="down":return true
 if op=="call":
  response=true
  quiet=0.
 elif op in ["open","close","down","power"]:
  response=false
  quiet=0.
 if op=="interrupt":op="listening"
 if op=="success" and line in [0,1]:actor.alternate=line+1
 elif op=="success":actor.alternate=0
 if op=="power":
  reset()
  endpoint=4.5
  begin("power")
  return true
 if op=="down":
  requested=false
  actor.tap=-1.
  actor.flash=0.
  actor.relay=false
  queued=""
  pose("idle")
  begin("down")
  return true
 if mode=="down":
  # Keep removing the suit through subsequent status and interruption events.
  pose("idle" if op=="returning" else op)
  return true
 if mode in ["power","hold","recover","open","call","close"] and actor.seal>0. and actor.seal<1. and op in ["idle","working"]:
  actor.tap=-1.
  queued=op
  pose("idle")
  begin("open")
  return true
 if mode in ["power","hold","down","recover"]:
  actor.tap=-1.
  actor.flash=0.
  if actor.forge>0. and actor.forge<1.:
   begin("recover")
   pose(op)
   return true
 mode=""
 follow=""
 if op=="close":
  if actor.state!="working":pose("idle")
  actor.lift=minf(actor.lift,1.)
  begin("close")
  return true
 if op in ["call","open"] or (actor.seal>0. and actor.seal<1. and op not in ["idle","working"]):
  queued="listening" if op=="call" else ("idle" if op=="open" else op)
  if op=="call":line=4
  pose("idle")
  begin("call" if op=="call" else "open")
  return true
 if actor.state=="sleeping" and op=="listening":op="waking"
 if actor.lift>.03 and op not in ["listening","waking"]:
  actor.relay=op=="thinking"
  queued="idle" if op=="returning" else op
  pose("returning")
  actor.blink(true)
  begin("return")
 elif op=="returning":
  queued="idle"
  pose("listening")
  begin("preview_return")
 elif op=="speaking" and (actor.think>.02 or actor.reaction>.05 or actor.salute>.02):
  pose("idle")
  begin("settle")
 else:
  actor.relay=false
  pose(op)
 return true

func tick(dt):
 age+=dt
 var t=age
 actor.retracting=mode in ["recover","down","open","call"]
 actor.flash=0.
 if mode in ["power","hold"]:
  t=minf(age,endpoint)
  actor.tap=t if t<1.14 else -1.
  emotion="mischievous" if t<.26 else ("focused" if t<3.30 else "confident")
  actor.emotion=emotion
  actor.flash=.62*exp(-pow((t-.405)/.052,2.)) + 1.12*exp(-pow((t-.765)/.067,2.))+.65*smoothstep(.78,.97,t)*(1.-smoothstep(1.07,1.47,t))
  actor.forge=clampf((t-1.15)/2.15,0.,1.)
  actor.seal=clampf((t-3.30)/.95,0.,1.)
  if t>=endpoint:
   if endpoint>=4.5:actor.seal=1.
   if endpoint>=3.30:actor.forge=1.
   mode="" if endpoint>=4.5 else "hold"
 elif mode=="recover":
  actor.forge=maxf(0.,start_body-1.35*t)
  if actor.forge<=0.:mode=""
 elif mode=="down":
  # Both fronts start on this event. Extremities release during the face reveal.
  var gap=0.
  actor.seal=maxf(0.,start_mask-t/.94)
  actor.forge=maxf(0.,start_body-maxf(0.,t-gap)/2.08)
  actor.flash=.52*exp(-pow((t-gap-2.08*start_body)/.13,2.))*start_body
  if t>=maxf(.94*start_mask,2.08*start_body)+.23:mode=""
 elif mode=="close":
  actor.seal=minf(1.,start_mask+maxf(0.,t-.25)/.95)
  if actor.seal>=1.:mode=""
 elif mode in ["call","open"]:
  var wait=.10 if mode=="call" else 0.
  actor.flash=exp(-pow((t-.09)/.085,2.))
  actor.seal=maxf(0.,start_mask-maxf(0.,t-wait)/.94)
  if actor.seal<=0.:
   var call_mode=mode=="call"
   mode=""
   pose(queued)
   if call_mode:begin("answer")
 elif mode=="answer" and t>.92:
  command("speaking")
 elif mode=="preview_return" and t>.94:command("returning")
 elif mode=="return":
  actor.lift=start_reach*(1.-smoothstep(0.,.36,t))
  if t>=.36:
   mode=""
   pose(queued)
 elif mode=="settle" and t>.23:
  mode=""
  pose("speaking")
 if response and mode=="" and actor.seal<=0. and actor.forge>=.99999:
  quiet=(quiet+dt) if actor.state=="idle" else 0.
  if quiet>=.34:command("close")
 if actor.state=="success" and actor.age>=.76:pose("idle")
 if actor.state=="error" and actor.age>2.25:pose("idle")
 if actor.state!="returning":
  actor.lift=move_toward(actor.lift,1. if actor.state=="listening" else 0.,dt*(1.74 if actor.state=="listening" else 3.2))
 actor.think=move_toward(actor.think,1. if actor.state=="thinking" else 0.,dt*(2.32 if actor.state=="thinking" else 4.8))
 if actor.state in ["safety","error","hot"]:
  actor.reaction_id=actor.state
  actor.reaction=minf(1.,actor.reaction+dt*3.8)
 else:actor.reaction=maxf(0.,actor.reaction-dt*5.5)
 appearance="transforming" if mode in ["power","hold"] else ("deactivating" if mode in ["down","recover"] else ("armored" if actor.forge>=1. else "normal"))
 helmet="retracted" if actor.forge<.99 and actor.seal<=0. else ("closed" if actor.seal>=1. else ("open" if actor.seal<=0. else ("opening" if mode in ["call","open","down"] else "closing")))
 if mode=="" and actor.emotion!=emotion:emotion=actor.emotion
