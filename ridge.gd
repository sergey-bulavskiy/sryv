extends Node3D
var a
var rng=RandomNumberGenerator.new()
var st
func vertex(p,c):
	st.set_color(c)
	st.add_vertex(p)
var skyline:MeshInstance3D
func finish():
	st.generate_normals()
	var obj=MeshInstance3D.new()
	obj.mesh=st.commit()
	var mat=StandardMaterial3D.new()
	mat.vertex_color_use_as_albedo=true
	mat.cull_mode=BaseMaterial3D.CULL_DISABLED
	obj.material_override=mat
	skyline=obj
	obj.cast_shadow=GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	add_child(obj)
func build(sim):
	a=sim
	rng.seed=1234+a.course
	var sky=Sky.new()
	var sk=ProceduralSkyMaterial.new()
	sk.sky_top_color=Color(["493999","12649b","0a1238"][a.course])
	sk.sky_horizon_color=Color(["ffb892","ffe6d4","de89ae"][a.course])
	sk.ground_horizon_color=sk.sky_horizon_color
	sk.ground_bottom_color=Color("858fba")
	sk.sky_curve=.3
	sk.sun_angle_max=9.
	sky.sky_material=sk
	var env=Environment.new()
	env.background_mode=Environment.BG_SKY
	env.sky=sky
	env.ambient_light_source=Environment.AMBIENT_SOURCE_COLOR
	env.ambient_light_color=Color(["acb9ed","b3d6ff","7583c3"][a.course])
	env.ambient_light_energy=.46
	env.fog_enabled=true
	env.fog_light_color=sk.sky_horizon_color
	env.fog_density=.00155
	env.fog_sky_affect=.1
	env.fog_light_energy=.67
	env.tonemap_mode=Environment.TONE_MAPPER_LINEAR
	var world=WorldEnvironment.new()
	world.environment=env
	add_child(world)
	var sun=DirectionalLight3D.new()
	# Keep side lighting across the banks while reaching into downhill dips.
	sun.rotation_degrees=Vector3(-25,-68,0)
	sun.light_color=Color(["ffd2ac","fff0e2","ffb4cc"][a.course])
	sun.light_energy=1.05
	sun.shadow_enabled=true
	sun.directional_shadow_max_distance=88
	sun.directional_shadow_mode=DirectionalLight3D.SHADOW_PARALLEL_2_SPLITS
	add_child(sun)
	var snow=ShaderMaterial.new()
	snow.shader=preload("snow.gdshader")
	snow.set_shader_parameter("course",float(a.course))
	snow.set_shader_parameter("freeride",a.freeride)
	snow.set_shader_parameter("goal",float(a.LENGTH[a.course]))
	# Two-metre grid under the car. Increase spacing smoothly toward the horizon.
	st=SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	for j in range(-28,161):
		var d=2.*j+.072*pow(maxf(j-40.,0.),2.)
		for i in range(-116,117):
			var x=2.*i+signf(i)*.146*pow(maxf(absf(i)-28.,0.),2.)
			st.set_normal(Vector3.UP)
			st.add_vertex(Vector3(x,0,-d))
			if i> -116 and j> -28:
				var k=(j+28)*233+i+116
				for q in [k-234,k-1,k,k-234,k,k-233]:st.add_index(q)
	var obj=MeshInstance3D.new()
	obj.mesh=st.commit()
	obj.material_override=snow
	obj.cast_shadow=GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	obj.ignore_occlusion_culling=true
	RenderingServer.instance_set_ignore_culling(obj.get_instance(),true)
	add_child(obj)
	st=SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	for i in 42:
		var angle=lerpf(-1.72,1.72,i/41.)
		var distance=rng.randf_range(840.,1030.)
		var p=Vector3(sin(angle)*distance,-420.,-cos(angle)*distance)
		var h=rng.randf_range(238.,385.)+absf(angle)*110.
		mountain(p,rng.randf_range(250.,420.),h,rng.randf_range(-80.,80.))
	finish()

func mountain(p,r,h,offset):
	var prev=[]
	var ridges=[]
	for j in 22:ridges.append(rng.randf_range(.68,1.08))
	for i in 12:
		var ring=[]
		var t=i/11.
		for j in 22:
			var theta=TAU*j/22.
			var rr=r*(1.-t)*ridges[j]*rng.randf_range(.91,1.07)
			var pos=p+Vector3(offset*t+cos(theta)*rr,h*(t+sin(PI*t)*rng.randf_range(-.046,.046)),sin(theta)*rr)
			ring.append(pos)
		if i:
			for j in 22:
				var k=(j+1)%22
				var pts=[prev[j],prev[k],ring[j],ring[j],prev[k],ring[k]]
				for n in [0,3]:
					if i==11 and n==3:continue
					var normal=(pts[n+1]-pts[n]).cross(pts[n+2]-pts[n]).normalized()
					var ice=clampf((absf(normal.y)+.41*t-.76)*4.,0.,1.)
					var color=Color("2b3c58").lerp(Color("becde4"),ice)
					for m in 3:vertex(pts[n+m],color)
		prev=ring
