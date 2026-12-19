extends "terrain.gd"

const MASS = [1360.,1780.,1210.]
const BASE = [1.325,1.4985,1.242]
const HALF_TRACK = [.8395,.851,.769]
var patch:=PackedFloat64Array([0.,0.,0.,0.])
var tuning:Dictionary=preload("handling.gd").new().values
var drift:=0.
var model:int
var x:=0.
var d:=0.
var y:=0.
var v:=0.
var u:=0.
var w:=0.
var pitch:=0.
var roll:=0.
var yaw:=0.
var spin:=0.
var pitch_rate:=0.
var roll_rate:=0.
var road_bank:=0.
var steer:=0.
var slip:=0.
var air:=0.
var flight:=0.
var landing:=0.
var damping_time:=0.
var held_throttle:=false
var compression:=0.
var at_lip:=false
var pop_time:=0.
var powered_jump:=false
var recharge:=0.
var press_time:=0.
var travel:=[0.,0.,0.,0.]
var clock:=0.
var peak:=0.
var grip:=0.
var rear_grip_factor:=1.
var last_jump:=0.
var flow:=0
var flow_time:=0.
var flow_bonus:=0.
var flow_speed:=0.
const FLOW_WINDOW:=10.

var finished:=false
var misses:=0
var recovery:=0.
func _init(t=0,c=0,open=false,number:=0):
	super(t,open,number)
	model=c
	y=h(0.,0.)+.69
	pitch=atan((h(0.,1.)-h(0.,-1.))*.5)

func clear_flow():
	flow_speed=0.
	end_combo()

func end_combo():
	flow=0
	flow_time=0.
	flow_bonus=0.

# Evaluate the loaded contact patch before the suspension absorbs the impact.
func touchdown(sx:float,sd:float,cs:float,sn:float):
	var speed:=sqrt(u*u+v*v)
	var grade:=(sx*u+sd*v)/maxf(speed,1.)
	var impact:=(grade*speed-w)/sqrt(1.+sx*sx+sd*sd)
	var target:=atan(sd*cs+sx*sn)
	var tilt:=pitch-target
	var bank:=roll-atan((sx*cs-sd*sn)*cos(target))
	if impact>9.4 or impact>speed*.24:
		clear_flow()
		return
	if air<.15 or speed<12. or grade>-.06 or impact<0. \
			or tilt*tilt+bank*bank>.30*.30 or absf(slip)>.27:
		end_combo()
		return
	flow=mini(3,flow+(2 if powered_jump and air>=.3 else 1))
	flow_time=FLOW_WINDOW
	# Add speed along the slope without increasing normal impact or steering the car.
	flow_bonus=clampf(120.-speed,0.,1.25+.75*flow)
	u+=u/speed*flow_bonus
	v+=v/speed*flow_bonus
	w+=grade*flow_bonus
	if flow_bonus>0.:flow_speed=v

func tick(dt:float,gas:float,brake:float,turn:float,hand:bool,press:=false):
	var m:float=MASS[model]
	var base:float=BASE[model]
	var lift:=0.
	var tx:=0.
	var tz:=0.
	var downhill:=0.
	var across:=0.
	var bank_slope:=0.
	var grade_slope:=0.
	var load:=[0.,0.]
	var cs:=cos(yaw)
	var sn:=sin(yaw)
	var stiffness:float=[94.,77.,111.][model]
	var sag:=9.81/stiffness
	# Project the wheelbase and track onto the snow in the body's actual pose.
	# Eight shared samples supply all four contact heights and second-order
	# one-sided derivatives along both axles and along both sides of the car.
	var half_track:float=HALF_TRACK[model]
	var pc:=cos(pitch)
	var ps:=sin(pitch)
	var rc:=cos(roll)
	var rs:=sin(roll)
	var front_x:=base*sn*pc
	var front_d:=base*cs*pc
	var right_x:=half_track*(cs*rc-sn*ps*rs)
	var right_d:=half_track*(-sn*rc-cs*ps*rs)
	var mid_front:=h(x+front_x,d+front_d)
	var mid_rear:=h(x-front_x,d-front_d)
	var mid_left:=h(x-right_x,d-right_d)
	var mid_right:=h(x+right_x,d+right_d)
	patch[0]=h(x+front_x-right_x,d+front_d-right_d)
	patch[1]=h(x+front_x+right_x,d+front_d+right_d)
	patch[2]=h(x-front_x-right_x,d-front_d-right_d)
	patch[3]=h(x-front_x+right_x,d-front_d+right_d)
	for i in 4:
		var side:=half_track if i%2 else -half_track
		var f:=base if i<2 else -base
		var mid_axle:=mid_front if i<2 else mid_rear
		var mid_side:=mid_right if i%2 else mid_left
		var along:=(3.*patch[i]-4.*mid_side+patch[i^2])/(2.*f*pc)
		var cross:=((3.*patch[i]-4.*mid_axle+patch[i^1])/(2.*side)+along*ps*rs)/rc
		var sx:=cross*cs+along*sn
		var sd:=along*cs-cross*sn
		bank_slope+=cross*.25
		grade_slope+=along*.25
		var comp:=.69+sag+patch[i]-y-f*ps-side*pc*rs
		travel[i]=clampf(comp-sag,-sag,.205)
		if comp<=0.:continue
		var fore:=f*pc-side*ps*rs
		var speed:=sx*u+sd*v-w+spin*(cross*fore-along*side*rc)
		speed-=pitch_rate*(fore+along*(f*ps+side*pc*rs))
		speed-=roll_rate*side*(rc*(pc+along*ps)+cross*rs)
		var damper:=speed*(8.4 if speed>0 else 13.2)
		# Active suspension shortens the loaded rest length, keeping wheel centres on the snow.
		comp-=.068*compression
		var bump:=maxf(0.,comp-sag-.135)
		var force:=clampf(stiffness*comp+damper+4300.*bump*bump,0.,110.)*.25
		lift+=force
		load[i>>1]+=force
		tx+=force*f
		tz+=force*side
		downhill-=sd*force
		across-=sx*force
	recharge=maxf(0.,recharge-dt)
	pop_time=maxf(0.,pop_time-dt)
	at_lip=false
	var pin:=0.
	if press or compression>0.:
		var usable:=v>11. and not hand and brake<=0. and recharge<=0. and damping_time<.18
		if usable and air<.065 and compression>.28:
			# Look along the velocity vector for a convex break in the slope.
			var ahead:=clampf(v*.50,8.,37.)
			var offset:=ahead*u/v
			var bend:=(2.*h(x,d)-h(x-offset,d-ahead)-h(x+offset,d+ahead))/ahead
			at_lip=bend>.043
		if press and usable:
			press_time+=dt
			if lift>.05 and air<.05:
				compression=minf(1.,compression+dt*clampf(lift/8.,.45,1.55)/.54)
			if air<.35:
				pin=compression*clampf(9.81-lift,0.,8.)
			else:
				compression=0.
				press_time=0.
		else:
			press_time=0.
			if at_lip:
				# Release once. Only the vertical component changes at takeoff.
				w+=compression*3.65
				powered_jump=compression>=.7
				pop_time=.52
				recharge=.85
			compression=0.
			at_lip=false
	damping_time=maxf(0.,damping_time-dt)
	landing=move_toward(landing,0.,dt*3.)
	steer=lerpf(steer,turn,1.-exp(-dt*1.08*tuning.response))
	var lateral:=u*cs-v*sn
	var forward:=maxf(0.,v*cs+u*sn)
	slip=atan2(lateral,maxf(forward,6.))
	var gain:=lerpf(.54,1.,smoothstep(4.,14.,forward))
	var angle:float=steer*(.04+.42/(1.+forward*forward*.006))*(1. if hand else 1.085*tuning.steering*gain)
	var ax:=0.
	var ay:=0.
	if flow>0:
		flow_time-=dt
		if flow_time<=0.:end_combo()
	if lift>.05:
		if air<.001 and pop_time<=0.:powered_jump=false
		held_throttle=gas>.5
		road_bank=atan(bank_slope*pc)
		if brake>0. or hand:clear_flow()
		if air>.14:
			damping_time=.48
			last_jump=air
			landing=minf(1.,air)
			if brake<=0. and not hand:
				touchdown(-across/lift,-downhill/lift,cs,sn)
		if air>0.:powered_jump=false
		air=0.
		var mu:float=GRIP[course]*(.97+.03*cos(.037*d+.23*x))
		grip=mu
		# Release braking immediately, then rebuild rear traction on snow.
		var recovery_step:float=(1.-tuning.handbrake_grip)*dt/tuning.recovery
		var sharp:=smoothstep(tuning.drift_steer,1.,absf(steer))
		var fast:=smoothstep(tuning.drift_kmh,tuning.drift_kmh+45.,forward*3.6)
		drift=move_toward(drift,sharp*fast if not hand and tuning.drift_grip<1. else 0.,dt*3.)
		var target_grip:=lerpf(1.,tuning.drift_grip,drift)
		rear_grip_factor=tuning.handbrake_grip if hand else move_toward(rear_grip_factor,target_grip,recovery_step)
		# Extra lateral bite at speed. Keep handbrake slides and airborne motion free.
		var bite:=clampf(inverse_lerp(tuning.handbrake_grip,1.,rear_grip_factor),0.,1.)
		var assist:=absf(steer)*(.65+.85*smoothstep(8.,40.,forward))*bite
		# Axle slip angles, friction circle and reduced rear grip under braking.
		for i in 2:
			var lever:=base if i==0 else -base
			var cap:=minf(load[i],8.)*mu
			var drive:float=gas*[5.4,4.9,6.1][model]*.5/(1.+forward*.018)-brake*(4.4 if i==0 else 3.1)
			if i==1:
				cap*=rear_grip_factor
				if hand:
					drive=-cap*.78
			var longitudinal:=clampf(drive,-.92*cap,.86*cap)
			var limit:=sqrt(maxf(0.,cap*cap-longitudinal*longitudinal*.72))
			# Retain a steering response over lightly loaded crests, only on contacting tyres.
			var contact:=smoothstep(.0,.35,load[i])
			limit+=assist*maxf(limit,contact*mu*4.2*smoothstep(20.,50.,forward))
			limit*=lerpf(1.,tuning.grip,bite)
			if i==1:limit*=lerpf(1.,1.16-drift*.22,bite)
			var alpha:=atan2(lateral+spin*lever,maxf(forward,4.))-(angle if i==0 else 0.)
			var corner:=-limit*tanh(alpha*(15. if i==0 else 17.))*minf(1.,forward*.4)
			ax+=longitudinal
			ay+=corner
			spin+=corner*lever*dt/1.82
		# Mild steering return and stability assistance at large slip angles.
		spin+=dt*(slip*(1.9 if hand else 4.1)-spin*2.1-yaw*1.35)
	else:
		air+=dt
		flight+=dt
		# Air controls change attitude only. Positive turn lowers the right side.
		# Steer relative to the flight path. A long key press should settle
		# at a small yaw offset instead of winding the car up to the lock.
		# Neither torque changes the velocity vector in mid-air.
		var free_spin:=1.34*turn-3.4*spin
		var aligned_spin:=2.45*turn+14.*slip-6.6*spin
		var alignment:float=tuning.air_assist*smoothstep(.055,.175,absf(slip))
		spin+=dt*(free_spin if hand else lerpf(free_spin,aligned_spin,alignment))
		if gas<.5 or brake>.5:held_throttle=false
		# Carrying throttle over a crest shouldn't force a nosedive.
		var pitch_input:=brake-gas
		if held_throttle:pitch_input=clampf((atan2(w,maxf(v,1.))-pitch)*1.8,-.4,.4)
		pitch_rate+=dt*(2.45*pitch_input-4.1*pitch_rate)
		# A held key sets a small target bank rather than adding roll indefinitely.
		var air_bank:=lerpf(road_bank,clampf(road_bank,-.16,.16),smoothstep(.0,.68,air))
		var clearance:=y-.69-(patch[0]+patch[1]+patch[2]+patch[3])*.25
		var approach:=smoothstep(.10,.30,air)*(1.-smoothstep(.2,4.5,clearance))
		air_bank=lerpf(air_bank,clampf(atan(bank_slope*pc),-.60,.60),approach*.74)-turn*.098
		var stabilize:=smoothstep(.02,.10,absf(roll-road_bank)+absf(turn))
		roll_rate+=dt*(25.*(air_bank-roll)*stabilize-roll_rate*lerpf(2.98,7.,stabilize))
	spin=clampf(spin,-.68,.68)
	yaw=clampf(yaw+dt*spin,-.65,.65)
	if absf(yaw)>=.65 and yaw*spin>0.:spin=0.
	pitch_rate+=dt*((tx+.49*ax)/1.85-.44*pitch_rate)
	if lift>.05:
		# Resist roll relative to the snow, not relative to the horizon.
		var cornering:=smoothstep(0.,.35,absf(steer))
		var anti_roll:=(72.*(road_bank-roll)-8.42*roll_rate)*cornering
		var transfer:=clampf(ay*lerpf(.5,.245,cornering),-3.6,3.6)
		roll_rate+=dt*((tz+transfer)/.91+anti_roll-.58*roll_rate)
	# On touchdown the first loaded axle can briefly carry the whole impact.
	# Follow the four-patch grade with a critically damped response instead
	# of feeding that impulse straight into body rotation.
	var damping:=smoothstep(0.,.24,damping_time)
	if damping>0. and air<.06:
		var target_rate:=clampf(8.*(atan(grade_slope)-pitch),-1.05,1.05)
		pitch_rate=lerpf(pitch_rate,target_rate,damping*(1.-exp(-dt*36.)))
		var limit:=lerpf(4.,1.15,damping)
		pitch_rate=clampf(pitch_rate,-limit,limit)
		roll_rate=lerpf(roll_rate,clampf(8.*(atan(bank_slope*pc)-roll),-1.,1.),damping*(1.-exp(-dt*28.)))
	pitch=clampf(pitch+dt*pitch_rate,-.91,.91)
	# Never feed an impossible angular rate back to the wheel dampers.
	if absf(pitch)>=.91 and pitch*pitch_rate>0.:pitch_rate=0.
	roll=clampf(roll+dt*roll_rate,-1.03,1.03)
	if absf(roll)>=1.03 and roll*roll_rate>0.:roll_rate=0.
	var drag:=((.00070 if freeride else .00088)*1360./m+.00018)*v*v+.23
	# Keeping the active suspension loaded trades speed for a lower line.
	var scrub:=compression*smoothstep(.6,1.35,press_time)*minf(2.2,v*.036) if lift>.05 else 0.
	var driven:=v+dt*(ax*cs-ay*sn+downhill-scrub)
	# Only cancel drag. Never undo a loss from the terrain or tyres.
	v=maxf(0.,maxf(driven-dt*drag,minf(driven,flow_speed)))
	flow_speed=minf(flow_speed,v)
	u+=dt*(ay*cs+ax*sn+across*.43-.075*u)
	# High-speed aerodynamic load limits long, uncontrollable flights.
	var downforce:=(.0012*(v*v+u*u)+.62*maxf(0.,w+v*.28))*smoothstep(.48,1.05,air)
	# Steep banks can launch the car almost vertically. Damp that component
	# progressively, leaving the short hops used for flow untouched.
	var settle:=smoothstep(.65,1.65,air)*(24.+2.15*maxf(0.,w+.35*v))
	settle+=smoothstep(1.65,2.4,air)*8.
	# Limit only unusually steep departures relative to the fall line.
	# Bleed off the excess close to launch, without a late downward kick.
	var climb:=maxf(0.,w+v*descent-16.)
	var lift_drag:=.026*climb*climb*smoothstep(.10,.55,air)
	w+=dt*(lift-9.81-downforce-settle-lift_drag-pin)
	if damping>0. and lift>.05:
		var ground_speed:=grade_slope*(v*cs+u*sn)+bank_slope*lateral
		w=lerpf(w,minf(w,ground_speed+.85),damping)
	y+=w*dt
	x+=dt*u
	d+=dt*v
	# End of bump-stop travel. Absorb remaining inward velocity relative to the snow.
	var floor_y:=h(x,d)+.405
	if y<floor_y:
		var surface_speed:=(h(x+dt*u,d+dt*v)+.405-floor_y)/dt
		y=floor_y
		w=maxf(w,surface_speed)
		pitch_rate*=.42
		roll_rate*=.42
	clock+=dt
	peak=maxf(peak,v)

func drive(dt:float,gas:float,brake:float,turn:float,hand:bool,press:=false):
	if finished:return
	if recovery>0.:
		clock+=dt
		recovery=maxf(0.,recovery-dt)
		return
	var before:=Vector2(x,d)
	tick(dt,gas,brake,turn,hand,press)
	if freeride or d<LENGTH[course]:return
	var crossing:=lerpf(before.x,x,clampf((LENGTH[course]-before.y)/maxf(.00001,d-before.y),0.,1.))
	if absf(crossing-goal_x())<=18.:
		finished=true
		return
	# No reverse gear on a downhill run. Offer another approach and keep the clock.
	misses+=1
	clear_flow()
	recovery=.85
	d=LENGTH[course]-330.
	x=goal_x()+clampf(x-goal_x(),-55.,55.)
	y=h(x,d)+.69
	pitch=atan((h(x,d+1.)-h(x,d-1.))*.5)
	road_bank=atan((h(x+.84,d)-h(x-.84,d))*cos(pitch)/1.68)
	roll=road_bank
	v=22.
	w=tan(pitch)*v
	u=0.
	yaw=0.
	spin=0.
	steer=0.
	slip=0.
	pitch_rate=0.
	roll_rate=0.
	air=0.
	landing=0.
	damping_time=0.
	compression=0.
	at_lip=false
	pop_time=0.
	powered_jump=false
	recharge=0.
	press_time=0.
	drift=0.
	rear_grip_factor=1.
	travel.fill(0.)
