extends Node3D

const MODEL=preload("res://assets/Alpine.glb")
const RADIUS=.36065*1.07
var hubs:Array[Node3D]=[]
var wheels:Array[Node3D]=[]
var brake_light:StandardMaterial3D
var materials:Dictionary={}
var ice:=StandardMaterial3D.new()

func finish_material(original:StandardMaterial3D)->StandardMaterial3D:
	if materials.has(original):return materials[original]
	var mat:StandardMaterial3D=original.duplicate()
	materials[original]=mat
	match original.resource_name:
		"Glass":
			mat=StandardMaterial3D.new()
			mat.transparency=BaseMaterial3D.TRANSPARENCY_ALPHA
			mat.albedo_color=Color(.16,.24,.31,.32)
			mat.roughness=.085
			mat.metallic=.18
			mat.metallic_specular=.85
			mat.cull_mode=BaseMaterial3D.CULL_BACK
			materials[original]=mat
		"Paint 1 Carmine","Paint 2 Carmine":
			mat.clearcoat_enabled=true
			mat.clearcoat=.79
			mat.clearcoat_roughness=.17
			mat.roughness=.29
			mat.metallic=.68
			mat.normal_scale=.14
			if original.resource_name=="Paint 1 Carmine":
				mat.albedo_color=Color("991722")
		"Brakelight":
			brake_light=mat
			mat.emission_enabled=true
			mat.emission=Color("ff0910")
			mat.emission_energy_multiplier=1.5
		"Headlight":
			mat.emission_enabled=true
			mat.emission=Color("daedff")
			mat.emission_energy_multiplier=2.2
		"Signallight":
			mat.emission_enabled=false
			mat.albedo_color=Color("89401d")
		"Rim2":
			mat.roughness=.28
			mat.albedo_color=Color("b8bcc2")
		"Disc":
			mat.albedo_color=Color("696b70")
			mat.roughness=.61
		"Tireside":
			mat.roughness=.72
			mat.metallic=0.
	return mat

func build(_kind,_base,ghost:=false):
	var model:Node3D=MODEL.instantiate()
	add_child(model)
	model.transform=Transform3D(Basis.from_scale(Vector3(-.87,1.07,-1.07)),Vector3(0.,-.69-.0231*1.07,.092))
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
				obj.set_surface_override_material(i,finish_material(source))
				if source.resource_name=="Glass":
					obj.cast_shadow=GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	# All pivots below use vehicle coordinates. Preserve the authored rim orientation.
	for key in ["WheelFrontL","WheelFrontR","WheelRearL","WheelRearR"]:
		var assembly:Node3D=model.find_child(key,true,false)
		var hub:=Node3D.new()
		add_child(hub)
		hub.global_position=assembly.global_position
		hubs.append(hub)
		var rotor:=Node3D.new()
		hub.add_child(rotor)
		wheels.append(rotor)
		for part in assembly.get_children():
			part.reparent(hub if "BrakePad" in part.name else rotor,true)
	if not ghost:
		var badge:=Label3D.new()
		badge.text="S R Y V   /   G T"
		badge.font_size=42
		badge.pixel_size=.00105
		badge.outline_size=0
		badge.position=Vector3(0.,-.38,2.15)
		badge.rotation.x=deg_to_rad(-18.)
		add_child(badge)

func update_pose(a,brake,dt):
	position=Vector3(a.x,a.y,-a.d)
	rotation=Vector3(a.pitch,-a.yaw,a.roll)
	position.y+=minf(.17,.69*(1./maxf(.75,basis.y.y)-1.))*(1.-smoothstep(.0,.2,a.air))
	if brake_light:brake_light.emission_energy_multiplier=7. if brake else 1.5
	for i in 4:
		hubs[i].position.y=RADIUS-.69+a.travel[i]
		hubs[i].rotation.y=-a.steer*.24 if i<2 else 0.
		wheels[i].rotate_x(-a.v*dt/RADIUS)
