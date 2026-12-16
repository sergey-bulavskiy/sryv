shader_type spatial;
varying vec3 p;

float grain(vec2 v) {
	vec3 a = fract(v.xyx * vec3(.1031, .103, .0973));
	a += dot(a, a.yzx + 33.33);
	return fract((a.x + a.y) * a.z);
}

float noise_at(vec2 v) {
	vec2 i = floor(v), t = smoothstep(vec2(0.), vec2(1.), fract(v));
	return mix(mix(grain(i), grain(i + vec2(1., 0.)), t.x),
		mix(grain(i + vec2(0., 1.)), grain(i + 1.), t.x), t.y);
}

void vertex() {
	p = VERTEX;
}

void fragment() {
	vec3 face = normalize(cross(dFdx(VERTEX), dFdy(VERTEX)));
	face = dot(face, VIEW) < 0. ? -face : face;
	float slope = (mat3(INV_VIEW_MATRIX) * face).y;
	float detail = 1. - smoothstep(.025, .32, length(fwidth(p)));
	float fault = noise_at(p.xz * .38 + p.y * vec2(.09, -.12));
	vec2 bed = vec2(p.x + .64*p.z, p.y + .21*p.x - .14*p.z + .42*fault);
	float strata = noise_at(bed * vec2(.55, 3.2));
	float grit = (noise_at(bed * vec2(8., 21.)) - .5) * detail;
	float vein = .42*fault + .58*strata + .38*grit;
	float crack = smoothstep(.015, .11, abs(fault - .37 + .035*grit));
	vec3 stone = mix(vec3(.026, .035, .051), vec3(.24, .225, .21), vein);
	stone *= mix(.48, 1., crack) * (1. - 1.45*UV.y);
	float drift = 1. - smoothstep(.04, .52, UV.x - .45*fault - .15*grit);
	float cover = smoothstep(.51, .72, slope + .58*(vein - .5));
	vec3 snow = mix(vec3(.39, .49, .66), vec3(.69, .77, .88), cover);
	ALBEDO = mix(stone, snow * (.86 + .24*vein), max(cover, drift));
	ROUGHNESS = .91 - .13*cover;
	NORMAL = normalize(face + mat3(VIEW_MATRIX) * vec3(grit, strata-.5, -grit) * (.22-.15*cover));
}
