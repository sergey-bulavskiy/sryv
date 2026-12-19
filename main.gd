extends Node3D
const Sim=preload("motion.gd")
const Car=preload("car.gd")
var orbit:=-2.32
var elevation:=.22
var inspecting:=false
var mirror:=SubViewport.new()
var reflected_eye:=Camera3D.new()
var studio:=Environment.new()
var floor_mesh:=MeshInstance3D.new()
var zoom:=1.
const Ridge=preload("ridge.gd")
var a
var car
var world
var danger:Label
var camera=Camera3D.new()
var freeride:=true
var map_id:=randi_range(1,999999)
var t:=0
var c:=0
var state:=0
var view:=0
var cy:=0.
var start_y:=0.
var fx=preload("effects.gd").new()
var hud=CanvasLayer.new()
var title
var brand:Label
var panorama:=preload("course_view.gd").new()
var index_label:Label
var terrain_note:Label
var vehicle_label:Label
var mode_label:Label
var summary_label:Label
var action_label:Label
var exit_label:Label
var action_back:=ColorRect.new()
var menu_panel:=ColorRect.new()
var race_panels:Array[ColorRect]=[]
const CHARACTER=[
	"Мягкие склоны и короткие прыжки", "Ветреные седловины", "Крутые склоны в сумерках",
	"Высокий борт над открытой долиной", "Виражи между снежными стенами", "Серии длинных волн",
	"Узкий хребет и боковые спуски", "Затяжные обрывы и быстрые выкаты", "Глубокие снежные впадины", "Две расходящиеся ложбины"
]
var info
var hint
var inspect_hint:Label
var credits:Label
var stats
var speed
var bar
var slide
var echo_car
var best=[]
var path=[]
var record:=0.
var fps
var economy=false
var settings=ConfigFile.new()
var handling=preload("handling.gd").new()
var notice:Label
var notice_time:=0.
var spring_panel:=ColorRect.new()
var spring_label:Label
var spring_bar:=ColorRect.new()
var flow_label:Label
var flow_meter:=ColorRect.new()
const TRACK=Sim.TRACK
const CARS=["ИСКРА   /   GT","ТИТАН   /   AWD","ВИХРЬ   /   RS"]
func label(x,y,size,color=Color.WHITE):
	var l=Label.new()
	l.position=Vector2(x,y)
	l.add_theme_font_size_override("font_size",size)
	l.add_theme_color_override("font_color",color)
	l.add_theme_color_override("font_shadow_color",Color(0,0,.1,.56))
	l.add_theme_constant_override("shadow_offset_y",2)
	hud.add_child(l)
	return l
func _ready():
	studio.background_mode=Environment.BG_SKY
	studio.sky=Sky.new()
	studio.sky.sky_material=ShaderMaterial.new()
	studio.sky.sky_material.shader=preload("studio.gdshader")
	studio.sky.sky_material.set_shader_parameter("panorama",preload("res://assets/snowy_field_2k.hdr"))
	studio.tonemap_mode=Environment.TONE_MAPPER_ACES
	studio.sky.radiance_size=Sky.RADIANCE_SIZE_512
	studio.sky.process_mode=Sky.PROCESS_MODE_QUALITY
	studio.ssao_radius=.48
	studio.ssao_intensity=3.
	studio.ssao_power=1.75
	studio.ssao_enabled=RenderingServer.get_current_rendering_method()=="forward_plus"
	floor_mesh.mesh=PlaneMesh.new()
	floor_mesh.mesh.size=Vector2(800.,800.)
	floor_mesh.material_override=ShaderMaterial.new()
	floor_mesh.material_override.shader=preload("studio_floor.gdshader")
	floor_mesh.position.y=150.
	floor_mesh.layers=2
	add_child(floor_mesh)
	mirror.render_target_update_mode=SubViewport.UPDATE_DISABLED
	mirror.transparent_bg=true
	add_child(mirror)
	reflected_eye.cull_mask=1
	reflected_eye.environment=studio.duplicate()
	reflected_eye.environment.background_mode=Environment.BG_COLOR
	reflected_eye.environment.reflected_light_source=Environment.REFLECTION_SOURCE_SKY
	reflected_eye.environment.ambient_light_source=Environment.AMBIENT_SOURCE_SKY
	reflected_eye.environment.ssao_enabled=false
	mirror.add_child(reflected_eye)
	floor_mesh.material_override.set_shader_parameter("reflection",mirror.get_texture())
	add_child(camera)
	add_child(fx)
	camera.near=.16
	camera.far=10000.
	add_child(hud)
	menu_panel.color=Color("0c1426f7")
	menu_panel.size=Vector2(470,720)
	hud.add_child(menu_panel)
	title=label(31,1,77)
	brand=label(318,51,18,Color("ff9454"))
	brand.text="A L P I N E"
	panorama.position=Vector2(0,115)
	panorama.size=Vector2(470,164)
	hud.add_child(panorama)
	info=label(32,292,23)
	index_label=label(355,297,17,Color("a7bdd3"))
	terrain_note=label(33,329,17,Color("a7bdd3"))
	vehicle_label=label(32,368,22)
	mode_label=label(32,417,20,Color("d8e4f2"))
	summary_label=label(32,450,17,Color("a7bdd3"))
	action_back.color=Color("ff8245")
	action_back.mouse_default_cursor_shape=Control.CURSOR_POINTING_HAND
	action_back.mouse_entered.connect(func():action_back.color=Color("ff9c65"))
	action_back.mouse_exited.connect(func():action_back.color=Color("ff8245"))
	action_back.gui_input.connect(activate_from_menu)
	action_back.size=Vector2(406,48)
	action_back.position=Vector2(32,494)
	hud.add_child(action_back)
	action_label=label(49,503,20,Color("0c1426"))
	action_label.mouse_filter=Control.MOUSE_FILTER_IGNORE
	action_label.add_theme_color_override("font_shadow_color",Color.TRANSPARENT)
	hint=label(32,556,17,Color("d5e0ed"))
	hint.text="WASD    Руль, газ и тормоз      C    Камера\nShift    Подвеска        Пробел    Ручник\nF2    Графика        F3    FPS        M    Звук\nF5    Настройки       F11    Полный экран"
	exit_label=label(32,670,17,Color("d5e0ed"))
	for rect in [Rect2(24,22,510,52),Rect2(24,582,352,108)]:
		var bg=ColorRect.new()
		bg.position=rect.position
		bg.size=rect.size
		bg.color=Color("091328bd")
		hud.add_child(bg)
		race_panels.append(bg)
	stats=label(42,32,21)
	speed=label(42,581,56)
	slide=label(48,655,18)
	bar=ColorRect.new()
	bar.color=Color("ff612a")
	hud.add_child(bar)
	settings.load("user://times.cfg")
	fps=label(930,32,19)
	fps.hide()
	danger=label(555,38,23,Color("ff7429"))
	danger.hide()
	notice=label(490,90,20)
	inspect_hint=label(507,658,17)
	inspect_hint.text="ЛКМ   Вращать     •     Колесо   Масштаб     •     Пробел   Осмотр     •     F1   Авторы"
	credits=label(507,35,16)
	credits.text="Искра GT, Титан AWD, Вихрь RS — модели «Срыв» (Blender)\nSnowy Field — Andreas Mischok, Poly Haven, CC0"
	credits.hide()
	spring_panel.position=Vector2(24,515)
	spring_panel.size=Vector2(352,59)
	spring_panel.color=Color("091328d6")
	hud.add_child(spring_panel)
	spring_label=label(42,526,19)
	spring_bar.position=Vector2(42,559)
	hud.add_child(spring_bar)
	flow_label=label(42,95,24,Color("98ffdf"))
	flow_meter.position=Vector2(42,134)
	flow_meter.color=Color("69ffd2")
	hud.add_child(flow_meter)
	reload_handling(true)
	economy=settings.get_value("video","eco",false)
	setup()
	get_viewport().size_changed.connect(resize_preview)
func resize_preview():
	if state==0:
		apply_render_scale()
		show_preview()
func setup():
	fx.samples.clear()
	fx.trail.clear_surfaces()
	a=Sim.new(t,c,freeride,map_id)
	a.tuning=handling.values
	cy=a.y
	start_y=a.y
	a.roll=atan((a.h(.84,0.)-a.h(-.84,0.))*cos(a.pitch)/1.68)
	if not world or world.a.course!=t or world.a.freeride!=freeride or world.a.map_id!=a.map_id:
		if world:
			remove_child(world)
			world.queue_free()
		world=Ridge.new()
		add_child(world)
		world.build(a)
		fx.flakes.set_shader_parameter("density",Ridge.LIGHTING[t].flakes)
		apply_quality()
	if car:
		car.queue_free()
		echo_car.queue_free()
	world.skyline.position=Vector3.ZERO
	world.range_material.set_shader_parameter("travel_km",Vector2.ZERO)
	world.snow.set_shader_parameter("contact_patch",Vector4(0.,0.,0.,1.))
	car=Car.new()
	add_child(car)
	car.build(c)
	car.update_pose(a,false,0.)
	echo_car=Car.new()
	add_child(echo_car)
	echo_car.build(c,true)
	echo_car.hide()
	record=settings.get_value(str("alpine14_",t,c),"time",0.)
	best=settings.get_value(str("alpine14_",t,c),"path",[])
	path=[]
	if state==0: show_preview()
	car.reset_physics_interpolation()
	menu()
func show_preview():
	car.position=Vector3(0.,150.69,0.)
	car.rotation=Vector3.ZERO
	for wheel in car.hubs:wheel.position.y=car.radius-.69
	var hub:Vector3=car.hubs[0].position
	floor_mesh.material_override.set_shader_parameter("axle",Vector2(-hub.x,-hub.z))
	# A longer lens keeps the near and far wheels close in apparent size.
	var distance:float=[13.85,15.2,13.55][c]
	var center:Vector3=car.position+Vector3.UP*[-.07,.15,-.045][c]
	camera.position=center+Vector3(sin(orbit),elevation,cos(orbit)).normalized()*distance*zoom
	camera.look_at(center)
	camera.fov=20.
	if inspecting:
		camera.fov=14.
	else:
		camera.rotate_object_local(Vector3.UP,deg_to_rad(6.48))
	camera.reset_physics_interpolation()
	floor_mesh.material_override.set_shader_parameter("polished",not economy)
	if not economy:
		# A second camera sees the car from below the floor, excluding the floor itself.
		mirror.size=Vector2i(get_viewport().get_visible_rect().size*.5).max(Vector2i(2,2))
		reflected_eye.fov=camera.fov
		var reflected:Transform3D=camera.transform
		var flip:=Basis.from_scale(Vector3(1.,-1.,1.))
		reflected.basis=flip*reflected.basis*flip
		reflected.origin.y=2.*floor_mesh.position.y-camera.position.y
		reflected_eye.transform=reflected
		reflected_eye.reset_physics_interpolation()
		mirror.render_target_update_mode=SubViewport.UPDATE_ONCE
func menu():
	if state!=0:inspecting=false
	hud.visible=not inspecting
	apply_render_scale()
	var leaving_studio:bool=state==1 and (camera.environment==studio or a.clock==0.)
	world.visible=state!=0
	danger.hide()
	fx.visible=state!=0
	floor_mesh.visible=state==0
	camera.environment=studio if state==0 else null
	if leaving_studio:
		car.update_pose(a,false,0.)
		car.reset_physics_interpolation()
		cy=preload("res://chase.gd").follow(camera,a,view,freeride,cy,0.,car.transform)
		camera.reset_physics_interpolation()
	inspect_hint.visible=state==0
	credits.hide()
	flow_label.hide()
	flow_meter.hide()
	spring_panel.hide()
	spring_label.hide()
	spring_bar.hide()
	for item in [menu_panel,title,panorama,info,hint,action_label,action_back,exit_label]:item.visible=state!=1
	for item in [brand,index_label,terrain_note,vehicle_label,mode_label,summary_label]:item.visible=state==0
	for item in [stats,speed,bar,slide]:item.visible=state==1
	for panel in race_panels:panel.visible=state==1
	title.text=["СРЫВ.","","ПАУЗА","ФИНИШ"][state]
	var pb="—" if not record else "%.2f с"%record
	if state==0:
		info.text="←  "+TRACK[t]+"  →"
		index_label.text="%02d  /  %02d"%[t+1,TRACK.size()]
		terrain_note.text=CHARACTER[t]
		vehicle_label.text="↑  "+CARS[c]+"  ↓"
		mode_label.text="ФРИРАЙД      Tab   К финишу" if freeride else "НА ВРЕМЯ      Tab   Во фрирайд"
		summary_label.text="Без финиша   •   N   Новый склон   №%06d"%map_id if freeride else "%.2f км   •   Перепад %d м   •   Рекорд %s"%[a.goal*.001,roundi(start_y-a.h(a.gate_x,a.goal)-.69),pb]
	elif state==2 and freeride:
		info.text="ФРИРАЙД   /   %d м\n№%06d\nМаксимум   %d км/ч\nВ полёте   %.2f с"%[a.d,map_id,a.peak*3.6,a.flight]
	elif state>=2:
		info.text="%s   /   %.2f с\n\nМаксимум   %d км/ч\nВ полёте   %.2f с\nРекорд   %s"%[TRACK[t],a.clock,a.peak*3.6,a.flight,pb]
	action_label.text="ENTER     "+["СТАРТ","","ПРОДОЛЖИТЬ","ЕЩЁ РАЗ"][state]
	exit_label.text="Esc    "+("Выход" if state==0 else "В меню")
func activate_from_menu(event:InputEvent):
	if event is InputEventMouseButton and event.pressed and event.button_index==MOUSE_BUTTON_LEFT:
		start_run(false)
		get_viewport().set_input_as_handled()

func start_run(restart:bool):
	if state==3 or restart:setup()
	state=1
	menu()

func reload_handling(startup:=false):
	var error:String=handling.reload_file()
	if startup and error.is_empty():return
	notice.text="F5   /   Настройки применены" if error.is_empty() else "handling.cfg   /   "+error
	notice.modulate=Color.WHITE if error.is_empty() else Color("ff9966")
	notice_time=3. if error.is_empty() else 7.
	notice.show()

func _input(e):
	if state==0 and e is InputEventMouseMotion and e.button_mask & MOUSE_BUTTON_MASK_LEFT:
		orbit-=e.relative.x*.008
		elevation=clampf(elevation+e.relative.y*.004,.045,.8)
		show_preview()
	if state==0 and e is InputEventMouseButton and e.pressed:
		if e.button_index in [MOUSE_BUTTON_WHEEL_UP,MOUSE_BUTTON_WHEEL_DOWN]:
			zoom=clampf(zoom+(-.08 if e.button_index==MOUSE_BUTTON_WHEEL_UP else .08),.53,1.35)
			show_preview()
	if not e is InputEventKey or not e.pressed or e.echo:return
	var k=e.physical_keycode
	if state==0 and (k==KEY_SPACE or (k==KEY_ESCAPE and inspecting)):
		inspecting=not inspecting
		menu()
		show_preview()
		return
	if k==KEY_F1 and state==0:credits.visible=not credits.visible
	if k==KEY_F5:reload_handling()
	if k==KEY_N and freeride and state==0:
		map_id=1+(map_id-1+randi_range(1,999998))%999999
		setup()
		return
	if k==KEY_F3:fps.visible=not fps.visible
	if k==KEY_F2:
		economy=not economy
		apply_quality()
		if state==0:show_preview()
		fps.show()
		settings.set_value("video","eco",economy)
		settings.save("user://times.cfg")
	if k==KEY_M:fx.muted=not fx.muted
	if k==KEY_F11:DisplayServer.window_set_mode(DisplayServer.WINDOW_MODE_FULLSCREEN if DisplayServer.window_get_mode()==0 else DisplayServer.WINDOW_MODE_WINDOWED)
	if k==KEY_ESCAPE:
		if state==0:get_tree().quit()
		elif state==1:state=2;menu()
		else:state=0;setup()
	elif k==KEY_ENTER or k==KEY_R:
		start_run(k==KEY_R)
	elif k==KEY_C:view=(view+1)%3
	elif state==0:
		if k==KEY_TAB:freeride=not freeride;setup()
		if k==KEY_LEFT or k==KEY_RIGHT:t=posmod(t+(1 if k==KEY_RIGHT else -1),TRACK.size());setup()
		if k==KEY_UP or k==KEY_DOWN:c=posmod(c+(1 if k==KEY_DOWN else -1),3);setup()
func held(k):return Input.is_physical_key_pressed(k)
func world_height(x,d):return a.h(x,d)
func _physics_process(dt):
	fx.update(a,car,state==1,held(KEY_W) or held(KEY_UP),dt)
	if state!=1:return
	var gas=held(KEY_W) or held(KEY_UP)
	var brake=held(KEY_S) or held(KEY_DOWN)
	var turn=int(held(KEY_D) or held(KEY_RIGHT))-int(held(KEY_A) or held(KEY_LEFT))
	var previous:int=a.misses
	a.drive(dt,float(gas),float(brake),turn,held(KEY_SPACE),held(KEY_SHIFT))
	var hit:bool=previous!=a.misses
	if hit:
		cy=a.y
		fx.samples.clear()
		fx.trail.clear_surfaces()
	danger.visible=not freeride
	if not freeride:
		var dx:float=a.goal_x()-a.x
		danger.text="ФИНИШ   "+("↑" if absf(dx)<=18. else ("←" if dx<0. else "→")+"  %d м"%ceili(absf(dx)))
		if a.recovery>0.:danger.text="МИМО ВОРОТ   /   Ещё заход"
	car.update_pose(a,brake,dt)
	var shade:float=1.-smoothstep(.78,2.4,(car.position.y-a.h(a.x,a.d))*car.basis.y.y)
	world.snow.set_shader_parameter("contact_patch",Vector4(a.x,-a.d,a.yaw,shade))
	cy=preload("res://chase.gd").follow(camera,a,view,freeride,cy,dt,car.transform)
	if hit:
		car.reset_physics_interpolation()
		camera.reset_physics_interpolation()
	world.skyline.position=Vector3(a.x,a.y-start_y,-a.d)
	world.range_material.set_shader_parameter("travel_km",Vector2(a.x,a.d)*.001)
	stats.text="%s     /     %.2f с      •      %d м"%( [TRACK[t],a.clock,maxi(0,Sim.LENGTH[t]-a.d)] )
	speed.text="%03d км/ч"%(a.v*3.6)
	spring_label.visible=a.compression>0. or a.pop_time>0.
	spring_panel.visible=spring_label.visible
	spring_bar.visible=a.compression>0.
	if spring_label.visible:
		spring_label.text="ТОЛЧОК" if a.pop_time>0. else ("ОТПУСТИ SHIFT   /   ПРЫЖОК" if a.at_lip else "ПОДВЕСКА   /   %d%%"%roundi(a.compression*100.))
		spring_label.modulate=Color("82ffdd") if a.at_lip or a.pop_time>0. else Color.WHITE
		spring_bar.color=spring_label.modulate
		spring_bar.size=Vector2(258.*a.compression,5.)
	flow_label.visible=a.flow>0 or a.flow_speed>0.
	flow_meter.visible=a.flow>0
	if a.flow>0:
		flow_label.text="ПОТОК  ×%d    +%.1f км/ч"%[a.flow,a.flow_bonus*3.6]
		flow_meter.size=Vector2(258.*a.flow_time/a.FLOW_WINDOW,4.)
	elif a.flow_speed>0.:flow_label.text="ПОТОК   /   Скорость сохранена"
	slide.text="В ПОЛЁТЕ    Нос %+.0f°    Крен %+.0f°"%[rad_to_deg(a.pitch),rad_to_deg(a.roll)] if a.air>.09 else ("СКОЛЬЖЕНИЕ   %.1f°"%absf(rad_to_deg(a.slip)) if absf(a.slip)>.04 else "СНЕГ    /    %d м"%a.d)
	if freeride:
		stats.text="%.2f с    /    %.2f км     ↓  %d м"%[a.clock,a.d*.001,start_y-a.y]
		bar.hide()
		return
	bar.size=Vector2(get_viewport().get_visible_rect().size.x*a.d/Sim.LENGTH[t],5)
	if path.size()<=a.clock*10:path.append(car.transform)
	var i=floori(a.clock*10.)
	if i+1<best.size():
		echo_car.transform=best[i].interpolate_with(best[i+1],a.clock*10.-i)
		echo_car.visible=echo_car.position.distance_to(car.position)>2.6
	else:echo_car.hide()
	if a.finished:
		state=3
		if not record or a.clock<record:
			record=a.clock
			settings.set_value(str("alpine14_",t,c),"time",record)
			settings.set_value(str("alpine14_",t,c),"path",path)
			settings.save("user://times.cfg")
		menu()
func apply_render_scale():
	var vp=get_viewport()
	var scale_factor:=1.
	if state==0 and RenderingServer.get_current_rendering_method()=="forward_plus":
		scale_factor=clampf(1920./maxf(1.,vp.size.x),1.,1.5)
	vp.scaling_3d_scale=.78 if economy else scale_factor
func apply_quality():
	var vp=get_viewport()
	world.set_quality(not economy)
	if state==0:panorama.show_course(world,a,economy)
	world.env.ssao_enabled=not economy and RenderingServer.get_current_rendering_method()=="forward_plus"
	vp.msaa_3d=Viewport.MSAA_DISABLED if economy else Viewport.MSAA_4X
	if RenderingServer.get_current_rendering_method()=="forward_plus":
		vp.screen_space_aa=Viewport.SCREEN_SPACE_AA_DISABLED if economy else Viewport.SCREEN_SPACE_AA_FXAA
	apply_render_scale()
	for node in world.get_children():
		if node is DirectionalLight3D:
			node.directional_shadow_max_distance=45. if economy else 88.
			node.directional_shadow_mode=DirectionalLight3D.SHADOW_ORTHOGONAL if economy else DirectionalLight3D.SHADOW_PARALLEL_2_SPLITS
		if node is MeshInstance3D and node.visibility_range_end>0 and node.visibility_range_end<500:
			node.visibility_range_end=300. if economy else 470.
func _process(_dt):
	if notice_time>0.:
		notice_time-=_dt
		if notice_time<=0.:notice.hide()
	if fps.visible:
		fps.text=("%d FPS   /   "%Engine.get_frames_per_second())+("ПРОИЗВОДИТЕЛЬНОСТЬ" if economy else "КАЧЕСТВО")
