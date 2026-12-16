shader_type spatial;
render_mode unshaded, cull_disabled, depth_draw_never;
varying float opacity;
void vertex(){
 vec3 center = (MODELVIEW_MATRIX * vec4(0.,0.,0.,1.)).xyz;
 float radius = length(MODEL_MATRIX[0].xyz);
 POSITION = PROJECTION_MATRIX * vec4(center + vec3(VERTEX.xy * radius, 0.), 1.);
 opacity = COLOR.a * smoothstep(1.7, 4.5, -center.z);
}
void fragment(){
 ALBEDO=vec3(.86,.92,1.);
 ALPHA=.34*opacity*(1.-smoothstep(.0,.5,length(UV-.5)));
}
