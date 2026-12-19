extends Node3D
var a
# Sky, airborne snow, distant ridges and light share one weather preset.
const LIGHTING = [
	{"horizon":"ffc394","zenith":"404f91","tint":"f4e3e7","fog":"d6b7b0","sun":"ffd3a0",
		"angle":Vector2(-24,-68),"energy":1.55,"haze":.00030,"flakes":.50,"peaks":.03},
	{"horizon":"c6deea","zenith":"426185","tint":"c3d6e5","fog":"bcd4eb","sun":"fff7ef",
		"angle":Vector2(-33,74),"energy":1.24,"haze":.00045,"flakes":1.10,"peaks":.08},
	{"horizon":"ad789d","zenith":"0b1643","tint":"818fc5","fog":"9486b2","sun":"ffd2f5",
		"angle":Vector2(-18,-87),"energy":1.05,"haze":.00029,"flakes":.40,"peaks":.00},
	{"horizon":"d7e5ff","zenith":"205298","tint":"deeaff","fog":"afcbe7","sun":"fff0d6",
		"angle":Vector2(-37,-67),"energy":1.67,"haze":.00027,"flakes":.07,"peaks":-.10},
	{"horizon":"b7e8ef","zenith":"226880","tint":"bddfe9","fog":"9ac8de","sun":"f1faff",
		"angle":Vector2(-31,81),"energy":1.48,"haze":.00036,"flakes":.64,"peaks":.11},
	{"horizon":"ffd395","zenith":"926392","tint":"ffe3d7","fog":"f6bfaa","sun":"ffc481",
		"angle":Vector2(-17,63),"energy":1.72,"haze":.00031,"flakes":.09,"peaks":-.06},
	{"horizon":"9fbfee","zenith":"18265f","tint":"8eaadc","fog":"829aba","sun":"ffcdf2",
		"angle":Vector2(-21,-98),"energy":1.22,"haze":.00023,"flakes":.23,"peaks":-.025},
	{"horizon":"e6f4ff","zenith":"294f85","tint":"d9e8ff","fog":"a2c3dd","sun":"fff0cb",
		"angle":Vector2(-44,54),"energy":1.63,"haze":.00022,"flakes":.14,"peaks":.04},
	{"horizon":"5273ac","zenith":"091636","tint":"708cc8","fog":"697bb4","sun":"c0dbff",
		"angle":Vector2(-32,76),"energy":.84,"haze":.00027,"flakes":.12,"peaks":-.065},
	{"horizon":"ffe9be","zenith":"366398","tint":"e0f0ff","fog":"a3c7db","sun":"ffe4b9",
		"angle":Vector2(-29,-73),"energy":1.55,"haze":.00032,"flakes":.38,"peaks":.035}
]
static var grid:ArrayMesh
var snow:ShaderMaterial
var skyline:MultiMeshInstance3D
var range_material:=ShaderMaterial.new()
var env:=Environment.new()

func build(sim):
	a=sim
	var light:Dictionary=LIGHTING[a.course]
	var sky=Sky.new()
	var sk=ShaderMaterial.new()
	sk.shader=preload("alpine_sky.gdshader")
	sk.set_shader_parameter("panorama",preload("res://assets/snowy_field_2k.hdr"))
	for key in ["horizon","zenith","tint"]:
		sk.set_shader_parameter(key,Color(light[key]))
	sk.set_shader_parameter("night",1 if a.course==2 else (2 if a.course==8 else 0))
	sky.radiance_size=Sky.RADIANCE_SIZE_512
	sky.sky_material=sk
	if a.course!=8:env.sky_rotation=Vector3(0.,1.24+.77*a.course,0.)
	env.background_mode=Environment.BG_SKY
	env.sky=sky
	env.ambient_light_source=Environment.AMBIENT_SOURCE_SKY
	env.ambient_light_color=Color(light.tint).lerp(Color("879fcd"),.52)
	env.ambient_light_sky_contribution=.73
	env.ambient_light_energy=.57
	env.reflected_light_source=Environment.REFLECTION_SOURCE_SKY
	env.fog_enabled=true
	env.fog_light_color=Color(light.fog)
	env.fog_density=light.haze
	env.fog_sky_affect=.1
	env.fog_light_energy=.65
	env.tonemap_mode=Environment.TONE_MAPPER_ACES
	env.ssao_radius=.72
	env.ssao_intensity=2.2
	env.ssao_power=1.6
	var world=WorldEnvironment.new()
	world.environment=env
	add_child(world)
	var sun=DirectionalLight3D.new()
	# Keep side lighting across the banks while reaching into downhill dips.
	sun.rotation_degrees=Vector3(light.angle.x,light.angle.y,0)
	sun.light_color=Color(light.sun)
	sun.light_energy=light.energy
	sun.light_angular_distance=.42
	sun.shadow_opacity=.82
	sun.shadow_blur=1.35
	sun.directional_shadow_split_1=.24
	sun.directional_shadow_blend_splits=true
	sun.shadow_enabled=true
	sun.directional_shadow_max_distance=88
	sun.directional_shadow_mode=DirectionalLight3D.SHADOW_PARALLEL_2_SPLITS
	add_child(sun)
	snow=ShaderMaterial.new()
	snow.shader=preload("snow.gdshader")
	snow.set_shader_parameter("course",a.course)
	snow.set_shader_parameter("shelf_span",a.shelf_span)
	snow.set_shader_parameter("descent",a.descent)
	snow.set_shader_parameter("freeride",a.freeride)
	snow.set_shader_parameter("map_id",a.map_id)
	snow.set_shader_parameter("goal",float(a.LENGTH[a.course]))
	snow.set_shader_parameter("gate_x",a.goal_x())
	snow.set_shader_parameter("sunlight",sun.basis.z)
	if not a.freeride:
		var gate=preload("finish.gd").new()
		add_child(gate)
		gate.build(a)
	var obj=MeshInstance3D.new()
	if not grid:grid=build_grid()
	obj.mesh=grid
	obj.material_override=snow
	obj.cast_shadow=GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	obj.ignore_occlusion_culling=true
	RenderingServer.instance_set_ignore_culling(obj.get_instance(),true)
	add_child(obj)
	build_range(light.peaks)

static func build_grid()->ArrayMesh:
	# One-metre grid under the car. Increase spacing smoothly toward the horizon.
	var st:=SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	const HALF_WIDTH=147
	const STRIDE=2*HALF_WIDTH+1
	for j in range(-28,212):
		var d=j+maxf(j-40.,0.)+.072*pow(maxf(j-40.,0.),2.)+.54*pow(maxf(j-130.,0.),2.)
		for i in range(-HALF_WIDTH,HALF_WIDTH+1):
			var x=i+signf(i)*(maxf(absf(i)-16.,0.)+.146*pow(maxf(absf(i)-28.,0.),2.)+1.35*pow(maxf(absf(i)-92.,0.),2.))
			st.set_normal(Vector3.UP)
			st.add_vertex(Vector3(x,0,-d))
			if i> -HALF_WIDTH and j> -28:
				var k=(j+28)*STRIDE+i+HALF_WIDTH
				for q in [k-STRIDE-1,k-1,k,k-STRIDE-1,k,k-STRIDE]:st.add_index(q)
	return st.commit()

# Two indexed sheets share one strip mesh. A continuous angular coordinate
# keeps the skyline registered to the world when the camera turns.
func build_range(peaks:float):
	var sheet:=PlaneMesh.new()
	sheet.subdivide_width=736
	sheet.subdivide_depth=42
	var ranges:=MultiMesh.new()
	ranges.transform_format=MultiMesh.TRANSFORM_3D
	ranges.mesh=sheet
	ranges.instance_count=2
	for layer in 2:
		ranges.set_instance_transform(layer,Transform3D.IDENTITY)
	range_material.shader=preload("skyline.gdshader")
	range_material.set_shader_parameter("line_height",peaks)
	range_material.set_shader_parameter("descent",a.descent)
	range_material.set_shader_parameter("offset",a.course*27.3+(a.map_id%3571)*.0251)
	skyline=MultiMeshInstance3D.new()
	skyline.multimesh=ranges
	skyline.material_override=range_material
	skyline.custom_aabb=AABB(Vector3(-7000,-6600,-7000),Vector3(14000,9600,14000))
	skyline.cast_shadow=GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	add_child(skyline)

func set_quality(high:bool):
	snow.set_shader_parameter("high_quality",high)
	var sheet:PlaneMesh=skyline.multimesh.mesh
	sheet.subdivide_width=736 if high else 384
	sheet.subdivide_depth=42 if high else 23
