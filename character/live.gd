extends "res://studio.gd"

var mailbox=""
var control=""
var seq=-1
var tick_ms=0
var alive=0
var previous=""
var old_location=Vector2i.ZERO
var user_event=0
var last_write=0
var stamp=0
var mouthed=0
var last_cue=0
var frame_request=0
var frame_done=0
var taking=false
func deliver_frame(id):
 taking=true
 await RenderingServer.frame_post_draw
 var image=get_viewport().get_texture().get_image()
 if image and image.save_png(mailbox+".png")==OK:
  frame_done=id
  last_write=0
 taking=false
var current_pose="idle"
func _ready():
 super()
 win.title="JUDAS"
 actor.mute=true
 win.unfocusable=true
 low_fps=true
 mailbox=OS.get_environment("JUDAS_CHANNEL")
 control=mailbox+".out"
 if mailbox=="":quit();return
 alive=Time.get_ticks_msec()
 last_write=alive
 update_packet()
 send_status()
func update_packet():
 if !FileAccess.file_exists(mailbox):return
 var raw=FileAccess.get_file_as_string(mailbox)
 if raw.is_empty() or raw==previous:return
 var parser=JSON.new()
 if parser.parse(raw)!=OK:return
 var packet=parser.data
 if !(packet is Dictionary) or packet.get("seq",-1)<=seq:return
 previous=raw
 alive=Time.get_ticks_msec()
 var initial=seq<0
 seq=int(packet.seq)
 frame_request=int(packet.get("frame",0))
 if packet.get("quit",false):quit();return
 if initial and packet.has("x"):win.position=clamp_to_screen(Vector2i(int(packet.x),int(packet.y)))
 var h=clampf(float(packet.get("size",264)),158.,500.)
 if desktop_h!=h:
  desktop_h=h
  desk_size()
 win.always_on_top=packet.get("top",true)
 low_fps=packet.get("eco",false)
 var pose=packet.get("pose","idle")
 if pose not in ["idle","listening","thinking","speaking","sleeping","working","success","error","safety","waking","hot"]:return
 var amp=clampf(packet.get("amp",0.),0.,1.)
 if pose!="safety" and packet.get("armor","")!="" and int(packet.get("cue",0))!=last_cue:
  last_cue=int(packet.cue)
  last_write=0
  if packet.armor=="on" and (actor.forge<1. or director.mode=="down"):director.sim("power")
  elif packet.armor=="on" and actor.seal<1.:director.sim("close")
  if packet.armor=="off":director.sim("down")
  if packet.armor=="open" and actor.forge>=.99:director.sim("open")
  if packet.armor=="close" and actor.forge>=.99:director.sim("close")
 if pose!=current_pose or int(packet.get("stamp",0))!=stamp:
  last_write=0
  stamp=int(packet.get("stamp",0))
  current_pose=pose
  if pose=="safety":director.sim("lock")
  else:
   if director.locked:director.sim("unlock")
   if pose=="speaking":
    if director.mode in ["return","answer","settle","preview_return"]:director.mode=""
    actor.accept_event({"state":"speaking","mouth_openness":amp,"expression":"confident"})
   elif director.mode=="open" and pose in ["listening","thinking"]:
    director.queued=pose
   elif director.mode not in ["power","open","close"] or pose not in ["working","success","idle","thinking","listening"]:
    director.command(pose)
 if pose=="speaking":
  actor.forced_lips=amp
  mouthed=Time.get_ticks_msec()
func send_status():
 var out=FileAccess.open(control,FileAccess.WRITE)
 if out:
  out.store_string(JSON.stringify({"cue":last_cue,"mode":director.mode,"locked":director.locked,"settled":actor.reaction>.99,"frame":frame_done,"x":win.position.x,"y":win.position.y,"size":desktop_h,"click":user_event,"state":actor.state,"mouth":actor.phonation,"seq":seq,"suit":actor.forge,"seal":actor.seal,"fps":Engine.get_frames_per_second()}))
  out.close()
 old_location=win.position
 last_write=Time.get_ticks_msec()
func _process(delta):
 var now=Time.get_ticks_msec()
 if now-tick_ms>=(28 if current_pose=="speaking" else 44):
  tick_ms=now
  update_packet()
 if quitting:return
 if now-alive>16000:quit();return
 if current_pose=="speaking" and now-mouthed>260:actor.forced_lips=0.
 if current_pose=="speaking" and director.mode=="open":director.queued="idle"
 super(delta)
 if frame_request!=frame_done and not taking:deliver_frame(frame_request)
 if current_pose=="sleeping":Engine.max_fps=12
 elif current_pose=="idle" and director.mode=="":Engine.max_fps=18 if low_fps else 22
 if last_write==0 or now-last_write>(100 if director.mode!="" else 600) or (old_location!=win.position and now-last_write>125) or (now-last_write>95 and current_pose=="speaking"):send_status()
func _input(e):
 if e is InputEventMouseMotion:
  if held:move_drag()
 if e is InputEventMouseButton:
  if e.button_index in [MOUSE_BUTTON_WHEEL_UP,MOUSE_BUTTON_WHEEL_DOWN] and e.pressed:
   adjust(1 if e.button_index==MOUSE_BUTTON_WHEEL_UP else -1)
   send_status()
  if e.button_index==MOUSE_BUTTON_RIGHT and e.pressed:
   user_event+=1
   send_status()
  if e.button_index!=MOUSE_BUTTON_LEFT:return
  if e.pressed:
   held=true
   moved=false
   origin=DisplayServer.mouse_get_position()
   old_win=win.position
  else:
   if held:move_drag()
   if held and !moved:
    user_event+=1
    if not director.locked:actor.acknowledge()
   held=false
   moved=false
   send_status()
