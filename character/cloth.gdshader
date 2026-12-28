shader_type canvas_item;
render_mode unshaded;
#include "res://assembly.gdshaderinc"
uniform float flash;
uniform float tug;
uniform float glow;
void fragment(){
 vec2 p=UV*vec2(320.,300.);
 float pull=smoothstep(65.,205.,p.y)*(1.-smoothstep(210.,238.,p.y));
 float dx=1.-smoothstep(11.,29.,abs(p.x-110.));
 float dy=1.-smoothstep(11.,29.,abs(p.x-210.));
 p.x+=tug*pull*(dx+.84*dy);
 vec4 tex=texture(TEXTURE,p/vec2(320.,300.));
 tex.rgb+=vec3(.15,.24,.21)*glow*(1.-smoothstep(1.,8.,abs(length(p-vec2(160.,107.))-17.)));
 tex.a*=hood(p+vec2(165.,450.));
 tex.rgb+=vec3(.12,.64,.73)*flash*(1.-smoothstep(0.,92.,length(p-vec2(160.,107.))));
 COLOR=tex;
}
