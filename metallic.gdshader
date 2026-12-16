shader_type spatial;
render_mode cull_disabled, diffuse_burley, specular_schlick_ggx;

uniform vec3 pigment : source_color;
uniform vec3 edge : source_color;
varying vec3 point;

void vertex() {
	point = VERTEX;
}

void fragment() {
	vec3 n = FRONT_FACING ? NORMAL : -NORMAL;
	float facing = max(dot(n,VIEW),0.);
	// A coarser metallic base under the smooth clear coat. Suppress subpixel
	// flakes at distance, and anchor their pattern to the body in turns.
	vec3 p = point*420.;
	vec3 cell = fract(floor(p)*vec3(.1031,.103,.0973));
	cell += dot(cell,cell.yxz+33.33);
	float grain = fract((cell.x+cell.y)*cell.z)-.5;
	grain *= 1.-smoothstep(.65,3.,length(fwidth(p)));
	vec3 base = mix(pigment,edge,pow(1.-facing,1.08));
	ALBEDO = base*(1.+grain*.18);
	AO = COLOR.r;
	METALLIC = .49;
	ROUGHNESS = .345+grain*.034;
	CLEARCOAT = .72;
	CLEARCOAT_ROUGHNESS = .205;
}
