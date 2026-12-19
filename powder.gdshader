shader_type spatial;
render_mode unshaded, cull_disabled, depth_draw_never;
varying float opacity;
void vertex(){
 vec3 center = (MODELVIEW_MATRIX * vec4(0.,0.,0.,1.)).xyz;
 float radius = length(MODEL_MATRIX[0].xyz);
 POSITION = PROJECTION_MATRIX * vec4(center + vec3(VERTEX.xy * radius, 0.), 1.);
 opacity = COLOR.a * smoothstep(1.25, 3.8, -center.z);
}
void fragment(){
 ALBEDO=vec3(.86,.92,1.);
 vec2 p=UV-.5;
 float cloud=length(p)+.022*sin(p.x*19.+p.y*37.)+.019*cos(p.y*18.-p.x*41.);
 ALPHA=.51*opacity*(1.-smoothstep(.0,.5,cloud));
}
