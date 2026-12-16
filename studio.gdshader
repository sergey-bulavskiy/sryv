shader_type sky;

void sky() {
	vec3 d = EYEDIR;
	vec3 wall = vec3(.34,.41,.53) * exp(-max(d.y,0.)*5.5);
	if (AT_CUBEMAP_PASS) {
		vec2 roof = abs(d.xz) / max(d.y,.001);
		vec2 side = d.yz / max(abs(d.x),.001);
		float strip = 1.-smoothstep(.10,.18,abs(roof.x-.65));
		float band = 1.-smoothstep(.035,.085,abs(side.x-.24+.08*side.y));
		wall = mix(vec3(.035,.038,.048),vec3(.23,.25,.3),smoothstep(.06,.68,d.y));
		wall += vec3(4.,4.5,5.) * strip * (1.-smoothstep(1.,1.4,roof.y));
		wall += vec3(2.2,2.3,2.6) * band * (1.-smoothstep(1.,1.6,abs(side.y)));
		wall += vec3(2.,1.85,1.7) * smoothstep(.72,.99,-d.z);
	}
	COLOR = wall;
}
