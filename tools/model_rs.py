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

# y, width, centre deck height, shoulder height
hull=[(-2.20,.896,.849,.796),(-1.85,.951,.857,.858),
      (-1.32,.977,.871,.902),(-.58,.91,.852,.845),
      (.22,.898,.825,.81),(.92,.948,.804,.822),
      (1.32,.964,.756,.836),(1.72,.941,.696,.776),
      (2.1,.883,.631,.661),(2.24,.834,.606,.591)]
def deck(y,t):
    w,z,h=profile(hull,y)
    f=abs(t)
    return (t*w,y-.16*max(0,(abs(y)-1.75)/.49)**2*f**4*(1 if y>0 else -1),
            z+(h-z)*f**3+.018*f*f+.036*f**8-.054*f**28)
def arch(y):
    d=abs(abs(y)-1.27)
    return .345+sqrt(max(0,.381**2-d*d)) if d<=.38101 else .143

def flank(y,f):
    w,v,h=deck(y,1)
    low=arch(y)
    hollow=min(1,max(0,(.94-abs(y))*4))
    x=w+profile([(0,-.041),(.12,-.016),(.25,-.011),(.5,-.002),(.8,.003),(.94,.006),(1,0)],f)[0]
    x+=.039*(1-f)**3*min(1,max(0,(.59-abs(abs(y)-1.27))*7))
    x-=hollow*.047*(1-f)*sin(pi*f)**2
    return x,v,low+(h-low)*f
ys=span(-2.2,-1.652,12)
for e in [-1,1]:
    ys.extend([1.27*e+.381*sin(a) for a in span(-pi/2,pi/2,36)])
    ys.extend(span(-.888,.888,28) if e==-1 else span(1.652,2.24,15))
# bottom of wheel openings extends down vertically
def side(s,p,offset=0):
    return (s*(p[0]+offset),p[1],p[2])
for s in (-1,1):
    surface(P,[[side(s,flank(y,f)) for f in [0,.08,.23,.42,.67,.8,.93,.975,1]] for y in ys],(s,0,0))
    surface(K,[[side(s,flank(y,0),d) for d in (-.032,-.28)] for y in ys],(0,0,-1))
    for e in (-1,1):
        arc=[e*1.27+.381*sin(a) for a in span(-pi/2,pi/2,36)]
        arc=[arc[0]-.001]+arc+[arc[-1]+.001]
        lip=[]
        for y in arc:
            x,v,z=flank(y,0)
            dy=y-e*1.27
            lip.append([side(s,(x+dx,v+dy*f,z+max(0,z-.345)*f)) for dx,f in [(-.032,0),(.006,0),(.011,.015),(.012,.045),(-.003,.094)]])
        surface(P,lip,(s,0,0))
        surface(K,[[side(s,(.615,y,z)) for z in (.146,.74)] for y in (e*1.27-.395,e*1.27+.395)],(s,0,0))
    surface(C,[[side(s,(.89+.017*y+dx,y,z+.04*abs(y)**5)) for dx,z in [(-.11,.115),(.041,.115),(.043,.136),(.012,.151),(-.075,.23)]] for y in span(-.91,.91,12)],(0,0,-1))
    # intake turning vanes in front of the haunches
    def duct(y,f,off):
        return side(s,flank(y,f),off)
    surface(B,[[duct(y,f,.007) for y in span(a,b,6)] for a,b,f in [
        (-.848,-.773,.106),(-.851,-.585,.243),(-.841,-.653,.4),(-.827,-.764,.61)]],(s,0,0))
    tube(C,[duct(y,f,.018) for y,f in [(-.766,.607),(-.649,.403),(-.581,.243),(-.772,.107),(-.845,.108)]],.009)
    for i in range(3):
        tube(A,[duct(y,.246+.054*i,.014) for y in span(-.834,-.639-i*.022,7)],.005)
    # door shut lines and flush pull
    path=[(.64,1),(.67,.84),(.69,.33),(.62,.15),(.55,.12),(-.4,.12),(-.47,.16),(-.64,.55),(-.68,.78),(-.69,1)]
    tube(K,[side(s,flank(a+(b-a)*t,c+(d-c)*t),.002) for (a,c),(b,d) in zip(path,path[1:]) for t in span(0,1,7)[:-1]],.003)
    oval(B,side(s,flank(-.49,.806),.004),(.012,.082,.016),16,6,.58)
    oval(P,side(s,flank(-.49,.812),.011),(.007,.073,.009),16,6,.55)

# bonnet sculpting
ts=[0,.18,.38,.52,.57,.6,.62,.65,.71,.78,.85,.89,.92,.95,.97,.985,.995,1]
def skin(y,t):
    x,v,z=deck(y,t)
    return x,v,z+.026*max(0,1-((y-1.42)/.88)**2)*max(0,1-abs(abs(t)-.62)/.08)
surface(P,[[skin(y,t) for t in [-f for f in ts[:0:-1]]+ts] for y in ys],(0,0,1))
oval(K,(0,0,.3),(.663,2.08,.17),24,8,.23)
for s in (-1,1):
    tube(K,[skin(y,s*(.743-.15*(y-.74)/1.42)) for y in span(.74,2.16,34)],.003)
    for y in [1.32,1.365,1.41,1.455,1.5]:
        surface(B,[[Vector(skin(v,s*t))+Vector((0,0,dz)) for t in span(.35,.514,7)] for v,dz in [(y,.003),(y+.029,.012),(y+.036,.002)]],(0,0,1))

# Roof, laminated glazing, pillars and weatherstrips
roof=[(-1.83,.849,.69,.79),(-1.51,.982,.633,.807),(-.78,1.255,.595,.814),
      (-.39,1.325,.605,.814),(-.17,1.331,.613,.812),(.19,1.298,.623,.809),
      (.37,1.218,.65,.805),(.81,.939,.71,.793),(1.04,.792,.744,.78)]
def canopy(y,f):
    h,w,b=profile(roof,y)
    return w*f,y-.08*f*f,h-.041*f*f-.015*f**12
def window(y,f):
    h,w,b=profile(roof,y)
    a,v,z=canopy(y,1)
    return (b+(a-b)*f+.015*sin(pi*f),v,deck(v,.84)[2]-.033+(z-deck(v,.84)[2]+.033)*f)
for a,b,m in [(-1.83,-1.62,P),(-1.62,-1.578,B),(-1.578,-.64,G),(-.64,-.601,B),(-.601,.21,P),(.21,.245,B),(.245,.962,G),(.962,1.04,B)]:
    surface(m,[[canopy(y,f) for f in span(-1,1,24)] for y in span(a,b,1+int((b-a)*23))],(0,0,1))
for s in (-1,1):
    for a,b,m in [(-1.83,-.93,P),(-.93,-.886,B),(-.886,-.51,G),(-.51,-.445,B),(-.445,.808,G),(.808,1.04,P)]:
        def border(y):
            return max(.105,.105+max(0,-y-.52)*1.21,.105+max(0,y-.54)*1.3)
        for f0,f1,mm in [(0,1,m)] if m==P else [(0,.001,P),(.001,.002,B),(.002,.94,m),(.94,1,B)]:
            def part(y,f):
                if m==P:return f
                return {0:0,.001:border(y),.002:border(y)+.039,.94:.93,1:1}[f]
            surface(mm,[[side(s,window(y,f)) for f in span(part(y,f0),part(y,f1),4)] for y in span(a,b,2+int((b-a)*19))],(s,0,0))
    tube(P,[side(s,canopy(y,1)) for y in span(-1.82,1.,54)],.022,10)
    tube(B,[side(s,window(y,.12)) for y in span(-.64,.706,26)],.009)
    tube(B,[(s*.781,.533,.854),(s*.9,.502,.906),(s*.966,.484,.919)],.023,12)
    oval(B,(s*.968,.471,.939),(.118,.08,.049))
    oval(P,(s*.974,.482,.957),(.116,.08,.04))
    oval(S,(s*.969,.41,.936),(.089,.019,.036))
flush('Shell')
for s in (-1,1):
    # bucket seat with harness slots, bolster and piping
    oval(L,(s*.36,-.347,.877),(.226,.081,.217),20,10,.56)
    oval(C,(s*.36,-.381,1.106),(.121,.065,.09),16,8,.64)
    for k in (-1,1):
        oval(K,(s*.36+k*.082,-.418,1.004),(.048,.019,.026))
        oval(B,(s*.36+k*.2,-.282,.829),(.061,.108,.178))
# Lined cockpit tub and rear parcel shelf
surface(K,[[Vector(skin(y,t))+Vector((0,0,.013)) for t in span(-.845,.845,28)] for y in span(-1.59,.885,42)],(0,0,1))
oval(L,(0,-.95,.889),(.669,.496,.051),28,8,.49)
for s in (-1,1):
    for i in range(7):
        tube(B,[(s*.235,-.86-i*.035,.943),(s*.514,-.86-i*.035,.943)],.007)
    for f in (.055,.95):
        tube(B,[side(s,window(v,f)) for v in span(-.93,.808,42)],.01)
    tube(B,[side(s,canopy(v,.953)) for v in span(-1.63,.98,44)],.009)
    oval(B,(s*.348,.182,.875),(.25,.275,.047),16,8,.48)
oval(L,(0,.59,.831),(.77,.235,.072))
tube(B,[(-.365+.163*cos(a),.315-.044*sin(a),.894+.153*sin(a)) for a in span(0,2*pi,32)],.018,10)
tube(B,[(0,.163,1.282),(0,.224,1.18)],.012)
oval(B,(0,.22,1.18),(.119,.027,.036),16,6,.47)

flush('Interior')
# bumper stations from splitter to deck, y displacements measured outward
for e,end in [(-1,-2.2),(1,2.24)]:
    def face(x,z,d=0):
        w=profile(hull,end)[0]
        return x,deck(end,x/w)[1]+e*d,z
    stations=[(.115,.021,C),(.134,.039,C),(.153,.032,P),(.183,.008,P),(.276,-.004,P),(.434,-.003,P),(.473,.012,P),(.508,.013,P)]
    if e<0: stations.extend([(.588,.003,P),(.63,.0,B),(.731,.001,B),(.763,.006,P)])
    width=profile(hull,end)[0]
    def row(z,d):
        return [face(t*width,z,d*(1-abs(t)**10)) for t in span(-1,1,44)]
    for (z,d,m),(zz,dd,_) in zip(stations,stations[1:]):
        surface(m,[row(z,d),row(zz,dd)],(0,e,0))
    surface(P,[row(*stations[-1][:2]),[deck(end,t) for t in span(-1,1,44)]],(0,e,0))
    def ribbon(m,x0,x1,coords,n=24):
        surface(m,[[face(x,z(x),d) for x in span(x0,x1,n)] for z,d in coords],(0,e,0))
    def panel(m,bottom,top,d,dd=None):
        surface(m,[[face(x,z,u) for x in span(a,b,24)] for (a,b,z),u in [(bottom,d),(top,dd if dd is not None else d)]],(0,e,0))
    for s in (-1,1):
        def edge(m,path,r):
            tube(m,[face(s*(x+(u-x)*t),z+(v-z)*t,d+(w-d)*t) for (x,z,d),(u,v,w) in zip(path,path[1:]) for t in span(0,1,6)[:-1]]+[face(s*path[-1][0],*path[-1][1:])],r,8)
        if e<0:
            # recessed registration plate and satin frame
            panel(C,(0,s*.276,.357),(0,s*.257,.51),.019)
            panel(K,(0,s*.242,.378),(0,s*.242,.49),.022)
            edge(S,[(.202,.434,.026),(.212,.434,.026)],.005)
            # paired blades floating in the smoked fascia
            ribbon(D,0,s*.866,[(lambda x:.663-.024*x*x,.009),(lambda x:.704+.045*x*x,.012)])
            ribbon(R,0,s*.852,[(lambda x:.687+.041*x*x,.016),(lambda x:.699+.041*x*x,.017)])
            for j in range(13):
                x=.417+j*.032
                panel(R,(x*s,(x+.012)*s,.649),((x+.021)*s,(x+.039)*s,.685+.033*x*x),.017)
            edge(R,[(.827,.69,.019),(.855,.73,.02)],.009)
            panel(K,(.536*s,.782*s,.327),(.615*s,.854*s,.557),.021)
            for i in range(5):
                edge(A,[(.586+i*.013,.36+i*.04,.025),(.778+i*.013,.36+i*.04,.025)],.006)
            edge(D,[(.626,.292,.021),(.793,.3,.021)],.012)
            # diffuser and paired exhausts
            panel(C,(0,s*.836,.114),(0,s*.777,.268),.046,.023)
            for x in [.139,.278,.69]:
                surface(C,[[face(s*x,z,d) for d in (-.18,.075)] for z in (.081,.232)],(s,0,0))
            for x in (.411,.552):
                a=face(s*x,.202,.069)
                oval(K,a,(.068,.011,.061))
                tube(S,[(a[0]+.064*cos(t),a[1]-.008,.202+.056*sin(t)) for t in span(0,2*pi,24)],.006)
                tube(A,[(a[0],a[1]+.103,a[2]),a],.061,24)
        else:
            panel(C,(0,s*.833,.11),(0,s*.826,.157),.064,.043)
            panel(K,(0,s*.508,.174),(0,s*.347,.451),.018)
            panel(K,(s*.557,s*.783,.188),(s*.429,s*.777,.444),.019)
            for j in range(8):
                edge(A,[(0,.19+j*.032,.022),(.465-j*.018,.19+j*.032,.023)],.004)
            for j in range(4):
                edge(C,[(.568-j*.027,.226+j*.056,.03),(.766,.226+j*.056,.03)],.012)
            ribbon(B,s*.337,s*.811,[(lambda x:.467+.045*x*x,.021),(lambda x:.505+.122*x*x,.022)])
            for j in range(3):
                x=.576+j*.084
                oval(S,face(s*x,.497+.087*x*x,.027),(.035,.025,.023))
                oval(H,face(s*x,.497+.087*x*x,.048),(.024,.012,.014))
            ribbon(H,s*.361,s*.8,[(lambda x:.49+.125*x*x,.039),(lambda x:.501+.125*x*x,.04)])
            edge(H,[(.36,.511,.041),(.407,.48,.04),(.516,.487,.04)],.005)
# custom lettering on plate
for x,paths in [(-.094,[[(0,0),(0,1),(.85,1),(1,.83),(1,.61),(.85,.47),(0,.47)],[(.46,.47),(1,0)]]),(.002,[[(1,1),(.16,1),(0,.85),(0,.59),(.14,.51),(.85,.51),(1,.38),(1,.14),(.86,0),(0,0)]])]:
    for path in paths:
        tube(S,[(x+.078*u+.018*v,-2.229,.4+.066*v) for u,v in path],.007)
# wing and pylons
for s in (-1,1):
    for dx in [-.017,.017]:
        surface(B,[[(s*.461+dx,y,z) for y in (a,b)] for z,a,b in [(.834,-2.09,-1.9),(.939,-2.121,-2.023),(1.024,-2.194,-2.06)]],(s,0,0))
    oval(C,(s*.925,-2.12,1.045),(.009,.165,.079),20,8,.55)
surface(C,[[(x,y,z+.048*x*x) for y,z in [(-2.272,1.059),(-2.081,1.036),(-1.979,1.035),(-1.963,1.023),(-2.016,1.005),(-2.102,1.005),(-2.272,1.047)]] for x in span(-.93,.93,22)],(0,0,1),True,True)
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
        lathe(A,[(0,.062),(.199,.062),(.202,.058),(.202,.035),(0,.035)],(s,0,0))
        lathe(B,[(0,.115),(.065,.115),(.083,.064)],(s,0,0))
        for a in span(0,2*pi,10)[:-1]:
            for k in (-1,1):
                surface(A,[[hub(r,d,a+u+shift*k) for u,d in [(-w,h),(w,h),(w,h-.035),(-w,h-.035)]] for r,w,h,shift in [(.047,.221,.111,.038),(.108,.083,.134,.075),(.246,.029,.141,.196)]],(s,0,0),False,True)
                surface(S,[[hub(r,h,a+u+shift*k) for u in (-w,w)] for r,w,h,shift in [(.054,.09,.116,.038),(.108,.049,.135,.075),(.246,.014,.142,.196)]],(s,0,0))
            for j in range(4):
                oval(K,hub(.173-j*.014,.063,a+.065*j),(.002,.006,.006),6,4)
        for a in span(0,2*pi,5)[:-1]:
            oval(S,hub(.04,.119,a),(.01,.011,.011),8,4)
        oval(S,hub(0,.116,0),(.009,.025,.025))
        flush('Wheel'+fr+lr,pivot)
        oval(Y,hub(.171,.078,pi),(.02,.037,.081),12,6,.6)
        flush('Pad'+fr+lr,pivot)

bpy.ops.export_scene.gltf(filepath=str(Path(__file__).resolve().parents[1]/'assets/RS.glb'),
    export_format='GLB',export_yup=True,export_animations=False)
