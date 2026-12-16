shader_type spatial;
render_mode cull_disabled;
varying vec3 p;
varying float steepness;
float hash(vec2 v){return fract(sin(dot(mod(v,512.),vec2(41.53,79.7)))*4182.21);}
float noise(vec2 v){
 vec2 a=floor(v),b=fract(v);
 b=b*b*(3.-2.*b);
 return mix(mix(hash(a),hash(a+vec2(1,0)),b.x),mix(hash(a+vec2(0,1)),hash(a+1.),b.x),b.y);
}
uniform float course;
uniform float goal;
uniform float goal_x;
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
float height_at(float a,float s){
	// Broad meandering snow valleys, with asymmetric windswept sides.
	float region=field(a/330.+3.7,s/660.+course*4.1);
	float local=field(a/165.+course*2.,s/290.+.31);
	float phase=course*2.15+region*1.6;
	float sweep=37.*sin(s*.0047+phase)+13.*sin(s*.01-course+local);
	float crosshill=a+sweep+24.*local;
	float side=.5-.5*cos(.021*crosshill);
	float ridge=side*side*(40.+16.*sin(.005*s+.005*a+phase)+12.*local);
	// A second set of shorter diagonal spurs divides the valley into lines.
	float finger=.5+.5*cos(.045*a+.009*s+phase+1.9*local);
	float saddle=.5+.5*sin(.011*s-.013*a+1.6*region+course);
	float spur=finger*finger*(3.+13.*saddle*saddle);
	float bowl=4.*sin(.011*s+.009*a+phase)+1.9*sin(.018*s-.016*a+local);
	float cut=.5+.5*cos(.073*a-.011*s+1.6*sin(s*.012+course)+2.4*local);
	float flank=.5+.5*sin(.017*s+.019*a+phase);
	float knife=cut*cut*cut*(2.+14.*flank*flank);
	float shape=ridge+knife+spur+bowl+7.*region+3.*local;
	// Snow shelves with lips of different depths and an extended landing slope.
	float edge=s+24.*sin(.018*a+.008*s+phase)+31.*sin(.005*s+course)+22.*local;
	float span=174.-course*9.;
	float tier=floor(edge/span);
	float dist=edge-span*(tier+.5);
	float width=13.+2.4*sin(.021*a+.011*s+phase);
	float drop=3.6*tier+1.8*(1.+tanh(dist/width));
	float lip=(.62+.52*sin(.033*a+.013*s+local))*exp(-dist*dist/470.);
	float fade=smoothstep(0.,230.,s);
	float runout=freeride ? 1. : 1.-smoothstep(goal-360.,goal-40.,s);
	float base=-(.293+.021*course)*s-3.6*s/span;
	return base+runout*(fade*shape+lip-drop+3.6*s/span)+.09*sin(.044*s+.043*a);
}
void vertex(){
 vec2 center=2.*floor(INV_VIEW_MATRIX[3].xz*.5);
 VERTEX.xz+=center;
 float x=VERTEX.x, d=-VERTEX.z;
 VERTEX.y=height_at(x,d);
 NORMAL=normalize(vec3(height_at(x-.5,d)-height_at(x+.5,d),1.,height_at(x,d+.5)-height_at(x,d-.5)));
 // Use the unperturbed surface so the tint stays fixed as the camera turns.
 steepness=1.-smoothstep(.85,.985,NORMAL.y);
 p=VERTEX;
}
void fragment(){
 vec2 uv=p.xz;
 // Fade small features when a pixel covers several grains of snow.
 vec2 footprint=fwidth(uv);
 float detail=1.-smoothstep(.05,.32,max(footprint.x,footprint.y*.35));
 float fine=(noise(uv*vec2(4.,1.4))-.5)*detail;
 float drift=noise(uv*.055)-.5;
 float wind=(noise(vec2(uv.x*.62+uv.y*.17+drift,uv.y*.09))-.5)
            *(1.-smoothstep(.35,2.,max(footprint.x,footprint.y*.3)));
 float finish=(freeride || abs(uv.x-goal_x)>18.) ? 0. : 1.-smoothstep(.85,1.15,abs(uv.y+goal));
 ALBEDO=mix(vec3(.67,.76,.88),vec3(.46,.59,.79),steepness);
 ALBEDO+=vec3(.14*drift+.11*wind+.08*fine);
 vec2 local=uv-contact_patch.xy;
 float cs=cos(contact_patch.z),sn=sin(contact_patch.z);
 vec2 footprint_car=abs(vec2(cs*local.x+sn*local.y,cs*local.y-sn*local.x));
 float shade=1.-smoothstep(.0,.85,length(max(footprint_car-vec2(.65,1.52),vec2(0.))));
 ALBEDO*=1.-.72*shade*contact_patch.w;
 ALBEDO=mix(ALBEDO,vec3(.98,.21,.045),finish);
 ROUGHNESS=.78-.16*steepness+.08*wind;
 vec3 ripple=vec3(.055*fine+.035*wind,0.,.025*wind);
 NORMAL=normalize(NORMAL+mat3(VIEW_MATRIX)*ripple);
}
