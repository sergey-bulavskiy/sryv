"""Original Vikhr fastback. Run Blender -b -t 4 -P tools/model_rs.py."""
import bpy
from math import sin, cos, pi, sqrt
from mathutils import Vector
from pathlib import Path

bpy.ops.wm.read_factory_settings(use_empty=True)
mats=[]
def mat(name, rgb, metal=0, rough=.35, glow=0, alpha=1):
    m=bpy.data.materials.new(name)
    m.use_nodes=True
    p=m.node_tree.nodes.get('Principled BSDF').inputs
    rgba=[((c/255+.055)/1.055)**2.4 for c in bytes.fromhex(rgb)]+[alpha]
    for k,v in [('Base Color',rgba),('Metallic',metal),('Roughness',rough),
                ('Emission Color',rgba),('Emission Strength',glow),('Alpha',alpha)]:
        p[k].default_value=v
    if alpha<1: m.surface_render_method='BLENDED'
    mats.append(m)
    return len(mats)-1

P=mat('Paint','e94116',.48,.21)
G=mat('Glass','152431',.58,.11,0,.88)
B=mat('Piano black','101317',.32,.19)
C=mat('Carbon','23262b',.33,.36)
K=mat('Cavity','060709',0,.75)
R=mat('BrakeLight','ff1021',.18,.21,2.4)
D=mat('Lens','870014',.25,.16,.29)
H=mat('DRL','def6ff',.1,.15,3)
S=mat('Machined alloy','c8cbd0',.87,.24)
A=mat('Titanium','63666a',.78,.31)
T=mat('Tread','181a1d',0,.62)
L=mat('Suede','313338',0,.86)
Y=mat('Calipers','ff9606',.3,.28)
verts=[]
faces=[]
ids=[]
smooth=[]
def surface(m,rows,out,soft=True,loop=False):
    base=len(verts)
    n=len(rows[0])
    verts.extend(Vector(v) for row in rows for v in row)
    flip=None
    for i in range(len(rows)-1):
        for j in range(n if loop else n-1):
            a=base+i*n+j
            b=base+i*n+(j+1)%n
            idx=(a,b,b+n,a+n)
            if flip is None:
                normal=(verts[b+n]-verts[a]).cross(verts[a+n]-verts[b])
                if abs(normal.dot(Vector(out)))>1e-10:
                    flip=normal.dot(Vector(out))<0
            faces.append(idx[::-1] if flip else idx)
            ids.append(m)
            smooth.append(soft)

def flush(name,pivot=(0,0,0)):
    if G in ids:
        # Keep transparent glazing on its own shadow-free draw object.
        glass=[f for f,k in zip(faces,ids) if k==G]
        remap={v:i for i,v in enumerate(sorted(set(v for f in glass for v in f)))}
        mesh=bpy.data.meshes.new("Windows")
        mesh.from_pydata([verts[v] for v in remap],[],[[remap[v] for v in f] for f in glass])
        mesh.materials.append(mats[G])
        mesh.polygons.foreach_set('use_smooth',[True]*ids.count(G))
        obj=bpy.data.objects.new("Windows",mesh)
        bpy.context.collection.objects.link(obj)
        keep=[i for i,k in enumerate(ids) if k!=G]
        for group in (faces,ids,smooth): group[:]=[group[i] for i in keep]
    mesh=bpy.data.meshes.new(name)
    mesh.from_pydata([v-Vector(pivot) for v in verts],[],faces)
    used=sorted(set(ids))
    for k in used: mesh.materials.append(mats[k])
    mesh.polygons.foreach_set('material_index',[used.index(i) for i in ids])
    mesh.polygons.foreach_set('use_smooth',smooth)
    mesh.update()
    obj=bpy.data.objects.new(name,mesh)
    obj.location=pivot
    bpy.context.collection.objects.link(obj)
    for group in (verts,faces,ids,smooth): group.clear()

def span(a,b,n):
    return [a+(b-a)*i/n for i in range(n+1)]

def tube(m,path,r,n=6):
    rows=[]
    pts=list(map(Vector,path))
    u=None
    for i,p in enumerate(pts):
        d=(pts[min(i+1,len(pts)-1)]-pts[max(i-1,0)]).normalized()
        if u is None: u=d.orthogonal().normalized()
        v=d.cross(u).normalized()
        u=v.cross(d)
        rows.append([p+r*(u*cos(a)+v*sin(a)) for a in span(0,2*pi,n)[:-1]])
    surface(m,rows,rows[0][0]-pts[0],True,True)

def oval(m,pos,size,n=16,bands=8,exp=1):
    def f(x): return abs(x)**exp*(1 if x>=0 else -1)
    surface(m,[[Vector(pos)+Vector((size[0]*f(cos(t)*cos(a)),size[1]*f(cos(t)*sin(a)),size[2]*f(sin(t)))) for a in span(0,2*pi,n)[:-1]] for t in span(-1.57,1.57,bands)],(0,0,-1),True,True)

def profile(rows,y):
    # Cubic Hermite with monotone tangents at each design station.
    i=next((k for k in range(len(rows)-1) if rows[k+1][0]>=y),len(rows)-2)
    a,b=rows[i:i+2]
    h=b[0]-a[0]
    t=(y-a[0])/h
    def slope(k,c):
        if k==0 or k==len(rows)-1:return 0
        l,r=rows[k-1],rows[k+1]
        q=rows[k]
        x=(q[c]-l[c])/(q[0]-l[0])
        z=(r[c]-q[c])/(r[0]-q[0])
        return 2*x*z/(x+z) if x*z>0 else 0
    return [a[c]+(b[c]-a[c])*t*t*(3-2*t)+h*t*(1-t)*((1-t)*slope(i,c)-t*slope(i+1,c)) for c in range(1,len(a))]

# Cross sections through the crown and outer shoulder. The planform bends
# toward the centre as it rolls around the ends of the car.
from math import exp
def clamp(t):
    return min(1,max(0,t))

def eased(t):
    t=clamp(t)
    return t*t*(3-2*t)

hull=[(-2.20,.948,.801,.792),(-2.17,.958,.839,.83),
      (-2.09,.973,.86,.852),(-1.81,.983,.84,.891),
      (-1.36,.992,.851,.924),(-.96,.965,.854,.907),
      (-.51,.918,.846,.873),(.09,.901,.822,.852),
      (.59,.919,.782,.848),(1.22,.974,.728,.873),
      (1.52,.962,.69,.853),(1.78,.945,.637,.789),
      (2.03,.921,.592,.707),(2.15,.894,.556,.654),
      (2.187,.881,.523,.605),(2.2,.875,.486,.555)]
def side(s,p,offset=0):
    return (s*(p[0]+offset),p[1],p[2])

def skin(y,t):
    w,z,h=profile(hull,y)
    a=abs(t)
    q=clamp((abs(y)-1.69)/.51)
    x=w*t*(1-.086*q**2*a**3)
    v=y-(.148 if y>0 else -.148)*a**3*q**2
    ramp=eased((a-.49)/.415)
    hood=eased((y-.78)/.42)*eased((2.19-y)/.4)
    z+= (h-z)*ramp-.019*a*a-.068*a**29
    z+=hood*(.021*exp(-((a-.48-.105*(1.55-y))/.052)**2)-.026*exp(-((a-.669)/.103)**2))
    return x,v,z

def opening(y):
    d=abs(abs(y)-1.27)
    return .345+sqrt(max(0,.381**2-d*d)) if d<=.38101 else .135

def bodyside(y,z):
    w,v,h=skin(y,1)
    q=clamp((abs(y)-1.69)/.51)
    r=sqrt((abs(y)-1.27)**2+max(0,z-.345)**2)
    d=h-z
    sill=eased((z-.14)/.24)
    scoop=exp(-((y+.31)/.695)**4)*exp(-((z-.34-.12*y)/.143)**2)
    x=w-.048*(1-sill)-.026*eased(d/.21)+.007*exp(-((d-.038)/.014)**2)
    x+=.023*eased((.458-r)/.057)-.054*scoop
    x-=.019*q*(1-sill)
    x+=.012*exp(-((z-.215)/.032)**2)*eased((.97-abs(y))/.35)
    return x,v,z

def flank(y,f):
    low=opening(y)
    return bodyside(y,low+(skin(y,1)[2]-low)*f)

arcs=[[e*1.27+.381*sin(a) for a in span(-pi/2,pi/2,42)] for e in (-1,1)]
runs=[span(-2.2,-1.651,30),span(-.889,.889,54),span(1.651,2.2,32)]
ys=runs[0][:-1]+arcs[0][:-1]+runs[1][:-1]+arcs[1][:-1]+runs[2]
ts=span(0,.95,38)+[.968,.981,.991,.996,1]
fs=span(0,.9,14)+[.947,.981,1]
surface(P,[[skin(y,t) for t in [-f for f in ts[:0:-1]]+ts] for y in ys],(0,0,1))
oval(K,(0,0,.303),(.662,2.045,.17),24,8,.23)
for s in (-1,1):
    surface(P,[[side(s,flank(y,f)) for f in fs] for y in ys],(s,0,0))
    for run in runs:
        surface(P,[[side(s,bodyside(y,z)) for z in span(.135,.345,9)] for y in run],(s,0,0))
    for arc in arcs:
        edge=[bodyside(arc[0],z) for z in span(.135,.345,9)[:-1]]
        edge+=[flank(y,0) for y in arc]
        edge+=[bodyside(arc[-1],z) for z in span(.345,.135,9)[1:]]
        tube(P,[side(s,p) for p in edge],.006)
        surface(K,[[side(s,p,d) for d in (0,-.339)] for p in edge],(0,0,-1))
        surface(K,[[side(s,(.615,y,z)) for z in (.135,opening(y)+.002)] for y in arc],(s,0,0))
    surface(C,[[side(s,(.844-.011*cos(3*y)+dx,y,z+.035*abs(y)**5)) for dx,z in [(-.16,.11),(.044,.11),(.048,.127),(.012,.153),(-.062,.193)]] for y in span(-.892,.892,28)],(0,0,-1))
    # Cut line running from the scuttle across the front clamshell.
    tube(K,[skin(y,s*(.746-.223*(y-.74)/1.34)) for y in span(.74,2.08,48)],.003)
    tube(K,[skin(2.08,s*t) for t in span(0,.523,22)],.003)
    path=[(.64,1),(.67,.84),(.69,.33),(.62,.15),(.55,.12),(-.38,.12),(-.461,.16),(-.556,.55),(-.68,.78),(-.69,1)]
    tube(K,[side(s,flank(a+(b-a)*t,c+(d-c)*t),.002) for (a,c),(b,d) in zip(path,path[1:]) for t in span(0,1,7)[:-1]],.003)
    oval(B,side(s,flank(-.49,.806),.004),(.012,.082,.016),16,6,.58)
    oval(P,side(s,flank(-.49,.812),.011),(.007,.073,.009),16,6,.55)
    # NACA-style side scoop with curved lower sill
    def inlet(a,b,d):
        y=-.842+(.055+.173*sin(pi*b)**.75)*a+.022*b
        z=.224+.318*b+.025*a
        return side(s,bodyside(y,z),d)
    surface(K,[[inlet(a,b,.006) for a in span(0,1,13)] for b in span(0,1,24)],(s,0,0))
    surface(C,[[inlet(a,b,d) for a,d in [(.846,.007),(.97,.023),(1.04,.002)]] for b in span(0,1,24)],(s,0,0))
    for j in range(3):
        tube(C,[inlet(a,.24+.114*j,.019) for a in span(0,.92,12)],.009)
    for i in range(3):
        y=1.145+i*.062
        surface(B,[[Vector(skin(v,s*t))+Vector((0,0,dz)) for t in span(.372,.476,19)] for v,dz in [(y,.003),(y+.035,.012),(y+.049,.002)]],(0,0,1))

# Curved screen edges, roof rails and steeply raked quarter glass.
roof=[(-1.83,.792,.635,.804),(-1.41,.954,.633,.817),(-.78,1.197,.598,.818),
      (-.39,1.267,.607,.813),(-.09,1.293,.621,.809),(.11,1.277,.63,.807),
      (.31,1.206,.65,.806),(.81,.914,.711,.797),(1.095,.726,.742,.765)]
def canopy(y,f):
    h,w,b=profile(roof,y)
    bend=.174 if y>0 else -.154
    return w*f,y-bend*f*f*eased(abs(y)/1.21),h-.058*f*f-.023*f**14

def window(y,f):
    h,w,b=profile(roof,y)
    a,v,z=canopy(y,1)
    bottom=skin(v,.86)[2]-.047
    return b+(a-b)*f+.016*sin(pi*f),v,bottom+(z-bottom)*f

for a,b,m in [(-1.83,-1.58,P),(-1.58,-1.51,B),(-1.51,-.668,G),(-.668,-.607,B),(-.607,.121,P),(.121,.174,B),(.174,.88,G),(.88,1.095,B)]:
    surface(m,[[canopy(y,f) for f in span(-1,1,38)] for y in span(a,b,1+int((b-a)*34))],(0,0,1))
for s in (-1,1):
    for a,b,m in [(-1.83,-.932,P),(-.932,-.904,B),(-.904,-.493,G),(-.493,-.422,B),(-.422,.747,G),(.747,1.095,P)]:
        def border(y):
            return .128+.318*eased((-y-.49)/.50)+.138*eased((y-.48)/.317)
        def panel_edge(y,f):
            return [0,border(y),border(y)+.045,.926-.094*eased((-y-.82)/.116),1][f]
        for j,mm in enumerate([P,B,m,B] if m!=P else [P]):
            def part(y,f):
                return panel_edge(y,j)*(1-f)+panel_edge(y,j+1)*f if m!=P else f
            surface(mm,[[side(s,window(y,part(y,f))) for f in span(0,1,5)] for y in span(a,b,2+int((b-a)*37))],(s,0,0))
    tube(P,[side(s,canopy(y,1)) for y in span(-1.58,.878,70)],.017,10)
    tube(B,[side(s,window(v,border(v)+.043)) for v in span(-.928,.748,54)],.008)
    tube(B,[(s*.755,.535,.854),(s*.9,.502,.906),(s*.966,.484,.919)],.023,12)
    oval(B,(s*.968,.471,.939),(.118,.08,.049))
    oval(P,(s*.974,.482,.957),(.116,.08,.04))
    tube(S,[(s*(.981+.086*sin(a)),.476+.083*cos(a),.932+.006*sin(a)) for a in span(0,1.31,13)],.004)
    oval(S,(s*.969,.41,.936),(.089,.019,.036))

flush('Shell')
for s in (-1,1):
    # bucket seat with harness slots, bolster and piping
    oval(L,(s*.36,-.347,.877),(.213,.081,.204),20,10,.56)
    oval(C,(s*.36,-.381,1.106),(.121,.065,.09),16,8,.64)
    for k in (-1,1):
        oval(K,(s*.36+k*.082,-.418,1.004),(.048,.019,.026))
        oval(B,(s*.36+k*.2,-.282,.829),(.061,.108,.178))
# Lined cockpit tub and rear parcel shelf
def lining(y,t):
    v=y+.22*t*t*eased(-y/1.38)-(.222*t*t+.117*t**8)*eased(y/.92)
    return Vector(skin(v,t*(.848-.236*eased((-v-.53)/.668)-.081*eased(v/.9))))+Vector((0,0,.006))
surface(K,[[lining(y,t) for t in span(-1,1,40)] for y in span(-1.459,.944,46)],(0,0,1))
oval(L,(0,-.95,.889),(.537,.354,.042),28,8,.49)
for s in (-1,1):
    for i in range(7):
        tube(B,[(s*.235,-.86-i*.035,.943),(s*.514,-.86-i*.035,.943)],.007)
    for f in (.055,.95):
        tube(B,[side(s,window(v,f)) for v in span(-.897,.706,42)],.01)
    tube(B,[side(s,canopy(v,.953)) for v in span(-1.389,.875,44)],.009)
    oval(B,(s*.348,.182,.875),(.25,.275,.047),16,8,.48)
oval(L,(0,.542,.831),(.698,.193,.054))
tube(B,[(-.365+.163*cos(a),.315-.044*sin(a),.894+.153*sin(a)) for a in span(0,2*pi,32)],.018,10)
tube(B,[(0,.163,1.222),(0,.224,1.15)],.012)
oval(B,(0,.22,1.15),(.119,.027,.036),16,6,.47)

flush('Interior')
# Curved bumpers. Each aperture includes its own return and recessed core.
for e in (-1,1):
    end=e*2.2
    def fascia(t,z,d=0):
        x,v,h=skin(end,t)
        w,_,top=skin(end,1)
        inset=bodyside(end,z)[0]-w
        lower=eased((.354-z)/.229)
        bow=.033*eased((h-z)/.197)-.069*lower
        return s*(x+inset*t**4),v+e*(bow*(1-t**4)+d),z
    for s in (-1,1):
        def row(f):
            return [fascia(t,.345+(skin(end,t)[2]-.345)*f) for t in ts]
        surface(P,[[fascia(t,z) for t in ts] for z in span(.135,.345,9)[:-1]]+[row(f) for f in fs],(0,e,0))
        def splitter(t,z,d):
            x,v,h=fascia(t,.135)
            return x+s*t*d,v+e*d*(1-t**4),z
        if e>0:
            surface(C,[[splitter(t,z,d) for t in ts] for z,d in [(.151,0),(.137,.091),(.113,.098),(.108,-.14)]],(0,e,0))
            surface(C,[[side(s,bodyside(y,.135),d)[:2]+(z,) for d,z in [(-.097,.105),(.026,.11),(.025,.128),(-.048,.163)]] for y in span(1.655,2.2,20)],(s,0,0))
        else:
            surface(C,[[side(s,bodyside(y,.135),d)[:2]+(z,) for d,z in [(-.162,.109),(.014,.11),(.018,.126),(-.027,.149)]] for y in span(-2.2,-1.655,20)],(s,0,0))
        def slot(rows,metal=C):
            def ring(a,b,z,d):
                return [fascia(t,z,d) for t in span(a,b,24)]
            rows=[tuple(u+(v-u)*f for u,v in zip(a,b)) for a,b in zip(rows,rows[1:]) for f in span(0,1,5)[:-1]]+[rows[-1]]
            surface(K,[ring(a,b,z,.008) for a,b,z in rows],(0,e,0))
            for a,b in zip(rows,rows[1:]):
                for i in (0,1):
                    if a[i]==b[i]==0:continue
                    surface(metal,[[fascia(u[i]+f,u[2],d) for f,d in [(0,.006),(.003*(2*i-1),.027),(.012*(2*i-1),.029),(.021*(2*i-1),-.006)]] for u in (a,b)],(0,e,0))
            for a,b,z in [rows[0],rows[-1]]:
                surface(metal,[ring(a,b,z,d) for d in (.005,.032)],(0,e,0))
        if e==1:
            slot([(0,.492,.164),(0,.506,.207),(0,.409,.365),(0,.367,.389)])
            slot([(.59,.893,.176),(.559,.912,.208),(.496,.923,.354),(.491,.894,.386)])
            for j in range(7):
                z=.201+j*.025
                tube(C,[fascia(t,z,.015) for t in span(0,.499-.016*j,22)],.004)
            for j in range(3):
                z=.226+j*.05
                surface(A,[[fascia(t,z+dz,d) for t in span(.55-j*.018,.916,23)] for dz,d in [(-.009,.008),(.004,.024),(.01,.009)]],(0,e,0))
            # Headlamp bezels follow the bonnet in both directions.
            def lamp(a,b,d):
                t=.494+.444*a
                y=2.194-.087*a*a-.009*a-b*(.041+.173*sin(pi*a)**.65)
                x,v,z=skin(y,t)
                return s*x,v+d*.56,z+d*.83
            for m,lo,hi,d in [(B,0,1,.005),(A,.145,.851,.008),(B,.185,.808,.01),(H,.066,.148,.014)]:
                surface(m,[[lamp(a,b,d) for a in span(0,1,32)] for b in span(lo,hi,8)],(0,1,1))
            for b in (0,1):
                tube(C,[lamp(a,b,.006) for a in span(0,1,39)],.006)
            for a in (0,1):
                tube(C,[lamp(a,b,.006) for b in span(0,1,8)],.005)
            for j in range(3):
                a=.304+j*.19
                surface(S,[[lamp(u,b,.014) for u in span(a-.078,a+.078,6)] for b in span(.24,.774,4)],(0,1,1))
                surface(H,[[lamp(u,b,.017) for u in span(a-.048,a+.048,5)] for b in span(.326,.612,3)],(0,1,1))
        else:
            # Continuous plate fitted once across the centre line
            if s==1:
                oval(C,(0,-2.241,.45),(.292,.018,.089),36,12,.24)
                oval(K,(0,-2.255,.45),(.277,.013,.077),36,12,.24)
            oval(A,(s*.238,-2.269,.45),(.006,.004,.006),8,4)
            slot([(.581,.809,.323),(.547,.851,.36),(.624,.897,.51),(.668,.877,.53)])
            for j in range(4):
                tube(C,[fascia(t,.362+j*.042,.02) for t in span(.549+j*.026,.842+j*.011,14)],.009)
            for m,z0,z1,d in [(B,.577,.688,.006),(D,.599,.671,.011),(R,.645,.659,.014)]:
                surface(m,[[fascia(t,z+.012*t*t,d) for t in ts] for z in span(z0,z1,6)],(0,e,0))
            for j in range(16):
                a=.412+j*.033
                surface(R,[[fascia(t+.022*f,.609+.033*f+.012*t*t,.016) for t in (a,a+.012)] for f in (0,1)],(0,e,0))
            surface(C,[[fascia(t,z,d) for t in ts] for z,d in [(.107,-.222),(.109,.094),(.13,.095),(.174,.081),(.228,.062),(.267,.051),(.298,.038),(.314,-.007)]],(0,e,0))
            for x in [.115,.247,.628]:
                surface(C,[[(s*x+dx,y,z) for y,z in [(-2.282,.09),(-2.287,.181),(-2.225,.23),(-1.928,.157),(-1.928,.089)]] for dx in (-.006,.006)],(0,-1,0),False,True)
                for dx in (-.006,.006):
                    surface(C,[[(s*x+dx,y,z) for y in (a,b)] for z,a,b in [(.09,-2.282,-1.928),(.181,-2.287,-2.06),(.23,-2.225,-2.223)]],(dx,0,0))
            for x in (.384,.526):
                y=-2.301+.026*(x/.526)**4
                oval(K,(s*x,y,.216),(.064,.008,.062))
                tube(S,[(s*x+.062*cos(t),y-.006,.216+.058*sin(t)) for t in span(0,2*pi,32)],.005)
                tube(A,[(s*x,y+.141,.216),(s*x,y,.216)],.063,32)

# custom lettering on plate
for x,paths in [(-.094,[[(0,0),(0,1),(.85,1),(1,.83),(1,.61),(.85,.47),(0,.47)],[(.46,.47),(1,0)]]),(.002,[[(1,1),(.16,1),(0,.85),(0,.59),(.14,.51),(.85,.51),(1,.38),(1,.14),(.86,0),(0,0)]])]:
    for path in paths:
        tube(S,[(x+.078*u+.018*v,-2.27,.418+.066*v) for u,v in path],.007)
# wing and pylons
for s in (-1,1):
    # Box-section uprights capped by the wing underside.
    upright=[(.795,-2.083,-1.921),(.865,-2.067,-1.946),(.954,-2.13,-2.048),(1.028,-2.179,-2.079)]
    surface(C,[[(s*.461+dx,y,z) for dx,y in [(-.015,a),(.015,a),(.015,b),(-.015,b)]] for z,a,b in upright],(0,-1,0),False,True)
    oval(B,(s*.461,-1.996,.845),(.049,.122,.017),16,6,.56)
    oval(C,(s*.925,-2.12,1.045),(.009,.156,.064),20,8,.55)
surface(C,[[(x,y,z+.048*x*x) for y,z in [(-2.272,1.065),(-2.081,1.036),(-1.979,1.035),(-1.963,1.023),(-2.016,1.005),(-2.102,1.005),(-2.272,1.047)]] for x in span(-.93,.93,22)],(0,0,1),True,True)
flush('Vortex')

for s,lr in [(-1,'L'),(1,'R')]:
    for y,fr in [(1.27,'F'),(-1.27,'R')]:
        pivot=(s*.809,y,.345)
        def hub(r,d,a):
            return s*(.809+d),y+r*cos(a),.345+r*sin(a)
        def lathe(m,points,out,n=56):
            surface(m,[[hub(r,d,a) for a in span(0,2*pi,n)[:-1]] for r,d in points],out,True,True)
        lathe(T,[(.24,.124),(.258,.142),(.289,.146),(.322,.135),(.34,.119),(.345,.099),(.345,-.099),(.34,-.119),(.32,-.135),(.27,-.139),(.24,-.125),(.24,.124)],(s,0,0))
        for d in [-.073,-.025,.025,.073]:
            lathe(K,[(.3455,d-.005),(.3455,d+.005)],(0,1,0))
        for r in [.268,.31]:
            lathe(T,[(r-.002,.144),(r,.148),(r+.002,.144)],(s,0,0))
        lathe(A,[(.233,.131),(.246,.145),(.257,.143),(.258,-.124),(.235,-.127),(.233,.131)],(s,0,0))
        lathe(S,[(.249,.146),(.256,.146)],(s,0,0))
        # Dished forged spokes and deeply set cross-drilled rotors
        lathe(C,[(0,.048),(.197,.048),(.202,.044),(.202,.031),(0,.031)],(s,0,0))
        lathe(A,[(.123,.049),(.19,.049)],(s,0,0))
        lathe(B,[(0,.092),(.064,.092),(.089,.052)],(s,0,0))
        lathe(S,[(.025,.095),(.029,.095)],(s,0,0))
        for a in span(0,2*pi,5)[:-1]:
            for k in (-1,1):
                spoke=[(.054,.214,.091,.149),(.106,.133,.122,.151),(.196,.061,.15,.227),(.246,.066,.136,.325)]
                surface(A,[[hub(r,d,a+u+shift*k) for u,d in [(-w,h),(w,h),(w,h-.029),(-w,h-.029)]] for r,w,h,shift in spoke],(s,0,0),False,True)
                surface(S,[[hub(r,h+.002,a+u+shift*k) for u in (-w*.59,w*.59)] for r,w,h,shift in spoke],(s,0,0))
            oval(S,hub(.043,.097,a+.575),(.009,.009,.009),8,4)
        for a in span(0,2*pi,14)[:-1]:
            for j in range(3):
                oval(K,hub(.178-j*.019,.05,a+.092*j),(.002,.006,.006),6,4)
        oval(A,hub(0,.093,0),(.009,.023,.023))
        flush('Wheel'+fr+lr,pivot)
        oval(Y,hub(.166,.071,pi),(.026,.037,.091),12,6,.6)
        flush('Pad'+fr+lr,pivot)

# Match the track to a compact two-seater. Keep rolling diameter and
# hub coordinates in the same space as the brake assemblies.
for obj in bpy.context.scene.objects:
    if obj.type!='MESH':continue
    wheel=obj.name.startswith(('Wheel','Pad'))
    if wheel:
        obj.location.x=(.769 if obj.location.y>0 else .767)*(1 if obj.location.x>0 else -1)
        obj.location.y=1.242 if obj.location.y>0 else -1.242
    for vertex in obj.data.vertices:
        p=vertex.co
        if wheel:
            p.x*=.801 if obj.location.y>0 else .865
        else:
            # Narrow the shoulder, retaining the outboard tips of the mirrors.
            p.x*=.8955+.019*eased((abs(p.x)-.944)/.138)*eased((p.z-.86)/.045)
            p.y+=.078*eased((-p.y-1.664)/.51)
            p.y-=(1 if p.y>0 else -1)*eased(abs(p.y)/.85)*(.028-.0116*eased((abs(p.y)-1.67)/.489))
            p.z-=.024*eased((p.z-.836)/.433)
    obj.data.update()
bpy.context.view_layer.update()
for obj in bpy.context.scene.objects:
    cloud=[obj.matrix_world@v.co for v in obj.data.vertices]
    if obj.name=="Shell":print("Half-width",max(abs(p.x) for p in cloud if p.z<.85))
    print(obj.name,[(round(min(p[i] for p in cloud),4),round(max(p[i] for p in cloud),4)) for i in range(3)])
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from vehicle_finish import bake_vehicle
bake_vehicle()
bpy.ops.export_scene.gltf(export_vertex_color='ACTIVE',filepath=str(Path(__file__).resolve().parents[1]/'assets/RS.glb'),
    export_format='GLB',export_yup=True,export_animations=False)
