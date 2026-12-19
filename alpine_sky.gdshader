shader_type sky;
uniform sampler2D panorama : filter_linear, repeat_enable;
uniform vec3 horizon : source_color;
uniform vec3 zenith : source_color;
uniform vec3 tint : source_color;

uniform int night = 0;

float stars(vec2 uv) {
	vec2 cell=uv*vec2(1420.,710.);
	vec2 p=fract(cell)-.5;
	vec3 q=fract(floor(cell).xyx*vec3(.1031,.103,.0973));
	q+=dot(q,q.yzx+33.33);
	float b=fract((q.x+q.y)*q.z);
	return smoothstep(.994,1.,b)*(1.-smoothstep(.0,.25,length(p)));
}

void sky() {
	if (AT_CUBEMAP_PASS) {
		COLOR=texture(panorama,SKY_COORDS).rgb*.58*tint;
	} else {
		// Below the skyline the haze picks up the colour of the snow.
		float y=EYEDIR.y;
		vec2 uv=vec2(SKY_COORDS.x,clamp(.265-y*.37,.005,.39));
		vec3 cloud=texture(panorama,uv).rgb*.53;
		float bank=smoothstep(.32,.76,dot(cloud,vec3(.21,.72,.07)));
		vec3 gradient=mix(horizon,zenith,smoothstep(-.32,.145,y));
		COLOR=mix(gradient,tint*(.55+.33*cloud),bank*.54*smoothstep(-.24,.035,y));
		if (night!=0) {
			float a=atan(EYEDIR.x,-EYEDIR.z);
			COLOR+=vec3(.7,.82,1.)*stars(SKY_COORDS)*smoothstep(-.18,.16,y);
			if (night==1) {
				float base=y+.055+.041*sin(a*5.)+.014*sin(a*13.+.8);
				float curtain=smoothstep(-.03,.024,base)*exp(-9.*max(base,0.));
				float beams=.75+.17*sin(a*41.+base)+.08*sin(a*113.-base*6.);
				COLOR+=mix(vec3(.016,.225,.124),vec3(.16,.06,.22),smoothstep(.04,.19,base))*curtain*beams;
			} else {
				float rad=length(EYEDIR-normalize(vec3(.38,.014,-1.)));
				COLOR+=vec3(.65,.84,1.)*(.14*exp(-15.*rad)+2.*(1.-smoothstep(.019,.021,rad)));
			}
		}
	}
}
