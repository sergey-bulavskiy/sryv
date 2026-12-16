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
# Cross sections along the car, with rounded shoulders and tapered sills.
func hull(rows,mat):
	var st=SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	var prev=[]
	for row in rows:
		var z=row[0]
		var w=row[1]
		var lo=row[2]
		var hi=row[3]
		var top=w*row[4]
		var ring=[]
		for p in [[-w*.93,lo],[-w,lo+.065],[-w,hi-(hi-lo)*.76],[-top,hi-.055],[-top*.91,hi-.012],[0,hi],[top*.91,hi-.012],[top,hi-.055],[w,hi-(hi-lo)*.76],[w,lo+.065],[w*.93,lo]]:
			ring.append(Vector3(p[0],p[1],z))
		if prev:
			for i in ring.size():
				var j=(i+1)%ring.size()
				for v in [prev[i],ring[i],ring[j],prev[i],ring[j],prev[j]]:st.add_vertex(v)
		if row==rows.front() or row==rows.back():
			for i in range(1,ring.size()-1):
				for v in [ring[0],ring[i],ring[i+1]]:st.add_vertex(v)
		prev=ring
	st.generate_normals()
	part(self,st.commit(),mat,Vector3.ZERO)
func build(c,b,ghost=false):
	kind=c
	base=b
	var truck=c==1
	var race=c==2
	paint=material(["ff4816","14c6ac","ffcd21"][c],.43,.23)
	glass=material("112237",.58,.13)
	steel=material("a3b2c2",.8,.26)
	rubber=material("10141c",0,.89)
	trim=material("222935",.32,.37)
	rear=material("ff1426",0,.24,1.3)
	var white=material("e2faff",0,.16,2.)
	var end=b+.84
	var roof=.98 if truck else (.68 if race else .8)
	var tail=1.64 if truck else (.72 if race else 1.21)
	hull([[-end,.83,-.18,.13,.98],[-end+.16,.99,-.27,.23,.96],[-b,1.02,-.24,.32,.94],[-.65,.96,-.3,.33,.98],[.47,.96,-.3,.34,.98],[b,1.03,-.23,.36,.95],[end-.15,1.,-.28,.34,.99],[end,.91,-.21,.28,.98]],paint)
	hull([[-1.12,.91,.27,.39,.98],[-.4,.91,.3,roof-.045,.8],[.04,.92,.3,roof,.79],[tail,.93,.31,roof-.04,.8],[end-.21,.905,.3,.415,.94]],glass)
	hull([[-.44,.72,roof-.09,roof+.008,.96],[.08,.76,roof-.07,roof+.05,.94],[tail+.035,.755,roof-.097,roof+.01,.97]],paint)
	box(self,Vector3(0,-.24,0),Vector3(1.78,.18,end*2-.08),trim)
	box(self,Vector3(0,.068,end),Vector3(1.78,.21,.05),glass)
	box(self,Vector3(0,.13,end+.032),Vector3(1.65,.024,.016),rear)
	box(self,Vector3(0,-.084,end+.025),Vector3(.45,.117,.026),steel)
	var plate=Label3D.new()
	plate.text="S R Y V   0"+str(c+1)
	plate.pixel_size=.0021
	plate.font_size=29
	plate.outline_size=0
	plate.modulate=Color("11172a")
	plate.position=Vector3(0,-.084,end+.041)
	add_child(plate)
	for s in [-1,1]:
		box(self,Vector3(s*.7,.104,end+.035),Vector3(.36,.085,.035),rear)
		box(self,Vector3(s*.66,.075,-end),Vector3(.35,.082,.042),white)
		box(self,Vector3(s*.98,-.211,0),Vector3(.08,.14,1.74),trim)
		box(self,Vector3(s*.853,.31+(roof-.33)*.5,.32),Vector3(.064,roof-.31,.107),trim).rotation.z=s*.32
		box(self,Vector3(s*1.022,.388,-.57),Vector3(.22,.094,.19),paint)
		box(self,Vector3(s*1.03,.39,-.47),Vector3(.184,.072,.012),glass)
		box(self,Vector3(s*.97,.21,.17),Vector3(.035,.033,.18),steel)
		var post=box(self,Vector3(s*.815,(roof+.36)*.5,(tail+end-.21)*.5),Vector3(.116,.083,Vector2(end-.21-tail,roof-.39).length()),paint)
		post.rotation.x=atan2(roof-.39,end-.21-tail)
		box(self,Vector3(s*.64,-.25,end),Vector3(.235,.116,.14),steel)
		box(self,Vector3(s*.64,-.25,end+.073),Vector3(.192,.085,.012),rubber)
		if truck:
			box(self,Vector3(s*.63,roof+.085,.66),Vector3(.053,.065,1.86),trim)
		else:
			box(self,Vector3(s*.61,.41 if race else .38,end-.16),Vector3(.05,.24 if race else .125,.12),trim)
	if not truck:
		box(self,Vector3(0,.534 if race else .45,end-.15),Vector3(2.04,.052,.245),trim)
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
		disc(wheel,Vector3.ZERO,.395,.325,rubber)
		disc(wheel,Vector3(.165*s,0,0),.276,.014,steel)
		disc(wheel,Vector3(.18*s,0,0),.25,.019,glass)
		disc(wheel,Vector3(.195*s,0,0),.085,.025,steel)
		for j in 6:
			box(wheel,Vector3(.197*s,0,0),Vector3(.019,.49,.032),steel).rotation.x=j*PI/6
		for j in 24:
			var a=PI*j/24.
			box(self,Vector3(s*1.017,.485*sin(a+.065)-.258,z+.485*cos(a+.065)),Vector3(.094,.077,.068),trim).rotation.x=-a-.13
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
