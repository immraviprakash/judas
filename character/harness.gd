extends RefCounted
const Surface=preload("res://surface.gdshader")
const Shell=preload("res://shell.gdshader")
var a
var regions=[]
var plates={}
var gloves={}
var guard
var last_form=["",""]
var forces=0.
func attach(node,kind,file):
 var m=ShaderMaterial.new()
 m.shader=Surface
 m.set_shader_parameter("metal",load("res://assets/"+file+".png"))
 m.set_shader_parameter("region",kind)
 node.material=m
 regions.append(m)
 return m
func _init(actor):
 a=actor
 attach(a.parts.body,0,"cuirass")
 attach(a.parts.legs,1,"sabatons")
 for form in a.limbs.FORMS:gloves[form]=load("res://assets/gauntlet_"+form+".png")
 for b in a.limbs.links:
  attach(b.upper,2,"plate_upper")
  attach(b.lower,3,"plate_fore")
  attach(b.hand,4,"gauntlet_rest")
  for obj in [b.upper,b.lower,b.hand]:
   obj.material.set_shader_parameter("side",float(b.s))
 guard=a.limbs.sprite("gorget",a.torso,Vector2(200,0),-1,.5)
 guard.position=Vector2(325,434)
 attach(guard,5,"gorget")
 for key in ["liner","temple_l","temple_r","crown","jaw","cheeks","front","optics","light"]:
  var id="temple" if key.begins_with("temple") else key
  var item=a.limbs.sprite(id,a.neck,Vector2(508,0),5,.5)
  if key=="temple_l":item.scale.x*=-1
  item.position=Vector2(326.5,80)
  var m=ShaderMaterial.new()
  m.shader=Shell
  m.set_shader_parameter("piece",plates.size())
  item.material=m
  plates[key]=item
func tick(chest,breath):
 for i in 2:
  var arm=a.limbs.links[i]
  if arm.form!=last_form[i]:
   arm.hand.material.set_shader_parameter("metal",gloves[arm.form])
   last_form[i]=arm.form
 var f=a.forge
 for m in regions:
  m.set_shader_parameter("forge",f)
  m.set_shader_parameter("time",a.clock)
  m.set_shader_parameter("power",a.flash+.16*breath+.3*a.focus_level)
  m.set_shader_parameter("tug",a.sway)
  m.set_shader_parameter("glow",a.jacket.get_shader_parameter("glow"))
 guard.visible=f>.1
 a.parts.lining.visible=f<.42
 var h=a.seal
 var opening=a.retracting
 var light=smoothstep(.82,.93,h)
 if opening:light=smoothstep(.88,.995,h)
 var opacity=1.-smoothstep(.17,.38,h)
 var hood=1.-smoothstep(.28,.62,h)
 for m in regions:m.set_shader_parameter("withdrawing",opening)
 for id in plates:
  var item=plates[id]
  item.visible=h>.0001
  if !item.visible:continue
  var d=Vector2.ZERO
  var k=0.
  match id:
   "temple_l","temple_r":
    k=1.-smoothstep(.06,.39,h)
    d=Vector2((-12 if id=="temple_l" else 12)*k,31.*k)
    if opening:d.y-=43.*k
   "jaw":
    k=1.-smoothstep(.11,.41,h)
    d.y=14.*k
   "cheeks":
    k=1.-smoothstep(.27,.63,h)
    d.y=28.*k
   "front":
    k=1.-smoothstep(.37,.78,h)
    d.y=-31.*k
   "crown":
    k=1.-smoothstep(.24,.58,h)
    d.y=-21.*k
   "optics":
    k=1.-smoothstep(.68,.8,h)
    d.y=9.*k
  item.position=Vector2(326.5,80)+d
  item.material.set_shader_parameter("closure",h)
  item.material.set_shader_parameter("open_bias",float(opening))
  item.material.set_shader_parameter("lit",light)
 a.parts.head.visible=h<.8
 a.face.set_shader_parameter("cover",h)
 for item in [a.limbs.ear,a.limbs.audio_cup,a.limbs.yoke,a.limbs.arc]:
  item.visible=h<.38
  item.modulate.a=opacity
 if h>.39:
  a.lips.visible=false
  a.jaw.visible=false
 var trans=a.neck.transform
 a.limbs.joints["optic_L"]=trans*Vector2(265.,390.5)
 a.limbs.joints["optic_R"]=trans*Vector2(388.,390.5)
 a.limbs.joints["throat"]=a.torso.transform*guard.position
 a.limbs.joints["helmet_origin"]=trans*plates.front.position
