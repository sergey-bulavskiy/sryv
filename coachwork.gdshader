shader_type spatial;
render_mode cull_disabled, specular_schlick_ggx;
uniform vec3 lacquer : source_color;
uniform bool window = false;
uniform bool suv;
uniform float tail;
varying vec3 body;

void vertex() {
	body = VERTEX;
}

void fragment() {
	vec3 n = normalize(NORMAL);
	vec3 r = mat3(INV_VIEW_MATRIX) * reflect(-VIEW, n);
	float fresnel = pow(1.0 - clamp(dot(VIEW,n),0.,1.), 4.);
	// Soft mountain skyline in the clear coat. The reflection stays in
	// world space as the camera moves around the vehicle.
	float ridge = .145 + .074*sin(14.*r.x+9.*r.z) + .025*sin(33.*r.z-28.*r.x);
	vec3 env = mix(vec3(.29,.34,.43), vec3(.034,.051,.081), smoothstep(-.36,-.04,r.y));
	vec3 sky = mix(vec3(.92,.9,.85),vec3(.08,.2,.39),smoothstep(.1,.79,r.y));
	env = mix(env,sky,smoothstep(ridge-.047,ridge+.047,r.y));
	float ao = smoothstep(-.34,.32,body.y);
	ALBEDO = lacquer * mix(.25,.78,ao);
	ROUGHNESS = window ? .21 : .28;
	METALLIC = window ? .45 : .31;
	SPECULAR = .32;
	EMISSION = env * ((window ? .44 : .173) + .58*fresnel) * (.44+.56*ao);
	// Filter narrow panel gaps at distance to avoid sparkling in motion.
	float x = abs(body.x);
	float y = body.y;
	float z = body.z;
	if (!window && x>.91 && y>-.38 && y<.39 && abs(z)<1.17) {
		float seam = abs(z - (suv ? .205 : .515) - .084*y);
		seam = min(seam,abs(z+.77-.14*y));
		if (suv) seam = min(seam,abs(z-1.11-.88*min(0.,y-.22)));
		float aa = max(.004,fwidth(z)*.64);
		float gap = 1.-smoothstep(.0,aa+.006,seam);
		float shade = 1.-gap*.84*min(1.,.017/aa);
		ALBEDO *= shade;
		EMISSION *= shade;
	}
	if (!window && z>tail-.17) {
		float line = abs(y+.041-.102*x*x);
		float hatch = abs(x-.592-.135*y);
		if (suv && y>-.123) line = min(hatch,abs(y+.113));
		float gap = 1.-smoothstep(.001,.012,line);
		ALBEDO *= 1.-.78*gap;
		EMISSION *= 1.-.75*gap;
	}
	if (window && z>.55 && y>.31) {
		float wire = smoothstep(.91,1.,cos(y*169.));
		EMISSION += vec3(.022,.016,.012)*wire;
	}
}
