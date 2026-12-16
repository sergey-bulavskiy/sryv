extends SceneTree
func key(node,k):
	var e=InputEventKey.new()
	e.physical_keycode=k
	e.pressed=true
	node._input(e)
func _initialize():run.call_deferred()

func check_proportions(car,kind:int):
	# Measure the actual imported vertices, including both mirrors, in vehicle space.
	var bounds:=AABB()
	for obj in car.find_children("*","MeshInstance3D",true,false):
		var local:Transform3D=car.global_transform.affine_inverse()*obj.global_transform
		for i in obj.mesh.get_surface_count():
			for point in obj.mesh.surface_get_arrays(i)[Mesh.ARRAY_VERTEX]:
				bounds=bounds.expand(local*point)
	var expected:Vector3=[Vector3(2.077,1.206,4.605),Vector3(2.209,1.821,4.949),Vector3(1.994,1.269,4.456)][kind]
	print("Model ",kind," dimensions ",bounds.size," floor ",bounds.position.y)
	assert(bounds.size.distance_to(expected)<.006)
	assert(absf(bounds.position.y+.69)<.002)
	var track:float=car.hubs[1].position.x-car.hubs[0].position.x
	assert(absf(track-[1.679,1.702,1.538][kind])<.002)

# Follow the nearest opening at a controlled speed, steering through normal inputs.
func pilot(a,target:float)->float:
	var j:int=a.rocks.row(a.d)
	if a.d>j*a.rocks.SPACING+50.:j+=1
	var i:int=a.rocks.column(target)
	for k in range(i-1,i+2):
		var rock:Vector4=a.rocks.at(k,j)
		if rock.z>0. and absf(rock.x-target)<rock.z+8.:
			target=rock.x+(-1. if target<rock.x else 1.)*(rock.z+8.)
	var steer:=clampf((target-a.x-1.28*a.u)*.14,-1.,1.)
	a.drive(1./120.,float(a.v<32.),float(a.v>35.),steer,false)
	return target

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
	assert(not node.handling.parse("steering = 1.1\ngrip = 27").is_empty())
	assert(node.a.tuning.steering==1.45)
	key(node,KEY_F5)
	assert(node.a.tuning.steering==1.2 and node.state==1)
	key(node,KEY_ESCAPE)
	key(node,KEY_ESCAPE)
	for open_mode in [true,false]:
		node.freeride=open_mode
		for track in 3:
			node.t=track
			node.c=(track+1)%3
			node.setup()
			assert(node.car.brake_light!=null and node.car.hubs.size()==4)
			assert(node.car.get_child(0).scale.is_equal_approx(Vector3.ONE))
			assert(absf(node.car.radius-[.36066,.405,.345][node.c])<.001)
			var base:float=node.car.hubs[2].position.z-node.car.hubs[0].position.z
			assert(absf(base-[2.650,2.997,2.484][node.c])<.002)
			if open_mode:check_proportions(node.car,node.c)
			assert(node.car.hubs[0].position.x<0. and node.car.hubs[0].position.z<0.)
			assert(node.car.hubs[3].position.x>0. and node.car.hubs[3].position.z>0.)
			assert(node.camera.environment==node.studio and not node.world.visible)
			var eye:Vector3=node.camera.position
			for j in 17:
				var point:=eye.lerp(node.car.position,j/16.)
				assert(point.y>node.a.h(point.x,-point.z)+.35)
			await process_frame
	node.t=0
	node.c=0
	node.freeride=true
	node.map_id=81196
	node.setup()
	key(node,KEY_F2)
	key(node,KEY_F2)
	key(node,KEY_F3)
	key(node,KEY_ENTER)
	assert(node.camera.environment==null and node.world.visible and absf(node.car.position.y-node.a.y)<.2)
	# A straight run must now fail, then recover upstream without resetting time.
	for i in 2000:
		node.a.drive(1./120.,1.,0.,0.,false)
		if node.a.crashes:break
	assert(node.a.crashes==1 and node.a.recovery>0. and node.a.clock>0.)
	assert(not node.a.rocks.touches(node.a.x,node.a.d))
	key(node,KEY_R)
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
	assert(node.state==2)
	key(node,KEY_ENTER)
	assert(node.state==1)
	var target:=0.
	for i in 12000:
		target=pilot(node.a,target)
		if i%10==0 or node.a.d>=node.a.LENGTH[node.t]:
			node._physics_process(1./120.)
		if node.state==3:break
	assert(node.state==3 and node.record>0 and node.a.crashes==0)
	key(node,KEY_ENTER)
	assert(node.best.size()>100 and node.state==1)
	print("PASS: track, vehicle, pause, finish, saved replay ",node.record)
	key(node,KEY_ESCAPE)
	key(node,KEY_ESCAPE)
	assert(node.state==0)
	node.queue_free()
	await create_timer(.2).timeout
	quit()
