shader_type spatial;
render_mode unshaded, cull_disabled, depth_draw_never;

// UV.x crosses the track, UV.y follows the rear axle down the slope.
uniform float last_d;
void fragment() {
	float edge=abs(UV.x*2.-1.);
	float wear=fract(sin(floor(UV.y*10.)*.824)*127.5);
	float grooved=sin((UV.y-edge*.07)*34.)*(1.-smoothstep(.032,.16,fwidth(UV.y)));
	float shoulder=smoothstep(.57,.74,edge);
	float feather=1.-smoothstep(.80,1.,edge);
	float fade=1.-smoothstep(8.,16.,last_d-UV.y);
	ALBEDO=mix(vec3(.09,.145,.22),vec3(.59,.68,.78),shoulder);
	ALPHA=(.16+.075*wear+.028*grooved)*feather*fade;
}
