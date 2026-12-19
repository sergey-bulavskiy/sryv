extends SceneTree

const Chase=preload("res://chase.gd")
const Sim=preload("res://motion.gd")

func _initialize():
	run.call_deferred()

func run():
	var camera:=Camera3D.new()
	root.add_child(camera)
	camera.near=.16
	var count:=0
	for freeride in [false,true]:
		for track in Sim.LENGTH.size():
			var a=Sim.new(track,1,freeride,413)
			for i in maxi(80,ceili(Sim.LENGTH[track]/41.)+1):
				a.x=270.*sin(i*.18)
				a.d=i*41.
				a.y=a.h(a.x,a.d)+.69+[0.,4.,24.,100.][i%4]
				a.v=[0.,193./3.6,100.][i%3]
				a.u=a.v*sin(i)*.6
				a.w=75.*cos(i)
				var pose:=Vector3(deg_to_rad(-38.),0.,deg_to_rad(20.)) if i%3==1 else Vector3(sin(i)*1.3,cos(i)*2.,sin(i*3.)*1.1)
				var body:=Transform3D(Basis.from_euler(pose),Vector3(a.x,a.y,-a.d))
				for view in 3:
					Chase.follow(camera,a,view,freeride,a.y,1./120.,body)
					for j in 17:
						var p:=body.origin.lerp(camera.position,j/16.)
						if p.y<a.h(p.x,-p.z)+.1:
							printerr("Terrain blocked view ",view," sample ",i)
							quit(1)
							return
					for j in 8:
						var corner:=body*(Chase.EXTENT*Vector3(1 if j&1 else -1,1 if j&2 else -1,1 if j&4 else -1))
						if not camera.is_position_in_frustum(corner):
							printerr("Lost body corner ",j," view ",view," sample ",i)
							quit(1)
							return
					count+=1
	print("CAMERA PASS ",count)
	quit()
