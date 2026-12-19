extends RefCounted

# Allow for mirrors, wheel travel and bumpers on all three bodies.
const EXTENT=Vector3(1.23,1.22,2.61)

static func follow(camera:Camera3D,a,view:int,freeride:bool,cy:float,dt:float,body:Transform3D)->float:
	cy=lerpf(cy,body.origin.y+a.w*.075,minf(dt*12.,1.))
	camera.fov=55.+clampf(a.v,0.,100.)*.155
	var pull:=clampf(a.v/65.,0.,1.) if freeride and view!=2 else 0.
	var dist:float=[8.,13.,4.5][view]+pull*3.25
	var heading:=atan2(a.u,maxf(a.v,10.))
	var back:=Vector3(-.8*sin(heading),0.,1.)
	var lift:float=[3.5,6.4,2.1][view]+pull*1.98
	var clearance:float=[2.75,4.6,1.5][view]+pull*1.98
	var eye:=body.origin+back*dist
	eye.y=clampf(cy-body.origin.y,-.35,.35)+body.origin.y+lift
	# Keep the whole sight line above convex crests, including the near plane.
	for i in range(1,9):
		var t:=i/8.
		var p:=body.origin.lerp(eye,t)
		var floor_y:float=a.h(p.x,-p.z)+lerpf(.18,clearance,t)
		eye.y+=maxf(0.,floor_y-p.y)/t

	# Aim relative to the body, even if the snow ahead drops away in flight.
	var centered:=Basis.looking_at(body.origin-eye)
	var aspect:=camera.get_viewport().get_visible_rect().size.aspect()
	var tan_y:=tan(deg_to_rad(camera.fov*.5))*.90
	var tan_x:=tan_y*aspect
	var offset:=deg_to_rad([12.,13.,8.][view])
	var distance:=eye.distance_to(body.origin)
	var corners:=PackedVector3Array()
	for i in 8:
		var sign_vec:=Vector3(1 if i&1 else -1,1 if i&2 else -1,1 if i&4 else -1)
		var c:=centered.inverse()*(body.basis*(EXTENT*sign_vec))
		corners.append(c)
		offset=minf(offset,atan(tan_y)+atan2(c.y,distance-c.z))
	var tilt:=Basis(Vector3.RIGHT,maxf(0.,offset))
	var extra:=0.
	for c in corners:
		var q:=tilt.inverse()*(c+Vector3.FORWARD*distance)
		extra=maxf(extra,q.z+maxf(absf(q.x)/tan_x,absf(q.y)/tan_y))
	var orientation:=centered*tilt
	eye+=orientation.z*extra
	camera.transform=Transform3D(orientation,eye)
	return cy
