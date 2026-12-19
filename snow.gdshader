shader_type spatial;
render_mode cull_disabled;
varying vec3 world_pos;
varying float steepness;
float hash(vec2 v){
	vec3 p=fract(vec3(v.xyx)*vec3(.1031,.103,.0973));
	p+=dot(p,p.yzx+33.33);
	return fract((p.x+p.y)*p.z);
}
float noise(vec2 v){
 vec2 a=floor(v),b=fract(v);
 b=b*b*(3.-2.*b);
 return mix(mix(hash(a),hash(a+vec2(1,0)),b.x),mix(hash(a+vec2(0,1)),hash(a+1.),b.x),b.y);
}
uniform int course;
uniform float descent;
uniform float shelf_span;
uniform float goal;
uniform float gate_x;
uniform bool freeride;
uniform vec4 contact_patch;
uniform int map_id;
float sample_cell(int i,int j){
	uint n=(uint(i)*73856093u ^ uint(j)*19349663u ^ uint(map_id)*83492791u)&2147483647u;
	n=((n^(n>>16u))*73244475u)&2147483647u;
	n=((n^(n>>16u))*73244475u)&2147483647u;
	return float(n&65535u)/32767.5-1.;
}
float field(float px,float pz){
	int i=int(floor(px)),j=int(floor(pz));
	vec2 t=smoothstep(vec2(0.),vec2(1.),fract(vec2(px,pz)));
	return mix(mix(sample_cell(i,j),sample_cell(i+1,j),t.x),
		mix(sample_cell(i,j+1),sample_cell(i+1,j+1),t.x),t.y);
}
#include "res://terrain.gdshaderinc"
uniform vec3 sunlight;
uniform bool high_quality = true;
varying float exposure;
varying float hollow;

// Sample the relief between this patch and the sun. Fade near the horizon
// where the terrain grid is too sparse to resolve narrow shadows.
float obstruction(vec3 at,float reach) {
	vec3 probe=at+sunlight*reach;
	return (height_at(probe.x,-probe.z)-probe.y)/reach;
}
void vertex(){
	vec2 center=floor(INV_VIEW_MATRIX[3].xz);
	VERTEX.xz+=center;
	float x=VERTEX.x, d=-VERTEX.z;
	VERTEX.y=height_at(x,d);
	float left=height_at(x-1.,d),right=height_at(x+1.,d);
	float back=height_at(x,d-1.),ahead=height_at(x,d+1.);
	NORMAL=normalize(vec3(left-right,2.,ahead-back));
	steepness=1.-smoothstep(.72,.975,NORMAL.y);
	hollow=clamp(7.*(left+right+back+ahead-4.*VERTEX.y),-.25,.65);
	exposure=1.;
	float dist=length(VERTEX.xz-center);
	if (high_quality && dist<950.) {
		float mask=max(obstruction(VERTEX,14.),obstruction(VERTEX,43.));
		mask=max(mask,obstruction(VERTEX,106.));
		exposure=1.-smoothstep(-.075,.045,mask)*(1.-smoothstep(530.,930.,dist));
	}
	world_pos=VERTEX;
}
void fragment(){
	vec2 uv=world_pos.xz;
	vec2 footprint=fwidth(uv);
	float span=max(footprint.x,footprint.y*.35);
	float fine=(noise(uv*vec2(4.,1.4))-.5)*(1.-smoothstep(.05,.32,span));
	float drift=noise(uv*.055)-.5;
	vec2 wind_uv=vec2(uv.x*.62+uv.y*.17+drift,uv.y*.09);
	float wind=(noise(wind_uv)-.5)*(1.-smoothstep(.35,2.,span));
	float streak=(noise(wind_uv*vec2(2.1,1.8))-.5)*(1.-smoothstep(.09,.55,span));
	float finish=(freeride || abs(uv.x-gate_x)>18.) ? 0. : 1.-smoothstep(.85,1.15,abs(uv.y+goal));
	ALBEDO=mix(vec3(.58,.68,.79),vec3(.37,.49,.69),steepness);
	ALBEDO+=vec3(.115*drift+.08*wind+.09*fine+.043*streak);
	ALBEDO*=1.-.34*hollow;
	vec2 delta=uv-contact_patch.xy;
	float cs=cos(contact_patch.z),sn=sin(contact_patch.z);
	vec2 footprint_car=abs(vec2(cs*delta.x+sn*delta.y,cs*delta.y-sn*delta.x));
	float shade=1.-smoothstep(.0,.85,length(max(footprint_car-vec2(.65,1.52),vec2(0.))));
	ALBEDO*=1.-.76*shade*contact_patch.w;
	ALBEDO=mix(ALBEDO,vec3(.98,.21,.045),finish);
	ROUGHNESS=.76-.18*steepness+.08*wind;
	vec3 ripple=vec3(.07*fine+.055*wind+.031*streak,0.,.03*wind-.039*fine);
	NORMAL=normalize(NORMAL+mat3(VIEW_MATRIX)*ripple);
}
void light(){
	float diffuse=max(0.,dot(NORMAL,LIGHT));
	DIFFUSE_LIGHT+=ATTENUATION*LIGHT_COLOR*(exposure*diffuse/PI);
}
