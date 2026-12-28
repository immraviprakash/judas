extends RefCounted
# Lengths are in the character plane's native units. Z is foreshortening toward camera.
const UP=80.
const LOWER=78.
const FORMS=["rest","grip","chin","point","tap","open","fist","salute"]
var owner
var links=[]
var gloves={}
var joints={}
var arc
var audio_cup
var yoke
var ear
var fan
var contact=0.
var rise=0.
var reach=0.
var handoff=0.
var band_root=Vector2.ZERO
var cup_center=Vector2.ZERO
var tip=Vector2.ZERO
var anchor=Vector2.ZERO
var retracted=false
var armor
var cup_home=Vector2(161.,397.)
var visibility=1.
var previous=""
var tip_contact=false
var aim_point=Vector2.ZERO
func sprite(tag,parent,pivot,z,scale=1.):
 var s=Sprite2D.new()
 s.name=tag
 s.texture=load("res://assets/"+tag+".png")
 s.centered=false
 s.offset=-pivot
 s.scale=Vector2.ONE*scale
 s.z_index=z
 parent.add_child(s)
 return s
func _init(a):
 owner=a
 for item in FORMS:gloves[item]=load("res://assets/glove_"+item+".png")
 for sign_x in [-1,1]:
  var up=sprite("upper",a,Vector2(128,100),0,.5)
  var fore=sprite("fore",a,Vector2(128,256),3,.5)
  var glove=sprite("glove_rest",a,Vector2(120,192),6,.5)
  up.scale.x*=-sign_x
  glove.scale.x*=-sign_x
  links.append({"s":sign_x,"upper":up,"lower":fore,"hand":glove,"rot":sign_x*2.72,"elbow":Vector3.ZERO,"wrist":Vector3.ZERO,"shoulder":Vector3.ZERO,"form":"rest","active":0.,"from":Vector3.ZERO,"angle":0.,"track":"","counter":0.,"start_form":"rest","swing":0.})
 ear=sprite("ear",a.neck,Vector2(25,28),1,1.34)
 ear.position=Vector2(185,423)
 arc=sprite("arc",a.neck,Vector2(16,104)*2.,1,.5)
 yoke=sprite("rail",a.neck,Vector2(30,4)*2.,2,.5)
 audio_cup=sprite("cup",a.neck,Vector2(36,50),3,1.55)
 fan=sprite("folding_fan",a,Vector2(78,92)*2.,8,.5)
func target(id):
 var a=owner
 if a.tap>=0.:return "tap"
 if a.state=="listening" or a.state=="returning" or a.lift>.02:return "listen"
 if a.state=="thinking":return "chin"
 if a.state=="success" and a.alternate==0:return "salute"
 if a.state in ["error","safety","hot"]:return a.state
 return "rest"
func tick(dt,chest,breath):
 var a=owner
 var id=target(0)
 var l=a.lift
 # Contact comes before unlocking the yoke. The reverse movement seats it before release.
 rise=smoothstep(.61,.99,l)
 reach=smoothstep(.05,.58,l)
 contact=smoothstep(.57,.61,l)
 var bridge=Vector2(289,220)
 band_root=Vector2(155.,314.)+Vector2(-13.,-19.)*rise
 var cup_local=cup_home+Vector2(-25.,-41.)*rise
 var end=cup_local+Vector2(-1.,-26.).rotated(.25+.15*rise)
 arc.position=band_root
 arc.rotation=(bridge-band_root).angle()-Vector2(130,-91).angle()
 arc.scale.x=(bridge-band_root).length()/318.
 yoke.position=band_root-Vector2(0,6)
 yoke.rotation=(end-yoke.position).angle()-PI/2.
 yoke.scale.y=end.distance_to(yoke.position)/201.
 audio_cup.position=cup_local
 audio_cup.rotation=.25+.15*rise
 ear.visible=true
 cup_center=a.neck.transform*cup_local
 anchor=a.torso.transform*(a.parts.body.transform*Vector2(0,-159))
 var h=a.neck.transform
 joints={"head":h*Vector2(325,321),"eye_L":h*Vector2(265,394),"eye_R":h*Vector2(388,387),"chin":h*Vector2(325,479),"neck":chest+Vector2(325,489),"reactor":anchor,"waist":Vector2(325,710)+chest,"knee_L":Vector2(258,741),"knee_R":Vector2(394,741),"ankle_L":Vector2(254,781),"ankle_R":Vector2(398,781),"foot_L":Vector2(245,860),"foot_R":Vector2(406,860),"rail_end":h*(yoke.transform*Vector2(0,201)),"socket":h*end,"cup":cup_center}
 fan.visible=false
 for arm in links:
  solve(arm,id,chest,dt,breath)
 previous=id
func solve(b,id,chest,dt,breath):
 var a=owner
 var s=b.s
 var left=s<0
 var side="L" if left else "R"
 var task=id
 if !left and id not in ["chin","error","safety"]:task="rest"
 var changed=b.track!=task
 if changed:
  b.counter=0.
  b.from=b.wrist
  b.angle=b.rot
  b.track=task
  b.start_form=b.form
  b.swing=b.active
 b.counter+=dt
 var t=b.counter
 var pose="rest"
 var shoulder=Vector2(325+s*110,543)+chest
 var target_pt=Vector2(325+s*192,653)+chest+Vector2(s*(2.*breath+2.*sin(a.clock*1.9)+a.weight("speaking")*7.),breath*2.)
 var angle=s*2.72
 var z=43.
 var lead=0.
 var speed=.31
 var bend=0.
 var relaying=left and a.relay and (a.state=="returning" or task=="chin")
 var chin=a.neck.transform*Vector2(311.,471.)
 var grip=cup_center+Vector2(-30.,59.).rotated(a.neck.rotation)
 if task=="listen":
  pose="grip"
  lead=1.
  angle=.21+a.neck.rotation
  target_pt=grip
  z=28.
  speed=.315
  bend=-45.
  if a.state!="listening" and a.lift<.57:
   var v=1.-smoothstep(.01,.57,a.lift)
   if relaying:
    target_pt=grip.lerp(chin+Vector2(-92,62),v)
    angle=lerpf(angle,.42,v)
    if v>.56:pose="chin"
   else:
    target_pt=grip.lerp(Vector2(128,563)+chest,v)+Vector2(-23.,0)*sin(v*PI)
    angle=lerpf(angle,-1.33,v)
    if v>.73:pose="rest"
   z=lerpf(28.,79.,v)
 elif task=="chin":
  pose="chin" if left else "fist"
  speed=.38
  angle=.45 if left else -1.5
  target_pt=chin-Vector2(6,-66).rotated(angle) if left else Vector2(311,623)+chest
  z=96. if left else 39.
  lead=.6
  bend=-32. if left else 28.
 elif task=="salute":
  pose="salute"
  angle=.78
  target_pt=a.neck.transform*Vector2(201,339)-Vector2(2,-69).rotated(angle)
  z=18.
  speed=.26
  lead=1.1
  bend=-51.
 elif task=="tap":
  pose="tap"
  angle=1.38
  var v=a.tap
  var pull=1.-smoothstep(.32,.405,v)+smoothstep(.465,.58,v)*(1.-smoothstep(.62,.765,v))
  var lower=smoothstep(.85,1.14,v)
  target_pt=(anchor-Vector2(20,-82).rotated(angle)+Vector2(-26,-14)*pull).lerp(target_pt,lower)
  angle=lerp_angle(angle,-2.72,lower)
  if lower>.5:pose="rest"
  z=lerpf(86.,43.,lower)
  speed=.35
  lead=.6*(1.-lower)
  bend=-42.
 elif task=="error":
  pose="open"
  target_pt=Vector2(325+s*221,530+22*(1.-a.strength))+chest
  angle=s*(1.13+.10*sin(a.age*5.))
  z=82.
  speed=.32
  lead=.88
  bend=s*19.
 elif task=="safety":
  pose="fist"
  target_pt=Vector2(325-s*19,568+(0 if left else 25))+chest
  angle=-s*1.39
  z=64.
  lead=.47
  speed=.34
  bend=s*22.
 elif task=="hot":
  pose="fist"
  target_pt=Vector2(159,547)+chest
  angle=-.5+.29*sin(a.age*10.)
  lead=.62
  z=85.
  bend=-39.
 elif task=="rest":
  speed=.245 if b.start_form=="salute" else .29
  bend=s*23.
 if b.from==Vector3.ZERO:b.counter=1.;t=1.
 var u=clampf(t/speed,0.,1.)
 var curve=smoothstep(.045,1.,u)
 var roll=smoothstep(.16,.97,u)
 b.active=lerpf(b.swing,lead,smoothstep(0.,.62,u))
 shoulder+=Vector2(s*5.,-10.)*b.active
 var w=b.from.lerp(Vector3(target_pt.x,target_pt.y,z),curve)
 w.x+=bend*sin(curve*PI)
 b.rot=lerp_angle(b.angle,angle,roll)
 if u<.49:pose=b.start_form
 if task=="rest" and u>.52:pose="rest"
 b.form=pose
 var start=Vector3(shoulder.x,shoulder.y,0)
 var delta=(w-start).limit_length(UP+LOWER-.25)
 var length=delta.length()
 var along=delta.normalized()
 var axis=Vector3(.5*s,1.,-.29)
 var pole=(axis-along*axis.dot(along)).normalized()
 var mid=(UP*UP-LOWER*LOWER+length*length)/(2.*length)
 b.elbow=start+mid*along+pole*sqrt(maxf(0.,UP*UP-mid*mid))
 b.shoulder=start
 b.wrist=start+delta
 var elbow=Vector2(b.elbow.x,b.elbow.y)
 var wrist=Vector2(b.wrist.x,b.wrist.y)
 var upper=b.upper
 var lower=b.lower
 var hand=b.hand
 upper.position=shoulder
 upper.rotation=(elbow-shoulder).angle()-PI/2.
 lower.scale.x=.46*(-s)
 lower.position=wrist
 lower.rotation=(wrist-elbow).angle()-PI/2.
 upper.scale.y=.5*maxf(.48,elbow.distance_to(shoulder)/UP)
 lower.scale.y=.5*maxf(.58,wrist.distance_to(elbow)/LOWER)
 hand.position=wrist
 hand.texture=gloves[pose]
 hand.scale.x=.5*(s if pose=="rest" else -s)
 hand.rotation=b.rot
 hand.z_index=10 if left else 8
 lower.z_index=9 if left else 7
 if task=="hot" and u>.5:
  fan.visible=true
  fan.z_index=9
  fan.position=wrist+Vector2(0,-41).rotated(angle)
  fan.rotation=angle
 if left:
  tip=hand.transform*Vector2(40,-164)
  aim_point=grip
  tip_contact=pose=="tap" and tip.distance_to(anchor)<2.
 joints["shoulder_"+side]=shoulder
 joints["elbow_"+side]=elbow
 joints["wrist_"+side]=wrist
 joints["palm_"+side]=hand.transform*Vector2(0,-64)
