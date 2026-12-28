extends RefCounted
# Capture scene-local coordinates and sensor data only during deterministic recording.
var file
func _init(seq,rate):
 file=FileAccess.open("res://evidence/qa/take_%s_%d.csv"%[seq,rate],FileAccess.WRITE)
func sample(a,d,frame):
 var l=a.limbs
 var o={"frame":frame,"state":a.state,"appearance":d.appearance,"mode":d.mode,"helm":d.helmet,"suit":a.forge,"seal":a.seal,"contact":l.contact,"lift":l.rise,"tap":a.tap,"tip_error":l.tip.distance_to(l.anchor),"jaw":a.jaw.position.y,"mouth":a.phonation,"blink":a.face.get_shader_parameter("lids"),"gaze_x":a.eyes.x,"gaze_y":a.eyes.y,"brow_l":a.face.get_shader_parameter("brows").x,"brow_r":a.face.get_shader_parameter("brows").y,"head_rotation":a.neck.rotation,"head_x":a.neck.position.x,"head_y":a.neck.position.y,"rail_gap":l.joints.rail_end.distance_to(l.joints.socket),"grip_gap":l.links[0].hand.position.distance_to(l.aim_point)}
 for k in l.joints:
  var v=l.joints[k]
  o[k+"_x"]=v.x
  o[k+"_y"]=v.y
 for b in l.links:
  var s="L" if b.s<0 else "R"
  o["form"+s]=b.form
  o["shoulder_depth"+s]=b.shoulder.z
  o["elbow_depth"+s]=b.elbow.z
  o["wrist_depth"+s]=b.wrist.z
  o["wrist_angle"+s]=b.hand.rotation
  o["wrist_attach"+s]=b.hand.position.distance_to(b.lower.position)
  o["shoulder_attach"+s]=b.upper.position.distance_to(Vector2(b.shoulder.x,b.shoulder.y))
  o["upper_len"+s]=b.shoulder.distance_to(b.elbow)
  o["fore_len"+s]=b.wrist.distance_to(b.elbow)
  o["scale"+s]=b.hand.transform.x.length()
  o["scale_y"+s]=b.hand.transform.y.length()
  o["shown"+s]=int(b.hand.visible and b.lower.visible and b.upper.visible)
 for i in ["L","R"]:
  var point=a.neck.transform.affine_inverse()*l.joints["optic_"+i]
  o["optic_error"+i]=point.distance_to(Vector2(265 if i=="L" else 388,390.5))
 o["throat_overlap"]=l.joints.chin.y-l.joints.throat.y
 o["collar"]=int(a.harness.guard.visible)
 o["layers"]=a.harness.regions.size()
 o["head_hidden"]=int(!a.parts.head.visible)
 o["reactor_error"]=l.anchor.distance_to(a.torso.position+a.parts.body.position+Vector2(0,-159*a.parts.body.scale.y))
 if frame==0:file.store_csv_line(PackedStringArray(o.keys()))
 var row=PackedStringArray()
 for v in o.values():row.append(str(v))
 file.store_csv_line(row)
