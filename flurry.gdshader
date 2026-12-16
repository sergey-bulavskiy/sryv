shader_type spatial;
render_mode unshaded, cull_disabled, depth_draw_never;
uniform float density = 1.;
uniform float speed = 0.;
varying float strength;
void vertex(){
 vec3 cam=INV_VIEW_MATRIX[3].xyz;
 vec3 seed=VERTEX;
 vec3 wind=vec3(.85,-1.7,.35)*TIME;
 vec3 span=vec3(35.,15.,42.);
 vec3 rel=mod(seed+wind-cam+span*.5,span)-span*.5;
 vec3 center=mat3(VIEW_MATRIX)*rel;
 float size=.035+.058*COLOR.r;
 vec2 quad=(UV-.5)*size;
 quad+=normalize(center.xy+vec2(.001))*(UV.y-.5)*size*speed*.025;
 POSITION=PROJECTION_MATRIX*vec4(center+vec3(quad,0.),1.);
 strength=density*(.34+COLOR.g*.57)*smoothstep(1.,4.,-center.z)*(1.-smoothstep(12.,20.,-center.z));
}
void fragment(){
 ALBEDO=vec3(.95,.98,1.);
 ALPHA=strength*(1.-smoothstep(.06,.5,length(UV-.5)));
}
