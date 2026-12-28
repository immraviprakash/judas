extends Node2D
# One stage, one clock. Nothing here reads user files or invokes tools.
const Face = preload("res://face.gdshader")
const Cloth = preload("res://cloth.gdshader")
const STATES = ["idle","listening","thinking","speaking","success","sleeping","waking","returning","working","error","hot","safety"]
const SAY = ["Yes, I am here, sir.", "I was absolutely not sleeping!", "Give me a moment. I’m thinking.", "Consider it done, sir.","Yes, sir?"]
var state = "idle"
var line = -1
var age = 0.0
var clock = 0.0
var speed = 1.0
var direction = Vector2.ZERO
var pointer = Vector2.ZERO
var head_follow = Vector2.ZERO
var eyes = Vector2.ZERO
var dart = Vector2.ZERO
var blink_age = 2.0
var next_blink = 2.2
var next_dart = 1.1
var next_mood = 4.0
var beat = 0.0
var tempo = 1.5
var mood = 0
var mood_age = 6.0
var tap_age = 4.0
var salute = 0.0
var blend = {}
var voice = AudioStreamPlayer.new()
var sounds = []
var cues = []
var mouths = []
var parts = {}
var torso = Node2D.new()
var neck = Node2D.new()
var jaw = Sprite2D.new()
var face = ShaderMaterial.new()
var jacket = ShaderMaterial.new()
var phonation = 0.0
var forced_lips = -1.0
var strength = 1.0
var accent = ""
var gesture = ""
var manual_lids = -1.0
var mute = false
var rng = RandomNumberGenerator.new()
var last_angle = 0.0
var curl = 0.0
var sway = 0.0
var lean = 0.0
var pitch = 1.12

func layer(id:String, parent:Node2D, origin:Vector2, pivot:Vector2) -> Sprite2D:
 var obj=Sprite2D.new()
 obj.texture=load("res://assets/"+id+".png")
 obj.centered=false
 obj.position=pivot
 obj.offset=origin-pivot
 parent.add_child(obj)
 parts[id]=obj
 return obj

func _ready():
 rng.randomize()
 for key in STATES: blend[key]=0.0
 add_child(voice)
 for i in range(5):
  sounds.append(load("res://sound/line%d.wav"%i))
  cues.append(JSON.parse_string(FileAccess.get_file_as_string("res://sound/line%d.json"%i)))
 for i in range(16): mouths.append(load("res://assets/mouth%d.png"%i))
 layer("legs",self,Vector2(165,700),Vector2(325,724))
 add_child(torso)
 layer("lining",torso,Vector2(165,474),Vector2(325,550))
 var coat=layer("body",torso,Vector2(165,450),Vector2(325,716))
 jacket.shader=Cloth
 coat.material=jacket
 add_child(neck)
 var hair=layer("head",neck,Vector2.ZERO,Vector2(325,474))
 face.shader=Face
 hair.material=face
 neck.add_child(jaw)
 rig()
 tick(0.001)

func blink(once=false):
 blink_age=0
 next_blink=rng.randf_range(2.1,5.6)
 if !once and rng.randf()<.17: next_blink=.32

func acknowledge():
 tap_age=0
 blink(true)

# Local event contract. State changes cancel any preceding speech.
func accept_event(e:Dictionary):
 var key=String(e.get("state",state)).to_lower()
 if not key in STATES:return
 if key!=state or e.has("line") or e.get("restart",false):
  voice.stop()
  phonation=0.
  state=key
  age=0
  if key=="speaking" and not e.has("mouth_openness"):
   line=clampi(int(e.get("line",(line+1)%4)),0,4)
   voice.stream=sounds[line]
   voice.pitch_scale=pitch*speed
   voice.volume_db=-80 if mute else -5
   voice.play()
  if key=="success": blink(true)
 strength=clampf(float(e.get("intensity",1)),0.,1.)
 forced_lips=clampf(float(e.get("mouth_openness",-1.)),-1.,1.)
 accent=e.get("expression","")
 emotion=accent if accent!="" else "neutral"
 gesture=e.get("gesture","")

func weight(k:String)->float:
 return float(blend.get(k,0.))

func tick(dt:float):
 clock+=dt
 age+=dt
 tap_age+=dt
 mood_age+=dt
 blink_age+=dt
 next_dart-=dt
 next_blink-=dt
 next_mood-=dt
 if next_mood<0:
  mood=(mood+rng.randi_range(1,4))%5
  mood_age=0
  next_mood=rng.randf_range(3.5,8.7)
 if next_dart<0:
  dart=Vector2(rng.randf_range(-.68,.68),rng.randf_range(-.46,.47)) if rng.randf()<.72 else Vector2.ZERO
  next_dart=rng.randf_range(.64,3.2)
 if next_blink<=0:blink()
 if state=="waking" and age>1.18:accept_event({"state":"listening"})
 if state=="speaking" and forced_lips<0 and not voice.playing and age>.1:accept_event({"state":"idle"})
 for st in STATES:
  var rate=6.5 if st!="sleeping" else (4.8 if state=="sleeping" else 3.9)
  blend[st]=lerpf(weight(st),strength if state==st else 0.,1.-exp(-dt*rate))
 var nap=weight("sleeping")
 var listen=weight("listening")
 var idea=weight("thinking")
 var talk=weight("speaking")
 var yay=weight("success")
 var wake=weight("waking")
 var idle=weight("idle")
 var trick=sin(PI*minf(mood_age/2.8,1.))*idle
 var nod=sin(minf(tap_age/.58,1.)*TAU)*exp(-tap_age*2.)
 var pleased=sin(PI*minf(tap_age/1.4,1.))
 var curio=trick if mood==1 else 0.
 if accent=="curious" and state!="listening" or gesture=="head_tilt":curio=1
 var sleepy=trick if mood==2 else 0.
 var smirk=trick if mood==3 else 0.
 var watch=1.-.85*smoothstep(.45,.95,trick if mood==0 else 0.)
 focus_level=weight("working")+.95*weight("safety")
 shock_level=weight("error")
 if emotion=="serious" or emotion=="focused" and state=="idle":focus_level=maxf(focus_level,.72)
 if emotion=="surprised" and state!="hot":shock_level=1.
 if emotion=="mischievous" or tap>=0:smirk=1.
 if emotion=="happy" and state=="idle":pleased=.83
 if emotion=="sleepy" and state=="idle":sleepy=.88
 if emotion in ["confused","embarrassed"] and state=="idle":curio=1.0
 var intent=dart.lerp(pointer,clampf(direction.x,0,1)*watch)
 intent=intent.lerp(Vector2(.06,0)+dart*.23,listen)
 intent=intent.lerp(Vector2(dart.x*.58,.47),focus_level*.83)
 if state=="working":intent+=Vector2(.16*sin(age*4.5),.12*pow(maxf(0.,sin(age*2.)),4.))
 if tap>=.06:intent=intent.lerp(Vector2(0,1.),smoothstep(.06,.26,tap)*(1.-smoothstep(.59,.84,tap)))
 intent=intent.lerp(Vector2(.62+dart.x*.44,-.94),idea).lerp(Vector2.ZERO,yay*.74+nap*.2)
 intent+=Vector2(sin(clock*8.8),cos(clock*6.9))*.025
 eyes=eyes.lerp(intent,1.-exp(-dt*14.))
 head_follow=head_follow.lerp(eyes,1.-exp(-dt*3.1))
 beat+=dt*tempo*(1.-.28*nap)
 if beat>=TAU:
  beat-=TAU
  tempo=rng.randf_range(1.32,1.99)
 var breath=sin(beat-.17*sin(beat))
 var bob=sin(clock*1.01)*1.1
 var puff=breath*2.2+listen*2.4+talk*1.7+wake*4.
 lean=lerpf(lean,5.*listen-4.*idea+4.*yay+head_follow.x*3.+curio*4.,1.-exp(-dt*4.))
 var chest=Vector2(lean,-puff)
 torso.position=chest
 var coat=parts.body
 coat.scale=Vector2(1.+.007*breath,1.+puff/430.)
 coat.position=Vector2(325,716+puff*.62)
 var lift_on=(state=="success" and alternate==0) or gesture=="salute"
 salute=move_toward(salute,1. if lift_on else 0.,dt*4.24)
 var blink1=smoothstep(.0,.078,blink_age)*(1.-smoothstep(.104,.223,blink_age))
 var wakeup=wake*sin(minf(age*PI,PI))
 var lid=maxf(blink1,maxf(smoothstep(.28,.85,nap),.48*sleepy))
 lid=maxf(lid,weight("hot"))
 if state=="returning":lid=maxf(lid,smoothstep(.0,.09,age)*(1.-smoothstep(.2,.36,age)))
 if manual_lids>=0:lid=manual_lids
 var amp=0.
 if voice.playing or voice.stream_paused and state=="speaking":
  var time=maxf(0.,voice.get_playback_position()+(AudioServer.get_time_since_last_mix()-AudioServer.get_output_latency())*voice.pitch_scale)
  var idx=clampi(int(time*100.23),0,cues[line].size()-1)
  amp=float(cues[line][idx])
 if forced_lips>=0:amp=forced_lips
 phonation=lerpf(phonation,amp,1.-exp(-dt*(27. if amp>phonation else 21.)))
 if state=="success" and alternate==1:nod+=sin(clampf(age/.64,0.,1.)*PI)*2.2
 var head_angle=deg_to_rad(-6.9*yay+6.8*idea-5.15*listen+5.*nap+3.2*curio+1.6*nod+1.4*talk*sin(clock*4.5)+1.6*head_follow.x+sin(clock*.83)*.72)
 head_angle+=deg_to_rad(shock_level*4.-3.1*flash+1.5*idea*sin(age*1.9)+1.6*listen*sin(age*1.7))
 var pos=chest+Vector2(head_follow.x*6.-4.*yay,nap*15.-2.6*wakeup+head_follow.y*4.+bob+5.*nod+2.25*phonation)
 pos.y+=listen*5.*pow(maxf(0.,sin(age*2.25)),8.)+8.*focus_level+weight("returning")*7.+7.*minf(1.,maxf(0.,tap*5.))
 neck.rotation=head_angle
 neck.position=Vector2(325,474)+pos-Vector2(325,474).rotated(head_angle)
 curl=lerpf(curl,(head_angle-last_angle)*48./maxf(dt,.016),1.-exp(-dt*6.))
 last_angle=head_angle
 sway=lerpf(sway,clampf(curl*.18,-3,3)+sin(clock*2.25)*1.5,1.-exp(-dt*5.))
 face.set_shader_parameter("wink",Vector2(0.,smoothstep(.17,.24,age)*(1.-smoothstep(.31,.43,age))) if state=="success" and alternate==2 else Vector2.ZERO)
 face.set_shader_parameter("gaze",eyes)
 face.set_shader_parameter("brows",Vector2(5.*shock_level+4.2*listen-2.0*idea+1.5*phonation+smirk*3.,6.*shock_level+5.7*idea+4.9*listen+2.*curio+3.*wakeup+1.5*phonation))
 face.set_shader_parameter("lids",lid)
 face.set_shader_parameter("alert",minf(1.,listen+talk*.55+wakeup+idea*.86))
 face.set_shader_parameter("flow",Vector2(clampf(curl*.15,-4.,4.)+1.8*sin(beat-.73),sin(beat-.43)*2.+sway*.5))
 face.set_shader_parameter("glow",listen*(.78+.22*sin(clock*5.)))
 face.set_shader_parameter("smile",pleased+yay)
 jacket.set_shader_parameter("tug",sway)
 jacket.set_shader_parameter("glow",.22+.12*breath+.52*listen+.53*phonation+.35*yay+.4*focus_level*(1.+sin(clock*4.)))
 var grin=.46*listen*forge*smoothstep(.34,.58,age)*(1.-smoothstep(.88,1.3,age))
 var opening=clampf(maxf(maxf(grin,phonation),maxf(.54*pleased, .99*yay)),0.,1.)
 jaw.texture_filter=CanvasItem.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS
 jaw.texture=mouths[roundi(opening*15.)]
 var roundness=talk*smoothstep(.04,.38,phonation)*(.5+.5*sin(clock*15.))
 jaw.scale=Vector2(.25*(.98+.12*smirk-.28*idea-.31*nap-.34*roundness),.25)
 jaw.position=Vector2(326,447.+2.*phonation-5.*opening+2.*smirk)
 jaw.rotation=deg_to_rad(-2.*smirk-3.*yay+2.*idea)

 motion(chest,breath,idea,talk,listen,dt)

const Plate=preload("res://plate.gdshader")
var seal=0.
var forge=0.
var flash=0.
var tap=-1.
var lift=0.
var think=0.
var reaction=0.
var reaction_id=""
var emotion="neutral"
var fx=Node2D.new()
var metal=[]
var plain=[]
var moving=[]
var lips=Node2D.new()
var focus_level=0.
var shock_level=0.
var expression_angle=0.
var alternate=0
var relay=false

var retracting=false
var harness
var limbs
func rig():
 # Use the unchanged face shader as the source. Append an exterior occlusion pass only.
 var wrapper=Shader.new()
 wrapper.code=Face.code.replace("uniform vec2 gaze;","uniform float cover;\\nuniform vec2 gaze;".replace("\\n","\n")).replace(" COLOR=tex;", """
 
 float d=length((p-vec2(326.5,307.))*vec2(.94,1.));

 float w=.016*sin(.08*p.y+.04*p.x)+.021*cos(.05*p.x);
 float at=clamp(.345-.255*smoothstep(151.,290.,d)-.047*(1.-smoothstep(0.,155.,p.y))+w,.08,.40);
 float hair=smoothstep(154.,184.,d)*smoothstep(at,at+.075,cover);
 tex.a*=1.-hair;
 tex.a*=1.-smoothstep(.744,.785,cover);
 COLOR=tex;""")
 face.shader=wrapper
 neck.z_index=4
 move_child(torso,1)
 torso.z_index=1
 limbs=preload("res://limbs.gd").new(self)
 neck.add_child(lips)
 lips.z_index=4
 lips.draw.connect(draw_lips)
 harness=preload("res://harness.gd").new(self)
 add_child(fx)
 fx.z_index=13
 fx.draw.connect(draw_effects)
func motion(chest,breath,idea,talk,listen,dt):
 limbs.tick(dt,chest,breath)
 face.set_shader_parameter("seal",0.)
 face.set_shader_parameter("flash",flash)
 face.set_shader_parameter("focus",focus_level)
 face.set_shader_parameter("shock",shock_level)
 face.set_shader_parameter("attend",listen+.56*idea)
 jacket.set_shader_parameter("flash",flash)
 jacket.set_shader_parameter("forge",forge)
 var special=state in ["thinking","error","safety","hot","working"]
 jaw.visible=!special and seal<.87
 lips.visible=special and seal<.87
 if lips.visible:lips.queue_redraw()
 fx.visible=(listen>.3 and forge>.99) or flash>.003 or state in ["safety","error","hot"] or (tap>=0. and tap<.86)
 if fx.visible:fx.queue_redraw()
 harness.tick(chest,breath)

func draw_lips():
 var c=Vector2(326,447)
 var ink=Color("5c211a")
 if state=="hot":
  lips.draw_circle(c,17,Color("63171f"),true,-1,true)
  lips.draw_circle(c+Vector2(0,7),9,Color("ed7573"),true,-1,true)
 elif state=="error":
  var pts=PackedVector2Array()
  for i in 32:
   var a=i*TAU/32.
   pts.append(c+Vector2(27*cos(a),9*sin(a)-4*cos(a)-3*cos(3*a)))
  lips.draw_colored_polygon(pts,Color("772426"))
  lips.draw_circle(c+Vector2(13,-5),3,Color("ffe0cb"))
 else:
  var width=10. if state=="thinking" else 18.
  var points=PackedVector2Array()
  for i in 21:
   var x=(i-10.)/10.
   points.append(c+Vector2(width*x,(7. if state=="thinking" else 4.)*x*x-3.))
  lips.draw_polyline(points,ink,2.4,true)
func draw_effects():
 var mint=Color("84ffe6")
 if state=="listening" and forge>.99 and age<1.2:
  var scale_bars=smoothstep(.12,.31,age)*(1.-smoothstep(.9,1.2,age))
  for i in 3:
   var d=Vector2.from_angle(-1.25+i*.46)
   var center=Vector2(527,307)+d*54.
   fx.draw_line(center,center+d*(22.-i*3.),Color(.51,1.,.91,scale_bars),6,true)
 if state=="safety":
  var lock=Vector2(543,546)
  fx.draw_colored_polygon(PackedVector2Array([Vector2(436,583),lock-Vector2(23,38),lock+Vector2(0,44)]),Color(.2,1.,.85,.12))
  for i in range(8,0,-1):fx.draw_circle(lock,51+i*2,Color(.02,.86,.7,.023))
  for i in 4:fx.draw_arc(lock,47,PI*.5*i+.1,PI*.5*(i+1)-.1,22,mint,3,true)
  fx.draw_arc(lock-Vector2(0,5),14,PI,TAU,24,mint,6,true)
  fx.draw_rect(Rect2(lock-Vector2(21,5),Vector2(42,31)),mint)
  fx.draw_circle(lock+Vector2(0,6),5,Color("146563"))
  fx.draw_line(lock+Vector2(0,6),lock+Vector2(0,17),Color("146563"),5)
 if state in ["error","hot"]:
  var p=neck.transform*Vector2(243,426+minf(age*17,21))
  if strength>.32:
   fx.draw_colored_polygon(PackedVector2Array([p+Vector2(-6,0),p+Vector2(0,-16),p+Vector2(6,0)]),Color("a6e4e9"))
   fx.draw_circle(p,6,Color("a6e4e9"))
   fx.draw_circle(p+Vector2(-2,-1),2,Color.WHITE)
  if state=="error":
   for i in (2 if strength>.76 else 1):
    var q=Vector2(534+24*i,237+i*11)
    fx.draw_line(q,q+Vector2(8+i*6,-26),Color("ffcc62"),8,true)
    fx.draw_circle(q+Vector2(-3,10),4,Color("ffcc62"))
 if flash>.001 and tap>=0.:
  var core=limbs.anchor
  for i in range(1,10):
   fx.draw_circle(core,6.+i*4.,Color(.36,.95,1.,.043*flash))
  for beat_time in [.405,.765]:
   var v=clampf((tap-beat_time)/.235,0.,1.)
   if v>0 and v<1:fx.draw_arc(core,14+v*51,0,TAU,52,Color(.52,1.,1.,.85*(1.-v)),2.3,true)
