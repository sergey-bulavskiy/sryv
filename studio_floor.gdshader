shader_type spatial;
render_mode unshaded;
uniform vec2 axle;
uniform sampler2D reflection : source_color, filter_linear, repeat_disable;
uniform bool polished;
varying vec2 point;

void vertex() {
	point = VERTEX.xz;
}

void fragment() {
	vec2 p = abs(point);
	vec2 q = max(p-axle*vec2(.88,1.12),vec2(0.));
	vec2 tire = (p-axle)*vec2(5.,4.);
	float depth = smoothstep(2.4,17.,length(p));
	float pool = exp(-dot(p,p)*.07);
	vec3 floor_color = mix(vec3(.029,.033,.041)+vec3(.066,.075,.09)*pool,vec3(.195,.215,.245),depth);
	float shadow = (1.-.94*exp(-dot(q,q)*2.65))*(1.-.98*exp(-dot(tire,tire)));
	floor_color *= shadow;
	if (polished) {
		// Rough, brushed floor. Mirror the vertical screen coordinate to restore handedness.
		vec2 uv = vec2(SCREEN_UV.x,1.-SCREEN_UV.y);
		vec2 radius = vec2(.003,.011)*(1.+length(q));
		vec3 reflected = vec3(0.);
		for (int i=0;i<13;i++) {
			float a = float(i)*2.4;
			vec2 offset = vec2(cos(a),sin(a))*sqrt(float(i)/13.)*radius;
			vec4 sample_color = texture(reflection,uv+offset);
			reflected += (sample_color.rgb-floor_color)*sample_color.a;
		}
		floor_color += reflected*(.095/13.)*exp(-.38*dot(q,q));
	}
	float grain = fract(52.982*fract(dot(FRAGCOORD.xy,vec2(.06711,.005837))));
#if CURRENT_RENDERER == RENDERER_COMPATIBILITY
	floor_color = pow(max(floor_color,vec3(0.)),vec3(.4545));
#endif
	ALBEDO = floor_color*(1.+.037*(grain-.5));
}
