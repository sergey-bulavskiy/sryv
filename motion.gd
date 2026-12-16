extends RefCounted

const LENGTH = [1850,2400,3100]
const MASS = [1360.,1780.,1210.]
const BASE = [1.32,1.46,1.27]
const HAND_GRIP := .43
const GRIP_RECOVERY_TIME := .15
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

var freeride:=false
func _init(t=0,c=0,open=false):
	freeride=open
	course=t
	model=c
	y=h(0.,0.)+.69
	pitch=atan((h(0.,1.)-h(0.,-1.))*.5)

# Broad diagonal ridges, bowls and rounded lips. Shared with snow.gdshader.
func h(a:float,s:float)->float:
	var wide:=.45*a+110.*tanh(.005*a) if freeride else a
	var crest:=.027*wide+1.1*sin(.005*s+course)
	var shoulder:=.5-.5*cos(crest)
	var summit:=.5+.5*sin(.012*s+.009*a+course+.9*sin(.004*s))
	var spur:=smoothstep(45.,115.,absf(a))*pow(shoulder,3.)*summit*summit*26.
	if freeride:
		var outer:=smoothstep(220.,650.,absf(a))
		var phase:=.0125*wide+.0018*s+course+.78*sin(.0036*s)*(1.-.85*outer)
		var bank:=pow(.5+.5*cos(phase),3.)*(42.+10.*cos(.0055*s+course)-19.*outer)
		var rolloff:=9.5*sin(.008*s+.006*a+course)+2.2*sin(.016*s-.011*a)
		var z0:=s+110.+56.*sin(.009*wide+course)+105.*sin(.0024*s+course)+48.*sin(.0037*s-.004*a)
		var step0:=floorf(z0/490.)
		var edge:=z0-490.*step0-245.
		var edge_width:=34.+7.*cos(.0024*s+course)+5.*cos(.0037*s-.004*a)+5.*sin(.004*a+.005*s)
		return -(.308+.025*course)*s+bank+rolloff+spur*(1.-.72*outer)-5.*step0-2.5*(1.+tanh(edge/edge_width))+.11*sin(.043*s+.037*a)
	var span:=384.-course*28.
	var z:=s+46.+35.*sin(.006*a+.6*course)+62.*sin(.0035*s)+31.*sin(.005*s+.004*a)
	var k:=floorf(z/span)
	var r:=z-span*(k+.5)
	var lip:=(1.68+.12*course)*(1.+.15*sin(.031*a+.011*s))
	var swell:=6.*sin(.011*s+course+.008*a)+1.7*sin(.019*s-.014*a)
	var bowl:=9.*cos(.012*a+.003*s+course)*sin(.007*s)
	var ridge:=pow(.5+.5*cos(.011*a-.0025*s+.5*course),2.)*25.*(.57-.43*cos(.006*s))
	var lip_width:=18.+4.*cos(.0035*s)+3.*cos(.005*s+.004*a)+3.*sin(.007*s)
	return -(.228+.033*course)*s+swell+bowl+ridge+.58*spur*(1.-smoothstep(165.,315.,absf(a)))-3.5*k-1.75*(1.+tanh(r/lip_width))+(lip-1.75)*exp(-r*r/1500.)+.12*sin(.044*s+.043*a)

func tick(dt:float,gas:float,brake:float,turn:float,hand:bool):
	var m:float=MASS[model]
	var base:float=BASE[model]
	var lift:=0.
	var tx:=0.
	var tz:=0.
	var downhill:=0.
	var across:=0.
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
	steer=lerpf(steer,turn,1.-exp(-dt*15.))
	var lateral:=u*cs-v*sn
	var forward:=maxf(0.,v*cs+u*sn)
	slip=atan2(lateral,maxf(forward,6.))
	var angle:=steer*(.04+.42/(1.+forward*forward*.006))
	var ax:=0.
	var ay:=0.
	if lift>.05:
		if air>.14:
			last_jump=air
			landing=minf(1.,air)
		air=0.
		var mu:float=[.63,.56,.52][course]*(.97+.03*cos(.037*d+.23*x))
		grip=mu
		# Release braking immediately, then rebuild rear traction on snow.
		var recovery_step:=(1.-HAND_GRIP)*dt/GRIP_RECOVERY_TIME
		rear_grip_factor=HAND_GRIP if hand else move_toward(rear_grip_factor,1.,recovery_step)
		# Extra lateral bite at speed. Keep handbrake slides and airborne motion free.
		var assist:=absf(steer)*(.4+.9*smoothstep(8.,40.,forward))*inverse_lerp(HAND_GRIP,1.,rear_grip_factor)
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
		spin*=exp(-dt*1.65)
		pitch_rate+=dt*(-.045*gas+.55*brake-pitch_rate*1.7)
	spin=clampf(spin,-.68,.68)
	yaw=clampf(yaw+dt*spin,-.65,.65)
	pitch_rate+=dt*((tx+.49*ax)/1.85-.44*pitch_rate)
	roll_rate+=dt*((tz+.5*ay)/.91-.58*roll_rate)
	pitch=clampf(pitch+dt*pitch_rate,-.67,.67)
	roll=clampf(roll+dt*roll_rate,-.42,.42)
	v=maxf(0.,v+dt*(ax*cs-ay*sn+downhill-((.00070 if freeride else .0012)*1360./m+.00018)*v*v-.23))
	u+=dt*(ay*cs+ax*sn+across*0.25-.075*u)
	w+=dt*(lift-9.81)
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
