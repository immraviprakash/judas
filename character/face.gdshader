shader_type canvas_item;
render_mode unshaded;
uniform vec2 gaze;
uniform float seal;
uniform float shock;
uniform float attend;
uniform float focus;
uniform float flash;
uniform vec2 brows;
uniform vec2 flow;
uniform float lids;
uniform float alert;
uniform float glow;
uniform float smile;
uniform vec2 wink;
float area(vec2 p,vec2 c,vec2 r){return 1.0-smoothstep(0.45,1.,length((p-c)/r));}
float ink(float d){return 1.-smoothstep(-.68,.68,d);}
vec3 eye(vec3 src,vec2 p,float close,float side){
 // Local coordinates run from temple to nose. Separate moving irises under two lids.
 float x=side<0. ? p.x-222. : 427.-p.x;
 float y=p.y+(side<0.?0.:7.);
 float t=clamp(x/70.,0.,1.);
 float arc=pow(max(.0001,sin(t*3.14159)),.55);
 float line=384.+(side<0.?6.:10.)*t-4.6*arc;
 float base=416.-(side<0.?3.:0.)*t;
 float floorline=min(base, line+43.*pow(arc,.91));
 float shut=396.+t*3.+9.*arc;
 float upper=mix(line-(alert*3.+attend*6.+shock*13.-focus*7.)*arc,shut,close);
 float lower=mix(floorline+(shock*3.+attend*2.5)*arc,shut,close);
 float top=line-12.-2.*arc;
 float margin=mix(5.,0.,smoothstep(.0,.3,t));
 float patch=.53*(1.-smoothstep(-1.,3.,max(max(-x-margin,x-70.),max(top-y,y-floorline))));
 // Tapered contour avoids touching the fringe.
 if(side<0.)patch*=ink(73.-(70.-x)-.99*(y-319.));
 vec3 lid=mix(vec3(.48,.23,.15),vec3(.91,.57,.40),clamp((y-369.)/43.,0.,1.));
 lid*=1.-.23*(1.-t)*(1.-t);
 lid*=1.-.16*exp(-abs(y-upper+3.)*.26);
 vec3 c=mix(src,lid,patch);
 float white=ink(max(max(-x,x-69.),max(upper-y,y-lower)))*(1.-smoothstep(.91,1.,close));
 vec3 sclera=mix(vec3(.61,.49,.50),vec3(1.,.948,.91),smoothstep(0.,17.,y-upper));
 vec2 v=(p-vec2(side<0.?265.:388.,side<0.?394.:387.)-gaze*vec2(10.,6.))/vec2(22.7,23.8);
 float rr=length(v)*(1.+.47*shock-.04*attend);
 vec3 col=mix(vec3(.055,.104,.15),vec3(.23,.78,.74),smoothstep(-.48,.8,v.y));
 col+=vec3(.23,.21,.12)*exp(-6.*length((v-vec2(.0,.72))*vec2(.55,1.)));
 col=mix(col,vec3(.04,.10,.15),smoothstep(.80,1.,rr));
 col=mix(col,vec3(.033,.060,.10),1.-smoothstep(.32,.39,length(v*vec2(1.23,.81))));
 col*=mix(.58,1.,smoothstep(0.,10.,y-upper));
 col=mix(col,vec3(1.,.98,.94),1.-smoothstep(.144,.20,length(v-vec2(-.53,-.26))));
 col+=.72*(1.-smoothstep(.055,.11,length(v-vec2(.5,-.26))));
 col+=vec3(.27,.27,.18)*(1.-smoothstep(.045,.1,length(v-vec2(-.33,.61))));
 sclera=mix(sclera,col,1.-smoothstep(.935,1.,rr));
 c=mix(c,sclera,white);
 float lower_ink=(1.-smoothstep(.0,1.6,abs(y-lower)))*(1.-close)*smoothstep(.06,.28,arc);
 c=mix(c,vec3(.29,.12,.1),.74*lower_ink);
 float lash=mix(12.,5.,close)*(.35+.65*sqrt(max(.0,1.-t*t)));
 float yy=upper-(x<0.?x*x*.13:0.);
 float band=ink(max(max(yy-lash-y,y-yy-1.),max(-x-6.,x-70.5)));
 c=mix(c,vec3(.074,.032,.056),band);
 float accent=ink(max(abs(y-(upper-lash-4.))-.48,max(9.-x,x-61.)));
 c=mix(c,vec3(.26,.095,.059),accent*.26);
 return c;
}
void fragment(){
 vec2 p=UV*vec2(640.,500.);
 vec2 q=p;
 // Flexible crown, outer locks, and mint tips. Head pose is a separate bone.
 float f=1.-smoothstep(60.,186.,p.y);
 q+=f*vec2(flow.x*1.7,flow.y)*smoothstep(285.,370.,p.x);
 q+=flow*.64*area(p,vec2(158.,331.),vec2(76.,65.));
 q-=flow*.48*area(p,vec2(546.,308.),vec2(86.,110.));
 q.y+=brows.x*area(p,vec2(250.,351.),vec2(32.,21.));
 q.y+=brows.y*area(p,vec2(373.,351.),vec2(39.,23.));
 float close_cap=smoothstep(.01,.49,seal);
 q.y-=close_cap*1.51*max(0.,281.-p.y);
 q.x+=close_cap*.68*sign(p.x-325.)*max(0.,abs(p.x-325.)-117.);
 vec4 tex=texture(TEXTURE,q/vec2(640.,500.));
 if(q.y<0.||q.x<0.||q.x>639.)tex.a=0.;
 if(p.y>353.&&p.y<423.){
  if(p.x>211.&&p.x<297.)tex.rgb=eye(tex.rgb,p,max(lids,wink.x),-1.);
  if(p.x>353.&&p.x<439.)tex.rgb=eye(tex.rgb,p,max(lids,wink.y),1.);
 }
 if(p.x>284.&&p.x<368.&&p.y>429.&&p.y<463.){
  float clean=(1.-smoothstep(35.,41.,abs(p.x-326.)))*(1.-smoothstep(8.,14.,abs(p.y-445.)));
  vec3 a=textureLod(TEXTURE,vec2(p.x,432.)/vec2(640.,500.),0.).rgb;
  vec3 b=textureLod(TEXTURE,vec2(p.x,458.)/vec2(640.,500.),0.).rgb;
  tex.rgb=mix(tex.rgb,mix(a,b,clamp((p.y-432.)/26.,0.,1.)),clean);
 }
 tex.rgb+=vec3(.09,.012,.005)*smile*(area(p,vec2(260.,432.),vec2(24.,10.))+area(p,vec2(390.,424.),vec2(21.,10.)));
 float ring=1.-smoothstep(2.,6.,abs(length((p-vec2(501.,408.))*vec2(2.2,1.))-34.));
 tex.rgb+=vec3(.17,.31,.25)*glow*ring;
 float r=length((p-vec2(325.,348.))*vec2(.93,1.));
 float cap=mix(398.,142.,smoothstep(.12,.54,seal));
 tex.a*=1.-smoothstep(cap-3.,cap+3.,r);
 tex.a*=1.-smoothstep(.93,.975,seal);
 tex.rgb+=vec3(.055,.24,.28)*flash*area(p,vec2(325.,526.),vec2(122.,96.));
 COLOR=tex;
}
