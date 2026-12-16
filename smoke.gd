extends SceneTree
func key(node,k):
	var e=InputEventKey.new()
	e.physical_keycode=k
	e.pressed=true
	node._input(e)
func _initialize():run.call_deferred()
func run():
	var node=load("res://main.tscn").instantiate()
	root.add_child(node)
	await process_frame
	node.set_physics_process(false)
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
			var eye:Vector3=node.camera.position
			for j in 17:
				var point:=eye.lerp(node.car.position,j/16.)
				assert(point.y>node.a.h(point.x,-point.z)+.35)
			await process_frame
	node.t=0
	node.c=0
	node.freeride=true
	node.setup()
	key(node,KEY_F2)
	key(node,KEY_F2)
	key(node,KEY_F3)
	key(node,KEY_ENTER)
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
	Input.action_press("ui_up")
	for i in 8500:
		node.a.tick(1./120.,1.,0.,0.,false)
		if i%10==0 or node.a.d>=node.a.LENGTH[node.t]:
			node._physics_process(1./120.)
		if node.state==3:break
	assert(node.state==3 and node.record>0)
	key(node,KEY_ENTER)
	assert(node.best.size()>100 and node.state==1)
	print("PASS: track, vehicle, pause, finish, saved replay ",node.record)
	key(node,KEY_ESCAPE)
	key(node,KEY_ESCAPE)
	assert(node.state==0)
	node.queue_free()
	await create_timer(.2).timeout
	quit()
