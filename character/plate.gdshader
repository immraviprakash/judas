shader_type canvas_item;
render_mode unshaded;
#include "res://assembly.gdshaderinc"
uniform int kind=0;
uniform float seal;
uniform float power;
uniform float activity;
uniform float tint;
void fragment(){
 vec4 c=texture(TEXTURE,UV);
 vec2 p=origin+UV*extent;
 if(kind==0){
  if(extent.x<260.){
   float phase=.24+.19*UV.y+.012*sin(p.x*.27+p.y*.23);
   c.a*=1.-smoothstep(-.01,.022,forge-phase);
  }else{c.a*=hood(p);}
 }
 if(kind==1){
  float edge=forge-metal_at(p);
  c.a*=smoothstep(-.015,.008,edge);
  float fire=(1.-smoothstep(.0,.04,abs(edge-.01)))*step(.001,forge)*(1.-step(.995,forge));
  c.rgb+=vec3(.32,.64,.79)*fire;
  float r=length(p-vec2(325.,539.));
  c.rgb+=vec3(.22,.65,.8)*(power+.34*activity)*(1.-smoothstep(11.,55.,r));
  c.rgb+=vec3(.09,.05,.035)*activity*(1.-smoothstep(.0,14.,abs(r-105.)));
 }
 if(kind==2){
  vec2 h=UV*vec2(210.,194.);
  float x=abs(h.x-105.);
  float y=h.y;
  // Neck seals first. Side rails converge into crown and articulated faceplate.
  float rim=.05+.31*clamp((184.-y)/138.,0.,1.)+.006*(100.-x);
  float crown=.27+.21*clamp(1.-x/86.,0.,1.)+.0016*y;
  float plate=.48+.40*(1.-x/87.)+.0011*abs(y-117.);
  float t=x>78. || y>169.-.34*x ? rim : (y<35.+x*.17?crown:plate);
  if(y>164.)t=min(t,.15+.21*(1.-x/100.));
  if(x>77.)t=min(t,.43);
  t=clamp(t,.01,.976);
  float eye=1.-smoothstep(.05,.29,c.r-c.b+.15);
  eye*=smoothstep(.53,.96,c.b)*step(80.,y)*step(y,142.);
  c.rgb=mix(c.rgb,vec3(.09,.12,.16),eye*(1.-smoothstep(.89,.99,seal)));
  c.rgb+=vec3(.32,.67,.94)*eye*power;
  c.a*=smoothstep(-.012,.009,seal-t);
  c.rgb+=vec3(.54,.28,.13)*(1.-smoothstep(.0,.029,abs(seal-t)))*(1.-step(.99,seal));
 }
 if(kind==3){
  float v=dot(c.rgb,vec3(.31,.49,.20));
  vec3 red=mix(vec3(.10,.018,.065),vec3(.84,.095,.16),smoothstep(.065,.35,v));
  red+=vec3(.84,.68,.46)*smoothstep(.31,.62,v);
  if(c.g-c.r>.05)red=vec3(.99,.7,.31)*(.3+v);
  c.rgb=mix(c.rgb,red,tint);
 }
 COLOR=c;
}
