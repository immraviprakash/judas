extends SceneTree
var d
var stage
var count_checks=0
var failures=0
func _initialize():
 run.call_deferred()
func event(id,extra={}):
 var payload={"version":1,"event":id,"session_id":"demo-session"}
 payload.merge(extra,true)
 return d.dispatch(payload)
func check(value,label):
 count_checks+=1
 if !value:
  failures+=1
  print("FAIL ",label)
func advance(t):
 for i in ceili(t*60.):
  d.tick(1./60.)
  stage.actor.tick(1./60.)
func run():
 stage=load("res://studio.tscn").instantiate()
 root.add_child(stage)
 stage.set_process(false)
 d=stage.director
 stage.actor.mute=true
 check(!event("unknown"),"unrecognized")
 for data in [{"version":2},{"session_id":"x"},{"intensity":-1.},{"intensity":INF},{"expression":"nope"},{"line":8},{"intensity":"test"}]:
  check(!event("assistant.thinking",data),"invalid payload")
 check(!event("power.authorized"),"requires pending")
 check(d.phrase("JUDAS, power up.")=="power.requested","power mapping")
 check(event("power.requested") and d.appearance=="normal","request only")
 check(event("power.denied") and !event("power.authorized"),"denial")
 check(event("power.requested") and event("power.authorized"),"authorized")
 advance(4.6)
 check(d.appearance=="armored" and d.helmet=="closed","complete")
 check(event("helmet.open"),"open")
 advance(1.15)
 check(d.helmet=="open" and stage.actor.forge==1.,"body retained")
 check(event("user.speech_started"),"listen")
 advance(.62)
 check(stage.actor.lift==1.,"lift")
 check(event("assistant.thinking",{"intensity":.7,"expression":"curious"}),"think")
 check(stage.actor.state=="returning","bridge")
 advance(.88)
 check(stage.actor.think==1. and stage.actor.lift==0.,"rest")
 check(event("assistant.speech_started",{"line":4}),"speak")
 advance(.3)
 check(stage.actor.voice.playing,"audio")
 check(event("assistant.interrupted") and !stage.actor.voice.playing and stage.actor.state=="listening","interrupt")
 check(event("safety.locked") and d.locked,"lock")
 for id in d.EVENTS:
  if id not in ["safety.locked","safety.unlocked"]:check(!event(id),"blocked "+id)
 check(event("safety.unlocked"),"unlock")
 check(event("task.started") and event("task.progress",{"intensity":.5}) and event("task.failed") and !event("task.completed"),"failed task")
 check(event("task.started") and event("task.completed"),"new task")
 advance(1.1)
 check(stage.actor.state=="idle" and stage.actor.salute==0.,"automatic recovery")
 stage.trigger("power")
 advance(1.22)
 check(stage.actor.forge>0 and stage.actor.forge<1.,"partial build")
 check(event("power.deactivated"),"stand down")
 advance(2.)
 check(stage.actor.forge==0. and d.appearance=="normal","restored")
 for which in ["tap","ignite","deploy","assemble","power","open","close","call","down","armor_listening","armor_thinking","armor_speaking","interrupt","reset"]:
  stage.trigger(which)
  advance(4.6)
  check(is_finite(stage.actor.seal) and stage.actor.forge>=0. and stage.actor.forge<=1.,which)
 stage.trigger("pause")
 check(stage.paused,"paused")
 stage.trigger("step")
 check(stage.step_once,"step")
 stage.trigger("pause")
 check(!stage.paused,"resume")
 var start=stage.actor.get_child_count()
 for i in 30:
  stage.trigger("power")
  advance(.1+.08*i)
  stage.trigger("lock")
  advance(.06)
  stage.trigger("lock")
  advance(.05)
 check(stage.actor.get_child_count()==start,"constant node count")
 for phase in [.12,.43,.76,1.,1.5,2.27,3.1,3.53,3.92,4.11,4.4]:
  for op in ["lock","interrupt","down","idle"]:
   d.reset()
   d.sim("power")
   advance(phase)
   d.sim(op)
   if op=="lock":check(d.locked and stage.actor.state=="safety","lock is immediate")
   advance(3.6)
   var x=stage.actor
   check(x.seal in [0.,1.] and x.forge in [0.,1.],"endpoint "+op)
   check(x.tap<0 and x.flash<.01 and d.mode=="","cleared "+op)
   check(x.seal==0. or x.forge==1.,"suit before cap")
   if op=="lock":d.sim("unlock")
 for moment in [0.1,.48,.91]:
  d.reset()
  d.sim("power")
  advance(4.7)
  d.sim("call")
  advance(moment)
  d.sim("close")
  advance(1.54)
  check(stage.actor.seal==1 and stage.actor.forge==1 and !stage.actor.voice.playing,"resealed")
  d.sim("down")
  advance(moment)
  d.sim("interrupt")
  advance(2.)
  check(stage.actor.seal==0 and stage.actor.lift==1.,"interrupt withdrawal")
 check(d.phrase("Judas")=="helmet.call","call transcription")
 check(d.phrase("Turn off the power mode")=="power.deactivated","off transcription")
 d.reset()
 stage.trigger("down")
 advance(.05)
 check(stage.actor.forge==0 and stage.actor.seal==0,"off never equips armor")
 for off_at in [0.,.45,1.57,2.61,4.9]:
  d.reset()
  d.sim("power")
  advance(4.7)
  if off_at>0:
   check(event("helmet.call"),"accept call")
   advance(off_at)
   check(stage.actor.forge==1,"only helmet moves on call")
   if off_at>1.1 and off_at<3.:check(stage.actor.seal==0,"open during response")
  check(event("power.deactivated"),"allow off")
  advance(.24)
  check(stage.actor.forge<1. and stage.actor.seal<1.,"overlap")
  check(!event("helmet.call"),"call cannot cancel off")
  advance(2.7)
  check(stage.actor.forge==0 and stage.actor.seal==0 and !d.response and d.mode=="","off cleaned")
 d.reset()
 d.sim("power")
 advance(4.6)
 d.sim("working")
 advance(.6)
 check(stage.actor.seal==1.,"status keeps visor closed")
 d.sim("call")
 advance(2.46)
 check(stage.actor.state=="speaking" and stage.actor.line==4,"spoken reply")
 event("assistant.speech_finished")
 advance(1.8)
 check(stage.actor.forge==1. and stage.actor.seal==1. and !d.response,"auto reseal after quiet")
 print("CHECKS ",count_checks," FAILURES ",failures," children ",start)
 stage.actor.voice.stop()
 stage.actor.voice.stream=null
 stage.queue_free()
 Engine.max_fps=60
 await create_timer(.38).timeout
 await process_frame
 quit(failures)
