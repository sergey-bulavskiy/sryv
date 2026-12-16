extends Node3D
var wheels=[]
var hubs=[]
var lamps=[]
var paint
var rubber
var glass
var steel
var trim
var base:float
var kind:int
var rear
func material(c,metal=.0,rough=.45,glow=0.):
	var mat=StandardMaterial3D.new()
	mat.albedo_color=Color(c)
	mat.metallic=metal
	mat.roughness=rough
	mat.cull_mode=BaseMaterial3D.CULL_DISABLED
	if glow:
		mat.emission_enabled=true
		mat.emission=Color(c)
		mat.emission_energy_multiplier=glow
	return mat
func part(parent,mesh,mat,pos):
	var o=MeshInstance3D.new()
	o.mesh=mesh
	o.material_override=mat
	parent.add_child(o)
	o.position=pos
	return o
func box(parent,pos,size,mat):
	var mesh=BoxMesh.new()
	mesh.size=size
	return part(parent,mesh,mat,pos)
func disc(parent,pos,r,width,mat):
	var mesh=CylinderMesh.new()
	mesh.top_radius=r
	mesh.bottom_radius=r
	mesh.height=width
	mesh.radial_segments=40
	var o=part(parent,mesh,mat,pos)
	o.rotation.z=PI/2
	return o
# Cross sections run from the nose to the tail. Each row describes
# half of the profile from the sill to the centre line.
func shell(rows,mat):
	var st=SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	var prev=[]
	for row in rows:
		var ring=[]
		for p in row[1]:
			ring.append(Vector3(p[0],p[1],row[0]))
		for i in range(ring.size()-2,-1,-1):
			ring.append(Vector3(-ring[i].x,ring[i].y,row[0]))
		if prev:
			for i in ring.size():
				var j=(i+1)%ring.size()
				for v in [prev[i],ring[i],ring[j],prev[i],ring[j],prev[j]]:st.add_vertex(v)
		if row==rows.front() or row==rows.back():
			for i in range(1,ring.size()-1):
				st.add_vertex(ring[0])
				st.add_vertex(ring[i] if prev else ring[i+1])
				st.add_vertex(ring[i+1] if prev else ring[i])
		prev=ring
	st.generate_normals()
	part(self,st.commit(),mat,Vector3.ZERO)

func bar(a,b,width,height,mat):
	var node=box(self,(a+b)*.5,Vector3(width,height,a.distance_to(b)),mat)
	var dir=(b-a).normalized()
	node.basis=Basis.looking_at(dir,Vector3.RIGHT if absf(dir.y)>.99 else Vector3.UP)

func body(end,truck,race):
	var rows=[]
	var sections=[-end,-end+.052,-end+.17,0.,end-.17,end-.055,end]
	for axle in [-base,base]:
		for i in 25:
			sections.append(axle-.5*cos(PI*i/24.))
	sections.sort()
	for z in sections:
		var corner=smoothstep(end-.18,end,absf(z))
		var axle_dist=absf(absf(z)-base)
		var flare=1.-smoothstep(.15,.83,axle_dist)
		var w=.965+.076*flare-.076*corner
		var h=(.42 if truck else (.299 if race else .354))+.041*flare
		h-=smoothstep(base,end,-z)*(.098 if truck else .158)
		h-=.052*corner
		var lo=-.265 if truck else -.305
		if axle_dist<=.50001:
			lo=-.293+sqrt(maxf(0.,.25-axle_dist*axle_dist))
		rows.append([z,[[w-.05,lo],[w-.009,lo+.018],[w-.013,lerpf(lo,h,.52)],
			[w,lerpf(lo,h,.71)],[w-.016,h-.055],[w-.053,h-.018],[w-.16,h],[w-.24,h-.014],[0.,h-.008]]])
	shell(rows,paint)
	box(self,Vector3(0,-.08,0),Vector3(1.43,.44,end*2-.08),rubber)
	for s in [-1,1]:
		for axle in [-base,base]:
			disc(self,Vector3(s*.754,-.258,axle),.449,.15,rubber)
			for i in 24:
				var p=Vector3(s*1.011,-.293,axle)
				var a=PI*i/24.
				var b=PI*(i+1)/24.
				bar(p+Vector3(0,sin(a),cos(a))*.49,p+Vector3(0,sin(b),cos(b))*.49,
					.117,.075 if truck else .044,trim if truck else paint)
		box(self,Vector3(s*.935,-.265,0),Vector3(.107,.12,2*base-1.),trim)
		box(self,Vector3(s*.984,-.204,0),Vector3(.025,.038,2*base-1.),steel if truck else paint)
		for z in ([.21,1.08] if truck else [.51]):
			var x=.958+.076*(1.-smoothstep(.15,.83,absf(z-base)))
			box(self,Vector3(s*x,.203,z-.134),Vector3(.044,.035,.163),trim)
			box(self,Vector3(s*(x+.021),.21,z-.134),Vector3(.018,.021,.141),steel)
			if z<1.:
				bar(Vector3(s*x,.257,z),Vector3(s*(x+.004),-.194,z-.053),.012,.013,trim)

func cabin(end,truck,race):
	var belt=[.315,.396,.27][kind]
	var roof=[.735,1.025,.645][kind]
	var start=[-.41,-.56,-.56][kind]
	var tail=[.77,1.69,.55][kind]
	var back=end-[.48,.19,.59][kind]
	var width=.792 if truck else .743
	var nose=start-(.66 if truck else .82)
	var rows=[]
	for p in [[nose,.894,belt+.024],[start-.15,width+.04,roof-.096],
			[start,width,roof-.026],[.02,width,roof],[tail,width-.013,roof-.025],
			[tail+.094,width+.012,roof-.08],[back,.894,belt+.028]]:
		var w=p[1]
		var y=p[2]
		rows.append([p[0],[[.908,belt-.038],[.907,belt],[w,y-.021],[w-.053,y],[0.,y+.013]]])
	shell(rows,glass)
	rows=[]
	for p in [[start-.055,roof-.027],[start+.114,roof+.017],[.03,roof+.031],[tail-.11,roof+.014],[tail+.053,roof-.028]]:
		var y=p[1]
		rows.append([p[0],[[width-.011,y-.052],[width,y-.017],[width-.04,y+.008],[0.,y+.037]]])
	shell(rows,paint)
	for s in [-1,1]:
		var front=Vector3(s*width,roof-.045,start)
		var rear_corner=Vector3(s*(width-.012),roof-.051,tail)
		bar(Vector3(s*.881,belt+.007,nose),front,.084,.063,paint)
		bar(front,rear_corner,.054,.072,paint)
		bar(rear_corner,Vector3(s*.839,belt+.021,back),.168 if truck else .148,.112,paint)
		bar(Vector3(s*.908,belt,.22),Vector3(s*width,roof-.036,.21 if truck else .345),.062,.116,trim)
		bar(Vector3(s*.907,belt,nose),Vector3(s*.907,belt,back),.029,.026,steel if truck else trim)
		if truck:
			bar(Vector3(s*.913,belt,1.14),Vector3(s*width,roof-.048,1.08),.055,.084,trim)
			box(self,Vector3(s*.609,roof+.078,.57),Vector3(.057,.052,2.1),steel)
			for z in [-.39,1.49]:
				box(self,Vector3(s*.609,roof+.036,z),Vector3(.072,.086,.173),trim)
		var mirror=Vector3(s*1.064,belt+.119,-.695)
		bar(Vector3(s*.884,belt+.025,-.75),mirror,.055,.058,trim)
		box(self,mirror,Vector3(.225,.111,.145),trim)
		box(self,mirror+Vector3(0,.045,-.012),Vector3(.228,.054,.132),paint)
		box(self,mirror+Vector3(0,0,.074),Vector3(.194,.079,.011),steel)
	if truck:
		box(self,Vector3(0,roof-.021,tail+.118),Vector3(1.584,.072,.283),paint)
		box(self,Vector3(0,roof-.032,tail+.264),Vector3(.62,.031,.011),rear)
		bar(Vector3(-.14,.499,back),Vector3(.507,.585,back-.045),.024,.023,trim)
	else:
		var height=.601 if race else .39
		for s in [-1,1]:
			bar(Vector3(s*.574,.282,end-.197),Vector3(s*.574,height,end-.098),.053,.123,trim)
			if race:
				box(self,Vector3(s*.995,height,end-.098),Vector3(.036,.16,.297),trim)
		box(self,Vector3(0,height,end-.098),Vector3(2. if race else 1.818,.055,.208),trim if race else paint).rotation.x=-.082

func lens(pos,r,depth,mat):
	var node=disc(self,pos,r,depth,mat)
	node.rotation=Vector3(PI/2,0,0)

func fascia(end,truck,race):
	var white=material("e2faff",0,.16,2.)
	var lens_red=material("840d20",.23,.23)
	box(self,Vector3(0,.128,end),Vector3(1.766,.182,.047),trim)
	box(self,Vector3(0,-.069,end),Vector3(.594,.185,.054),rubber)
	box(self,Vector3(0,-.069,end+.029),Vector3(.488,.122,.016),material("ece9de"))
	box(self,Vector3(0,-.232,end-.066),Vector3(1.795,.137,.188),trim)
	box(self,Vector3(0,-.089,-end),Vector3(1.699,.146,.069),rubber)
	for i in 3:
		box(self,Vector3(0,-.129+.039*i,-end-.039),Vector3(1.66,.012,.016),trim)
	if truck:
		box(self,Vector3(0,-.213,end+.041),Vector3(.943,.097,.046),steel)
	else:
		for i in range(-2,3):
			box(self,Vector3(i*.168,-.278,end-.016),Vector3(.026,.106,.157),rubber)
	for s in [-1,1]:
		box(self,Vector3(s*.643,.051,-end),Vector3(.441,.122,.059),glass)
		box(self,Vector3(s*.663,.078,-end-.036),Vector3(.37,.027,.02),white)
		for x in [.541,.659]:
			lens(Vector3(s*x,.028,-end-.038),.031,.02,white)
		if race:
			for x in [.506,.745]:
				lens(Vector3(s*x,.13,end+.026),.105,.036,lens_red)
				lens(Vector3(s*x,.13,end+.047),.086,.014,rear)
				lens(Vector3(s*x,.13,end+.056),.054,.01,trim)
		elif truck:
			box(self,Vector3(s*.759,.153,end+.018),Vector3(.204,.327,.055),lens_red)
			for y in [.061,.146,.231]:
				box(self,Vector3(s*.759,y,end+.056),Vector3(.161,.042,.023),rear)
			box(self,Vector3(s*.527,.187,end+.029),Vector3(.347,.044,.023),rear)
		else:
			box(self,Vector3(s*.625,.133,end+.031),Vector3(.483,.126,.041),lens_red)
			for y in [.099,.167]:
				bar(Vector3(s*.383,y-.021,end+.056),Vector3(s*.852,y+.011,end+.056),.027,.023,rear)
			box(self,Vector3(s*.811,.134,end+.057),Vector3(.036,.094,.021),rear)
		box(self,Vector3(s*.738,-.113,end+.01),Vector3(.18,.028,.03),lens_red)
		for x in ([.563,.702] if race else [.652]):
			lens(Vector3(s*x,-.228,end+.022),.074,.133,steel)
			lens(Vector3(s*x,-.228,end+.091),.058,.01,rubber)
		bar(Vector3(0,.099,end+.035),Vector3(s*.073,.157,end+.035),.025,.023,steel)
	var plate=Label3D.new()
	plate.text="S R Y V   0"+str(kind+1)
	plate.pixel_size=.0021
	plate.font_size=29
	plate.outline_size=0
	plate.modulate=Color("11172a")
	plate.position=Vector3(0,-.069,end+.04)
	add_child(plate)
	return plate

func build(c,b,ghost=false):
	kind=c
	base=b
	var truck=c==1
	var race=c==2
	paint=material(["ff4816","14c6ac","ffcd21"][c],.36,.26)
	paint.clearcoat_enabled=true
	paint.clearcoat=.67
	glass=material("192f48",.44,.15)
	steel=material("c8d3df",.68,.27)
	rubber=material("10141c",0,.89)
	trim=material("222935",.32,.37)
	rear=material("ff1426",0,.24,1.3)
	var end=b+[.957,.878,.82][kind]
	body(end,truck,race)
	cabin(end,truck,race)
	var plate=fascia(end,truck,race)
	for i in 4:
		var s=1 if i%2 else -1
		var z=-b if i<2 else b
		var hub=Node3D.new()
		add_child(hub)
		hub.position=Vector3(.935*s,-.3,z)
		hubs.append(hub)
		var wheel=Node3D.new()
		hub.add_child(wheel)
		wheels.append(wheel)
		var r=.236 if truck else (.283 if race else .266)
		disc(wheel,Vector3.ZERO,.395,.267,rubber)
		disc(wheel,Vector3.ZERO,.372,.315,rubber)
		disc(wheel,Vector3(.159*s,0,0),r,.019,steel)
		disc(wheel,Vector3(.169*s,0,0),r-.019,.009,trim)
		disc(wheel,Vector3(.177*s,0,0),r*.63,.009,glass)
		disc(wheel,Vector3(.197*s,0,0),.067,.03,steel)
		var spokes=[5,6,9][c]
		for j in spokes:
			var a=TAU*j/spokes
			var axis=Vector3(0,cos(a),sin(a))
			box(wheel,Vector3(.188*s,0,0)+axis*r*.527,Vector3(.028,r*.891,.034 if race else .052),steel).rotation.x=a
			disc(wheel,Vector3(.212*s,0,0)+axis*.044,.011,.016,trim)
		for j in 34:
			var a=TAU*j/34
			box(wheel,Vector3(0,.388*cos(a),.388*sin(a)),Vector3(.287,.019,.045),rubber).rotation.x=a
	if ghost:
		var ice=material("60ebff",0,.3,.5)
		ice.transparency=BaseMaterial3D.TRANSPARENCY_ALPHA
		ice.albedo_color.a=.19
		for o in find_children("*","MeshInstance3D",true,false):o.material_override=ice
		plate.hide()
	batch(self,ghost)
	for w in wheels:batch(w,ghost)
func update_pose(a,brake,dt):
	position=Vector3(a.x,a.y,-a.d)
	rotation=Vector3(a.pitch,-a.yaw,a.roll)
	rear.emission_energy_multiplier=4. if brake else .96
	for i in 4:
		hubs[i].position.y=-.295+a.travel[i]
		hubs[i].rotation.y=-a.steer*.22 if i<2 else 0.
		wheels[i].rotate_x(-a.v*dt/.395)

# Batch rigid details per material, keeping wheel transforms independent.
func batch(parent,ghost):
	var groups={}
	for obj in parent.get_children():
		if not obj is MeshInstance3D:continue
		if obj.mesh is ArrayMesh:continue
		var m=obj.material_override
		if not groups.has(m):
			groups[m]=SurfaceTool.new()
			groups[m].begin(Mesh.PRIMITIVE_TRIANGLES)
		groups[m].append_from(obj.mesh,0,obj.transform)
		parent.remove_child(obj)
		obj.queue_free()
	for m in groups:
		var obj=part(parent,groups[m].commit(),m,Vector3.ZERO)
		if ghost:obj.cast_shadow=GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
