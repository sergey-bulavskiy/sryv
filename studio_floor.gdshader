shader_type spatial;
render_mode unshaded;
uniform vec2 axle;
varying vec2 point;
void vertex() {
	point = VERTEX.xz;
}
void fragment() {
	vec2 p = abs(point);
	vec2 q = max(p-axle*.87,vec2(0.));
	vec2 tire = (p-axle)*vec2(5.,4.);
	float shade = .91*exp(-dot(q,q)*3.2);
	float depth = smoothstep(2.,13.,length(p));
	vec3 floor_color = mix(vec3(.12,.139,.17),vec3(.34,.41,.53),depth);
	ALBEDO = floor_color*(1.-shade)*(1.-.98*exp(-dot(tire,tire)));
}
