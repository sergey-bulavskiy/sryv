extends Node3D

const MODELS=[preload("res://assets/Alpine.glb"),preload("res://assets/Titan.glb"),preload("res://assets/RS.glb")]
var radius:float
var hubs:Array[Node3D]=[]
var wheels:Array[Node3D]=[]
var brake_light:StandardMaterial3D
var materials:Dictionary={}
var ice:=StandardMaterial3D.new()

func finish_material(original:StandardMaterial3D,kind:int)->Material:
	if materials.has(original):return materials[original]
	if original.resource_name=="Paint":
		var finish:=ShaderMaterial.new()
		finish.shader=preload("metallic.gdshader")
		finish.set_shader_parameter("pigment",Color("305664" if kind==1 else "cf5516"))
		finish.set_shader_parameter("edge",Color("132433" if kind==1 else "762008"))
		materials[original]=finish
		return finish
	var mat:StandardMaterial3D=original.duplicate()
	materials[original]=mat
	# The GT packs occlusion into TEXCOORD_1 and tiles the surface maps on TEXCOORD_0.
	if mat.ao_enabled:mat.ao_on_uv2=true
	match original.resource_name:
		"Interior 1","Interior 3 Carmine":
			mat.uv1_scale=Vector3(200.,400.,1.)
		"Interior 2":
			mat.uv1_scale=Vector3(100.,100.,1.)
		"Floormat":
			mat.uv1_scale=Vector3(2.,3.,1.)
		"Glass":
			mat=StandardMaterial3D.new()
			mat.transparency=BaseMaterial3D.TRANSPARENCY_ALPHA
			mat.albedo_color=Color(.065,.105,.15,.39)
			mat.roughness=.075
			mat.metallic=.06
			mat.metallic_specular=.52
			mat.cull_mode=BaseMaterial3D.CULL_BACK
			materials[original]=mat
		"Matrix","DRL":
			mat.emission_energy_multiplier=1.6
		"Paint 1 Carmine","Paint 2 Carmine":
			mat.ao_enabled=false
			mat.uv1_scale=Vector3(30.,30.,1.)
			mat.clearcoat_enabled=true
			mat.clearcoat=.85
			mat.clearcoat_roughness=.14
			mat.roughness=.26
			mat.metallic=.77
			mat.normal_scale=.105
			if original.resource_name=="Paint 1 Carmine":
				mat.albedo_color=Color("9c091b")
		"Brakelight","BrakeLight":
			brake_light=mat
			mat.emission_enabled=true
			mat.emission=Color("ff0910")
			mat.emission_energy_multiplier=1.5
		"Headlight":
			mat.emission_enabled=true
			mat.emission=Color("daedff")
			mat.emission_energy_multiplier=2.2
		"Dashboard":
			mat.emission_energy_multiplier=.075
		"Signallight":
			mat.emission_enabled=false
			mat.albedo_color=Color("89401d")
		"Rim2":
			mat.roughness=.28
			mat.albedo_color=Color("b8bcc2")
		"Disc":
			mat.uv1_scale=Vector3(20.,10.,1.)
			mat.albedo_color=Color("696b70")
			mat.roughness=.61
		"Tiretread":
			mat.uv1_scale=Vector3(1.,4.,1.)
			mat.uv1_offset=Vector3(0.,1.5,0.)
		"Tireside":
			mat.roughness=.72
			mat.metallic=0.
	return mat

func build(kind,ghost:=false):
	var model:Node3D=MODELS[kind].instantiate()
	add_child(model)
	model.position.y=-.69
	if kind==0:
		model.rotation.y=PI
		model.position+=Vector3(0.,-.0231,.0855)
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
				if kind!=0 and source.resource_name=="Glass":continue
				obj.set_surface_override_material(i,finish_material(source,kind))
				if source.resource_name=="Glass":
					obj.cast_shadow=GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	# All pivots below use vehicle coordinates. Preserve the authored rim orientation.
	var names:=["WheelFrontL","WheelFrontR","WheelRearL","WheelRearR"] if kind==0 else ["WheelFL","WheelFR","WheelRL","WheelRR"]
	for key in names:
		var assembly:Node3D=model.find_child(key,true,false)
		var hub:=Node3D.new()
		add_child(hub)
		hub.global_position=assembly.global_position
		hubs.append(hub)
		var rotor:=Node3D.new()
		hub.add_child(rotor)
		wheels.append(rotor)
		if kind==0:
			for part in assembly.get_children():
				part.reparent(hub if "BrakePad" in part.name else rotor,true)
		else:
			assembly.reparent(rotor,true)
			var pad:=model.find_child(("Caliper" if kind==1 else "Pad")+key.right(2),true,false)
			if pad:pad.reparent(hub,true)
	radius=hubs[0].position.y+.69
	if not ghost and kind==0:
		var badge:=Label3D.new()
		badge.text="S R Y V   /   G T"
		badge.font_size=42
		badge.pixel_size=.00105
		badge.outline_size=0
		badge.position=Vector3(0.,-.40,2.178)
		badge.rotation.x=deg_to_rad(-18.)
		add_child(badge)

func update_pose(a,brake,dt):
	position=Vector3(a.x,a.y,-a.d)
	rotation=Vector3(a.pitch,-a.yaw,a.roll)
	position.y+=minf(.17,.69*(1./maxf(.75,basis.y.y)-1.))*(1.-smoothstep(.0,.2,a.air))
	if brake_light:brake_light.emission_energy_multiplier=7. if brake else 1.5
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
