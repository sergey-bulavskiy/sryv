shader_type spatial;
render_mode cull_disabled;
uniform vec2 travel_km;
uniform float line_height;
uniform float descent;
uniform float offset;
varying vec3 ridge;
varying float dust;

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

// Ridged noise leaves sharp divides between smoother erosion gullies.
float crag(vec2 p) {
	return 1.-abs(2.*strata(p)-1.);
}
void vertex() {
	float layer=float(INSTANCE_ID);
	float u=UV.x*2.-1.;
	float azimuth=2.26*u*(.66+.34*u*u);
	float t=UV.y;
	float bearing=azimuth+.025*travel_km.x+.018*travel_km.y*(1.-layer*1.6);
	float k=bearing+offset+layer*7.;
	float radius=mix(2650.,5450.,layer)*(.55+.45*t);
	// A low saddle downhill with mountain groups framing either side.
	float mass=strata(vec2(k*3.1,2.4));
	float center=bearing-.27*sin(offset+travel_km.y*.17);
	float saddle=exp(-6.*center*center);
	float high=mix(-.74,-.40,layer)*descent+line_height*.77;
	high+=(mass-.5)*.22+.087*abs(bearing)-(.125-line_height*.5)*saddle;
	vec2 rock=vec2(4.4*k,2.4*t);
	rock.x+=strata(rock*.86)*.53+(t-.5)*sin(k*4.)*.83;
	float spine=.51*crag(rock)+.27*crag(rock*2.35)+.15*crag(rock*5.7)+.07*crag(rock*13.4);
	float spur=strata(vec2(k*19.+.13*t,t*2.1));
	float slope=mix(-descent-.16,high,t)+(spine-.6)*.122+(spur-.5)*.063;
	radius*=1.-.09*(spine-.6)-.12*(mass-.5);
	VERTEX=vec3(sin(azimuth),slope,-cos(azimuth))*radius;
	ridge=VERTEX;
	dust=spine*.4+t*.6;
}
void fragment(){
	vec3 face=normalize(cross(dFdx(VERTEX),dFdy(VERTEX)));
	NORMAL=dot(face,VIEW)<0. ? -face : face;
	float up=abs((mat3(INV_VIEW_MATRIX)*NORMAL).y);
	vec2 p=vec2(ridge.x+.46*ridge.z,ridge.y+.17*ridge.x);
	float veins=strata(p*vec2(.029,.008))*.47+strata(p*.067)*.32+strata(p*.186)*.21;
	float snow=smoothstep(.48,.82,up+.63*(veins-.5)+.28*(dust-.45));
	vec3 stone=mix(vec3(.025,.037,.058),vec3(.18,.22,.29),veins);
	ALBEDO=mix(stone,vec3(.50,.62,.75)*(.63+.65*veins),snow);
	ROUGHNESS=.89;
}
