"""Original Vikhr fastback. Run Blender -b -t 4 -P tools/model_rs.py.
Append -- --clay for three monochrome body previews without export.
Visual reference https://www.cgtrader.com/3d-models/car/sport-car/porsche-718-cayman-gt4-2020
Dimensions https://newsroom.porsche.com/dam/jcr%3A2ce145ce-3b81-4e71-be41-2b617187ba6d/S19_2630.pdf
"""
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

# Rails sampled against the axle centres in the Porsche 718 GT4
# dimension sheet S19_2630. Distances in metres, nose along +Y.
# Each station gives crown height, roof edge (x,z), belt (x,z),
# fender crest (x,z) and maximum section width. All surfaces share
# common guides, including the glazing and its painted returns.
from math import exp
from functools import lru_cache

def clamp(t):
    return min(1,max(0,t))

def eased(t):
    t=clamp(t)
    return t*t*(3-2*t)

rails=[
 (-2.14,.757,.480,.759,.649,.753,.729,.746,.822),
 (-2.11,.794,.484,.791,.652,.785,.738,.761,.835),
 (-2.04,.817,.489,.817,.669,.802,.749,.785,.852),
 (-1.84,.846,.492,.851,.680,.850,.768,.846,.874),
 (-1.62,.908,.498,.914,.689,.906,.770,.899,.890),
 (-1.33,1.015,.519,.992,.699,.920,.766,.928,.901),
 (-1.12,1.095,.548,1.030,.719,.917,.775,.924,.899),
 (-.975,1.141,.575,1.060,.736,.910,.789,.913,.889),
 (-.80,1.185,.599,1.109,.748,.895,.799,.898,.876),
 (-.57,1.238,.623,1.157,.757,.877,.805,.875,.862),
 (-.32,1.264,.633,1.192,.765,.866,.809,.863,.854),
 (-.16,1.269,.638,1.197,.769,.862,.811,.859,.852),
 ( .02,1.257,.646,1.180,.772,.855,.815,.853,.852),
 ( .17,1.222,.662,1.133,.775,.850,.817,.850,.855),
 ( .39,1.104,.700,.994,.776,.847,.818,.848,.860),
 ( .59,.974,.731,.870,.774,.843,.817,.849,.868),
 ( .72,.875,.697,.826,.753,.841,.803,.851,.875),
 ( .91,.819,.605,.808,.704,.846,.779,.861,.884),
 (1.24,.784,.513,.800,.643,.855,.731,.862,.890),
 (1.51,.737,.488,.757,.626,.814,.714,.829,.883),
 (1.74,.676,.474,.691,.618,.740,.694,.761,.865),
 (1.96,.598,.452,.602,.603,.635,.679,.651,.835),
 (2.12,.526,.441,.535,.579,.561,.656,.573,.803),
 (2.17,.498,.430,.500,.562,.524,.644,.535,.786),
 (2.19,.464,.427,.465,.556,.483,.641,.494,.778)]

@lru_cache(None)
def section(y):
    return profile(rails,y)

def side(s,p,offset=0):
    return (s*(p[0]+offset),p[1],p[2])

def plan(y,x):
    end=eased((abs(y)-1.65)/.64)
    return y-(.215 if y>0 else -.176)*end*(x/.82)**3

def bez(a,b,c,d,u):
    v=1-u
    return v**3*a+3*u*v*(v*b+u*c)+u**3*d

# Crown, wraparound windscreen and backlight. Bend the centre of the
# glass forward between the pillars without moving the sill or axles.
def crown(y,u):
    h,a,b,*_=section(y)
    q=eased((y+.22)/.87)*(1-eased((y-.65)/.78))
    v=y+.242*q*(1-u*u)-.114*eased((-y-.41)/.69)*(1-eased((-y-1.10)/.52))*(1-u*u)
    x=a*u
    z=h+(b-h)*(.76*u*u+.24*u**8)
    return x,plan(v,x),z

# Use the same slope on both sides of the forward deck rail.
def deck_slope(y):
    _,a,b,c,d,k,l,w=section(y)
    return 2*(l-b)/(k-a)

def window(y,u):
    h,a,b,c,d,*_=section(y)
    cabin=eased((y+1.48)/.54)*(1-eased((y-.54)/.25))
    x=a+(c-a)*u+.024*cabin*sin(pi*u)
    z=b+(d-b)*u+.013*cabin*sin(pi*u)
    f=eased((y-.688)/.32)
    rail=b+(d-b)*eased(u)+(c-a)*u*(1-u)*((1-u)*3.44*(b-h)/a-u*deck_slope(y))
    return x,plan(y,x),z+f*(rail-z)

def deck(y,u):
    _,a,b,c,d,k,l,w=section(y)
    x=c+(k-c)*u
    tangent=2*(l-d)
    tangent+=eased((y-.688)/.32)*((k-c)*deck_slope(y)-tangent)
    return x,plan(y,x),d+(l-d)*eased(u)+tangent*u*(1-u)**2

def shoulder(y,u):
    *_,k,l,w=section(y)
    x=bez(k,k+(w-k)*.64,w-.004,w,u)
    return x,plan(y,x),l-(.088+.036*eased((abs(y)-1.45)/.65))*u*u

def skin(y,t):
    if t<=.56:return crown(y,t/.56)
    if t<=.72:return window(y,(t-.56)/.16)
    if t<=.82:return deck(y,(t-.72)/.1)
    return shoulder(y,(t-.82)/.18)

def opening(y):
    d=abs(abs(y)-1.242)
    return .345+sqrt(max(0,.376**2-d*d))

# Recess the entire side blade behind the trailing edge of the door.
# The intake is the steep part of its return into the rear haunch.
def inlet_edge(z):
    return -.38-.49*(z-.25)-.021*sin(9*(z-.25))

def bodyside(y,z):
    w,v,h=shoulder(y,1)
    d=max(0,h-z)
    r=sqrt((abs(y)-1.242)**2+max(0,z-.345)**2)
    belly=eased((.98-abs(y))/.44)
    x=w-.045*eased(d/.58)-.018*eased((.26-z)/.11)
    x+=.003*eased((.480-r)/.102)*eased(d/.078)
    x-=.019*belly*eased((.681-z-.027*y)/.06)*eased((z-.236)/.106)
    x+=.009*belly*exp(-((z-.249)/.034)**2)
    f=y-inlet_edge(z)
    x-=.084*eased((.696-z)/.074)*eased((z-.237)/.128)*eased((f+.187)/.096)*(1-eased((f+.089)/.125))
    taper=eased((abs(y)-1.67)/.47)
    return x-.021*taper*eased(d/.28),v+(.080 if y<0 else -.029)*taper*eased((.43-z)/.3),z

def flank(y,f):
    low=opening(y)
    return bodyside(y,low+(shoulder(y,1)[2]-low)*f)

arcs=[[e*1.242+.376*sin(a) for a in span(-pi/2,pi/2,40)] for e in (-1,1)]
runs=[span(-2.14,-1.618,22),span(-.866,.866,72),span(1.618,2.19,32)]
ys=runs[0][:-1]+arcs[0][:-1]+runs[1][:-1]+arcs[1][:-1]+runs[2]
ts=span(0,.56,19)[:-1]+span(.56,.72,10)[:-1]+span(.72,.82,6)[:-1]+span(.82,1,13)
fs=span(0,1,21)
oval(K,(0,0,.303),(.608,1.94,.17),24,8,.23)

for s in (-1,1):
    for lo,hi,m in [(-2.14,-1.38,P),(-1.38,-1.315,B),(-1.315,-.62,G),(-.62,-.577,B),(-.577,.093,P),(.093,.143,B),(.143,.611,G),(.611,.688,B),(.688,2.19,P)]:
        path=[lo]+[y for y in ys if lo<y<hi]+[hi]
        for a,b,metal in [(0,.924,m),(.924,.953,B if m==G else m),(.953,1,P)]:
            surface(metal,[[side(s,crown(y,u)) for u in span(a,b,20 if a==0 else 2)] for y in path],(0,0,1))
    # Quarterlight tapers at both ends, with the C pillar wrapping down
    # to the shoulder and a canted divider just behind the seat.
    def bounds(y):
        rear=clamp((-.56-y)/.394)**2
        front=eased((y-.36)/.235)
        return .065+.13*rear+.074*front,.94-.49*rear-.32*front
    for lo,hi,m in [(-2.14,-.953,P),(-.953,-.926,B),(-.926,-.55,G),(-.55,-.505,B),(-.505,.553,G),(.553,.588,B),(.588,2.19,P)]:
        path=[lo]+[y for y in ys if lo<y<hi]+[hi]
        for i,metal in enumerate([P,B,m,B,P] if m!=P else [P]*5):
            def quarter(y,f):
                a,b=bounds(y)
                div=[0,a,a+.043,b-.043,b,1]
                u=div[i]+f*(div[i+1]-div[i])
                return side(s,window(y+.078*(u-.5)*eased((.31-abs(y+.526))/.25)+.143*u*(1-u)*eased((-.75-y)/.19)*eased((y+1.4)/.36),u))
            surface(metal,[[quarter(y,f) for f in span(0,1,10 if i in (0,2,4) else 2)] for y in path],(s,0,.15))
    surface(P,[[side(s,skin(y,t)) for t in ts if t>=.72] for y in ys],(0,0,1))
    surface(P,[[side(s,flank(y,f)) for f in fs] for y in ys if y<=-.86599],(s,0,0))
    surface(P,[[side(s,flank(y,f)) for f in fs] for y in ys if y>=.86599],(s,0,0))
    # Use a UV grid aligned to the changing aperture rather than laying
    # a black patch over the door. The two lips have 90 mm of relief.
    def blade(z,i):
        cut=inlet_edge(z)
        back=-.866
        front=.866
        width=eased((z-.31)/.107)*eased((.66-z)/.067)
        edges=[back,cut-.188,cut-.118-.057*width,cut-.082+.026*width,cut+.052,front]
        return [side(s,bodyside(y,z)) for y in span(edges[i],edges[i+1],[10,3,7,9,36][i])]
    for i in range(5):
        for lo,hi in [(.135,.306),(.306,.64),(.64,.715)]:
            surface(K if i==2 and lo==.306 else P,[blade(z,i) for z in span(lo,hi,round((hi-lo)*88))],(s,0,0))
    surface(P,[[side(s,bodyside(y,z)) for z in span(.715,shoulder(y,1)[2],5)] for y in runs[1]],(s,0,0))
    for run in (runs[0],runs[2]):
        surface(P,[[side(s,bodyside(y,z)) for z in span(.135,.345,9)] for y in run],(s,0,0))
    for arc in arcs:
        edge=[bodyside(arc[0],z) for z in span(.135,.345,9)[:-1]]
        edge+=[flank(y,0) for y in arc]
        edge+=[bodyside(arc[-1],z) for z in span(.345,.135,9)[1:]]
        tube(P,[side(s,p) for p in edge],.004)
        surface(K,[[side(s,p,d) for d in (0,-.339)] for p in edge],(0,0,-1))
        surface(K,[[side(s,(.55,y,z)) for z in (.135,opening(y)+.002)] for y in arc],(s,0,0))
    surface(C,[[side(s,(.803-.017*cos(3*y)+dx,y,z)) for dx,z in [(-.16,.11),(.044,.11),(.048,.127),(.012,.153),(-.062,.193)]] for y in span(-.866,.866,28)],(0,0,-1))
    # Clamshell shut lines and door perimeter.
    # Taper the luggage lid into the slot above the nose.
    line=[side(s,crown(y,.98-.111*(y-.688))) for y in span(.688,1.888,60)]
    line+=[side(s,crown(1.888+.154*sin(a),.602+.245*cos(a))) for a in span(0,pi/2,20)[1:]]
    line+=[side(s,crown(2.042+.025*(1-u*u),.602*u)) for u in span(1,0,20)[1:]]
    tube(K,line,.0022)
    # Hatch seam follows the backlight before turning around the uprights.
    tube(K,[side(s,window(y,.095+.29*eased((-y-1.305)/.48))) for y in span(-.58,-2.14,84)],.003)
    for y,end in [(.537,.695),(-.51,-.565)]:
        tube(K,[side(s,skin(y+(end-y)*u,.72+.28*u)) for u in span(0,1,20)],.003)
    path=[(.695,shoulder(.695,1)[2]),(.726,.673),(.732,.541),(.718,.275),(.693,.249),(-.194,.249),(-.288,.26),(-.369,.291),(-.415,.327)]
    path+=[(inlet_edge(z)+.017,z) for z in span(.35,.634,22)]
    path+=[(-.559,.685),(-.565,shoulder(-.565,1)[2])]
    tube(K,[side(s,bodyside(a+(b-a)*t,c+(d-c)*t),.002) for (a,c),(b,d) in zip(path,path[1:]) for t in span(0,1,8)[:-1]],.003)
    oval(B,side(s,bodyside(-.403,.704),.002),(.014,.117,.022),16,6,.58)
    oval(P,side(s,bodyside(-.403,.71),.012),(.014,.112,.015),16,6,.55)
    tube(B,[(s*.775,.445,.833),(s*.85,.428,.898),(s*.897,.422,.925)],.024,12)
    oval(B,(s*.888,.415,.941),(.108,.077,.048))
    oval(P,(s*.888,.427,.958),(.109,.078,.042))
    oval(S,(s*.889,.361,.936),(.084,.017,.031))

    # Two parked wipers on the curved windscreen with offset hinge arms.
    def wiper(u,travel,depth):
        p=Vector(side(s,crown(.576-.035*travel+.024*u,u)))
        return p+Vector((0,.63*depth,.78*depth))
    tube(B,[wiper(u,0,.009) for u in span(.047,.906,26)],.005,8)
    tube(C,[wiper(.806,-1,.012),wiper(.734,-.77,.017),wiper(.424,0,.016)],.007,8)
    oval(B,wiper(.424,0,.014),(.03,.012,.009),14,6,.68)

flush('Shell')
for s in (-1,1):
    # bucket seat with harness slots, bolster and piping
    oval(L,(s*.36,-.347,.877),(.213,.081,.204),20,10,.56)
    oval(C,(s*.36,-.381,1.106),(.121,.065,.09),16,8,.64)
    for k in (-1,1):
        oval(K,(s*.36+k*.082,-.418,1.004),(.048,.019,.026))
        oval(B,(s*.36+k*.2,-.282,.829),(.061,.108,.178))
# Lined cockpit tub and rear parcel shelf
surface(K,[[(.737*t,y,.817-.032*t*t) for t in span(-1,1,24)] for y in span(-1.215,.63,28)],(0,0,1))
oval(L,(0,-.95,.889),(.537,.354,.042),28,8,.49)
for s in (-1,1):
    for i in range(7):
        tube(B,[(s*.235,-.86-i*.035,.943),(s*.514,-.86-i*.035,.943)],.007)
# Continuous dash top and a shallow cowl over the driver instruments.
def dashboard(x,t):
    y=.36+.386*t-.128*(x/.701)**2
    z=.869-.051*t-.034*(x/.701)**2
    z+=.065*exp(-((x+.355)/.191)**4)*(1-eased((t-.05)/.78))
    return x,y,z
surface(C,[[dashboard(x,t) for x in span(-.701,.701,64)] for t in span(0,1,16)],(0,0,1))
surface(K,[[Vector(dashboard(x,0))-Vector((0,.018*t,.091*t)) for x in span(-.701,.701,64)] for t in (0,1)],(0,-1,0))
for s in (-1,1):
    for i in range(3):
        tube(K,[dashboard(s*x,.633+.029*i) for x in span(.063,.53,24)],.004)


tube(B,[(-.365+.163*cos(a),.315-.044*sin(a),.894+.153*sin(a)) for a in span(0,2*pi,32)],.018,10)
tube(B,[(0,.163,1.222),(0,.224,1.15)],.012)
oval(B,(0,.22,1.15),(.119,.027,.036),16,6,.47)

flush('Interior')
# Curved bumpers. Each aperture includes its own return and recessed core.
for e in (-1,1):
    end=2.19 if e==1 else -2.14
    def fascia(t,z,d=0):
        x,v,h=skin(end,t)
        w,_,top=skin(end,1)
        bx,by,_=bodyside(end,z)
        inset=bx-w
        v+=(by-skin(end,1)[1])*t**4
        lower=eased((.354-z)/.229)
        bow=(.021 if e>0 else .033)*eased((h-z)/.197)-(.057 if e>0 else .069)*lower
        if e<0:
            # Raised impact beam around the recessed number plate.
            bow+=.029*eased((.594-z)/.079)*eased((z-.27)/.079)
            bow-=.032*eased((.451-.45*(z-.33)-x)/.04)*eased((.534-z)/.038)*eased((z-.322)/.04)
            bow-=.017*eased((z-.55)/.06)*eased((.757-z)/.037)
        return s*(x+inset*t**4),v+e*(bow*(1-t**4)+d*(1-.82*t**8)),z
    for s in (-1,1):
        def row(f):
            return [fascia(t,.345+(skin(end,t)[2]-.345)*f) for t in ts]
        surface(P,[[fascia(t,z) for t in ts] for z in span(.135,.345,9)[:-1]]+[row(f) for f in fs],(0,e,0))
        def splitter(t,z,d):
            x,v,h=fascia(t,.135)
            return x+s*t*d,v+e*d*(1-t**4),z
        if e>0:
            surface(C,[[splitter(t,z,d) for t in ts] for z,d in [(.151,0),(.137,.065),(.113,.073),(.108,-.14)]],(0,e,0))
            surface(C,[[side(s,bodyside(y,.135),d)[:2]+(z,) for d,z in [(-.097,.105),(.026,.11),(.025,.128),(-.048,.163)]] for y in span(1.618,2.19,20)],(s,0,0))
        else:
            surface(C,[[side(s,bodyside(y,.135),d)[:2]+(z,) for d,z in [(-.162,.109),(.014,.11),(.018,.126),(-.027,.149)]] for y in span(-2.14,-1.618,20)],(s,0,0))
        def slot(rows,metal=C):
            def ring(a,b,z,d):
                return [fascia(t,z,d) for t in span(a,b,24)]
            rows=[tuple(u+(v-u)*f for u,v in zip(a,b)) for a,b in zip(rows,rows[1:]) for f in span(0,1,5)[:-1]]+[rows[-1]]
            surface(K,[ring(a,b,z,.008) for a,b,z in rows],(0,e,0))
            for a,b in zip(rows,rows[1:]):
                for i in (0,1):
                    if a[i]==b[i]==0:continue
                    surface(metal,[[fascia(u[i]+f,u[2],d) for f,d in [(0,.006),(.003*(2*i-1),.021),(.012*(2*i-1),.023),(.021*(2*i-1),-.006)]] for u in (a,b)],(0,e,0))
            for a,b,z in [rows[0],rows[-1]]:
                surface(metal,[ring(a,b,z,d) for d in (.005,.026)],(0,e,0))
        if e==1:
            slot([(0,.485,.153),(0,.5,.18),(0,.417,.289),(0,.381,.308)])
            slot([(.638,.902,.17),(.611,.93,.195),(.497,.949,.339),(.493,.924,.383),(.535,.888,.409)])
            for j in range(6):
                z=.169+j*.024
                tube(C,[fascia(t,z,.015) for t in span(0,.481-.018*j,22)],.003)
            for j in range(8):
                z=.193+j*.023
                tube(C,[fascia(t,z,.016) for t in span(.612-j*.014,.923,24)],.0028)
            for j in range(14):
                a=.612+j*.022
                tube(C,[fascia(a,z,.016) for z in span(.192,.351,8)],.002)
            for m,r,d in [(B,.016,.016),(H,.006,.029)]:
                tube(m,[fascia(t,.376-.01*t*t,d) for t in span(.557,.884,32)],r,12)
            # Round projector and four independent running lights on a domed bed.
            def lightpoint(u,v,d):
                y=1.87+.188*v+.044*u
                x=.651+.151*u-.05*v
                lo,hi=.56,1.
                for _ in range(15):
                    t=(lo+hi)*.5
                    if skin(y,t)[0]<x:lo=t
                    else:hi=t
                _,q,z=skin(y,t)
                d+=(.023-.018*u)*max(0,1-u*u-v*v)
                return s*x,q+d*.47,z+d*.89
            def lamp(a,r,d):
                u=cos(a)*r
                v=sin(a)*r
                return lightpoint(u*(1-.105*v),v,d)
            for m,lo,hi,d in [(B,.001,1,.005),(A,.902,.944,.009),(C,.001,.856,.007)]:
                surface(m,[[lamp(a,r,d) for a in span(0,2*pi,64)] for r in span(lo,hi,14 if lo<.01 else 2)],(0,1,1))
            # Orient the projector independently of the steep inboard flank.
            center=Vector(lightpoint(.179,.057,.015))
            def projector(a,r,d):
                return center+Vector((s*(.967*r*cos(a)+.254*d),.706*d-.683*r*sin(a)-.185*r*cos(a),.66*d+.73*r*sin(a)-.173*r*cos(a)))
            for m,cross in [(K,[(.065,-.031),(.064,.002)]),
                            (A,[(.064,.002),(.059,.006),(.052,.006)]),
                            (K,[(.052,.006),(.041,.005)]),
                            (S,[(.041,.005),(.037,.008)]),
                            (A,[(.037,.008),(.023,.011)]),
                            (H,[(.023,.011),(.0001,.013)])]:
                surface(m,[[projector(a,r,d) for a in span(0,2*pi,48)] for r,d in cross],(0,1,1))
            for j in (-1,1):
                for k in (-1,1):
                    for m,r,d in [(S,.058,.012),(H,.032,.016)]:
                        tube(m,[lightpoint(j*.522+u,k*.358-.041-.13*u,d) for u in span(-.164,.164,10)],r*.138,10)
        else:
            if s==1:
                oval(C,(0,-2.178,.432),(.276,.015,.076),36,12,.24)
                oval(K,(0,-2.19,.432),(.265,.013,.067),36,12,.24)
            oval(A,(s*.238,-2.204,.432),(.006,.004,.006),8,4)
            # Separate wing-shaped lenses joined by a satin black trim.
            surface(B,[[fascia(t,z+.012*t*t,.015) for t in span(0,.566,38)] for z in span(.654,.701,5)],(0,-1,0))
            surface(P,[[fascia(t,z-.019*t*t,d) for t in span(0,.625,42)] for z,d in [
                (.696,.004),(.712,.024),(.728,.028),(.743,.022),(.756,-.005)]],(0,-1,0))
            tube(K,[fascia(t,.553+.021*t**4,.003) for t in span(0,.963,64)],.0027)
            def tail(a,r,d):
                u,v=cos(a)*r,sin(a)*r
                t=.736+.247*u+.025*v
                z=.649+.019*u+.087*v*(1+.139*u)
                return fascia(t,z,(d+.009*(1-r*r))*(1-.4*t**4))
            for m,lo,hi,d in [(B,.001,1,.009),(A,.91,.935,.011),(D,.001,.889,.014)]:
                surface(m,[[tail(a,r,d) for a in span(0,2*pi,72)] for r in span(lo,hi,14)],(0,e,0))
            for m,width,d in [(K,.011,.019),(R,.007,.031)]:
                tube(m,[fascia(t,.632+.025*eased((t-.532)/.405),(d-.002*((t-.74)/.2)**2)*(1-.4*t**4)) for t in span(.557,.929,48)],width,12)
            for j in range(10):
                t=.585+.032*j
                tube(D,[fascia(t+u,.611+.018*j/10,.017) for u in (0,.021)],.004)
            # Low reflectors above the diffuser.
            tube(D,[fascia(t,.342+.025*(t-.55),.013) for t in span(.583,.919,32)],.013,10)
            surface(C,[[fascia(t,z-.123*eased((t-.674)/.326)*eased((z-.105)/.209),d) for t in ts] for z,d in [(.107,-.177),(.109,.094),(.13,.095),(.174,.081),(.228,.062),(.267,.051),(.298,.038),(.314,-.007)]],(0,e,0))
            for x in [.115,.247]:
                surface(C,[[(s*x+dx,y,z) for y,z in [(-2.215,.09),(-2.214,.181),(-2.165,.23),(-1.868,.157),(-1.868,.089)]] for dx in (-.006,.006)],(0,-1,0),False,True)
                for dx in (-.006,.006):
                    surface(C,[[(s*x+dx,y,z) for y in (a,b)] for z,a,b in [(.09,-2.222,-1.868),(.181,-2.227,-2.00),(.23,-2.165,-2.163)]],(dx,0,0))
            for t in (.602,.663,.724,.785):
                surface(B,[[fascia(t+dt,z,d) for dt,d in [(-.009,.044),(-.003,.094),(.003,.094),(.009,.044)]]
                           for z in span(.116,.259-.21*(t-.602),6)],(0,-1,0))
            x=.384
            y=-2.213
            oval(K,(s*x,y,.216),(.079,.008,.072))
            tube(S,[(s*x+.077*cos(t),y-.006,.216+.069*sin(t)) for t in span(0,2*pi,32)],.005)
            tube(A,[(s*x,y+.141,.216),(s*x,y,.216)],.076,48)

# custom lettering on plate
for x,paths in [(-.094,[[(0,0),(0,1),(.85,1),(1,.83),(1,.61),(.85,.47),(0,.47)],[(.46,.47),(1,0)]]),(.002,[[(1,1),(.16,1),(0,.85),(0,.59),(.14,.51),(.85,.51),(1,.38),(1,.14),(.86,0),(0,0)]])]:
    for path in paths:
        tube(S,[(x+.078*u+.018*v,-2.205,.399+.066*v) for u,v in path],.007)
# wing and pylons
for s in (-1,1):
    # Box-section uprights capped by the wing underside.
    upright=[(.795,-2.023,-1.861),(.865,-2.007,-1.886),(.954,-2.07,-1.988),(1.028,-2.119,-2.019)]
    surface(C,[[(s*.461+dx,y,z) for dx,y in [(-.015,a),(.015,a),(.015,b),(-.015,b)]] for z,a,b in upright],(0,-1,0),False,True)
    oval(B,(s*.461,-1.936,.821),(.049,.122,.017),16,6,.56)
    oval(P,(s*.858,-2.055,1.061),(.007,.16,.044),32,12,.69)
surface(P,[[(x,y,z+.048*x*x) for y,z in [(-2.212,1.058),(-2.021,1.032),(-1.919,1.03),(-1.903,1.023),(-1.956,1.014),(-2.042,1.013),(-2.212,1.047)]] for x in span(-.862,.862,22)],(0,0,1),True,True)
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
        if not wheel:
            # Shape shell, glazing and trim together to keep shut lines flush.
            x,y,z=abs(p.x),p.y,p.z
            shoulder_band=eased((z-.687)/.15)*(1-eased((z-.912)/.32))
            waist=exp(-((y-.10)/.78)**2)
            p.z-=.038*waist*shoulder_band
            # Narrow the greenhouse, pull the foot of the screen forward and
            # lift the rear arches into the sweep of the side windows.
            p.x*=1-.057*eased((z-.839)/.32)*eased((y+1.6)/.55)*(1-eased((y-.51)/.45))*(1-eased((x-.745)/.114))
            p.y+=.074*exp(-((y-.72)/.384)**2)*eased((z-.57)/.229)
            p.z+=.022*exp(-((y+1.188)/.512)**2)*eased((x-.46)/.317)*eased((z-.71)/.21)
            # Drop the front luggage compartment between the high arches.
            nose=eased((y-.54)/.85)
            p.z-=nose*(.069-.049*eased((x-.34)/.371))*eased((z-.405)/.245)
            p.z+=.018*exp(-((y-1.355)/.439)**2)*eased((x-.459)/.247)*eased((z-.708)/.145)
            # Give the rear valance a rising lower edge behind the tyre.
            p.z+=.052*eased((-y-1.608)/.401)*eased((x-.44)/.353)*(1-eased((z-.19)/.23))
            # Taper the nose in plan and pull the flanks under the sill.
            p.x*=1-.031*eased((y-1.719)/.47)*eased((z-.186)/.351)
            p.x*=1-.018*waist*(1-eased((z-.196)/.236))
            if y<-1.7 and z>.86:
                p.z-=.043*eased((z-.86)/.154)
        if not wheel and p.y< -1.65:
            # Tuck in the diffuser corners below the vents and crown
            # the deck without moving the wing or the centre exhausts.
            rear=eased((-p.y-1.65)/.43)*eased((.905-p.z)/.15)
            p.y+=rear*(.102*max(0,(abs(p.x)-.51)/.35)**2+.034*eased((.35-p.z)/.135)*eased((abs(p.x)-.5)/.22))
            p.z+=rear*.019*eased((p.z-.674)/.101)*(1-(p.x/.91)**2)
        if wheel:
            p.x*=.801 if obj.location.y>0 else .865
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
root=Path(__file__).resolve().parents[1]
folder=root/'builds/models-0.16'
folder.mkdir(exist_ok=True,parents=True)
if '--clay' in sys.argv:
    scene=bpy.context.scene
    scene.render.engine='BLENDER_WORKBENCH'
    shade=scene.display.shading
    shade.background_type='VIEWPORT'
    shade.background_color=(.19,.19,.19)
    shade.light='STUDIO'
    shade.studio_light='paint.sl'
    shade.color_type='MATERIAL'
    shade.show_cavity=True
    shade.cavity_type='WORLD'
    for m in mats:
        m.diffuse_color=m.node_tree.nodes.get('Principled BSDF').inputs['Base Color'].default_value
    mats[P].diffuse_color=(.43,.43,.43,1)
    bpy.ops.object.camera_add()
    cam=scene.camera=bpy.context.object
    scene.render.resolution_x=1000
    scene.render.resolution_y=480
    scene.render.resolution_percentage=100
    for name,p in [('side',(8,0,.63)),('front',(4.92,6.1,2.65)),('rear',(5,-6,2.34))]:
        cam.location=p
        cam.rotation_euler=(Vector((0,0,.52 if name!='side' else .63))-cam.location).to_track_quat('-Z','Y').to_euler()
        cam.data.type='ORTHO' if name=='side' else 'PERSP'
        cam.data.ortho_scale=4.85
        cam.data.lens=49
        scene.render.filepath=str(folder/f'RS-{name}.png')
        bpy.ops.render.render(write_still=True)
    sys.exit(0)
bake_vehicle()
bpy.context.preferences.filepaths.save_version=0
bpy.ops.wm.save_as_mainfile(filepath=str(folder/'RS.blend'))
bpy.ops.export_scene.gltf(export_vertex_color='ACTIVE',filepath=str(Path(__file__).resolve().parents[1]/'assets/RS.glb'),
    export_format='GLB',export_yup=True,export_animations=False)
