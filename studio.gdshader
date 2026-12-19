shader_type sky;
uniform sampler2D panorama : filter_linear, repeat_enable;

// Broad bounced light and asymmetric diffusion panels, in linear radiance.
float panel(vec2 p, vec2 size, float feather) {
	vec2 f = smoothstep(size, size+feather, abs(p));
	return (1.-f.x)*(1.-f.y);
}

void sky() {
	vec3 d = EYEDIR;
	vec3 horizon = vec3(.195,.215,.245);
	vec3 wall = horizon * exp(-max(d.y,0.)*5.);
	if (AT_CUBEMAP_PASS) {
		vec2 roof = d.xz/max(d.y,.001);
		vec2 side = d.yz/max(abs(d.x),.001);
		vec2 end = d.xy/max(abs(d.z),.001);
		float key = panel(roof-vec2(-.64,-.25),vec2(.44,1.15),.42);
		float rim = panel(roof-vec2(1.48,.05),vec2(.16,1.48),.17);
		float kicker = panel(end-vec2(.27,.46),vec2(1.15,.22),.27);
		float sweep = panel(side-vec2(.20+.095*side.y,-.32),vec2(.11,1.05),.13);
		wall = mix(vec3(.016,.018,.024),vec3(.27,.31,.39),smoothstep(.18,.86,d.y));
		wall += vec3(.16,.18,.205)*smoothstep(.04,.55,-d.y);
		wall += vec3(.92,1.,1.12)*key*(1.55+roof.x);
		wall += vec3(1.5,1.7,2.)*rim;
		wall += vec3(1.,.96,.89)*kicker*(d.z<0.?1.1:1.55);
		wall += vec3(.65,.72,.82)*sweep;
		wall += vec3(.46,.51,.6)*panel(side-vec2(.05,1.14),vec2(.65,.27),.15);
		vec3 daylight = min(texture(panorama,SKY_COORDS).rgb,vec3(3.));
		wall = wall*.60 + daylight*.45;
	}
	COLOR = wall;
#if CURRENT_RENDERER == RENDERER_COMPATIBILITY
	COLOR = pow(max(COLOR,vec3(0.)),vec3(.4545));
#endif
}
