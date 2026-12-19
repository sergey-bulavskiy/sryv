extends SceneTree

const Sim=preload("motion.gd")

# A uniform slope isolates steering from banks, jumps and terrain changes.
class SteeringRun extends "motion.gd":
	func h(_a:float,s:float)->float:
		return -.3*s

func test_bank()->bool:
	for model in 3:
		for direction in [-1.,1.]:
			for airborne in [false,true]:
				var run:=SteeringRun.new(0,model)
				run.y=40. if airborne else .69
				run.pitch=atan(-.3)
				run.v=50.
				run.w=0. if airborne else -15.
				for i in 240:
					run.tick(1./120.,0.,0.,direction,false)
					if airborne:
						if absf(run.roll)>deg_to_rad(6.):return false
					else:
						if absf(run.roll-run.road_bank)>deg_to_rad(4.):return false
						for travel in run.travel:
							if travel<-.05:return false
	return true

func test_steering()->bool:
	var passed:=true
	for scenario in [[120.,1.,false],[300.,.65,false],[300.,1.,true]]:
		var run:=SteeringRun.new(0,0,true)
		run.v=scenario[0]/3.6
		run.w=-run.v*.3
		for i in 120:run.tick(1./120.,1.,0.,scenario[1],false)
		if (run.drift>.8)!=scenario[2]:return false
		if not scenario[2] and (run.rear_grip_factor<1. or absf(run.slip)>deg_to_rad(3.)):return false
	for model in 3:
		for direction in [-1.,1.]:
			var car:=SteeringRun.new(0,model,true)
			car.v=300./3.6
			car.w=-.3*car.v
			for i in 120:car.tick(1./120.,1.,0.,direction,false)
			if car.u*direction<5.:return false
			for i in 240:car.tick(1./120.,1.,0.,-direction,false)
			if car.u*direction> -3.:return false
	# Starting km/h and minimum lateral displacement in metres at 1 and 2 s.
	var cases:=[
		[0.,.65,4.4],[30.,1.2,6.],[60.,1.5,7.],[100.,1.9,8.5],
		[150.,2.4,11.],[200.,2.8,12.],[250.,3.1,14.],
		[280.,3.4,15.],[300.,3.5,16.],[320.,3.7,16.5]]
	for model in 3:
		for sample in cases:
			var speed:float=sample[0]
			for direction in [-1.,1.]:
				var a:=SteeringRun.new(0,model,true)
				a.v=speed/3.6
				a.w=-.3*a.v
				var first:=0.
				var peak_slip:=0.
				for i in 240:
					a.tick(1./120.,1.,0.,direction,false)
					peak_slip=maxf(peak_slip,absf(a.slip))
					if i==119:
						first=a.x*direction
				var second:float=a.x*direction
				for i in 360:
					a.tick(1./120.,1.,0.,0.,false)
					peak_slip=maxf(peak_slip,absf(a.slip))
				if first<sample[1] or second<sample[2] or peak_slip>deg_to_rad(7.) or absf(a.slip)>deg_to_rad(2.):
					printerr("model=%d speed=%d turn=%d 1s=%.2fm 2s=%.2fm slip=%.2f residual=%.2f"%[model,speed,direction,first,second,rad_to_deg(peak_slip),rad_to_deg(a.slip)])
					passed=false
	return passed

func test_rear_grip_recovery()->bool:
	for course in 3:
		var a=Sim.new(course,1,true)
		var peak_slip:=0.
		for i in 945:
			a.tick(1./120.,1.,0.,1. if i>=840 else 0.,i>=840)
			peak_slip=maxf(peak_slip,absf(a.slip))
		if not is_equal_approx(a.rear_grip_factor,.43):
			return false
		for i in 505:
			var previous:float=a.rear_grip_factor
			a.tick(1./120.,1.,0.,0.,false)
			peak_slip=maxf(peak_slip,absf(a.slip))
			var change:float=a.rear_grip_factor-previous
			if change<0. or change>.05 or a.rear_grip_factor>1.:
				return false
			if i==8 and (a.rear_grip_factor<.6 or a.rear_grip_factor>.85):
				return false
			if i==29 and not is_equal_approx(a.rear_grip_factor,1.):
				return false
		print(course," freeride handbrake peak=",rad_to_deg(peak_slip)," residual=",rad_to_deg(a.slip))
		if peak_slip<deg_to_rad(3.) or peak_slip>deg_to_rad(12.) or absf(a.slip)>.02:
			return false
	return true

func steer_to_gate(a)->float:
	var target:float=a.goal_x()*smoothstep(80.,a.LENGTH[a.course]-300.,a.d+90.)
	return clampf((target-a.x-1.42*a.u)*.12,-1.,1.)

func test_gates()->bool:
	for t in Sim.LENGTH.size():
		for offset in [-19.,-17.99,0.,17.99,19.]:
			var a=Sim.new(t,0)
			a.d=a.LENGTH[t]-.2
			a.x=a.goal_x()+offset
			a.y=a.h(a.x,a.d)+.69
			a.v=60.
			a.drive(1./120.,1.,0.,0.,false)
			if a.finished!=(absf(offset)<18.):return false
			if not a.finished:
				if a.misses!=1 or a.d!=a.LENGTH[t]-330.:return false
				for f in 2500:
					a.drive(1./120.,1.,0.,steer_to_gate(a),false)
					if a.finished:break
				if not a.finished or a.misses!=1:return false
		# Even from the widest retry offset, a keyboard-only driver should
		# have time to get back between the posts without another reset.
		for model in 3:
			for side in [-1.,1.]:
				var retry:=Sim.new(t,model)
				retry.d=retry.goal-.1
				retry.x=retry.gate_x+side*250.
				retry.y=retry.h(retry.x,retry.d)+.69
				retry.v=60.
				retry.drive(1./120.,1.,0.,0.,false)
				if retry.misses!=1 or not is_equal_approx(retry.x,retry.gate_x+side*55.):return false
				var turn:=0.
				for i in 2700:
					if i%12==0:
						var err:=retry.gate_x-retry.x-1.42*retry.u
						turn=signf(err) if absf(err)>1. else 0.
					retry.drive(1./120.,1.,0.,turn,false)
					if retry.finished or retry.misses>1:break
				if not retry.finished or retry.misses!=1:return false
	print("GATES PASS")
	return true

func test_terrain(t:int)->bool:
	var one:=Sim.new(t,0,true,817)
	var two:=Sim.new(t,0,true,752)
	var fixed:=Sim.new(t,0,false,817)
	var other:=Sim.new(t,0,false,752)
	var variation:=0.
	for i in 90:
		var d:=100.*i
		if fixed.h(20.,d)!=other.h(20.,d):return false
		var height:=one.h(20.,d)
		if not is_finite(height):return false
		variation=maxf(variation,absf(height-two.h(20.,d)))
		if absf(one.h(20.,d+.01)-height)>.03:return false
		# Evict the last noise cells, then revisit the same point.
		one.h(-752.,d+1800.)
		if one.h(20.,d)!=height:return false
	return variation>=10.

func _initialize():
	if not test_gates():
		printerr("Finish gate test failed")
		quit(1)
		return
	for t in Sim.LENGTH.size():
		if not test_terrain(t):
			printerr("Terrain seed or continuity failed on course ",t)
			quit(1)
			return
	print("TERRAIN PASS ",Sim.LENGTH.size()," courses")
	if not test_bank():
		printerr("Excessive bank or unloaded wheel at 180 km/h")
		quit(1)
		return
	if not test_steering():
		printerr("Steering failed")
		quit(1)
		return
	if not test_rear_grip_recovery():
		printerr("Freeride rear grip recovery failed")
		quit(1)
		return
	for t in Sim.LENGTH.size():
		for c in 3:
			var a=Sim.new(t,c,true)
			var jump=0.
			var gap=100.
			var drop=0.
			var touchdown=0.
			var window=0
			for i in 14500:
				a.tick(1./120.,1.,0.,0.,false)
				jump=maxf(jump,a.air)
				gap=minf(gap,a.y-a.h(a.x,a.d))
				if a.landing>0. and window==0:
					touchdown=a.v
					window=60
				if window>0:
					window-=1
					drop=maxf(drop,touchdown-a.v)
			print(t,c," freeride d %.0f v %.1f jump %.2f gap %.2f loss %.1f"%[a.d,a.peak*3.6,jump,gap,drop*3.6])
			if a.d<5500 or gap<.4 or jump<.6 or jump>3.5 or drop>6.:quit(1);return
	for t in Sim.LENGTH.size():
		for c in 3:
			var a=Sim.new(t,c)
			var bonuses:=0
			var combo:=0
			var peak:=0.
			var gap:=100.
			for i in 24000:
				a.drive(1./120.,1.,0.,steer_to_gate(a),false)
				if a.flow_time==a.FLOW_WINDOW:bonuses+=1
				combo=maxi(combo,a.flow)
				peak=maxf(peak,a.air)
				gap=minf(gap,a.y-a.h(a.x,a.d))
				if a.finished or a.misses:break
			print(t,c," %.1fs  %.1f km/h  bonuses %d chain %d air %.2f gap %.2f"%[a.clock,a.v*3.6,bonuses,combo,peak,gap])
			if not a.finished or a.misses or gap<.4 or bonuses<3 or combo<2 or peak<.30 or peak>3.5:quit(1);return
	for hand in [false,true]:
		var a=Sim.new()
		var peak=0.
		for i in 1450:
			var steer=1. if i>=840 and i<945 else 0.
			a.tick(1./120.,1.,0.,steer,hand and steer>0)
			peak=maxf(peak,absf(rad_to_deg(a.slip)))
		print("hand=",hand," peak=",peak," residual=",rad_to_deg(a.slip)," x=",a.x)
		if absf(a.slip)>.02 or peak>12. or peak<(3. if hand else .5):quit(1);return
	for t in Sim.LENGTH.size():
		for turn in [-1.,1.]:
			var a=Sim.new(t,1)
			var gap=10.
			var jump=0.
			var loss=0.
			for i in 32000:
				a.tick(1./120.,1.,0.,turn if i>360 else 0.,false)
				gap=minf(gap,a.y-a.h(a.x,a.d))
				jump=maxf(jump,a.air)
				loss=maxf(loss,a.peak-a.v)
				if a.d>=a.LENGTH[t]:break
			print(t," side=",turn," x=%.1f gap=%.2f jump=%.2f loss=%.1f d=%.1f"%[a.x,gap,jump,loss,a.d])
			if a.d<a.LENGTH[t] or turn*a.x<900. or gap<.4 or jump>4.5:quit(1);return
	quit()
