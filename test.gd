extends SceneTree

func test_rear_grip_recovery()->bool:
	for course in 3:
		var a=preload("motion.gd").new(course,1,true)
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

func _initialize():
	if not test_rear_grip_recovery():
		printerr("Freeride rear grip recovery failed")
		quit(1)
		return
	for t in 3:
		for c in 3:
			var a=preload("motion.gd").new(t,c,true)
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
			if a.d<5500 or gap<.4 or jump<.6 or jump>3. or drop>6.:quit(1);return
	for t in 3:
		for c in 3:
			var a=preload("motion.gd").new(t,c)
			var loss=0.
			var drift=0.
			var peak=0.
			var gap=100.
			for i in 15000:
				a.tick(1./120.,1.,0.,0.,false)
				loss=maxf(loss,a.peak-a.v)
				drift=maxf(drift,absf(a.x))
				peak=maxf(peak,a.air)
				gap=minf(gap,a.y-a.h(a.x,a.d))
				if a.d>=a.LENGTH[t]:break
			print(t,c," %.1fs  %.1f km/h  loss %.2f drift %.2f air %.2f gap %.2f"%[a.clock,a.v*3.6,loss*3.6,drift,peak,gap])
			if a.d<a.LENGTH[t] or gap<.4 or drift>30 or loss>8. or peak<.30 or peak>1.3:quit(1);return
	for hand in [false,true]:
		var a=preload("motion.gd").new()
		var peak=0.
		for i in 1450:
			var steer=1. if i>=840 and i<945 else 0.
			a.tick(1./120.,1.,0.,steer,hand and steer>0)
			peak=maxf(peak,absf(rad_to_deg(a.slip)))
		print("hand=",hand," peak=",peak," residual=",rad_to_deg(a.slip)," x=",a.x)
		if absf(a.slip)>.02 or peak>12. or peak<(3. if hand else .5):quit(1);return
	for t in 3:
		for turn in [-1.,1.]:
			var a=preload("motion.gd").new(t,1)
			var gap=10.
			var jump=0.
			var loss=0.
			for i in 10500:
				a.tick(1./120.,1.,0.,turn if i>360 else 0.,false)
				gap=minf(gap,a.y-a.h(a.x,a.d))
				jump=maxf(jump,a.air)
				loss=maxf(loss,a.peak-a.v)
				if a.d>=a.LENGTH[t]:break
			print(t," side=",turn," x=%.1f gap=%.2f jump=%.2f loss=%.1f d=%.1f"%[a.x,gap,jump,loss,a.d])
			if a.d<a.LENGTH[t] or turn*a.x<900. or gap<.4 or jump>2.5:quit(1);return
	quit()
