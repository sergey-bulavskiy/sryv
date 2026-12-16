extends SceneTree

class Ramp extends "motion.gd":
	var grade:=-.3
	var bank:=0.
	func h(a:float,s:float)->float:
		return grade*s+bank*a

const DT:=1./120.

func land(car:Ramp,impact:=2.,tilt:=0.,slide:=0.,speed:=40.) -> void:
	car.x=0.
	car.d=0.
	car.y=.69
	car.pitch=atan(car.grade)+tilt
	car.roll=atan(car.bank)
	car.air=.5
	car.u=slide
	car.v=speed
	car.w=car.grade*speed+car.bank*slide-impact
	car.tick(DT,0.,0.,0.,false)

func check_landings()->bool:
	var car:=Ramp.new()
	for level in [1,2,3,3]:
		land(car)
		if car.flow!=level or car.v<41. or car.flow_bonus>2.:return false
		car.tick(DT,0.,0.,0.,false)
		if car.flow!=level or car.v>42.5:return false
	car.flow_time=DT
	car.tick(DT,0.,0.,0.,false)
	if car.flow!=0 or car.flow_bonus!=0.:return false
	land(car,2.,0.,0.,110.)
	if car.flow_bonus!=0.:return false
	for grade in [0.,-.04,.2]:
		car.grade=grade
		land(car)
		if car.flow!=0 or car.flow_bonus!=0. or car.v>40.:return false
	car.grade=-.3
	for sample in [[10.,0.,0.],[2.,.32,0.],[2.,0.,16.]]:
		land(car)
		if car.flow!=1:return false
		land(car,sample[0],sample[1],sample[2])
		if car.flow!=0 or car.flow_bonus!=0.:return false
	# A steep bank alone does not count as a descent along the trajectory.
	car.grade=0.
	car.bank=.3
	land(car)
	return car.flow==0 and car.last_jump>.4

func check_controls()->bool:
	var right:=Ramp.new()
	var left:=Ramp.new()
	for car in [right,left]:
		car.y=20.
		car.v=40.
	for i in 60:
		right.tick(DT,1.,0.,1.,false)
		left.tick(DT,0.,1.,-1.,false)
	return right.pitch<-.32 and left.pitch>-.26 and right.roll<-.03 and left.roll>.03 \
		and right.yaw>.03 and left.yaw<-.03 and right.u==0. and left.u==0. \
		and right.v==left.v and right.w==left.w

func _init():
	if not check_landings():
		printerr("Flow landing checks failed")
		quit(1)
	elif not check_controls():
		printerr("Air control checks failed")
		quit(1)
	else:
		print("FLOW PASS")
		quit()
