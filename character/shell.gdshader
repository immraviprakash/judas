shader_type canvas_item;
render_mode unshaded;
uniform int piece;
uniform float closure;
uniform float lit;
uniform float open_bias;
void fragment(){vec4 c=texture(TEXTURE,UV);
 vec2 q=UV*vec2(508.,420.)-vec2(254.,-80.);
 float r=length((q-vec2(0.,284.))*vec2(.85,1.));
 float st=q.x+.245*(q.y-315.)-45.;
 c.rgb*=1.08-.24*smoothstep(95.,229.,r);
 float sheen=.54*exp(-abs(st)*.029)+.55*exp(-abs(st+38.)*.115);
 c.rgb+=vec3(.18,.16,.12)*sheen*c.r;
 c.rgb+=vec3(.16,.16,.19)*smoothstep(170.,212.,r)*c.r;
 if(piece==6)c.rgb*=.8+.2*smoothstep(127.,195.,q.y);
 // Balance ruby reflections with the shoulder plates and retain cool lenses.
 float ruby=smoothstep(.025,.16,c.r-c.g)*smoothstep(.006,.118,c.b-c.g+.024);
 float champagne=smoothstep(.022,.119,c.g-c.b)*smoothstep(.04,.26,c.r-c.b);
 vec3 enamel=c.rgb*vec3(.97,1.,.83)+vec3(.041,.043,.016)*c.r+vec3(.017,.008,.012);
 c.rgb=mix(c.rgb,enamel,ruby);
 vec3 alloy=c.rgb*vec3(.968,.991,1.08)+vec3(.0,.002,.02);
 c.rgb=mix(c.rgb,alloy,champagne);
 c.rgb-=vec3(.035,.039,.042)*smoothstep(.76,1.,c.r)*(1.-smoothstep(.46,.9,c.b-c.r));
 float x=abs(q.x);
 float y=q.y;
 float t=.0;
 if(piece==0){
  // Inner flexible frame. Grow around the outside without blanking the face.
  float rad=length((q-vec2(0.,341.))*vec2(.97,1.21));
  t=.18+.52*(1.-smoothstep(80.,191.,rad));
  t=max(t,.45*smoothstep(200.,332.,y)*(1.-smoothstep(89.,152.,x)));
  c.rgb*=.55;
 }else if(piece==1 || piece==2){
  t=.025+.28*(1.-clamp((y-203.)/251.,0.,1.))+.028*sin(x*.12);
 }else if(piece==3){
  t=.25+.16*(1.-x/220.)+.00055*abs(y-192.);
 }else if(piece==4){
  t=.135+.10*(1.-x/160.);
 }else if(piece==5){
  t=.276+.17*(1.-x/181.)+.00045*abs(y-423.);
 }else if(piece==6){
  t=.394+.28*clamp((y-153.)/227.,0.,1.)+.082*(1.-x/196.);
 }else if(piece==7){
  t=.67+.083*(1.-x/141.);
 }else{
  t=.74;
  c.rgb*=.2+.8*lit;
  c.a*=lit;
 }
 float fleck=fract(sin(dot(floor(q*.74),vec2(39.15,62.9)))*2617.9);
 float side=sin(x*.09+sin(y*.057)*2.)*.005+cos(y*.12-x*.08)*.005+(fleck-.5)*.014;
 if(piece==0)side*=.16;
 float edge=closure-t-side;
 float seam=exp(-abs(edge)*63.);
 c.a*=smoothstep(-.006,.008,edge);
 c.rgb=mix(c.rgb,vec3(.67,.75,.83)*(.7+c.r*.47),(.14+.77*fleck)*(1.-smoothstep(.0,.024,edge)));
 c.rgb+=vec3(.28,.26,.23)*seam;
 if(piece==7)c.rgb+=lit*vec3(.035,.18,.28)*exp(-abs(y-389.)*.063);
 COLOR=c;}
