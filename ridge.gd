extends Node3D
var a
var rng=RandomNumberGenerator.new()
var st
func vertex(p,c):
	st.set_color(c)
	st.add_vertex(p)
var snow:ShaderMaterial
var skyline:MeshInstance3D
var range_material:=ShaderMaterial.new()
var env:=Environment.new()
func finish():
	st.generate_normals()
	var obj=MeshInstance3D.new()
	obj.mesh=st.commit()
	range_material.shader=preload("skyline.gdshader")
	obj.material_override=range_material
	skyline=obj
	obj.cast_shadow=GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	add_child(obj)
func build(sim):
	a=sim
	rng.seed=1234+a.course
	var sky=Sky.new()
	var sk=ShaderMaterial.new()
	sk.shader=preload("alpine_sky.gdshader")
	sk.set_shader_parameter("panorama",preload("res://assets/snowy_field_2k.hdr"))
	sk.set_shader_parameter("horizon",Color(["ffca9e","d6e5f6","ec9384"][a.course]))
	sk.set_shader_parameter("tint",Color(["fff5f0","ffffff","9ba9d5"][a.course]))
	sky.radiance_size=Sky.RADIANCE_SIZE_512
	sky.sky_material=sk
	env.sky_rotation=Vector3(0.,1.24,0.)
	env.background_mode=Environment.BG_SKY
	env.sky=sky
	env.ambient_light_source=Environment.AMBIENT_SOURCE_SKY
	env.ambient_light_color=Color(["a3b8df","cbe0ff","798cc2"][a.course])
	env.ambient_light_sky_contribution=.73
	env.ambient_light_energy=.7
	env.reflected_light_source=Environment.REFLECTION_SOURCE_SKY
	env.fog_enabled=true
	env.fog_light_color=Color(["d3c7c5","c9dcee","a097b8"][a.course])
	env.fog_density=.00029
	env.fog_sky_affect=.1
	env.fog_light_energy=.52
	env.tonemap_mode=Environment.TONE_MAPPER_ACES
	env.ssao_radius=.72
	env.ssao_intensity=2.2
	env.ssao_power=1.6
	var world=WorldEnvironment.new()
	world.environment=env
	add_child(world)
	var sun=DirectionalLight3D.new()
	# Keep side lighting across the banks while reaching into downhill dips.
	sun.rotation_degrees=Vector3(-25,-68,0)
	sun.light_color=Color(["ffdfbb","fff4df","ffafaa"][a.course])
	sun.light_energy=1.35
	sun.light_angular_distance=.55
	sun.shadow_enabled=true
	sun.directional_shadow_max_distance=88
	sun.directional_shadow_mode=DirectionalLight3D.SHADOW_PARALLEL_2_SPLITS
	add_child(sun)
	snow=ShaderMaterial.new()
	snow.shader=preload("snow.gdshader")
	snow.set_shader_parameter("course",float(a.course))
	snow.set_shader_parameter("freeride",a.freeride)
	snow.set_shader_parameter("map_id",a.map_id)
	snow.set_shader_parameter("goal",float(a.LENGTH[a.course]))
	snow.set_shader_parameter("goal_x",a.goal_x())
	if not a.freeride:
		var gate=preload("finish.gd").new()
		add_child(gate)
		gate.build(a)
	# Two-metre grid under the car. Increase spacing smoothly toward the horizon.
	st=SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	const HALF_WIDTH=147
	const STRIDE=2*HALF_WIDTH+1
	for j in range(-28,212):
		var d=2.*j+.072*pow(maxf(j-40.,0.),2.)+.54*pow(maxf(j-130.,0.),2.)
		for i in range(-HALF_WIDTH,HALF_WIDTH+1):
			var x=2.*i+signf(i)*(.146*pow(maxf(absf(i)-28.,0.),2.)+1.35*pow(maxf(absf(i)-92.,0.),2.))
			st.set_normal(Vector3.UP)
			st.add_vertex(Vector3(x,0,-d))
			if i> -HALF_WIDTH and j> -28:
				var k=(j+28)*STRIDE+i+HALF_WIDTH
				for q in [k-STRIDE-1,k-1,k,k-STRIDE-1,k,k-STRIDE]:st.add_index(q)
	var obj=MeshInstance3D.new()
	obj.mesh=st.commit()
	obj.material_override=snow
	obj.cast_shadow=GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	obj.ignore_occlusion_culling=true
	RenderingServer.instance_set_ignore_culling(obj.get_instance(),true)
	add_child(obj)
	st=SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	# Continuous ridgelines with long spurs, cirques and a distant snow cap.
	for layer in 2:
		build_range(layer)
	finish()

func build_range(layer:int):
	var noise=FastNoiseLite.new()
	noise.seed=1234+a.course*91+layer*7+a.map_id
	noise.frequency=1.
	noise.fractal_octaves=5
	noise.fractal_gain=.48
	var prev=[]
	for row in 22:
		var t:=row/21.
		var line=[]
		for j in 401:
			var angle:float=-2.08+j*.0104
			var x:=angle*1.65
			var fold:=noise.get_noise_2d(x*2.,t*1.35)
			var massif:=noise.get_noise_2d(x,3.8)
			var crest:=noise.get_noise_2d(x*3.4,8.5)
			var peak:=(-.204 if layer==0 else -.082)+.079*absf(angle)+.15*massif+.032*crest
			var radius:float=(2700. if layer==0 else 5400.)*(.46+.54*t+.08*fold+.12*massif)
			var slope:=peak-(1.-t)*(.47+.1*fold)+.042*fold
			var p=Vector3(sin(angle),slope,-cos(angle))*radius
			line.append(p)
			if row and j:
				var pts=[prev[j-1],prev[j],line[j],line[j],line[j-1],prev[j-1]]
				for n in [0,3]:
					var normal=(pts[n+1]-pts[n]).cross(pts[n+2]-pts[n]).normalized()
					var ice=smoothstep(.57,.77,absf(normal.y)+.16*t+.12*crest)
					var color=Color("364762").lerp(Color("96aacf"),ice)
					for m in 3:vertex(pts[n+m],color)
		prev=line
