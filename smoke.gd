extends SceneTree
func key(node,k):
	var e=InputEventKey.new()
	e.physical_keycode=k
	e.pressed=true
	node._input(e)
func _initialize():run.call_deferred()

class BankedLanding extends "motion.gd":
	func h(px:float,s:float)->float:
		return -.48*s-.72*px

func check_tyre_contact(car,kind:int):
	var sim:=BankedLanding.new(0,kind)
	sim.y=.405
	sim.pitch=-.62
	sim.roll=.23
	sim.damping_time=.44
	car.update_pose(sim,false,0.)
	for hub in car.hubs:
		var foot:Vector3=hub.global_position-car.basis.y*car.radius
		assert(foot.y>=sim.h(foot.x,-foot.z)-.002)

func check_proportions(car,kind:int):
	# Measure the actual imported vertices, including both mirrors, in vehicle space.
	var bounds:=AABB()
	var lamps:={"front":[false,false],"rear":[false,false]}
	for obj in car.find_children("*","MeshInstance3D",true,false):
		var local:Transform3D=car.global_transform.affine_inverse()*obj.global_transform
		for i in obj.mesh.get_surface_count():
			var material=obj.mesh.surface_get_material(i)
			var lamp=""
			if material.resource_name in ["Matrix","DRL"]:lamp="front"
			elif material.resource_name=="BrakeLight":lamp="rear"
			for point in obj.mesh.surface_get_arrays(i)[Mesh.ARRAY_VERTEX]:
				var p:Vector3=local*point
				bounds=bounds.expand(p)
				if lamp!="" and absf(p.x)>.46 and (p.z if lamp=="rear" else -p.z)>1.5:
					lamps[lamp][int(p.x>0.)]=true
	for pair in lamps.values():assert(pair[0] and pair[1])
	var expected:Vector3=[Vector3(2.077,1.206,4.605),Vector3(2.209,1.821,4.949),Vector3(1.994,1.269,4.456)][kind]
	print("Model ",kind," dimensions ",bounds.size," floor ",bounds.position.y)
	assert(bounds.size.distance_to(expected)<.006)
	assert(absf(bounds.position.y+.69)<.002)
	var track:float=car.hubs[1].position.x-car.hubs[0].position.x
	assert(absf(track-[1.679,1.702,1.538][kind])<.002)

func steer_to_gate(a)->float:
	var target:float=a.goal_x()*smoothstep(80.,a.LENGTH[a.course]-300.,a.d+90.)
	return clampf((target-a.x-1.42*a.u)*.12,-1.,1.)

func run():
	var node=load("res://main.tscn").instantiate()
	root.add_child(node)
	await process_frame
	node.set_physics_process(false)
	assert(node.car.hubs.size()==4 and node.car.brake_light!=null)
	key(node,KEY_SPACE)
	assert(node.inspecting and not node.hud.visible and node.state==0)
	key(node,KEY_ESCAPE)
	assert(not node.inspecting and node.hud.visible and node.state==0)
	assert(node.car.hubs[0].position.x<0. and node.car.hubs[0].position.z<0.)
	assert(node.car.hubs[3].position.x>0. and node.car.hubs[3].position.z>0.)
	var before:Basis=node.car.wheels[0].basis
	node.a.v=20.
	node.a.steer=.7
	node.car.update_pose(node.a,true,1./120.)
	assert(not node.car.wheels[0].basis.is_equal_approx(before))
	assert(node.car.hubs[0].rotation.y<0. and is_zero_approx(node.car.hubs[2].rotation.y))
	assert(node.car.brake_light.emission_energy_multiplier>5.)
	key(node,KEY_F1)
	assert(node.credits.visible)
	key(node,KEY_F1)
	assert(not node.credits.visible)
	var old_map:int=node.a.map_id
	key(node,KEY_N)
	assert(node.a.map_id!=old_map and node.world.snow.get_shader_parameter("map_id")==node.a.map_id)
	var new_map:int=node.a.map_id
	var height:float=node.a.h(12.,530.)
	key(node,KEY_R)
	assert(node.a.map_id==new_map and node.a.h(12.,530.)==height)
	assert(node.handling.parse("steering = 1.45")=="")
	assert(node.a.tuning.steering==1.45)
	assert(node.a.tuning.air_assist==1.)
	assert(node.handling.parse("steering = 1.45\nair_assist = 0.4")=="")
	assert(node.a.tuning.air_assist==.4)
	assert(not node.handling.parse("air_assist = 1.1").is_empty())
	assert(node.a.tuning.air_assist==.4)
	assert(not node.handling.parse("steering = 1.1\ngrip = 27").is_empty())
	assert(node.a.tuning.steering==1.45)
	key(node,KEY_F5)
	assert(node.a.tuning.steering==1.2 and node.a.tuning.air_assist==1. and node.state==1)
	key(node,KEY_ESCAPE)
	key(node,KEY_ESCAPE)
	for open_mode in [true,false]:
		node.freeride=open_mode
		for track in node.TRACK.size():
			node.c=(track+1)%3
			if track==0:
				node.t=0
				node.setup()
			else:
				key(node,KEY_RIGHT)
			assert(node.t==track and node.a.course==track and node.world.a.course==track)
			assert(node.world.snow.get_shader_parameter("course")==track)
			assert(is_equal_approx(node.world.snow.get_shader_parameter("descent"),node.a.descent))
			assert(is_equal_approx(node.world.snow.get_shader_parameter("gate_x"),node.a.goal_x()))
			assert(node.info.text.contains(node.TRACK[track]))
			assert(node.panorama.field.material_override==node.world.snow)
			assert(node.panorama.eye.environment==node.world.env)
			assert(node.car.brake_light!=null and node.car.hubs.size()==4)
			assert(node.car.get_child(0).scale.is_equal_approx(Vector3.ONE))
			assert(absf(node.car.radius-[.36066,.405,.345][node.c])<.001)
			var base:float=node.car.hubs[2].position.z-node.car.hubs[0].position.z
			assert(absf(base-[2.650,2.997,2.484][node.c])<.002)
			if open_mode and track<3:
				check_proportions(node.car,node.c)
				check_tyre_contact(node.car,node.c)
				var tail:float=node.car.brake_light.emission_energy_multiplier
				node.car.update_pose(node.a,true,0.)
				assert(node.car.brake_light.emission_energy_multiplier>tail*3.)
				node.car.update_pose(node.a,false,0.)
				assert(is_equal_approx(node.car.brake_light.emission_energy_multiplier,tail))
				node.show_preview()
			assert(node.car.hubs[0].position.x<0. and node.car.hubs[0].position.z<0.)
			assert(node.car.hubs[3].position.x>0. and node.car.hubs[3].position.z>0.)
			assert(node.camera.environment==node.studio and not node.world.visible)
			var eye:Vector3=node.camera.position
			for j in 17:
				var point:=eye.lerp(node.car.position,j/16.)
				assert(point.y>node.a.h(point.x,-point.z)+.35)
			await process_frame
		key(node,KEY_RIGHT)
		assert(node.t==0)
		key(node,KEY_LEFT)
		assert(node.t==node.TRACK.size()-1)
	node.t=0
	node.c=0
	node.freeride=true
	node.map_id=81196
	node.setup()
	key(node,KEY_F2)
	key(node,KEY_F2)
	key(node,KEY_F3)
	await process_frame
	var press:=InputEventMouseButton.new()
	press.pressed=true
	press.button_index=MOUSE_BUTTON_LEFT
	press.position=node.action_label.get_global_rect().get_center()
	root.push_input(press,true)
	press.pressed=false
	root.push_input(press,true)
	assert(node.state==1 and not node.panorama.visible)
	assert(node.camera.environment==null and node.world.visible and absf(node.car.position.y-node.a.y)<.2)
	node.a.d=7000.
	node.a.y=node.a.h(0.,7000.)+.69
	node._physics_process(1./120.)
	assert(node.state==1 and node.path.is_empty())
	key(node,KEY_ESCAPE)
	key(node,KEY_ESCAPE)
	key(node,KEY_TAB)
	key(node,KEY_DOWN)
	key(node,KEY_RIGHT)
	key(node,KEY_ENTER)
	key(node,KEY_ESCAPE)
	assert(node.state==2 and not node.brand.visible)
	key(node,KEY_ENTER)
	assert(node.state==1)
	for i in 12000:
		node.a.drive(1./120.,1.,0.,steer_to_gate(node.a),false)
		if i%10==0 or node.a.finished:
			node._physics_process(1./120.)
		if node.state==3:break
	assert(node.state==3 and node.record>0 and node.a.misses==0)
	assert(not node.brand.visible)
	key(node,KEY_ENTER)
	assert(node.best.size()>100 and node.state==1)
	print("PASS: track, vehicle, pause, finish, saved replay ",node.record)
	key(node,KEY_ESCAPE)
	key(node,KEY_ESCAPE)
	assert(node.state==0 and node.brand.visible)
	node.queue_free()
	await create_timer(.2).timeout
	quit()
