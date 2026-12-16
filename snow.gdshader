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
	float region=freeride ? field(a/360.+3.7,s/875.-.2) : 0.;
	float local=freeride ? field(a/143.+.56,s/425.+.31) : 0.;
	float shift=region*1.35+local*.45;
	// A split ridge, a winding trough and alternating diagonal banks.
	float bend=sin(.009*s+.7*sin(.004*s)+course+shift);
	float ribs=.5+.5*cos(.052*a-.85*bend);
	if(course==1. || (course==0. && !freeride)){
		ribs=.5-.5*cos(.046*a-1.6*bend);
	}else if(course==2.){
		ribs=.5+.5*cos(.041*a+.006*s+.75*bend);
	}
	float reach=.5+.5*sin(.013*s+.008*a+course+1.1*bend+shift);
	float ribs_height=ribs*ribs*(5.+8.*reach);
	float relief=ribs_height*smoothstep(0.,120.,s)*(1.-(freeride ? .78 : .9)*smoothstep(640.,1370.,s));
	// Diagonal breakover with an easier shoulder to one side.
	if(!freeride){
		relief*=.44*(1.-smoothstep(45.,155.,abs(a)));
	}
	float curl=field(a/65.+course*5.,s/186.+13.);
	float spine=.5+.5*cos(.085*a+.007*s+1.35*curl+shift);
	float ramp=.5+.5*sin(.019*s-.022*a+2.2*curl+course);
	relief+=smoothstep(190.,430.,s)*(freeride ? .68 : .26*(1.-.7*smoothstep(220.,470.,abs(a))))*(spine*spine*(1.9+3.6*ramp)+1.55*curl-1.6*ramp);
	float ledge=s-410.-58.*course+32.*sin(.024*a+course)+65.*region;
	relief-=(freeride ? 4. : 3.4-2.9*smoothstep(45.,155.,abs(a)))*tanh(ledge/(20.+3.*sin(.035*a+course)));
	float wide=freeride ? .45*a+110.*tanh(.005*a) : a;
	float crest=.027*wide+1.1*sin(.005*s+course);
	float shoulder=.5-.5*cos(crest);
	float summit=.5+.5*sin(.008*s+.009*a+course+.71*sin(.003*s));
	float spur=smoothstep(45.,115.,abs(a))*pow(shoulder,3.)*summit*summit*26.;
 if(freeride){
	float outer=smoothstep(220.,650.,abs(a));
	float phase=.0125*wide+.0018*s+course+.76*sin(.003*s)*(1.-.85*outer)+region*.37;
	float bank=pow(.5+.5*cos(phase),3.)*(42.+10.*cos(.0055*s+course)-19.*outer);
	float rolloff=9.5*sin(.008*s+.006*a+course)+2.2*sin(.016*s-.011*a);
	float z0=s+110.+56.*sin(.009*wide+course)+105.*sin(.0024*s+course)+48.*sin(.0037*s-.004*a)+55.*region;
	float step0=floor(z0/490.);
	float edge=z0-490.*step0-245.;
	float edge_width=40.+6.*cos(.0024*s+course)+5.*cos(.0037*s-.004*a)+5.*sin(.004*a+.005*s);
	return relief+15.*region+8.*local-(.308+.025*course)*s+bank+rolloff+spur*(1.-.72*outer)-5.*step0-2.5*(1.+tanh(edge/edge_width))+.11*sin(.043*s+.037*a);
 }
	float span=384.-course*28.;
	float z=s+46.+35.*sin(.006*a+.6*course)+62.*sin(.0035*s)+31.*sin(.005*s+.004*a);
	float k=floor(z/span);
	float r=z-span*(k+.5);
	float lip=(1.68+.12*course)*(1.+.15*sin(.031*a+.011*s));
	float swell=5.4*sin(.011*s+course+.008*a)+1.45*sin(.019*s-.014*a);
	float bowl=9.*cos(.012*a+.003*s+course)*sin(.007*s);
	float ridge=pow(.5+.5*cos(.011*a-.0025*s+.5*course),2.)*25.*(.57-.43*cos(.006*s));
	float lip_width=18.+4.*cos(.0035*s)+3.*cos(.005*s+.004*a)+3.*sin(.007*s);
	return relief-(.228+.033*course)*s+swell+bowl+ridge+.58*spur*(1.-smoothstep(165.,315.,abs(a)))-3.5*k-1.75*(1.+tanh(r/lip_width))+(lip-1.75)*exp(-r*r/1500.)+.12*sin(.044*s+.043*a);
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
