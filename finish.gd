extends Node3D

const ORANGE := Color("ff540b")
const WHITE := Color("fff9ed")
const INK := Color("10192a")
const HALF := 18.0
var _surface := SurfaceTool.new()

func build(sim):
	var x: float = sim.goal_x()
	var d: float = sim.LENGTH[sim.course]
	var base: float = sim.h(x,d)
	position = Vector3(x,base,-d)
	# Keep the entire opening clear over a banked finish.
	var top := 0.0
	for i in range(-18,19):
		top = maxf(top,sim.h(x+i,d)-base)
	var beam := top+12.0
	_surface.begin(Mesh.PRIMITIVE_TRIANGLES)
	_box(Vector3(0,beam,0),Vector3(40,4,1.8),INK)
	for edge in [-1,1]:
		_box(Vector3(0,beam+edge*1.95,0),Vector3(40,.3,2),ORANGE)
	for side in [-1.,1.]:
		var post: float = side*(HALF+1.)
		var foot: float = sim.h(x+post,d)-base-2.
		_box(Vector3(post,(foot+beam)*.5,0),Vector3(2,beam-foot,1.8),ORANGE)
		for y in [2.,3.,7.]:
			_box(Vector3(post,beam-y,0),Vector3(2.04,.45,1.86),WHITE)
		for row in 4:
			for col in 10:
				var p := Vector3(side*(9.5+col),beam-1.5+row,.92)
				_quad(p,Vector3.RIGHT,Vector3.UP,WHITE if (row+col)%2==0 else INK)
		for z in [0.,36.,78.,128.]:
			var fx: float = side*(22.+z*.105)
			_flag(Vector3(fx,sim.h(x+fx,d-z)-base,z),side,15. if z==0. else 7.)
	_beacon(beam+2.)
	var mat := StandardMaterial3D.new()
	mat.vertex_color_use_as_albedo = true
	mat.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	mat.cull_mode = BaseMaterial3D.CULL_DISABLED
	var structure := MeshInstance3D.new()
	structure.mesh = _surface.commit()
	structure.material_override = mat
	add_child(structure)
	_surface.clear()
	var label := Label3D.new()
	label.text = "Ф И Н И Ш"
	label.font_size = 192
	label.pixel_size = .016
	label.outline_size = 0
	label.position = Vector3(0,beam,.98)
	add_child(label)

func _face(a:Vector3,b:Vector3,c:Vector3,d:Vector3,tint:Color):
	_surface.set_color(tint)
	for v in [a,b,c,a,c,d]:
		_surface.add_vertex(v)

func _quad(p:Vector3,u:Vector3,v:Vector3,tint:Color):
	var a := p-(u+v)*.5
	_face(a,a+u,a+u+v,a+v,tint)

func _box(p:Vector3,size:Vector3,tint:Color):
	var axes := [Vector3.RIGHT*size.x,Vector3.UP*size.y,Vector3.BACK*size.z]
	for i in 3:
		for sign_ in [-.5,.5]:
			_quad(p+sign_*axes[i],axes[(i+1)%3],axes[(i+2)%3],tint.darkened([.22,.08,0.][i]))

func _flag(p:Vector3,side:float,height:float):
	_box(p+Vector3.UP*(height-1.)*.5,Vector3(.14,height+1.,.14),INK)
	for i in range(2,10):
		var a := p+Vector3.UP*height*i*.1
		var b := a+Vector3.UP*height*.1
		var span := Vector3(side,0,-.24)*height*.22
		_face(a,b,b+span*(.6+.04*(i+1)),a+span*(.6+.04*i),WHITE if i in [3,7,8] else ORANGE)

# A tethered striped balloon remains visible above the last ridge.
func _beacon(start:float):
	_box(Vector3(0,start+44.,0),Vector3(.065,88.,.065),INK)
	var center := Vector3(0,start+100.,0)
	for i in 32:
		var a := Vector3(cos(TAU*i/32.),0,sin(TAU*i/32.))
		var b := Vector3(cos(TAU*(i+1)/32.),0,sin(TAU*(i+1)/32.))
		for j in 16:
			var lo := PI*(j/16.-.5)
			var hi := lo+PI/16.
			var p := center+Vector3.UP*12.*sin(lo)
			var q := center+Vector3.UP*12.*sin(hi)
			_face(p+a*11.*cos(lo),p+b*11.*cos(lo),q+b*11.*cos(hi),q+a*11.*cos(hi),
				(WHITE if j in [5,6,9,10] else ORANGE).darkened(.35*(1.-sin(hi))*.5))
