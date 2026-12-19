extends SceneTree

class Ramp extends "motion.gd":
	var grade:=-.3
	var bank:=0.
	func h(a:float,s:float)->float:
		return grade*s+bank*a

const DT:=1./120.

func land(car:Ramp,impact:=2.,tilt:=0.,slide:=0.,speed:=40.,duration:=.5) -> void:
	car.x=0.
	car.d=0.
	car.y=.69
	car.pitch=atan(car.grade)+tilt
	car.roll=atan(car.bank)
	car.air=duration
	car.u=slide
	car.v=speed
	car.w=car.grade*speed+car.bank*slide-impact
	car.tick(DT,0.,0.,0.,false)

func check_landings()->bool:
	var car:=Ramp.new()
	for level in [1,2,3,3]:
		land(car)
		var gain:float=1.25+.75*level
		if car.flow!=level or car.v<40.+gain or car.flow_bonus!=gain:return false
		car.tick(DT,0.,0.,0.,false)
		if car.flow!=level or car.v>40.5+gain:return false
	car.flow_time=DT
	car.tick(DT,0.,0.,0.,false)
	if car.flow!=0 or car.flow_bonus!=0.:return false
	land(car,2.,0.,0.,110.)
	if car.flow_bonus!=2. or car.v<112.:return false
	land(car,2.,0.,0.,120.)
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

func check_momentum()->bool:
	for control in ["brake","hand","rise","impact","steer"]:
		var car:=Ramp.new()
		car.grade=-.08
		land(car,2.,0.,0.,80.,.16)
		if car.flow!=1 or car.flow_speed!=82.:return false
		# Coast on level snow well beyond the combo timer.
		car.grade=0.
		car.pitch=0.
		car.y=.69
		car.w=0.
		for i in 1080:car.tick(DT,0.,0.,0.,false)
		if car.flow!=1 or not is_equal_approx(car.flow_time,1.):return false
		for i in 360:car.tick(DT,0.,0.,0.,false)
		if car.flow!=0 or car.flow_speed!=82. or car.v!=82.:return false
		match control:
			"rise":
				car.grade=.2
				car.d=0.
				car.pitch=atan(car.grade)
				car.w=car.grade*car.v
				car.tick(DT,0.,0.,0.,false)
				if car.v>=82. or car.flow_speed!=car.v:return false
			"impact":
				land(car,10.,0.,0.,82.)
				if car.flow_speed!=0.:return false
			"steer":
				for i in 60:car.tick(DT,0.,0.,1.,false)
				if car.u<=0. or car.yaw<=0. or car.flow_speed<=0.:return false
			_:
				car.tick(DT,0.,1. if control=="brake" else 0.,0.,control=="hand")
				if car.flow_speed!=0. or car.v>=82.:return false
	return true

# Both axles can strike first. Measure overshoot beyond the grade rather
# than counting the initial tilt itself as rebound.
func check_rebound()->bool:
	for model in 3:
		for angle in [-20.,-12.,0.,12.,20.]:
			for impact in [4.,9.,16.]:
				var a:=Ramp.new(0,model)
				var slope:=atan(a.grade)
				a.air=.57
				a.pitch=slope+deg_to_rad(angle)
				a.v=50.
				a.y=.69+absf(sin(a.pitch)-sin(slope))*a.BASE[model]
				a.w=a.grade*a.v-impact
				for f in 100:
					a.tick(DT,0.,0.,0.,false)
					if (slope-a.pitch)*signf(angle)>deg_to_rad(3.):return false
					if f>25 and a.y-a.h(a.x,a.d)>.77:return false
					if f>65 and absf(a.pitch-slope)>deg_to_rad(2.):return false
	return true

func check_controls()->bool:
	var right:=Ramp.new()
	var left:=Ramp.new()
	for car in [right,left]:
		car.y=20.
		car.v=40.
	for i in 60:
		right.tick(DT,1.,0.,1.,false)
		left.tick(DT,0.,1.,-1.,false)
	return right.pitch<-.43 and left.pitch>-.15 and right.roll<-.03 and left.roll>.03 \
		and right.yaw>.08 and left.yaw<-.08 and right.u==0. and left.u==0. \
		and right.v==left.v and right.w==left.w

func check_air_steering()->bool:
	for side in [-1.,1.]:
		for duration in [12,240]:
			var assisted:=Ramp.new()
			var free:=Ramp.new()
			var hand:=Ramp.new()
			free.tuning.air_assist=0.
			for car in [assisted,free,hand]:
				car.v=60.
				car.y=180.
			for i in 240:
				var turn:float=side if i<duration else 0.
				for car in [assisted,free,hand]:
					car.tick(DT,1.,0.,turn,car==hand)
				if not is_equal_approx(free.yaw,hand.yaw):return false
				if assisted.u!=free.u or assisted.v!=free.v or assisted.w!=free.w:return false
				if i==59 and assisted.yaw*side<.02:return false
			if duration==12:
				# A quick tap must remain available for fine corrections.
				if not is_equal_approx(assisted.yaw,free.yaw):return false
			else:
				if absf(assisted.slip)>deg_to_rad(12.) or absf(free.slip)<deg_to_rad(30.):return false
				if assisted.yaw*side<.14:return false
	return true

class SnowLip extends "motion.gd":
	func h(_x:float,s:float)->float:
		return -.23*s-3.*tanh((s-82.)/12.)

func check_suspension()->bool:
	var boosted:=Ramp.new()
	boosted.powered_jump=true
	land(boosted)
	if boosted.flow!=2 or boosted.powered_jump:return false
	for speed in [32.,50.,72.]:
		var heights:=[]
		for mode in 3:
			var a:=SnowLip.new()
			a.v=speed
			a.w=-speed*.23
			var released:=false
			var peak:=0.
			var impulses:=0
			for i in 720:
				if mode==2 and a.at_lip:released=true
				a.drive(DT,1.,0.,0.,false,mode>0 and not released)
				if a.pop_time==.52:impulses+=1
				peak=maxf(peak,a.y-.69-a.h(a.x,a.d))
			if impulses!=(1 if mode==2 else 0):return false
			heights.append(peak)
		print("Lip ",speed," m/s  ordinary, held, released ",heights)
		if heights[1]+.5>=heights[0] or heights[2]>6.:return false
		if heights[2]<heights[0]+1.:return false
	var flat:=Ramp.new()
	flat.grade=0.
	flat.v=40.
	flat.pitch=0.
	for i in 120:flat.tick(DT,1.,0.,0.,false,true)
	if flat.compression<.95 or flat.at_lip:return false
	flat.tick(DT,1.,0.,0.,false,false)
	if flat.pop_time>0. or flat.compression>0.:return false
	flat.y=40.
	for i in 50:flat.tick(DT,1.,0.,0.,false,true)
	return flat.air>0. and flat.compression==0.

func _init():
	if not check_suspension():
		printerr("Active suspension failed")
		quit(1)
	elif not check_landings():
		printerr("Flow landing checks failed")
		quit(1)
	elif not check_momentum():
		printerr("Flow momentum checks failed")
		quit(1)
	elif not check_rebound():
		printerr("Suspension rebound failed")
		quit(1)
	elif not check_controls() or not check_air_steering():
		printerr("Air control checks failed")
		quit(1)
	else:
		print("FLOW PASS")
		quit()
