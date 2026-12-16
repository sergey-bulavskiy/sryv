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
uniform bool freeride;
float height_at(float a,float s){
 if(freeride){
	float phase=.016*a+.0018*s+course+.72*sin(.004*s);
	float bank=pow(.5+.5*cos(phase),3.)*(31.+9.*cos(.006*s+course));
	float rolloff=7.*sin(.009*s+.006*a+course)+2.*sin(.016*s-.011*a);
	float z0=s+110.+45.*sin(.009*a+course);
	float step0=floor(z0/490.);
	float edge=z0-490.*step0-245.;
	return -(.308+.025*course)*s+bank+rolloff-5.*step0-2.5*(1.+tanh(edge/26.))+.11*sin(.043*s+.037*a);
 }
	float span=384.-course*28.;
	float z=s+46.+27.*sin(.006*a+.6*course);
	float k=floor(z/span);
	float r=z-span*(k+.5);
	float lip=(1.68+.12*course)*(1.+.15*sin(.031*a+.011*s));
	float swell=4.7*sin(.012*s+course+.009*a)+1.6*sin(.019*s-.014*a);
	float bowl=7.*cos(.014*a+.004*s+course)*sin(.007*s);
	float ridge=pow(.5+.5*cos(.015*a-.0025*s+.5*course),4.)*17.*(.5-.5*cos(.007*s));
	return -(.218+.038*course)*s+swell+bowl+ridge-3.5*k-1.75*(1.+tanh(r/19.))+(lip-1.75)*exp(-r*r/1500.)+.12*sin(.044*s+.043*a);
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
 float finish=freeride ? 0. : 1.-smoothstep(.85,1.15,abs(uv.y+goal));
 ALBEDO=mix(vec3(.67,.76,.88),vec3(.46,.59,.79),steepness);
 ALBEDO+=vec3(.14*drift+.11*wind+.08*fine);
 ALBEDO=mix(ALBEDO,vec3(.98,.21,.045),finish);
 ROUGHNESS=.78-.16*steepness+.08*wind;
 vec3 ripple=vec3(.055*fine+.035*wind,0.,.025*wind);
 NORMAL=normalize(NORMAL+mat3(VIEW_MATRIX)*ripple);
}
