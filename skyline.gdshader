shader_type spatial;
render_mode cull_disabled;
uniform vec2 travel_km;
void vertex() {
	// Broad changes to each chain's silhouette as the descent progresses.
	float r=length(VERTEX.xz);
	float bearing=atan(VERTEX.x,-VERTEX.z);
	float phase=travel_km.y*.54+travel_km.x*.33;
	float back=smoothstep(2450.,4400.,r);
	float offset=sin(bearing*4.3+phase)*.052+sin(bearing*8.6-phase*.63)*.023;
	VERTEX.y+=r*offset*(1.-back*1.7);
	VERTEX.x-=145.*sin(travel_km.x*1.8)*(1.-back*.6);
}
void fragment(){
	ALBEDO=COLOR.rgb;
}
