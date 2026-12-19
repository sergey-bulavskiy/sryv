extends RefCounted

# Stable indices are shared by the menu, replays and procedural seeds.
const TRACK = ["ЛИЛОВЫЙ ПЕРЕВАЛ", "ХОЛОДНЫЙ ФРОНТ", "ПОЛЯРНАЯ НОЧЬ",
	"БЕЛЫЙ КАРНИЗ", "ЛЕДЯНАЯ ЧАША", "СНЕЖНЫЙ ПРИБОЙ", "ОСТРЫЙ ГРЕБЕНЬ", "БОЛЬШОЙ СБРОС",
	"ЛУННАЯ ДОЛИНА", "ДВА РУКАВА"]
const LENGTH = [1850, 2400, 3100, 6000, 4650, 5250, 6300, 7800, 5850, 3850]
const GATE_X = [-94., 132., -168., -615., 235., 465., -535., 790., -375., 322.]
const GRIP = [.63, .56, .52, .57, .61, .58, .54, .60, .57, .64]
const GRADE = [.293, .314, .335, .498, .455, .484, .527, .515, .506, .468]
const SPAN = [174., 165., 156., 212., 194., 167., 227., 242., 186., 197.]

var course:int
var freeride:bool
var map_id:int
var goal:float
var gate_x:float
var descent:float
var shelf_span:float

func _init(t:=0,open:=false,number:=0):
	course=t
	freeride=open
	map_id=number if open else 0
	goal=LENGTH[t]
	gate_x=GATE_X[t]
	descent=GRADE[t]
	shelf_span=SPAN[t]

func goal_x()->float:
	return gate_x

# The wheel, camera and snow-trail samples usually share the same four
# corners at each noise scale. Only the integer cells are cached.
var _cell_x:=PackedInt64Array([0,0,0])
var _cell_z:=PackedInt64Array([0,0,0])
var _valid:=[false,false,false]
var _corners:=[PackedFloat64Array(),PackedFloat64Array(),PackedFloat64Array()]

func sample_cell(i:int,j:int)->float:
	var n:=(i*73856093 ^ j*19349663 ^ map_id*83492791)&2147483647
	n=((n^(n>>16))*73244475)&2147483647
	n=((n^(n>>16))*73244475)&2147483647
	return float(n&65535)/32767.5-1.


func field(px:float,pz:float,layer:int)->float:
	var i:=floori(px)
	var j:=floori(pz)
	if not _valid[layer] or i!=_cell_x[layer] or j!=_cell_z[layer]:
		_valid[layer]=true
		_cell_x[layer]=i
		_cell_z[layer]=j
		_corners[layer]=PackedFloat64Array([sample_cell(i,j),sample_cell(i+1,j),
			sample_cell(i,j+1),sample_cell(i+1,j+1)])
	var c:PackedFloat64Array=_corners[layer]
	var tx:=smoothstep(0.,1.,px-i)
	var tz:=smoothstep(0.,1.,pz-j)
	return lerpf(lerpf(c[0],c[1],tx),lerpf(c[2],c[3],tx),tz)

# The scalar height functions below also generate terrain.gdshaderinc.
# Run python tools/snow_shader.py after editing them.
func alpine(a:float,s:float)->float:
	# Broad meandering snow valleys, with asymmetric windswept sides.
	var region:=field(a/330.+3.7,s/660.+float(course)*4.1,0)
	var local:=field(a/165.+float(course)*2.,s/290.+.31,1)
	var id:=float(course)
	var phase:=id*2.15+region*1.6
	var sweep:=37.*sin(s*.0047+phase)+13.*sin(s*.01-id+local)
	var crosshill:=a+sweep+24.*local
	var side:=.5-.5*cos(.021*crosshill)
	var ridge:=side*side*(40.+16.*sin(.005*s+.005*a+phase)+12.*local)
	# A second set of shorter diagonal spurs divides the valley into lines.
	var finger:=.5+.5*cos(.045*a+.009*s+phase+1.9*local)
	var saddle:=.5+.5*sin(.011*s-.013*a+1.6*region+id)
	var spur:=finger*finger*(3.+13.*saddle*saddle)
	var bowl:=4.*sin(.011*s+.009*a+phase)+1.9*sin(.018*s-.016*a+local)
	var cut:=.5+.5*cos(.073*a-.011*s+1.6*sin(s*.012+id)+2.4*local)
	var flank:=.5+.5*sin(.017*s+.019*a+phase)
	var knife:=cut*cut*cut*(2.+14.*flank*flank)
	var shape:=ridge+knife+spur+bowl+7.*region+3.*local
	# Snow shelves with lips of different depths and an extended landing slope.
	var edge:=s+24.*sin(.018*a+.008*s+phase)+31.*sin(.005*s+id)+22.*local
	var span:=shelf_span
	var tier:=floorf(edge/span)
	var dist:=edge-span*(tier+.5)
	var width:=13.+2.4*sin(.021*a+.011*s+phase)
	var drop:=3.6*tier+1.8*(1.+tanh(dist/width))
	var lip:=(.62+.52*sin(.033*a+.013*s+local))*exp(-dist*dist/470.)
	var fade:=smoothstep(0.,230.,s)
	var runout:=1.
	if not freeride:
		runout=1.-smoothstep(goal-360.,goal-40.,s)
	var base:=-descent*s-3.6*s/span
	return base+runout*(fade*shape+lip-drop+3.6*s/span)+.09*sin(.044*s+.043*a)

# Each profile has a distinct cross section. The large forms are offset by
# slowly varying fields, with shorter ridges and takeoffs on a different axis.
func cornice(xp:float,s:float,region:float,local:float)->float:
	# Ride a high right bank or drop off its exposed left shoulder.
	var face:=xp-57.-48.*sin(s*.0042+region)-21.*sin(s*.0101+local)
	var wall:=tanh(face/39.)
	var shoulder:=tanh((face+127.+35.*local)/28.)
	var spur:=.5+.5*cos(.035*xp+.008*s+1.6*local)
	var crown:=.5+.5*sin(s*.0109-.017*xp+region)
	return (33.+8.*region)*(wall+.65)+18.*(shoulder-.79)+spur*spur*(3.+15.*crown*crown)

func cirque(xp:float,s:float,region:float,local:float)->float:
	# An S-shaped halfpipe. A central tongue splits it into two chutes.
	var bend:=xp+55.*sin(.006*s+region)+15.*sin(.011*s-local)
	var width:=.0165+.002*local
	var rim:=.5-.5*cos(width*bend)
	var valley:=1.-exp(-4.1*rim)
	var tongue:=.5+.5*sin(.009*s+1.8*local)
	var seam:=bend+19.*sin(.014*s+region)
	return valley*(49.+10.*region)+22.*tongue*tongue*exp(-seam*seam/730.)-17.

func rollers(xp:float,s:float,region:float,local:float)->float:
	# Wave trains bend diagonally, flatten and build again across the fall line.
	var cycle:=.5+.5*cos(s*.006+xp*.009+region)
	var wave:=s*.027+1.22*sin(xp*.018+s*.003)+2.1*local
	var slow:=cos(.018*xp+1.4*region-.005*s)
	var crest:=.5+.5*cos(wave)
	var dune:=.5+.5*sin(.035*xp-.013*s+2.*local)
	return (crest*crest-.38)*(5.+8.*cycle)+slow*(10.+6.*region)+dune*dune*(9.-6.*cycle)

func divide(xp:float,s:float,region:float,local:float)->float:
	# A narrow spine opens into two lower runs, then reunites.
	var axis:=xp+42.*sin(s*.0043+local)+23.*sin(s*.009+region)
	var fork:=.5+.5*sin(s*.007-1.6*region)
	var spine:=.5+.5*cos(.019*axis)
	var gap:=axis-17.*local
	var rib:=.5+.5*cos(.05*axis-.013*s+local)
	return (spine*spine-.56)*(47.+12.*local)-27.*fork*fork*exp(-gap*gap/525.)+rib*rib*(11.-7.*fork)

func cascade(xp:float,s:float,region:float,local:float)->float:
	# Long steep drops alternate with broad compression zones. The two
	# sides of the same drop offer different entry and landing angles.
	var stretch:=s*.0057+region+.38*sin(.007*xp)
	var cliff:=35.*tanh(1.43*sin(stretch))
	var shelf:=.5+.5*cos(.021*xp-.005*s+1.3*local)
	var cut:=.5+.5*sin(.015*s+.011*xp+region)
	var fold:=.5+.5*sin(.043*xp+.010*s+2.*local)
	return cliff+(shelf*shelf-.45)*(28.+37.*cut)+fold*fold*(5.+13.*(1.-cut))

func basins(xp:float,s:float,region:float,local:float)->float:
	# Round depressions with a low entry side and a raised far rim.
	var u:=.032*xp+1.5*sin(s*.007)+local
	var v:=.0185*s+.5*sin(.012*xp)+region+1.3*local
	var ring:=(1.-cos(u))*.87+1.-cos(v)
	var pit:=exp(-ring*1.35)
	var lip:=exp(-2.8*(ring-1.08)*(ring-1.08))
	var rise:=.5+.5*sin(v)
	return -(16.5+4.*local)*pit+(1.8+3.9*rise)*lip+8.*sin(.013*xp+.008*s+region)

func channels(xp:float,s:float,region:float,local:float)->float:
	# Two winding lines cut through a high plateau. They separate, cross
	# and converge, with the faster fall alternating between the two.
	var split:=.5+.5*cos(s*.0062+region)
	var cut:=.5+.5*sin(s*.009+local)
	var axis:=xp+36.*sin(.0056*s+local)
	var left:=axis+70.*split+13.*sin(.012*s+region)
	var right:=axis-87.*split+15.*sin(.014*s-local)
	var rib:=.5+.5*sin(.042*xp-.007*s+region)
	var trough:=(16.+21.*cut)*exp(-left*left/1575.)+(37.-21.*cut)*exp(-right*right/1740.)
	return 18.-trough+rib*(7.+5.*sin(.015*s+.011*xp+local))

func h(a:float,s:float)->float:
	if course<3:
		return alpine(a,s)
	var id:=float(course)
	var region:=field(a/380.+id*1.77,s/620.+.83,0)
	var local:=field(a/183.+7.,s/320.+id*2.7,1)
	var gust:=field(a/94.+4.8*id,s/135.-1.9,2)
	var xp:=a+47.*region+19.*local
	var runout:=1.
	if not freeride:
		xp-=gate_x*smoothstep(80.,goal-300.,s)
		runout=1.-smoothstep(goal-490.,goal-70.,s)
	var shape:=0.
	if course==3:
		shape=cornice(xp,s,region,local)
	if course==4:
		shape=cirque(xp,s,region,local)
	if course==5:
		shape=rollers(xp,s,region,local)
	if course==6:
		shape=divide(xp,s,region,local)
	if course==7:
		shape=cascade(xp,s,region,local)
	if course==8:
		shape=basins(xp,s,region,local)
	if course==9:
		shape=channels(xp,s,region,local)
	# Curved shelves with continuous heights and gradients across cycles.
	var warp:=.019*a+.006*s+local
	var phase:=6.28318530718*(s+24.*sin(warp)+26.*local+12.*gust)/shelf_span
	var step_height:=(3.12+1.15*gust)*atan(sin(phase)/(1.35+cos(phase)))
	var drift:=2.85*sin(.018*s-.024*a+1.9*gust)+3.7*gust+9.*local
	var shelf_fade:=smoothstep(0.,95.,s)
	var fade:=smoothstep(0.,290.,s)
	return -descent*s+runout*(fade*(shape+drift)+shelf_fade*step_height)+.10*sin(.042*s+.039*a)
