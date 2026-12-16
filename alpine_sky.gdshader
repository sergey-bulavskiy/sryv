shader_type sky;
uniform sampler2D panorama : filter_linear, repeat_enable;
uniform vec3 horizon : source_color;
uniform vec3 tint : source_color;
void sky() {
	// Reflections use the full HDR field. Only clouds should appear above the ridges.
	if (AT_CUBEMAP_PASS) {
		COLOR=texture(panorama,SKY_COORDS).rgb*.58*tint;
	} else {
		float y=EYEDIR.y;
		vec2 uv=vec2(SKY_COORDS.x,clamp(.321-y*.29,.01,.35));
		vec3 clouds=texture(panorama,uv).rgb*.58*tint;
		COLOR=mix(horizon,clouds,smoothstep(-.14,.24,y));
	}
}
