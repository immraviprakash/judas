uniform float forge=0.;
uniform vec2 origin;
uniform vec2 extent;
float metal_at(vec2 p){
 vec2 d=abs(p-vec2(325.,557.));
 float torso=length(d*vec2(1.,.94))*.0034;
 float side=.28+.33*clamp((d.y+max(0.,d.x-115.)*.46)/189.,0.,1.);
 float limb=smoothstep(87.,130.,d.x)*(1.-smoothstep(132.,207.,p.y-557.));
 float foot=.57+.39*clamp((p.y-698.)/163.,0.,1.);
 float t=mix(mix(torso,side,limb),foot,smoothstep(670.,713.,p.y));
 float seams=sin(p.x*.25+p.y*.37)+cos(p.y*.115-p.x*.29)+sin(p.x*.79);
 return clamp(t+.006*seams,.018,.972);
}
float hood(vec2 p){return 1.-smoothstep(-.022,.012,forge-metal_at(p)-.023);}
