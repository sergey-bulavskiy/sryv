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
# Length, width across the wings and roof height in metres.
const SIZE=[Vector3(4.71,1.89,1.4),Vector3(4.88,1.98,1.77),Vector3(4.52,1.95,1.31)]
const RADIUS=[.34,.38,.345]
var wheel_radius:float
var arch:float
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
	if size.x>.3:mesh.subdivide_width=18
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
			st.set_smooth_group(1)
			for i in range(1,ring.size()-1):
				st.add_vertex(ring[0])
				st.add_vertex(ring[i+1] if prev else ring[i])
				st.add_vertex(ring[i] if prev else ring[i+1])
			st.set_smooth_group(0)
		prev=ring
	st.generate_normals()
	st.index()
	part(self,st.commit(),mat,Vector3.ZERO)

func bar(a,b,width,height,mat):
	var node=box(self,(a+b)*.5,Vector3(width,height,a.distance_to(b)),mat)
	var dir=(b-a).normalized()
	node.basis=Basis.looking_at(dir,Vector3.RIGHT if absf(dir.y)>.99 else Vector3.UP)

func finish(color,window=false):
	var mat=ShaderMaterial.new()
	mat.shader=preload("coachwork.gdshader")
	mat.set_shader_parameter("lacquer",Color(color))
	mat.set_shader_parameter("window",window)
	mat.set_shader_parameter("suv",kind==1)
	mat.set_shader_parameter("tail",SIZE[kind].x*.5-.047)
	return mat

func body(end,truck,race):
	var rows=[]
	var sections=[]
	for i in 97:
		sections.append(lerpf(-end,end,i/96.))
	for axle in [-base,base]:
		for i in 49:
			sections.append(axle-arch*cos(PI*i/48.))
	for s in [-1,1]:
		for dz in [.01,.025,.048,.075]:
			sections.append(s*(end-dz))
	sections.sort()
	for z in sections:
		var corner=1.-sqrt(maxf(0.,1.-pow(maxf(0.,1.-(end-absf(z))/.212),2.)))
		var dist=absf(absf(z)-base)
		var flare=1.-smoothstep(.09,.89,dist)
		var w=.965+.092*flare-.166*corner
		var h=[.367,.454,.311][kind]+.045*flare
		h-=smoothstep(base-.42,end,-z)*(.098 if truck else .158)
		h-=.057*corner
		var lo=(-.417 if truck else -.485)+.067*smoothstep(base+.5,end,absf(z))
		if dist<=arch+.00001:
			lo=-.293+[1.156,1.033,1.12][kind]*sqrt(maxf(0.,arch*arch-dist*dist))
		h+=.043*smoothstep(end-.52,end-.14,z)
		var belt=clampf(lerpf(lo,h,.745),lo+.038,h-.067)
		rows.append([z,[[w-.1,lo],[w-.038,lo],[w-.015,lo+.018],
			[w-.023,lerpf(lo,h,.26)],[w-.026,lerpf(lo,h,.54)],
			[w-.005,belt-.014],[w,belt],[w-.002,belt+.014],
			[w-.016,h-.057],[w-.031,h-.033],[w-.058,h-.013],
			[w-.105,h],[w-.15,h+.003],[w-.214,h-.011],
			[w-.3,h-.018],[.46,h-.012],[0.,h-.007]]])
	shell(rows,paint)
	box(self,Vector3(0,-.121,0),Vector3(1.43,.342,end*2-.21),rubber)
	for s in [-1,1]:
		for axle in [-base,base]:
			disc(self,Vector3(s*.754,-.258,axle),.449,.15,rubber)
		box(self,Vector3(s*.935,(-.378 if truck else -.45),0),Vector3(.107,.12,2.*(base-arch)),trim)
		box(self,Vector3(s*.984,(-.318 if truck else -.389),0),Vector3(.025,.038,2.*(base-arch)),steel if truck else paint)
		for z in ([.21,1.08] if truck else [.51]):
			var x=.951+.092*(1.-smoothstep(.09,.89,absf(z-base)))
			box(self,Vector3(s*x,.203,z-.134),Vector3(.044,.035,.163),trim)
			box(self,Vector3(s*(x+.021),.21,z-.134),Vector3(.018,.021,.141),steel)


# Loft the greenhouse from the waist to the crown. Glass and painted
# pillars use the same curved grid so their edges meet at every height.
func cabin(end,truck,race):
	var belt=[.336,.435,.291][kind]
	var roof=[.826,1.126,.683][kind]
	var start=[-.43,-.615,-.48][kind]
	var tail=[.69,1.69,.485][kind]
	var back=end-[.53,.145,.32][kind]
	var width=.808 if truck else .738
	var nose=start-(.66 if truck else .953)
	var panels={}
	for mat in [paint,glass,trim]:
		panels[mat]=SurfaceTool.new()
		panels[mat].begin(Mesh.PRIMITIVE_TRIANGLES)
	for s in [-1,1]:
		var prev=[]
		for level in 26:
			var u=level/25.
			var y=lerpf(belt-.042,roof,u)
			var w=lerpf(.939,width,u)+.044*sin(PI*u)
			var front=lerpf(nose,start,u)-.07*sin(PI*u)
			var aft=lerpf(back,tail,u)+.058*sin(PI*u)
			var ring=[]
			var mats=[]
			for i in 17:
				var k=i/16.
				ring.append(Vector3(s*w*k,y+.036*(1.-k*k),front-.154*(1.-k*k)))
				mats.append(glass if i<=15 else paint)
			for i in range(1,33):
				var k=i/32.
				var z=lerpf(front,aft,k)
				var mat=glass
				if i<=1 or i>=[28,31,26][kind]:mat=paint
				elif i==16 or (truck and i==24):mat=trim
				ring.append(Vector3(s*(w+.026*sin(PI*k)),y+.033*sin(PI*k),z))
				mats.append(mat)
			for i in range(15,-1,-1):
				var k=i/16.
				ring.append(Vector3(s*w*k,y+.036*(1.-k*k),aft+.104*(1.-k*k)))
				mats.append(glass if i<14 else paint)
			if prev:
				for i in range(1,ring.size()):
					var mat=mats[i]
					if level<=3 or level>=24:mat=paint
					elif level==4 or level==23:
						if mat==glass:mat=trim
					var quad=[prev[i-1],ring[i-1],ring[i],prev[i]]
					for j in [0,1,2,0,2,3]:
						panels[mat].add_vertex(quad[j if s<0 else 3-j])
			prev=ring
	for mat in panels:
		var st=panels[mat]
		st.generate_normals()
		st.index()
		part(self,st.commit(),mat,Vector3.ZERO)
	var rows=[]
	for i in 33:
		var k=i/32.
		var z=lerpf(start-.185,tail+.14,k)
		var w=width+.024*sin(PI*k)-.078*pow(absf(k*2.-1.),8.)
		var h=roof+.049*sin(PI*k)-.026*pow(absf(k*2.-1.),8.)
		rows.append([z,[[w-.028,h-.05],[w,h-.018],[w,h],[w-.021,h+.021],
			[w-.075,h+.035],[w*.66,h+.05],[w*.33,h+.058],[0.,h+.061]]])
	shell(rows,paint)
	for s in [-1,1]:
		if truck:
			box(self,Vector3(s*.609,roof+.123,.57),Vector3(.047,.046,2.1),steel)
			for z in [-.39,1.49]:
				box(self,Vector3(s*.609,roof+.073,z),Vector3(.072,.086,.173),trim)
		var mirror=Vector3(s*1.064,belt+.119,-.695)
		bar(Vector3(s*.884,belt+.025,-.75),mirror,.055,.058,trim)
		var cover=SphereMesh.new()
		cover.radius=.11
		cover.height=.121
		cover.radial_segments=24
		cover.rings=12
		part(self,cover,paint,mirror).scale.z=.76
		box(self,mirror+Vector3(0,0,.059),Vector3(.159,.066,.011),steel)
	if truck:
		box(self,Vector3(0,roof+.012,tail+.118),Vector3(1.584,.058,.283),paint)
		box(self,Vector3(0,roof+.007,tail+.264),Vector3(.62,.031,.011),rear)
	elif race:
		for s in [-1,1]:
			bar(Vector3(s*.574,.282,end-.197),Vector3(s*.574,.525,end-.098),.036,.1,trim)
			box(self,Vector3(s*.968,.525,end-.098),Vector3(.022,.11,.247),trim)
		box(self,Vector3(0,.525,end-.098),Vector3(1.934,.035,.194),trim).rotation.x=-.082

func lens(pos,r,depth,mat):
	var node=disc(self,pos,r,depth,mat)
	node.rotation=Vector3(PI/2,0,0)

func fascia(end,truck,race):
	var white=material("e2faff",0,.16,2.)
	var lens_red=material("640818",.35,.19)
	box(self,Vector3(0,.128,end),Vector3(1.643,.176,.047),trim)
	box(self,Vector3(0,-.069,end),Vector3(.594,.185,.054),rubber)
	box(self,Vector3(0,-.069,end+.029),Vector3(.488,.122,.016),material("ece9de"))
	box(self,Vector3(0,-.276,end-.066),Vector3(1.724,.219,.188),trim)
	box(self,Vector3(0,-.089,-end),Vector3(1.699,.146,.069),rubber)
	for i in 3:
		box(self,Vector3(0,-.129+.039*i,-end-.039),Vector3(1.66,.012,.016),trim)
	if truck:
		box(self,Vector3(0,-.213,end+.041),Vector3(.943,.097,.046),steel)
	else:
		for i in range(-2,3):
			box(self,Vector3(i*.168,-.35,end-.016),Vector3(.026,.106,.157),rubber)
	for s in [-1,1]:
		box(self,Vector3(s*.627,.067,-end),Vector3(.431,.125,.059),glass)
		box(self,Vector3(s*.635,.102,-end-.036),Vector3(.37,.027,.02),white)
		for x in [.541,.659]:
			lens(Vector3(s*x,.049,-end-.038),.037,.02,steel)
			lens(Vector3(s*x,.049,-end-.052),.021,.013,white)
		if race:
			for x in [.506,.745]:
				lens(Vector3(s*x,.13,end+.026),.105,.036,lens_red)
				lens(Vector3(s*x,.13,end+.047),.086,.014,rear)
				lens(Vector3(s*x,.13,end+.056),.054,.01,trim)
		elif truck:
			box(self,Vector3(s*.744,.153,end+.009),Vector3(.206,.331,.055),lens_red)
			box(self,Vector3(s*.744,.152,end+.037),Vector3(.158,.039,.012),steel)
			for y in [.052,.096,.212,.256]:
				box(self,Vector3(s*.744,y,end+.038),Vector3(.158,.022,.023),rear)
			box(self,Vector3(s*.527,.187,end+.029),Vector3(.347,.032,.023),rear)
		else:
			box(self,Vector3(s*.625,.133,end+.031),Vector3(.483,.126,.041),lens_red)
			for y in [.099,.167]:
				bar(Vector3(s*.383,y-.021,end+.056),Vector3(s*.852,y+.011,end+.056),.027,.023,rear)
			box(self,Vector3(s*.811,.134,end+.057),Vector3(.026,.094,.021),rear)
		box(self,Vector3(s*.738,-.113,end+.01),Vector3(.185,.021,.03),lens_red)
		for x in ([.563,.702] if race else [.652]):
			lens(Vector3(s*x,-.292,end+.022),.074,.133,steel)
			lens(Vector3(s*x,-.292,end+.091),.058,.01,rubber)
		bar(Vector3(0,.099,end+.035),Vector3(s*.073,.157,end+.035),.025,.023,steel)
	if not race:
		box(self,Vector3(0,.224,end+.019),Vector3(1.6,.013,.024),steel)
	var plate=Label3D.new()
	plate.text="S R Y V   0"+str(kind+1)
	plate.pixel_size=.0021
	plate.font_size=29
	plate.outline_size=0
	plate.modulate=Color("11172a")
	plate.position=Vector3(0,-.069,end+.04)
	add_child(plate)
	return plate

func tyre(wheel,r):
	var st=SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	var prev=[]
	for p in [[-.153,r-.01],[-.16,r+.024],[-.157,.344],[-.149,.373],
		[-.137,.386],[-.116,.393],[0.,.395],[.116,.393],[.137,.386],
		[.149,.373],[.157,.344],[.16,r+.024],[.153,r-.01]]:
		var ring=[]
		for j in 64:
			var a=TAU*j/64.
			ring.append(Vector3(p[0],p[1]*cos(a),p[1]*sin(a)))
		if prev:
			for j in 64:
				for v in [prev[j-1],ring[j-1],ring[j],prev[j-1],ring[j],prev[j]]:
					st.add_vertex(v)
		prev=ring
	st.generate_normals()
	st.index()
	part(wheel,st.commit(),rubber,Vector3.ZERO).scale.x=1.11
func build(c,b,ghost=false):
	kind=c
	base=b
	wheel_radius=RADIUS[c]
	arch=wheel_radius+.048
	var truck=c==1
	var race=c==2
	paint=finish(["bd3621","166059","d99020"][c])
	glass=finish("0d1926",true)
	steel=material("9199a4",.68,.27)
	rubber=material("14161b",0,.89)
	trim=material("191d25",.32,.37)
	rear=material("ff1426",0,.24,1.3)
	var end=SIZE[kind].x*.5-.047
	body(end,truck,race)
	cabin(end,truck,race)
	var plate=fascia(end,truck,race)
	for i in 4:
		var s=1 if i%2 else -1
		var z=-b if i<2 else b
		var hub=Node3D.new()
		add_child(hub)
		hub.position=Vector3([.786,.822,.807][kind]*s,wheel_radius-.69,z)
		hubs.append(hub)
		var wheel=Node3D.new()
		hub.add_child(wheel)
		wheels.append(wheel)
		var radial=wheel_radius/.395
		wheel.scale=Vector3([.758,.813,.809][kind],radial,radial)
		var r=.242 if truck else (.282 if race else .271)
		tyre(wheel,r)
		disc(wheel,Vector3.ZERO,r,.262,rubber)
		disc(wheel,Vector3(.17*s,0,0),r,.019,steel)
		disc(wheel,Vector3(.178*s,0,0),r-.019,.009,trim)
		disc(wheel,Vector3(.184*s,0,0),r*.63,.009,glass)
		disc(wheel,Vector3(.197*s,0,0),.067,.03,steel)
		var spokes=[5,6,9][c]
		for j in spokes:
			var a=TAU*j/spokes
			var axis=Vector3(0,cos(a),sin(a))
			box(wheel,Vector3(.188*s,0,0)+axis*r*.527,Vector3(.028,r*.891,.023 if race else .041),steel).rotation.x=a
			var fork=a+.143
			var offset=Vector3(0,cos(fork),sin(fork))*r*.672
			box(wheel,Vector3(.186*s,0,0)+offset,Vector3(.025,r*.59,.022),steel).rotation.x=fork+.23
			disc(wheel,Vector3(.212*s,0,0)+axis*.044,.011,.016,trim)
		for j in 34:
			var a=TAU*j/34
			box(wheel,Vector3(0,.388*cos(a),.388*sin(a)),Vector3(.271,.019,.045),rubber).rotation.x=a
	if ghost:
		var ice=material("60ebff",0,.3,.5)
		ice.transparency=BaseMaterial3D.TRANSPARENCY_ALPHA
		ice.albedo_color.a=.19
		for o in find_children("*","MeshInstance3D",true,false):o.material_override=ice
		plate.hide()
	batch(self,ghost)
	round_ends(end)
	# Scale the shell about the axle centre, leaving the tyres circular.
	var size=SIZE[kind]
	var crown=[.826,1.126,.683][kind]+.11
	var stretch=Vector3(size.y/2.114,(size.z-wheel_radius)/(crown+.293),1.)
	for obj in get_children():
		if obj is MeshInstance3D or obj is Label3D:
			obj.scale=stretch
			obj.position=obj.position*stretch+Vector3.UP*(wheel_radius-.69+.293*stretch.y)
	for w in wheels:batch(w,ghost)

# Wrap the fascia, lamp lenses and bumper around the same curved nose
# and tail. Apply the inverse transpose of the bend to the normals.
func round_ends(end):
	for obj in get_children():
		if not obj is MeshInstance3D:continue
		var arrays=obj.mesh.surface_get_arrays(0)
		var points=arrays[Mesh.ARRAY_VERTEX]
		var normals=arrays[Mesh.ARRAY_NORMAL]
		for i in points.size():
			var p=points[i]
			if absf(p.z)<end-.47:continue
			var u=clampf((absf(p.z)-end+.47)/.41,0.,1.)
			var f=u*u*(3.-2.*u)
			var dx=maxf(0.,absf(p.x)-.27)
			var dz=.328*dx*dx
			var n=normals[i]
			n.z/=1.-dz*6.*u*(1.-u)/.41
			n.x+=n.z*.656*dx*signf(p.x*p.z)*f
			normals[i]=n.normalized()
			points[i].z-=signf(p.z)*dz*f
		arrays[Mesh.ARRAY_VERTEX]=points
		arrays[Mesh.ARRAY_NORMAL]=normals
		var curved=ArrayMesh.new()
		curved.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES,arrays)
		obj.mesh=curved
func update_pose(a,brake,dt):
	position=Vector3(a.x,a.y,-a.d)
	rotation=Vector3(a.pitch,-a.yaw,a.roll)
	# The simulation measures ride height vertically, the mesh along the body normal.
	position.y+=minf(.17,.69*(1./maxf(.75,basis.y.y)-1.))*(1.-smoothstep(.0,.2,a.air))
	rear.emission_energy_multiplier=4. if brake else .96
	for i in 4:
		hubs[i].position.y=wheel_radius-.69+a.travel[i]
		hubs[i].rotation.y=-a.steer*.22 if i<2 else 0.
		wheels[i].rotate_x(-a.v*dt/wheel_radius)

# Batch rigid details per material, keeping wheel transforms independent.
func batch(parent,ghost):
	var groups={}
	for obj in parent.get_children():
		if not obj is MeshInstance3D:continue
		if obj.mesh is ArrayMesh:
			if ghost:obj.cast_shadow=GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
			continue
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
