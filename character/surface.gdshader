shader_type canvas_item;
render_mode unshaded;
uniform sampler2D metal:source_color,filter_linear_mipmap;
uniform int region;
uniform float side;
uniform float forge;
uniform float power;
uniform float time;
uniform float glow;
uniform float tug;
uniform bool withdrawing;
float grain(vec2 p){
 vec3 g=fract(vec3(p.xyx)*vec3(.1031,.11369,.13787));
 g+=dot(g,g.yzx+19.19);
 return fract((g.x+g.y)*g.z);
}
// Streamlines use coordinates of the owning bone, not screen space.
float arrival(vec2 uv,vec2 p){
 vec2 d=p-vec2(160.,107.);
 float x=abs(d.x);
 float y=d.y;
 // Fixed, branching material paths. The distance advances, the paths never rotate.
 if(region==0){
  float lateral=x*.00162+abs(y)*.0038;
  float vertical=abs(y)*.00189+x*.0036;
  float clavicle=.108+abs(x-64.)*.00172+abs(y+min(30.,max(0.,x-58.)*.6))*.0033;
  float ribs=.135+abs(y-67.)*.0038+x*.00191;
  float belt=.277+abs(y-140.)*.0024+x*.00131;
  float flank=.203+abs(x-96.)*.0025+abs(y)*.00187;
  float m=min(min(lateral,vertical),min(clavicle,min(flank,min(ribs,belt))));
  return m+.012*sin(.21*x+.055*y)*sin(.24*y)*smoothstep(7.,48.,length(d));
 }
 if(region==1){
  float shoe=abs(p.x-160.)-76.;
  return .383+uv.y*.232+abs(shoe)*.00084+.014*sin(shoe*.23+uv.y*2.);
 }
 if(region==5)return .29+(1.-uv.y)*.105+.012*sin(uv.x*21.);
 float lane=(uv.x-.5)*128.;
 float along=region==4?1.-uv.y:uv.y;
 return (region==2?.135:(region==3?.279:.422))+.19*along+abs(lane)*.00062+.008*side+.012*cos(lane*.21+2.*along);
}
// sRGB ramps sampled from the closed crown and gold cheek under the studio light.
// Grade only the enamel and alloy. Seals, reactor and emissive inlays keep their values.
vec3 finish_plate(vec3 v,vec2 uv){
 float enamel=smoothstep(.073,.21,v.r-v.g)*(1.-smoothstep(.0,.06,v.g-v.b));
 float alloy=smoothstep(.038,.12,v.g-v.b)*smoothstep(.12,.24,v.r-v.b);
 float x=abs(uv.x-.5);
 float axis=x-.251+.136*(uv.y-.30);
 if(region==1)axis=x-.176+.099*(uv.y-.26);
 if(region>1)axis=uv.x-.31+.25*(uv.y-.26);
 float line=exp(-abs(axis)*(region<2?176.:89.));
 float scatter=exp(-abs(axis)*(region<2?36.:22.));
 float r=v.r;
 float q=clamp((r-.295)*1.54,0.,1.);
 float ruby=.87*r+.31*smoothstep(.46,.78,r);
 float cool=.024+.069*q;
 float shine=smoothstep(.62,.935,r);
 vec3 red=vec3(ruby,cool+.346*shine,.073+.116*q+.28*shine);
 red+=vec3(.34,.105,.12)*scatter*q+vec3(.24,.255,.214)*line*q;
 float y=smoothstep(.43,1.07,v.r*.55+v.g*.45);
 vec3 brass=mix(vec3(.39,.231,.155),vec3(.80,.568,.367),y);
 brass+=vec3(.18,.183,.155)*smoothstep(.58,1.,y);
 brass+=vec3(.23,.24,.198)*line+vec3(.11,.085,.052)*scatter;
 brass*=.58+.42*smoothstep(.17,.43,v.g);
 vec3 metal_color=mix(v,red,.91*enamel);
 return mix(metal_color,brass,.82*alloy);
}
void fragment(){
 vec2 p=UV*vec2(320.,300.);
 float pull=smoothstep(65.,205.,p.y)*(1.-smoothstep(210.,238.,p.y));
 float dx=1.-smoothstep(11.,29.,abs(p.x-110.));
 float dy=1.-smoothstep(11.,29.,abs(p.x-210.));
 if(region==0)p.x+=tug*pull*(dx+.84*dy);
 vec4 c=texture(TEXTURE,p/vec2(320.,300.));
 float r=length(p-vec2(160.,107.));
 if(region==0){
  c.rgb+=vec3(.15,.24,.21)*glow*(1.-smoothstep(1.,8.,abs(r-17.)));
  c.rgb+=vec3(.12,.64,.73)*max(0.,power-.14)*(1.-smoothstep(0.,92.,r));
 }
 if(region==5)c.a=0.;
 vec4 armor=texture(metal,UV);
 if(region==0){
  float cut=68.-.33*abs(p.x-160.);
  armor.a*=smoothstep(cut-.7,cut+.7,p.y);
  armor.rgb*=.53+.47*smoothstep(cut,cut+14.,p.y);
  armor.rgb+=vec3(.71,.42,.26)*(1.-smoothstep(0.,2.,abs(p.y-cut-2.)));
 }
 float edge=length((UV-.5)*vec2(1.5,1.1));
 float streak=UV.x+.19*UV.y-.31;
 float gloss=exp(-abs(streak)*49.)+.23*exp(-abs(streak+.128)*88.);
 armor.rgb*=1.11-.41*edge;
 armor.rgb+=vec3(.24,.194,.225)*gloss*armor.r;
 armor.rgb+=vec3(.16,.104,.06)*smoothstep(.5,.75,edge)*armor.r;
 if(forge>0. && armor.a>0.)armor.rgb=finish_plate(armor.rgb,UV);
 if(region==0)armor.rgb+=vec3(.28,.53,.69)*(.41+power)*(1.-smoothstep(0.,52.,r));
 vec4 result=c;
 if(forge>=.9999){result=armor;}
 else if(forge>.0001){
  vec2 uv=UV;
  // One local material wave. Red, gold and steel exist inside the same advancing edge.
  float t=arrival(uv,p);
  vec2 cells=uv*(region==0?vec2(118.,112.):vec2(51.,65.));
  float random=grain(floor(cells));
  float grain2=grain(floor(2.31*cells));
  float branch=sin(p.x*.31)*cos(p.y*.163);
  float wave=t*1.29+(withdrawing?.013*sin(uv.y*23.+uv.x*16.):0.);
  float micro=.010*branch+.024*(random-.5)+.011*(grain2-.5);
  float gold=smoothstep(.27,.55,armor.g)*smoothstep(.08,.25,armor.g-armor.b);
  float a=forge-clamp(wave+micro+.005*gold,.007,.988);
  float coverage=smoothstep(-.005,.006,a);
  float ribbon=exp(-abs(a-.006)*49.);
  float luma=dot(armor.rgb,vec3(.42,.39,.19));
  vec3 silver=vec3(.78,.86,1.)*(.46+.55*luma+.17*grain2);
  float flake=smoothstep(.43,.92,random+.12*branch);
  float cast=ribbon*(.14+.85*flake);
  vec3 colored=armor.rgb;
  colored=mix(colored,silver,cast);
  colored*=1.-.31*exp(-abs(a-.021)*102.);
  colored+=vec3(.63,.48,.29)*exp(-abs(a-.034)*146.);
  colored+=vec3(.22,.17,.12)*exp(-abs(a-.066)*87.)*smoothstep(.05,.69,luma);
  result=mix(c,vec4(colored,armor.a),coverage);
  float ahead=smoothstep(-.055,-.008,a)*(1.-coverage);
  float bead=1.-smoothstep(.19,.49,length(fract(cells)-.5));
  float seed=step(.38,random)*bead*ahead*step(.004,forge)*max(armor.a,c.a);
  vec3 nanite=mix(armor.rgb+vec3(.13,.09,.08),silver,step(.69,grain2));
  result.rgb=mix(result.rgb,nanite,seed);
  if(region==0 && r<17.)result=mix(c,armor,smoothstep(.0,.095,forge));
 }
 COLOR=result;
}
