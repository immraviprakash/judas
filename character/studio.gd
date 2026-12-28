extends Node2D
const Actor=preload("res://puppet.gd")
const NAMES=["Idle","Listening","Thinking","Speaking","Success","Sleeping"]
const KEYS=["1","2","3","4","5","0"]
const Shows=preload("res://sequences.gd")
const Director=preload("res://director.gd")
var director
var demo=0
var low_fps=false
var tab=0
var clean=false
var movie_rate=30.
var paused=false
var step_once=false
var error_level=1
var last_pose="idle"
const mint=Color("74efd0")
const soft=Color("aca8be")
const white=Color("f5f4fc")
const SPEED=[.65,1.,1.25]
var actor=Actor.new()
var win:Window
var scale_ui=1.
var desk=false
var top=true
var day=false
var desktop_h=264.
var zoom=1.
var rate=1
var show_time=-1.
var cue=0
var stage_box=Rect2()
var hit={}
var hovered=""
var font=SystemFont.new()
var bold=SystemFont.new()
var held=false
var moved=false
var origin=Vector2i.ZERO
var old_win=Vector2i.ZERO
var restore=Vector2i(-9999,-9999)
var frame=0
var qa=false
var movie=false
var meter
var state_before=""
var last_input=0
var status_clock=0.
var samples=0
var prev_arm=0
var sparks=Node2D.new()

func _ready():
 win=get_window()
 win.title="JUDAS"
 win.transparent=true
 get_viewport().transparent_bg=true
 win.content_scale_mode=Window.CONTENT_SCALE_MODE_DISABLED
 win.size_changed.connect(layout)
 get_tree().auto_accept_quit=false
 win.close_requested.connect(quit)
 font.font_names=PackedStringArray(["Segoe UI","Arial"])
 bold.font_names=font.font_names
 bold.font_weight=650
 actor.texture_filter=CanvasItem.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS
 add_child(actor)
 director=Director.new(actor)
 add_child(sparks)
 sparks.draw.connect(glints)
 var args=OS.get_cmdline_user_args()
 qa="--qa" in args
 movie="--record" in args
 clean=movie
 mode("--desktop" in args)
 if qa or movie:
  actor.rng.seed=384
  actor.mute=qa
 if qa:tests()
 if movie:
  if "--slow" in args:movie_rate=60.
  play(int(args[-1]))
  meter=preload("res://measure.gd").new(demo,int(movie_rate))
 if "--show" in args:showcase()
 if "--power" in args:play(1)
 if "--inspect-armor" in args and !movie and !qa:
  tab=1
  demo=1
  choose("sealed_still")
  actor.emotion="confident"
  director.emotion="confident"
  pass
 if "--eco" in args:low_fps=true
 if "--measure" in args:get_tree().create_timer(10.12).timeout.connect(quit)
 print("STUDIO_READY desktop=",desk," size=",win.size," per_pixel=",DisplayServer.is_window_transparency_available())

var quitting=false
func quit():
 if quitting:return
 quitting=true
 set_process(false)
 set_process_input(false)
 actor.voice.stream_paused=false
 actor.voice.stop()
 actor.voice.stream=null
 if !movie:await get_tree().create_timer(.16).timeout
 if meter:meter.file.close()
 print("CLEAN_EXIT")
 get_tree().quit()

func bounds()->Rect2i:
 return DisplayServer.screen_get_usable_rect(win.current_screen)

func clamp_to_screen(pos:Vector2i)->Vector2i:
 var rect=bounds()
 for screen in DisplayServer.get_screen_count():
  var candidate=DisplayServer.screen_get_usable_rect(screen)
  if candidate.has_point(pos+win.size/2):rect=candidate
 return pos.clamp(rect.position,rect.end-win.size)

func mode(to_desktop:bool):
 held=false
 if desk:restore=win.position
 samples=0
 status_clock=0.
 desk=to_desktop
 var area=bounds()
 win.mouse_passthrough_polygon=PackedVector2Array()
 win.min_size=Vector2i(100,100)
 win.borderless=desk
 win.unresizable=desk
 win.always_on_top=top and desk
 if desk:
  win.title="JUDAS   •   Desktop Companion"
  desk_size()
  win.position=clamp_to_screen(restore if restore.x!=-9999 else area.end-win.size-Vector2i(52,28))
 else:
  win.title="JUDAS"
  win.min_size=Vector2i(744,532)
  var factor=minf(1.16,minf((area.size.y-82.)/720.,(area.size.x-64.)/1040.))
  if qa:factor=minf(1.,factor)
  win.size=Vector2i(900,1000) if movie else Vector2i(Vector2(1040,720)*factor)
  win.position=area.position+(area.size-win.size)/2+Vector2i(0,9)
 layout()
 pass

func desk_size():
 var floor_center=win.position+Vector2i(win.size.x/2,win.size.y)
 win.size=Vector2i(ceil(desktop_h*.99),ceil(desktop_h*1.12))
 win.position=clamp_to_screen(floor_center-Vector2i(win.size.x/2,win.size.y))
 layout()

func layout():
 if not is_inside_tree() or not actor.is_inside_tree():return
 var sz=Vector2(win.size)
 scale_ui=minf(sz.x/1040.,sz.y/720.)
 if desk or clean:
  stage_box=Rect2(Vector2.ZERO,sz)
 else:
  stage_box=Rect2(0,68.*scale_ui,sz.x-348.*scale_ui,sz.y-68.*scale_ui)
 var h=desktop_h if desk else minf(stage_box.size.y*.873,stage_box.size.x*1.14)*zoom
 actor.scale=Vector2.ONE*h/844.
 var foot=Vector2(stage_box.get_center().x,stage_box.get_center().y+h*.494)
 actor.position=foot-Vector2(325.,860.)*actor.scale
 if desk:polygon()
 queue_redraw()

func polygon():
 if not desk:return
 # Windows also clips drawing to this region. Retain the full pose envelope.
 var pts=PackedVector2Array()
 var left=-60
 for p in [Vector2(116,-25),Vector2(482,-25),Vector2(517,92),Vector2(636,225),Vector2(638,394),Vector2(655,491),Vector2(662,710),Vector2(507,746),Vector2(469,741),Vector2(524,890),Vector2(115,890),Vector2(170,750),Vector2(-21,742),Vector2(left,602),Vector2(left-55,455),Vector2(-42,414),Vector2(2,234),Vector2(117,120)]:
  pts.append((p*actor.scale+actor.position).clamp(Vector2.ZERO,Vector2(win.size)))
 win.mouse_passthrough_polygon=pts

func adjust(delta:int):
 if desk:
  desktop_h=clampf(desktop_h+delta*36.,158.,minf(640.,bounds().size.y*.83))
  desk_size()
 else:
  zoom=clampf(zoom+delta*.06,.64,1.06)
  layout()
 pass

func choose(key:String,idx=-1):
 if key in ["open_still","sealed_still"]:
  director.reset()
  actor.forge=1.
  actor.seal=1. if key=="sealed_still" else 0.
  return
 director.sim(key,idx)
 last_input=Time.get_ticks_msec()
 queue_redraw()
func play(which):
 if director.locked:return
 director.reset()
 paused=false
 actor.voice.stream_paused=false
 demo=which
 cue=0
 show_time=0.
 queue_redraw()
func showcase():
 if show_time>=0:stop()
 else:play(demo)
func stop():
 show_time=-1.
 paused=false
 actor.voice.stream_paused=false
 if !director.locked:choose("idle")
 queue_redraw()
func trigger(action:String):
 if action.begins_with("tab"):
  tab=int(action.right(1))
 elif action.begins_with("demo"):
  play(int(action.right(1)))
 else:
  match action:
   "theme":day=!day
   "desktop":mode(!desk)
   "show":showcase()
   "minus":adjust(-1)
   "plus":adjust(1)
   "speed":
    rate=(rate+1)%SPEED.size()
    actor.speed=SPEED[rate]
    actor.voice.pitch_scale=actor.pitch*actor.speed
   "audio":actor.mute=!actor.mute;actor.voice.volume_db=-80 if actor.mute else -5
   "top":top=!top;win.always_on_top=top and desk
   "clean":clean=!clean;layout()
   "pause":paused=!paused;actor.voice.stream_paused=paused
   "step":paused=true;actor.voice.stream_paused=true;step_once=true
   "restart":
    if show_time>=0:play(demo)
    else:trigger(last_pose)
   "reset":stop();director.reset()
   "level":error_level=(error_level+1)%3
   "exit":quit()
   _:
    show_time=-1.
    paused=false
    actor.voice.stream_paused=false
    if action=="lock" and director.locked:action="unlock"
    if action!="unlock":last_pose=action
    if !director.locked and action in ["open","close"] and actor.forge<.99 and director.mode not in ["power","hold","down"]:
     director.reset()
     actor.forge=1.
     actor.seal=0. if action=="close" else 1.
    if action.begins_with("armor_"):
     if !director.locked:
      director.reset()
      actor.forge=1.
      choose(action.trim_prefix("armor_"))
    elif action=="error":director.sim("error",-1,[.29,.64,1.][error_level])
    else:choose(action)
 queue_redraw()

func tests():
 var bad=director.dispatch({"event":"other","version":1,"session_id":"demo-session"})
 assert(!bad)
 assert(!director.dispatch({"event":"power.authorized","version":1,"session_id":"demo-session"}))
 assert(!director.dispatch({"event":"safety.unlocked","version":2,"session_id":"demo-session"}))
 assert(director.phrase("JUDAS, give me some juice.")=="power.requested")
 choose("error")
 assert(!director.dispatch({"event":"task.completed","version":1,"session_id":"demo-session"}))
 choose("working")
 choose("power")
 director.tick(1.63)
 assert(actor.forge>0. and actor.forge<1.)
 choose("lock")
 choose("speaking")
 assert(director.locked and actor.state=="safety" and !actor.voice.playing)
 choose("unlock")
 choose("speaking")
 choose("interrupt")
 assert(!actor.voice.playing and actor.state=="listening")
 director.reset()
 pass
func _process(delta):
 if win.mode==Window.MODE_MINIMIZED and not movie:
  Engine.max_fps=4
  return
 if held and desk:move_drag()
 var dt=1./movie_rate if movie else minf(.065,delta)*actor.speed
 if paused:
  dt=1./60. if step_once else 0.
  if step_once and actor.voice.playing:actor.voice.seek(actor.voice.get_playback_position()+dt*actor.pitch)
  step_once=false
 if show_time>=0.:
  var seq=Shows.SHOWS[demo]
  if cue<seq.size() and show_time+.0001>=seq[cue][0]:
   var prompt=seq[cue]
   if prompt[1]=="end":
    if movie:quit();return
    stop()
   else:
    choose(prompt[1],prompt[2] if prompt.size()>2 else -1)
    cue+=1
  if show_time>=0:show_time+=dt
  if !clean and !desk and frame%3==0:queue_redraw()
 var offset=Vector2(DisplayServer.mouse_get_position()-win.position)-actor.position-Vector2(325,397)*actor.scale
 var aim=offset/(actor.scale.x*172.)
 var attention=1.-smoothstep(1.85,4.6,aim.length())
 actor.pointer=aim.limit_length(1.)
 actor.direction.x=0. if movie or director.locked else attention
 if dt>0:
  director.tick(dt)
  actor.tick(dt)
  if meter:meter.sample(actor,director,frame)
 var sig=actor.state+director.appearance+director.helmet+director.mode+director.emotion
 if state_before!=sig:
  pass
  state_before=sig
  queue_redraw()
 if actor.salute>0. or sparks.visible:
  sparks.visible=actor.salute>0.
  sparks.queue_redraw()
 var calm=actor.state in ["idle","sleeping","safety","working"] and actor.next_blink>.24 and actor.blink_age>.33 and actor.tap_age>2. and attention<.1 and show_time<0. and actor.age>1. and director.mode in ["","hold"]
 Engine.max_fps=int(movie_rate) if movie else (12 if paused else ((30 if low_fps else 60) if !calm else (12 if actor.state=="sleeping" else 22)))
 if !movie and samples<20:
  status_clock+=delta
  if status_clock>=2.:
   samples+=1
   status_clock=0.
   pass
 if qa:
  match frame:
   45:capture("studio")
   60:trigger("tab1");trigger("power")
   350:capture("studio-power")
   360:mode(true)
   377:capture("desktop-power")
   388:adjust(1);trigger("call")
   494:capture("desktop-listen")
   530:mode(false);trigger("tab2")
   560:capture("studio-test")
   568:quit()
 frame+=1

func hover_id(p:Vector2)->String:
 if not desk:
  var local=p/scale_ui
  for k in hit:
   if hit[k].has_point(local):return k
 return ""

func _input(e):
 if e is InputEventKey and e.pressed and !e.echo:
  var index=KEYS.find(e.as_text_keycode())
  if index>=0:trigger(NAMES[index].to_lower());return
  match e.keycode:
   KEY_ESCAPE:
    if clean:trigger("clean")
    elif director.locked:quit()
    elif director.mode!="" or actor.forge>0:trigger("reset")
    elif show_time>=0 or actor.state!="idle":stop()
    else:quit()
   KEY_N,KEY_W:
    if !director.locked:
     stop()
     choose("success",0 if e.keycode==KEY_N else 1)
   KEY_6:trigger("working")
   KEY_7:trigger("error")
   KEY_8:trigger("hot")
   KEY_9:trigger("lock")
   KEY_H:trigger("clean")
   KEY_V:low_fps=!low_fps;queue_redraw()
   KEY_P:trigger("power")
   KEY_C:trigger("call")
   KEY_D:trigger("down")
   KEY_I:trigger("interrupt")
   KEY_ENTER:trigger("pause")
   KEY_PERIOD:trigger("step")
   KEY_SPACE:trigger("show")
   KEY_F:trigger("desktop")
   KEY_T:trigger("top")
   KEY_M:trigger("audio")
   KEY_EQUAL,KEY_PLUS,KEY_KP_ADD:adjust(1)
   KEY_MINUS,KEY_KP_SUBTRACT:adjust(-1)
   KEY_B:trigger("theme")
 if e is InputEventMouseMotion:
  var hover=hover_id(e.position)
  if hovered!=hover:
   hovered=hover
   Input.set_default_cursor_shape(Input.CURSOR_POINTING_HAND if hovered!="" else Input.CURSOR_ARROW)
   queue_redraw()
  if held and desk:move_drag()
 if e is InputEventMouseButton:
  if e.button_index==MOUSE_BUTTON_RIGHT and e.pressed and desk:
   mode(false);return
  if e.pressed and e.button_index in [MOUSE_BUTTON_WHEEL_UP,MOUSE_BUTTON_WHEEL_DOWN]:
   adjust(1 if e.button_index==MOUSE_BUTTON_WHEEL_UP else -1)
  if e.button_index!=MOUSE_BUTTON_LEFT:return
  if e.pressed:
   var key=hover_id(e.position)
   if key!="":trigger(key);return
   if not stage_box.has_point(e.position):return
   held=true
   moved=false
   origin=DisplayServer.mouse_get_position()
   old_win=win.position
  else:
   if held and desk:move_drag()
   if held and !moved and !director.locked:
    if actor.state=="sleeping":show_time=-1;choose("waking")
    else:actor.acknowledge()
   held=false
   moved=false

func move_drag():
 var delta=DisplayServer.mouse_get_position()-origin
 if delta.length()>4:moved=true
 if moved:win.position=clamp_to_screen(old_win+delta)

func rect(r:Rect2,col:Color,rad=12.,line=Color.TRANSPARENT):
 var style=StyleBoxFlat.new()
 style.bg_color=col
 style.set_corner_radius_all(roundi(rad))
 if line.a>0:
  style.set_border_width_all(1)
  style.border_color=line
 draw_style_box(style,r)
func label(t:String,x:float,y:float,size:int,col:Color=white,heavy=false,center=false):
 var use=bold if heavy else font
 var off=use.get_string_size(t,HORIZONTAL_ALIGNMENT_LEFT,-1,size).x*.5 if center else 0.
 draw_string(use,Vector2(x-off,y),t,HORIZONTAL_ALIGNMENT_LEFT,-1,size,col)
func chip(id:String,r:Rect2,t:String,selected=false,tint=false):
 hit[id]=r
 var c=Color("302c3f") if id!=hovered else Color("413c50")
 if selected:c=Color("274540")
 if tint:c=Color("96f7de") if hovered==id else mint
 rect(r,c,10.,Color("549c87") if selected else Color.TRANSPARENT)
 var ink=Color("102723") if tint else (mint if selected else white)
 label(t,r.get_center().x,r.get_center().y+5.,15,ink,true,true)
func glints():
 sparks.draw_set_transform(actor.position,0,actor.scale)
 for index in 2:
  var center=Vector2(58+52*index,342-61*index)
  var a=actor.salute*smoothstep(.23,.48,actor.age) if actor.state=="success" else actor.salute
  var rad=(10.+6*index)*a*(1.+.16*sin(actor.clock*5.+index*2.))
  var points=PackedVector2Array()
  for i in 8:
   points.append(center+Vector2(1.,1.35)*Vector2.from_angle(i*PI/4.)*rad*(1. if i%2==0 else .34))
  if rad>.5:sparks.draw_colored_polygon(points,Color("ffcf65"))
  sparks.draw_circle(center,rad*.25,Color("fff7c7"))

func _draw():
 hit.clear()
 var sz=Vector2(win.size)
 if not desk:
  var base=Color("ebe8ef") if day else Color("1b1927")
  draw_rect(Rect2(Vector2.ZERO,sz),Color("17151f"))
  draw_rect(stage_box,base)
  var backdrop=Color("fcf7f4") if day else Color("373248")
  var focus=stage_box.get_center()
  for i in range(58,0,-1):
   var u=i/58.
   draw_circle(focus,stage_box.size.y*.498*u,base.lerp(backdrop,(1.-u*u)*(1.-u*u)))
  var grid=Color(0.27,0.25,.37,.12) if day else Color(.84,.8,1.,.072)
  var step=28.*scale_ui
  for j in range(1,ceili(stage_box.size.y/step)):
   for i in range(1,ceili(stage_box.size.x/step)):
    draw_circle(stage_box.position+step*Vector2(i,j),1.*scale_ui,grid)
 draw_set_transform(actor.position,0,actor.scale*Vector2(1,.115))
 for i in range(25,0,-1):
  draw_circle(Vector2(325,857/.115),200.*i/25.,Color(.043,.028,.066,.021))
 if desk or clean:return
 draw_set_transform(Vector2.ZERO,0,Vector2.ONE*scale_ui)
 var w=sz.x/scale_ui
 var h=sz.y/scale_ui
 var x=w-324.
 var tag={"returning":"Headset return","hot":"Overheating","safety":"Safety Lock"}.get(actor.state,actor.state.capitalize())
 if director.mode in ["power","hold"]:
  tag="Double tap" if minf(director.age,director.endpoint)<=.865 else ("Ignition" if minf(director.age,director.endpoint)<=1.15 else ("Deployment" if minf(director.age,director.endpoint)<=3.30 else "Helmet assembly"))
 if director.mode=="down":tag="Power down"
 rect(Rect2(0,0,w,68),Color("191721"),0)
 draw_line(Vector2(0,67),Vector2(w,67),Color("34313e"))
 draw_circle(Vector2(39,34),17,Color("2b5049"))
 for i in 3:draw_arc(Vector2(39,34),12.,i*TAU/3.+.11,(i+1)*TAU/3.-.12,24,mint,3.5,true)
 draw_circle(Vector2(39,34),4,mint)
 label("JUDAS",69,42,23,white,true)
 label("Motion Studio",164,40,16,soft)
 chip("clean",Rect2(w-466,15,112,38),"Present   H")
 chip("theme",Rect2(w-345,15,88,38),"Light" if !day else "Dark")
 chip("audio",Rect2(w-247,15,74,38),"Muted" if actor.mute else "Audio")
 chip("desktop",Rect2(w-163,15,141,38),"Desktop    F")
 rect(Rect2(x-24,68,348,h-68),Color("201e2b"),0)
 draw_circle(Vector2(x+6,100),4,mint)
 label("MOTION   /   30 FPS" if low_fps else "MOTION   /   60 FPS",x+19,105,12,soft,true)
 label(tag,x,141,25,white,true)
 label(director.appearance.capitalize()+"   /   "+director.helmet.capitalize()+"   /   "+director.emotion.capitalize(),x,165,14,mint)
 for i in 3:chip("tab"+str(i),Rect2(x+i*102,186,96,35),["Poses","Power","Test"][i],tab==i)
 var cmds=[["idle","listening","returning","thinking","speaking","working","success","error","sleeping","waking","hot","lock"],["tap","ignite","deploy","assemble","power","call","open","close","armor_listening","armor_thinking","armor_speaking","down"],["pause","step","restart","reset","interrupt","speed","minus","plus","level","lock","demo3","clean"]][tab]
 var captions=[["Idle","Listening","Headset return","Thinking","Speaking","Working","Success","Error","Sleeping","Waking","Overheating","Safety Lock"],["Double tap","Ignition","Deploy suit","Build helmet","Full power","Call JUDAS","Open helmet","Close helmet","Suit · Listen","Suit · Think","Suit · Speak","Power down"],["Resume" if paused else "Pause","Step frame","Restart","Reset","Interrupt","Speed   "+str(actor.speed)+"×","Size   −","Size   +",["Minor error","Medium error","Serious error"][error_level],"Safety Lock","All states","Present   H"]][tab]
 for i in 12:
  var id=cmds[i]
  var title="Demo unlock" if id=="lock" and director.locked else captions[i]
  chip(id,Rect2(x+(i%2)*153,237+(i/2)*41,147,35),title,id==actor.state or (id=="lock" and director.locked) or id=="power" and actor.forge==1.)
 if director.locked:
  chip("lock",Rect2(x,493,300,38),"Unlock simulation",true)
 else:
  chip("minus",Rect2(x,493,37,38),"−")
  label(str(int(desktop_h)) if desk else str(roundi(zoom*100))+"%",x+69,517,14,soft,true,true)
  chip("plus",Rect2(x+100,493,37,38),"+")
  chip("speed",Rect2(x+147,493,74,38),str(actor.speed)+"×")
  chip("pause",Rect2(x+231,493,69,38),"Play" if paused else "Pause")
 label("SEQUENCES",x,565,12,soft,true)
 for i in 3:
  chip("demo"+str(i),Rect2(x+[0,124,209][i],580,[118,79,91][i],36),["Dialogue","Power","Recovery"][i],demo==i)
 var txt="Play   ·   "+Shows.LABELS[demo] if show_time<0 else "Stop   ·   "+Shows.LABELS[demo]
 chip("show",Rect2(x,633,300,44),txt,false,true)
 if show_time>=0:rect(Rect2(x,681,300*show_time/Shows.SHOWS[demo][-1][0],3),mint,1)
 label("Space   Play      F   Desktop      Esc   Stop / exit",x+150,703,12,soft,false,true)
 if actor.state=="speaking":label(Actor.SAY[actor.line],(x-24)*.5,97,15,Color("393147") if day else mint,true,true)
 if actor.state=="sleeping":
  label("z",x*.76,267,20,soft,true)
  label("Z",x*.80,235,26,soft,true)

func capture(path:String):
 await RenderingServer.frame_post_draw
 var image=get_viewport().get_texture().get_image()
 var code=image.save_png(ProjectSettings.globalize_path("res://evidence/"+path+".png"))
 pass
