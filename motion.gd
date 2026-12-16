extends RefCounted

const LENGTH = [1850,2400,3100]
const MASS = [1360.,1780.,1210.]
const BASE = [1.32,1.46,1.27]
var tuning:Dictionary=preload("handling.gd").new().values
var drift:=0.
var course:int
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
var travel:=[0.,0.,0.,0.]
var clock:=0.
var peak:=0.
var grip:=0.
var rear_grip_factor:=1.
var last_jump:=0.
var flow:=0
var flow_time:=0.
var flow_bonus:=0.

var freeride:=false
var map_id:=0
var rocks
var crashes:=0
var recovery:=0.
func _init(t=0,c=0,open=false,number:=0):
	freeride=open
	map_id=number if open else 0
	course=t
	rocks=preload("rock_field.gd").new(map_id+1000003*t,0. if open else float(LENGTH[t]))
	model=c
	y=h(0.,0.)+.69
	pitch=atan((h(0.,1.)-h(0.,-1.))*.5)

# Exact integer hash on CPU and GPU. No texture wrapping or prebuilt track tiles.
func sample_cell(i:int,j:int)->float:
	var n:=(i*73856093 ^ j*19349663 ^ map_id*83492791)&2147483647
	n=((n^(n>>16))*73244475)&2147483647
	n=((n^(n>>16))*73244475)&2147483647
	return float(n&65535)/32767.5-1.

func field(px:float,pz:float)->float:
	var i:=floori(px)
	var j:=floori(pz)
	var tx:=smoothstep(0.,1.,px-i)
	var tz:=smoothstep(0.,1.,pz-j)
	return lerpf(lerpf(sample_cell(i,j),sample_cell(i+1,j),tx),
		lerpf(sample_cell(i,j+1),sample_cell(i+1,j+1),tx),tz)

# Broad diagonal ridges, bowls and rounded lips. Shared with snow.gdshader.
func h(a:float,s:float)->float:
	var region:=field(a/360.+3.7,s/875.-.2) if freeride else 0.
	var local:=field(a/143.+.56,s/425.+.31) if freeride else 0.
	var shift:=region*1.35+local*.45
	# A split ridge, a winding trough and alternating diagonal banks.
	var bend:=sin(.009*s+.7*sin(.004*s)+course+shift)
	var ribs:=.5+.5*cos(.052*a-.85*bend)
	if course==1 or (course==0 and not freeride):
		ribs=.5-.5*cos(.046*a-1.6*bend)
	elif course==2:
		ribs=.5+.5*cos(.041*a+.006*s+.75*bend)
	var reach:=.5+.5*sin(.013*s+.008*a+course+1.1*bend+shift)
	var ribs_height:=ribs*ribs*(5.+8.*reach)
	var relief:=ribs_height*smoothstep(0.,120.,s)*(1.-(.78 if freeride else .9)*smoothstep(640.,1370.,s))
	# Diagonal breakover with an easier shoulder to one side.
	if not freeride:
		relief*=.44*(1.-smoothstep(45.,155.,absf(a)))
	# Narrow wind lips alternate with cross-slope channels beyond the start.
	var curl:=field(a/65.+course*5.,s/186.+13.)
	var spine:=.5+.5*cos(.085*a+.007*s+1.35*curl+shift)
	var ramp:=.5+.5*sin(.019*s-.022*a+2.2*curl+course)
	relief+=smoothstep(190.,430.,s)*(.68 if freeride else .26*(1.-.7*smoothstep(220.,470.,absf(a))))*(spine*spine*(1.9+3.6*ramp)+1.55*curl-1.6*ramp)
	var ledge:=s-410.-58.*course+32.*sin(.024*a+course)+65.*region
	relief-=(4. if freeride else 3.4-2.9*smoothstep(45.,155.,absf(a)))*tanh(ledge/(20.+3.*sin(.035*a+course)))
	var wide:=.45*a+110.*tanh(.005*a) if freeride else a
	var crest:=.027*wide+1.1*sin(.005*s+course)
	var shoulder:=.5-.5*cos(crest)
	var summit:=.5+.5*sin(.008*s+.009*a+course+.71*sin(.003*s))
	var spur:=smoothstep(45.,115.,absf(a))*pow(shoulder,3.)*summit*summit*26.
	if freeride:
		var outer:=smoothstep(220.,650.,absf(a))
		var phase:=.0125*wide+.0018*s+course+.76*sin(.003*s)*(1.-.85*outer)+region*.37
		var bank:=pow(.5+.5*cos(phase),3.)*(42.+10.*cos(.0055*s+course)-19.*outer)
		var rolloff:=9.5*sin(.008*s+.006*a+course)+2.2*sin(.016*s-.011*a)
		var z0:=s+110.+56.*sin(.009*wide+course)+105.*sin(.0024*s+course)+48.*sin(.0037*s-.004*a)+55.*region
		var step0:=floorf(z0/490.)
		var edge:=z0-490.*step0-245.
		var edge_width:=40.+6.*cos(.0024*s+course)+5.*cos(.0037*s-.004*a)+5.*sin(.004*a+.005*s)
		return relief+15.*region+8.*local-(.308+.025*course)*s+bank+rolloff+spur*(1.-.72*outer)-5.*step0-2.5*(1.+tanh(edge/edge_width))+.11*sin(.043*s+.037*a)
	var span:=384.-course*28.
	var z:=s+46.+35.*sin(.006*a+.6*course)+62.*sin(.0035*s)+31.*sin(.005*s+.004*a)
	var k:=floorf(z/span)
	var r:=z-span*(k+.5)
	var lip:=(1.68+.12*course)*(1.+.15*sin(.031*a+.011*s))
	var swell:=5.4*sin(.011*s+course+.008*a)+1.45*sin(.019*s-.014*a)
	var bowl:=9.*cos(.012*a+.003*s+course)*sin(.007*s)
	var ridge:=pow(.5+.5*cos(.011*a-.0025*s+.5*course),2.)*25.*(.57-.43*cos(.006*s))
	var lip_width:=18.+4.*cos(.0035*s)+3.*cos(.005*s+.004*a)+3.*sin(.007*s)
	return relief-(.228+.033*course)*s+swell+bowl+ridge+.58*spur*(1.-smoothstep(165.,315.,absf(a)))-3.5*k-1.75*(1.+tanh(r/lip_width))+(lip-1.75)*exp(-r*r/1500.)+.12*sin(.044*s+.043*a)

func clear_flow():
	flow=0
	flow_time=0.
	flow_bonus=0.

# Evaluate the loaded contact patch before the suspension absorbs the impact.
func touchdown(sx:float,sd:float,cs:float,sn:float):
	var speed:=sqrt(u*u+v*v)
	var grade:=(sx*u+sd*v)/maxf(speed,1.)
	var impact:=(grade*speed-w)/sqrt(1.+sx*sx+sd*sd)
	var tilt:=pitch-atan(sd*cs+sx*sn)
	var bank:=roll-atan(sx*cs-sd*sn)
	if air<.20 or speed<12. or grade>-.12 or impact<0. or impact>7. or impact>speed*.16 \
			or tilt*tilt+bank*bank>.20*.20 or absf(slip)>.22:
		clear_flow()
		return
	flow=mini(3,flow+1)
	flow_time=6.
	# Add speed along the slope without increasing normal impact or steering the car.
	flow_bonus=clampf(100.-speed,0.,.9+.35*flow)
	u+=u/speed*flow_bonus
	v+=v/speed*flow_bonus
	w+=grade*flow_bonus

func tick(dt:float,gas:float,brake:float,turn:float,hand:bool):
	var m:float=MASS[model]
	var base:float=BASE[model]
	var lift:=0.
	var tx:=0.
	var tz:=0.
	var downhill:=0.
	var across:=0.
	var bank_slope:=0.
	var load:=[0.,0.]
	var cs:=cos(yaw)
	var sn:=sin(yaw)
	var stiffness:float=[94.,77.,111.][model]
	var sag:=9.81/stiffness
	for i in 4:
		var side:=.84 if i%2 else -.84
		var f:=base if i<2 else -base
		var a:=x+side*cs+f*sn
		var s:=d+f*cs-side*sn
		var sx:=(h(a+.15,s)-h(a-.15,s))/.3
		var sd:=(h(a,s+.15)-h(a,s-.15))/.3
		bank_slope+=(sx*cs-sd*sn)*.25
		var comp:=.69+sag+h(a,s)-y-f*sin(pitch)-side*sin(roll)
		travel[i]=clampf(comp-sag,-sag,.205)
		if comp<=0.: continue
		var speed:=sx*(u+spin*(s-d))+sd*(v-spin*(a-x))-w-f*pitch_rate-side*roll_rate
		var damper:=speed*(8.4 if speed>0 else 13.2)
		var bump:=maxf(0.,comp-sag-.135)
		var force:=clampf(stiffness*comp+damper+4300.*bump*bump,0.,110.)*.25
		lift+=force
		load[i>>1]+=force
		tx+=force*f
		tz+=force*side
		downhill-=sd*force
		across-=sx*force
	landing=move_toward(landing,0.,dt*3.)
	steer=lerpf(steer,turn,1.-exp(-dt*tuning.response))
	var lateral:=u*cs-v*sn
	var forward:=maxf(0.,v*cs+u*sn)
	slip=atan2(lateral,maxf(forward,6.))
	var gain:=lerpf(.54,1.,smoothstep(4.,14.,forward))
	var angle:float=steer*(.04+.42/(1.+forward*forward*.006))*(1. if hand else tuning.steering*gain)
	var ax:=0.
	var ay:=0.
	if flow>0:
		flow_time-=dt
		if flow_time<=0.:clear_flow()
	if lift>.05:
		road_bank=atan(bank_slope)
		if air>.14:
			last_jump=air
			landing=minf(1.,air)
			touchdown(-across/lift,-downhill/lift,cs,sn)
		air=0.
		var mu:float=[.63,.56,.52][course]*(.97+.03*cos(.037*d+.23*x))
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
		spin+=dt*(.44*turn-spin*2.6)
		pitch_rate+=dt*(.52*(brake-gas)-pitch_rate*2.4)
		# A held key sets a small target bank rather than adding roll indefinitely.
		var air_bank:=clampf(road_bank,-.16,.16)-turn*.095
		var stabilize:=smoothstep(.02,.10,absf(roll-road_bank)+absf(turn))
		roll_rate+=dt*(18.*(air_bank-roll)*stabilize-roll_rate*lerpf(2.98,7.,stabilize))
	spin=clampf(spin,-.68,.68)
	yaw=clampf(yaw+dt*spin,-.65,.65)
	pitch_rate+=dt*((tx+.49*ax)/1.85-.44*pitch_rate)
	if lift>.05:
		# Resist roll relative to the snow, not relative to the horizon.
		var cornering:=smoothstep(0.,.35,absf(steer))
		var anti_roll:=(72.*(road_bank-roll)-8.42*roll_rate)*cornering
		var transfer:=clampf(ay*lerpf(.5,.245,cornering),-3.6,3.6)
		roll_rate+=dt*((tz+transfer)/.91+anti_roll-.58*roll_rate)
	pitch=clampf(pitch+dt*pitch_rate,-.67,.67)
	roll=clampf(roll+dt*roll_rate,-.42,.42)
	v=maxf(0.,v+dt*(ax*cs-ay*sn+downhill-((.00070 if freeride else .0012)*1360./m+.00018)*v*v-.23))
	u+=dt*(ay*cs+ax*sn+across*0.25-.075*u)
	# High-speed aerodynamic load limits long, uncontrollable flights.
	var downforce:=.00064*(v*v+u*u)*smoothstep(.65,1.35,air)
	w+=dt*(lift-9.81-downforce)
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

# A collision costs real race time. Restart in the clear strip between outcrops,
# on the same lateral line so the player still has to make the turn.
func drive(dt:float,gas:float,brake:float,turn:float,hand:bool):
	if recovery>0.:
		clock+=dt
		recovery=maxf(0.,recovery-dt)
		return
	tick(dt,gas,brake,turn,hand)
	if not rocks.touches(x,d):return
	crashes+=1
	clear_flow()
	recovery=.55
	var approach:=d
	d=(rocks.row(d)-.5)*rocks.SPACING-18.
	y=h(x,d)+.69
	pitch=atan((h(x,d+1.)-h(x,d-1.))*.5)
	road_bank=atan((h(x+.84,d)-h(x-.84,d))/1.68)
	roll=road_bank
	v=clampf((approach-d-45.)*.21,4.,14.)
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
	drift=0.
	rear_grip_factor=1.
	travel.fill(0.)
