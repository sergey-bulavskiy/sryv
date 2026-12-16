extends RefCounted

# One shared layout for rendering, impact tests and line-of-travel warnings.
const SPACING=205.
const WIDTH=90.
var seed_value:int
var finish:float

func _init(seed_id:int,goal:float):
	seed_value=seed_id
	finish=goal

func row(d:float)->int:return roundi(d/SPACING)
func column(x:float)->int:return roundi(x/WIDTH)

func noise(i:int,j:int,k:int)->float:
	var n:=(i*73856093 ^ j*19349663 ^ seed_value*83492791 ^ k*49979687)&2147483647
	n=((n^(n>>16))*73244475)&2147483647
	n=((n^(n>>16))*73244475)&2147483647
	return float(n&65535)/32767.5-1.

func height(i:int,j:int)->float:
	return 19.+11.*noise(i,j,7)+4.*noise(0,j,11)

func at(i:int,j:int)->Vector4:
	if j<1 or (finish>0. and j*SPACING>finish-105.):return Vector4.ZERO
	var center:=i*WIDTH+39.*noise(0,j,1)+8.*noise(i,j,2)
	var radius:=19.+10.*noise(i,j,3)
	# Close the straight starting line. Either side is a viable first choice.
	if j==1:
		center=i*WIDTH+5.*noise(i,j,2)
		if i==0:radius=17.+3.*noise(i,j,3)
	var depth:=j*SPACING+17.*noise(0,j,4)+31.*noise(i,j,5)
	return Vector4(center,depth,radius,17.+10.*noise(i,j,6))

func touches(x:float,d:float)->bool:
	var j:=row(d)
	if absf(d-j*SPACING)>79.:return false
	var i:=column(x)
	for k in range(i-1,i+2):
		var rock:=at(k,j)
		if rock.z==0.:continue
		var dx:=(x-rock.x)/(rock.z+1.1)
		var ds:=(d-rock.y)/(rock.w+2.35)
		if dx*dx+ds*ds<=1.:return true
	return false

# Project current velocity onto each ellipse in its own normalized coordinates.
func warning(x:float,d:float,u:float,v:float)->float:
	var distance:=INF
	var ahead:=clampf(4.*v,135.,310.)
	var slope:=u/maxf(v,8.)
	var j0:=row(d)
	for j in range(j0,row(d+ahead)+1):
		var i:=column(x+slope*(j*SPACING-d))
		for k in range(i-2,i+3):
			var rock:=at(k,j)
			if rock.z==0. or rock.y<d or rock.y>d+ahead:continue
			var offset:=Vector2((x-rock.x)/(rock.z+2.),(d-rock.y)/(rock.w+2.5))
			var line:=Vector2(slope/(rock.z+2.),1./(rock.w+2.5))
			var s:=-offset.dot(line)/line.length_squared()
			if s>0. and (offset+s*line).length_squared()<1.:
				distance=minf(distance,rock.y-d)
	return distance
