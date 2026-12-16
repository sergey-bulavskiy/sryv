extends Node3D

const MODELS=[preload("res://assets/Iskra.glb"),preload("res://assets/Titan.glb"),preload("res://assets/RS.glb")]
var radius:float
var hubs:Array[Node3D]=[]
var wheels:Array[Node3D]=[]
const TAIL_ENERGY=.82
const STOP_ENERGY=6.4
var brake_light:StandardMaterial3D
var materials:Dictionary={}
var ice:=StandardMaterial3D.new()

func finish_material(original:StandardMaterial3D,kind:int)->Material:
	if materials.has(original):return materials[original]
	if original.resource_name=="Paint":
		var finish:=ShaderMaterial.new()
		finish.shader=preload("metallic.gdshader")
		finish.set_shader_parameter("pigment",Color(["a92229","47605d","a1adb9"][kind]))
		finish.set_shader_parameter("edge",Color(["520f1c","182b2e","414953"][kind]))
		materials[original]=finish
		return finish
	var mat:StandardMaterial3D=original.duplicate()
	materials[original]=mat
	match original.resource_name:
		"Glass":
			mat.metallic=.08
			mat.roughness=.085
			mat.albedo_color=Color(.036,.065,.079,.76 if kind!=1 else .83)
			mat.metallic_specular=.58
		"Panorama","Obsidian":
			mat.roughness=.21
			mat.metallic=.15
			mat.metallic_specular=.35
		"Lens","Projector":
			# Preserve the dark housing under a smooth, reflective outer lens.
			mat.clearcoat_enabled=true
			mat.clearcoat=.82
			mat.clearcoat_roughness=.1
		"Matrix","DRL":
			mat.emission_energy_multiplier=1.15
		"BrakeLight":
			brake_light=mat
			mat.emission_enabled=true
			mat.emission=Color("ff0910")
			mat.emission_energy_multiplier=TAIL_ENERGY
	return mat

func build(kind,ghost:=false):
	var model:Node3D=MODELS[kind].instantiate()
	add_child(model)
	model.position.y=-.69
	ice.transparency=BaseMaterial3D.TRANSPARENCY_ALPHA
	ice.albedo_color=Color(.24,.88,1.,.18)
	for obj in model.find_children("*","MeshInstance3D",true,false):
		if ghost:
			obj.material_override=ice
			obj.cast_shadow=GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
			if obj.name.begins_with("Interior"):obj.hide()
			continue
		for i in obj.mesh.get_surface_count():
			var source=obj.mesh.surface_get_material(i)
			if source is StandardMaterial3D:
				if source.resource_name=="Glass":
					obj.cast_shadow=GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
				obj.set_surface_override_material(i,finish_material(source,kind))
	# All pivots below use vehicle coordinates. Preserve the authored rim orientation.
	var names:=["WheelFL","WheelFR","WheelRL","WheelRR"]
	for key in names:
		var assembly:Node3D=model.find_child(key,true,false)
		var hub:=Node3D.new()
		add_child(hub)
		hub.global_position=assembly.global_position
		hubs.append(hub)
		var rotor:=Node3D.new()
		hub.add_child(rotor)
		wheels.append(rotor)
		assembly.reparent(rotor,true)
		var pad:=model.find_child(("Caliper" if kind==1 else "Pad")+key.right(2),true,false)
		if pad:pad.reparent(hub,true)
	radius=hubs[0].position.y+.69

func update_pose(a,brake,dt):
	position=Vector3(a.x,a.y,-a.d)
	rotation=Vector3(a.pitch,-a.yaw,a.roll)
	position.y+=minf(.17,.69*(1./maxf(.75,basis.y.y)-1.))*(1.-smoothstep(.0,.2,a.air))
	if brake_light:brake_light.emission_energy_multiplier=STOP_ENERGY if brake else TAIL_ENERGY
	for i in 4:
		hubs[i].position.y=radius-.69+a.travel[i]
		# The mesh and the suspension use different track widths. Seat each
		# loaded tyre on the local snow plane at its actual hub position.
		if a.air==0.:
			var center:=transform*hubs[i].position
			var up:=maxf(.75,basis.y.y)
			var error:float=a.h(center.x,-center.z)+radius/up-center.y
			hubs[i].position.y+=clampf(error*up,-.09,.09)
		hubs[i].rotation.y=-a.steer*.24 if i<2 else 0.
		wheels[i].rotate_x(-a.v*dt/radius)
