shader_type spatial;
render_mode cull_disabled;
uniform vec2 travel_km;
varying vec3 ridge;
varying float slope;
float grain(vec2 p) {
	vec3 a=fract(vec3(p.xyx)*vec3(.1031,.103,.0973));
	a+=dot(a,a.yzx+33.33);
	return fract((a.x+a.y)*a.z);
}
float strata(vec2 p) {
	vec2 i=floor(p),f=fract(p);
	f=f*f*(3.-2.*f);
	return mix(mix(grain(i),grain(i+vec2(1.,0.)),f.x),
		mix(grain(i+vec2(0.,1.)),grain(i+vec2(1.)),f.x),f.y);
}
void vertex() {
	// Broad changes to each chain's silhouette as the descent progresses.
	float r=length(VERTEX.xz);
	float bearing=atan(VERTEX.x,-VERTEX.z);
	float phase=travel_km.y*.54+travel_km.x*.33;
	float back=smoothstep(2450.,4400.,r);
	float offset=sin(bearing*4.3+phase)*.052+sin(bearing*8.6-phase*.63)*.023;
	VERTEX.y+=r*offset*(1.-back*1.7);
	VERTEX.x-=145.*sin(travel_km.x*1.8)*(1.-back*.6);
	ridge=VERTEX;
	slope=abs(NORMAL.y);
}
void fragment(){
	vec2 p=vec2(ridge.x+.46*ridge.z,ridge.y+.17*ridge.x);
	float veins=strata(p*vec2(.029,.008))*.57+strata(p*.067)*.29+strata(p*.136)*.14;
	float snow=smoothstep(.35,.68,slope+.5*(veins-.52));
	vec3 stone=mix(vec3(.032,.045,.072),vec3(.17,.18,.2),veins);
	ALBEDO=mix(stone,vec3(.58,.68,.83)*(.59+.49*veins),snow);
	ROUGHNESS=.88;
}
