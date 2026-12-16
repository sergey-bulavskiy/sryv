extends Node3D
var motor=AudioStreamPlayer.new()
var wind=AudioStreamPlayer.new()
var crunch=AudioStreamPlayer.new()
var spray=[]
var muted=false
var gear=0
var kick=0.
func sound(player,kind):
	var wave=AudioStreamWAV.new()
	var bytes=PackedByteArray()
	var rng=RandomNumberGenerator.new()
	var low=0.
	for i in 22050:
		var t=float(i)/22050
		var p=t*TAU*42.+.18*sin(TAU*4.*t)
		var noise=rng.randf_range(-1.,1.)
		low=lerpf(low,noise,.074)
		var value=.32*sin(p)+.22*sin(2*p)+.11*sin(3*p)+.06*sin(5*p)+.23*low
		if kind==1:value=low*2.+noise*.042
		if kind==2:value=(.43*sin(TAU*(81.-120.*t)*t)+noise*.19+low)*exp(-14.*t)
		bytes.append(int(clampf(value,-1.,1.)*127.+128.))
	wave.format=AudioStreamWAV.FORMAT_8_BITS
	for i in bytes.size():bytes[i]=bytes[i]^128
	wave.mix_rate=22050
	wave.data=bytes
	wave.loop_end=22050
	if kind!=2:wave.loop_mode=AudioStreamWAV.LOOP_FORWARD
	player.stream=wave
	add_child(player)
	player.volume_db=-65
	if kind!=2:player.play()
func _ready():
	weather()
	sound(motor,0)
	sound(wind,1)
	sound(crunch,2)
	for i in 2:
		var particles=CPUParticles3D.new()
		particles.amount=105
		particles.lifetime=.52
		particles.direction=Vector3(0,.35,1)
		particles.spread=28
		particles.gravity=Vector3.DOWN*4.
		particles.initial_velocity_min=1.
		particles.initial_velocity_max=4.
		particles.scale_amount_min=.03
		particles.scale_amount_max=.22
		particles.local_coords=false
		particles.mesh=QuadMesh.new()
		var mat=ShaderMaterial.new()
		mat.shader=preload("powder.gdshader")
		var gradient=Gradient.new()
		gradient.colors=PackedColorArray([Color("eefaff96"),Color("cbe4ff00")])
		particles.color_ramp=gradient
		particles.mesh.material=mat
		particles.cast_shadow=GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		particles.emitting=false
		add_child(particles)
		spray.append(particles)
func update(a,car,running,gas,dt):
	flakes.set_shader_parameter("speed",a.v)
	flakes.set_shader_parameter("density",[.68,1.15,.85][a.course])
	if running:tracks_update(a,car)
	var on=running and not muted
	var g=clampi(int(a.v/11.),0,5)
	if g>gear:kick=.28
	gear=g
	kick=move_toward(kick,0.,dt*2.)
	motor.pitch_scale=lerpf(motor.pitch_scale,.68+a.v/(7.+g*4.4)-kick,dt*10.)
	motor.volume_db=lerpf(motor.volume_db,(-14. if gas else -23.) if on else -70.,dt*12.)
	wind.volume_db=lerpf(wind.volume_db,clampf(-46.+a.v*.54+absf(a.slip)*58.,-50.,-11.) if on else -70.,dt*9.)
	if on and a.landing>.12 and not crunch.playing:
		crunch.volume_db=-14.+a.landing*12.
		crunch.play()
	for i in 2:
		var obj=spray[i]
		obj.emitting=running and a.v>6 and a.air==0
		obj.position=car.hubs[i+2].global_position+Vector3(0,-.31,.28)
		obj.scale_amount_max=clampf(.14+a.v*.003+absf(a.slip)*1.5+a.landing*.31,.1,.49)
func _exit_tree():
	for player in [wind,motor,crunch]:
		player.stop()
		player.stream=null
var flakes=ShaderMaterial.new()
var trail=ImmediateMesh.new()
var samples=[]
var trail_mat=StandardMaterial3D.new()
func weather():
	var rng=RandomNumberGenerator.new()
	rng.seed=591
	var st=SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	for i in 1450:
		var seedpos=Vector3(rng.randf()*35,rng.randf()*15,rng.randf()*42)
		st.set_color(Color(rng.randf(),rng.randf(),0))
		for p in [Vector2.ZERO,Vector2.RIGHT,Vector2.ONE,Vector2.ZERO,Vector2.ONE,Vector2.DOWN]:
			st.set_uv(p)
			st.add_vertex(seedpos)
	var obj=MeshInstance3D.new()
	obj.mesh=st.commit()
	flakes.shader=preload("flurry.gdshader")
	obj.material_override=flakes
	obj.ignore_occlusion_culling=true
	RenderingServer.instance_set_ignore_culling(obj.get_instance(),true)
	obj.cast_shadow=GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	add_child(obj)
	var tracks=MeshInstance3D.new()
	tracks.mesh=trail
	tracks.cast_shadow=GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	trail_mat.albedo_color=Color("65779864")
	trail_mat.transparency=BaseMaterial3D.TRANSPARENCY_ALPHA
	trail_mat.cull_mode=BaseMaterial3D.CULL_DISABLED
	trail_mat.shading_mode=BaseMaterial3D.SHADING_MODE_UNSHADED
	tracks.material_override=trail_mat
	add_child(tracks)
func tracks_update(a,car):
	if not samples.is_empty() and a.d-samples.back()[0]<.46:return
	var row=[a.d,a.air<.01]
	for i in [2,3]:
		for side in [-.146,.146]:
			var p=car.hubs[i].global_position+car.basis.x*side
			p.y=a.h(p.x,-p.z)+.037
			row.append(p)
	samples.append(row)
	if samples.size()>38:samples.pop_front()
	trail.clear_surfaces()
	if samples.size()<2:return
	var active=false
	for i in range(1,samples.size()):
		var prev=samples[i-1]
		var cur=samples[i]
		if not (prev[1] and cur[1]):continue
		if not active:
			trail.surface_begin(Mesh.PRIMITIVE_TRIANGLES)
			active=true
		for j in [2,4]:
			for v in [prev[j],prev[j+1],cur[j],cur[j],prev[j+1],cur[j+1]]:trail.surface_add_vertex(v)
	if active:trail.surface_end()
