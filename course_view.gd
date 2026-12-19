extends TextureRect

# A single still of the selected course, including the actual freeride seed.
# The separate world keeps the sun and the preview camera out of the studio.
var target:=SubViewport.new()
var eye:=Camera3D.new()
var field:=MeshInstance3D.new()
var distance_peaks:=MultiMeshInstance3D.new()
var light:=DirectionalLight3D.new()
const LOOKOUT = [720., 515., 820., 902., 600., 1450., 860., 550., 1030., 1240.]

func _ready():
	mouse_filter=Control.MOUSE_FILTER_IGNORE
	expand_mode=TextureRect.EXPAND_IGNORE_SIZE
	target.world_3d=World3D.new()
	target.render_target_update_mode=SubViewport.UPDATE_DISABLED
	target.transparent_bg=false
	target.size=Vector2i(size)*2
	add_child(target)
	texture=target.get_texture()
	target.add_child(eye)
	target.add_child(light)
	target.add_child(field)
	target.add_child(distance_peaks)
	eye.near=.5
	eye.far=8500.
	eye.fov=33.
	light.shadow_enabled=false
	field.custom_aabb=AABB(Vector3(-7000,-7000,-8100),Vector3(14000,9800,9200))

func show_course(world,sim,economy:bool):
	var d:float=LOOKOUT[sim.course]
	var x:float=0. if sim.freeride else sim.goal_x()*smoothstep(80.,sim.goal-300.,d)
	var y:float=sim.h(x,d)
	var light_info:Dictionary=world.LIGHTING[sim.course]
	light.rotation_degrees=Vector3(light_info.angle.x,light_info.angle.y,0.)
	light.light_color=Color(light_info.sun)
	light.light_energy=light_info.energy
	field.mesh=world.grid
	field.material_override=world.snow
	distance_peaks.multimesh=world.skyline.multimesh
	distance_peaks.material_override=world.range_material
	distance_peaks.custom_aabb=world.skyline.custom_aabb
	distance_peaks.position=Vector3(x,y,-d)
	eye.environment=world.env
	eye.position=Vector3(x,y+30.,-d)
	eye.rotation.x=-atan(sim.descent)-.045
	eye.reset_physics_interpolation()
	field.reset_physics_interpolation()
	distance_peaks.reset_physics_interpolation()
	target.size=Vector2i(size)*(1 if economy else 2)
	target.render_target_update_mode=SubViewport.UPDATE_ONCE
