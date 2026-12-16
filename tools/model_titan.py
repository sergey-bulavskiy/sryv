"""Blender 4.5 in background mode, run from project root to regenerate assets/Titan.glb."""
import bpy
import os
from math import sin, cos, pi, sqrt, exp
from mathutils import Vector
from collections import defaultdict

bpy.ops.wm.read_factory_settings(use_empty=True)
groups = defaultdict(lambda: ([], []))
materials = {}
owner = None


def finish(name, rgb, rough, metal=0, glow=0, alpha=1):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes.get('Principled BSDF').inputs
    color = tuple(((rgb >> shift) & 255) / 255 for shift in (16, 8, 0))
    b['Base Color'].default_value = (*color, 1)
    b['Roughness'].default_value = rough
    b['Metallic'].default_value = metal
    b['Emission Color'].default_value = (*color, 1)
    b['Emission Strength'].default_value = glow
    if alpha != 1:
        m.surface_render_method = 'BLENDED'
        b['Alpha'].default_value = alpha
    materials[name] = m
    return name


P = finish('Paint', 0x162f3b, .212, .76)
B = finish('Shadow', 0x020203, .45)
T = finish('Graphite', 0x08090a, .29, .6)
C = finish('Brightwork', 0x8e979d, .21, .92)
G = finish('Glass', 0x091014, .11, .42, alpha=.85)
R = finish('BrakeLight', 0xe50401, .2, .22, 1.65)
L = finish('Matrix', 0xcefaff, .16, .15, 2)
D = finish('Lens', 0x280102, .14, .45)
U = finish('Rubber', 0x040404, .65)
H = finish('Cognac', 0x54210e, .46)
A = finish('Rotor', 0x292827, .48, .82)
V = finish('Panorama', 0x050809, .09, .43)


def grid(m, nu, nv, fn, reverse=False):
    vs, fs = groups[owner, m]
    for j in range(nv + 1):
        for i in range(nu + 1):
            k = len(vs)
            vs.append(tuple(fn(i/nu, j/nv)))
            if i*j:
                f = (k-nu-2, k-nu-1, k, k-1)
                fs.append(f[::-1] if reverse else f)


def sweep(m, pts, r=.006, n=6):
    pts = list(map(Vector, pts))
    rings = []
    a = None
    for i, p in enumerate(pts):
        d = (pts[min(len(pts)-1, i+1)]-pts[max(i-1, 0)]).normalized()
        if a is None:
            a = d.orthogonal()
        b = d.cross(a).normalized()
        a = b.cross(d)
        rings.append([p+r*(a*cos(2*pi*k/n)+b*sin(2*pi*k/n)) for k in range(n+1)])
    grid(m, n, len(pts)-1, lambda u,v: rings[round(v*(len(pts)-1))][round(u*n)])


def box(m, p, size, r=.01, tilt=0):
    # Bevelled rectangular solid, with optional rake along the Y axis.
    r = min(r, min(size)*.49)
    for k in range(3):
        for s in (-1, 1):
            def face(u,v):
                q = [0]*3
                for l,t in enumerate((s, u*2-1, v*2-1)):
                    i = (k+l)%3
                    q[i] = (1 if t > 0 else -1)*(size[i]/2-(0 if l == 0 or abs(t)>.9 else r))
                c = Vector([max(r-d/2,min(d/2-r,x)) for x,d in zip(q,size)])
                a = c+(Vector(q)-c).normalized()*r
                a.y += tilt*a.z
                return a+Vector(p)
            grid(m,3,3,face,s<0)


def line(t, keys):
    for (a,x),(b,y) in zip(keys, keys[1:]):
        if t <= b:
            return x+(y-x)*(t-a)/(b-a)
    return keys[-1][1]


def mix(a,b,t):
    return a+(b-a)*t


# Outer skin. Longitudinal stations include the exact ends of both arch openings.
def belt(y):
    return 1.143-.019*y-.095*max(0,y-.82)**2-.07*max(0,-y-1.68)**2


def width(y):
    return .967+.039*exp(-((abs(y)-1.46)/.51)**2)-.119*max(0,abs(y)-1.84)**2


def pos(x,y,z):
    a = max(0,abs(y)-1.86)/.58
    return x,y-(1 if y>0 else -1)*a*a*(.228*x**8+.098*x*x+.065*max(0,.5-z)*4+.18*max(0,z-.965)),z


def arch(y,r=.434):
    d = abs(abs(y)-1.46)
    if d>r+.00001:
        return .235
    return .38+sqrt(max(0,r*r-d*d))


def side(y,z,s,off=0):
    h = belt(y)
    d = sqrt((abs(y)-1.46)**2+max(0,z-.38)**2)
    a = line(z,[(.235,-.068),(.32,-.035),(.388,-.031),(.42,-.038),
                (.52,-.04),(.79,-.009),(h-.106,.001),(h-.073,-.006),
                (h-.063,0),(h-.035,-.007),(h-.012,-.028),(h,-.06)])
    return pos(s*(width(y)+a+off+.021*exp(-((d-.448)/.12)**2)),y,z)


def crown(y,u):
    h = belt(y)
    return h+.051*(1-u*u)+.015*exp(-((abs(u)-.74)/.085)**2)


def top(y,u):
    return pos(u*(width(y)-.06), y, crown(y,u))


stations = [-2.44+i*.025 for i in range(20)]
for ax in (-1.46,1.46):
    stations += [ax-.434*cos(pi*i/36) for i in range(37)]
    if ax<0:
        stations += [i*.08 for i in range(-12,13)]
stations += [2.44-i*.025 for i in reversed(range(20))]
for s in (-1,1):
    def shell(u,v):
        y = stations[round(u*(len(stations)-1))]
        floor = arch(y)
        hi = belt(y)-.106
        k = round(v*26)
        z = mix(floor,hi,k/21) if k<=21 else belt(y)-(.073,.063,.035,.012,0)[k-22]
        return side(y,z,s)
    grid(P,len(stations)-1,26,shell,s<0)
    for ax in (-1.46,1.46):
        def lip(u,v):
            angle = u*pi
            r = .421+.054*v
            return side(ax-r*cos(angle),.38+r*sin(angle),s,.014-.007*v)
        grid(T,48,3,lip,s<0)
        grid(B,48,1,lambda u,v:(mix(lip(u,0)[0],s*.62,v),*lip(u,0)[1:]),s>0)
        grid(B,48,1,lambda u,v:(s*.62,lip(u,0)[1],mix(.206,lip(u,0)[2],v)),s<0)
        sweep(T,[lip(i/48,.89) for i in range(49)],.006)
        for t in (-1,1):
            grid(T,2,4,lambda u,v:side(ax+t*(.421+.054*u),.235+.145*v,s,.015),s*t<0)
            grid(B,1,1,lambda u,v:(s*(.99-.37*u),ax+t*.421,.206+.174*v),s*t>0)
    box(T,(s*.891,0,.24),(.145,2.06,.103),.03)
    sweep(C,[(s*.965,y,.248+.032*y*y) for y in (-1,-.8,0,.8,1)],.009)
box(B,(0,0,.235),(1.43,4.54,.085),.035)
for a,b in [(-2.44,-1.99),(.91,2.44)]:
    grid(P,42,18,lambda u,v:top(mix(a,b,v),2*u-1))
for s in (-1,1):
    grid(P,5,45,lambda u,v:top(mix(-1.99,.91,v),s*mix(.89,1,u)),s<0)
    sweep(B,[top(.925+i*.065,s*(.8-.005*i)) for i in range(23)],.003)

# Cabin sections share the side window edges with the front and rear glazing.
def cabin(u,v,s,off=0):
    y = mix(-1.99+.57*v,.91-.895*v,u)
    x = mix((width(y)-.06)*.953,.715,v)+.031*sin(v*pi)
    z = mix(belt(y)+.005,1.643+.026*sin(pi*u),v)
    return (s*(x+off),y,z)


def roof(x,t):
    _,y,z = cabin(t,1,1)
    return (.715*x,y,z+.077*sqrt(max(0,1-x*x)))


def screen(x,v,s):
    t = int(s>0)
    w,y,z = cabin(t,v,1)
    return x*w,y+s*.109*(1-x*x)*sin(v*pi),z+mix(crown(y,.953*x)-belt(y)-.005,
                                                         .077*sqrt(max(0,1-x*x)),v)


grid(P,44,16,lambda u,v: roof(2*u-1,v))
for a,b in [(.082,.478),(.491,.922)]:
    grid(V,32,12,lambda u,v:Vector(roof((2*u-1)*.806,mix(a,b,v)))+Vector((0,0,.005)))
for s in (-1,1):
    sweep(T,[Vector(screen((u/22-.5)*.8+s*.372,.114+.051*u/22,1))+Vector((0,.013,.012))
             for u in range(23)],.009)
sweep(T,[Vector(screen(.033-u*.027,.145+.028*u/22,-1))+Vector((0,-.013,.012))
         for u in range(23)],.012)
box(T,(0,.248,1.479),(.27,.055,.079),.025)
box(T,(0,.229,1.545),(.036,.054,.127),.01,-.87)
for s in (-1,1):
    for a,b,c,d,m in [(0,.048,0,1,P),(.048,.157,0,1,T),(.157,.968,.04,.96,G),
                      (.968,1,0,1,P),(.157,.968,0,.04,T),(.157,.968,.96,1,T)]:
        grid(m,24,10,lambda u,v:cabin(mix(a,b,u),mix(c,d,v),s),s<0)
    for t,k,w in [(.37,.26,.021),(.628,.578,.058)]:
        grid(T,3,14,lambda u,v:cabin(mix(t,k,v)+u*w,v,s,.004),s<0)
    for v in (.04,.963):
        sweep(C,[cabin(.153+i*.027,v,s,.005) for i in range(31)],.007)
    for a,b,c,d,m in [(-1,-.923,0,1,P),(.923,1,0,1,P),(-.923,.923,0,.087,B),
                      (-.923,.923,.945,1,B),(-.923,.923,.087,.945,G)]:
        grid(m,32,14,lambda u,v:screen(mix(a,b,u),mix(c,d,v),s),s>0)
    sweep(T,[roof(.887*s,i/16) for i in range(17)],.021)
    for y0,y1,y2 in [(-1.252,-.99,-.819),(-.113,-.108,-.126),(.803,.856,.846)]:
        sweep(B,[side(mix(y0,y1,i/14),mix(belt(y0),.828,i/14),s,.002) for i in range(15)]+
              [side(mix(y1,y2,i/18),mix(.828,.325,i/18),s,.002) for i in range(1,19)],.0037)
    for y in (-.875,.068):
        box(T, (s*(width(y)-.001),y,.998),(.019,.183,.035),.009)
        box(C, (s*(width(y)+.006),y,.999),(.015,.149,.019),.007)
    sweep(T,[(s*.86,.644,1.138),(s*.966,.616,1.21),(s*1.038,.596,1.23)],.039)
    box(T,(s*1.03,.61,1.24),(.238,.155,.112),.054)
    box(P,(s*1.03,.614,1.272),(.24,.153,.079),.039)
    box(C,(s*1.033,.531,1.251),(.195,.011,.078),.005)
    sweep(L,[(s*1.149,.604,1.25),(s*1.124,.677,1.25),(s*1.007,.694,1.25)],.005)

    # Door cards, contoured seat cushions, adjustable headrests.
    box(B,(.797*s,-.39,.832),(.11,2.77,.6),.05)
    for y in (-1.184,-.117):
        x = s*.404
        box(H,(x,y+.193,.626),(.562,.534,.162),.06)
        box(H,(x,y,.932),(.5,.179,.596),.08,-.234)
        for t in (-1,1):
            box(H,(x+.209*t,y+.071,.937),(.109,.165,.563),.048,-.24)
            box(C,(x+.072*t,y-.066,1.244),(.017,.017,.103))
        box(H,(x,y-.091,1.357),(.31,.155,.204),.065,-.14)
        for k in range(5):
            box(B,(x,y+.123-.017*k,.785+.073*k),(.302,.01,.004))
box(T,(0,.694,1.004),(1.621,.461,.221),.067)
box(T,(0,.446,1.092),(.464,.061,.274),.022)
box(B,(0,-.26,.526),(1.62,3.586,.136))
box(T,(0,.114,.73),(.258,.891,.33),.062)
box(T,(0,-1.62,1.077),(1.608,.721,.119))
sweep(B,[(-.406+.18*cos(i*pi/20),.342-.045*sin(i*pi/20),1.05+.173*sin(i*pi/20))
         for i in range(41)],.018,10)
box(T,(-.406,.342,1.05),(.316,.068,.084),.033)
box(P,(0,-1.504,1.659),(1.48,.29,.061),.029)
box(B,(0,-1.516,1.621),(1.439,.267,.029))
box(R,(0,-1.65,1.626),(.687,.017,.017))

# Bumpers, folded lamp signatures, cooling ducts and diffuser.
for end in (-1,1):
    y = end*2.44
    def nose(x,z,o=0):
        _,a,_ = pos(x,y,z)
        return x,a+end*o,z

    def strip(m,x1,x2,z1,z2,o,tilt=0):
        grid(m,24,3,lambda u,v:nose(mix(x1,x2,u)+tilt*v,mix(z1,z2,v),o),end>0)

    def trace(m,path,rad,o):
        points = []
        for (x,z),(b,h) in zip(path,path[1:]):
            points.extend(nose(mix(x,b,i/12),mix(z,h,i/12),o) for i in range(12))
        sweep(m,points+[nose(*path[-1],o)],rad)

    def fascia(u,v):
        x = u*2-1
        z = mix(.235,belt(y),v)
        r = side(y,z,1)[0]
        return nose(r*x,z+.051*(1-x*x)*v**10+.015*exp(-((abs(x)-.74)/.085)**2)*v**10)
    grid(P,72,48,fascia,end>0)
    strip(T,-.848,.848,.241,.414,.012)
    trace(T,[(-.839,.297),(-.56,.271),(.56,.271),(.839,.297)],.043,.021)
    if end>0:
        for s in (-1,1):
            grid(T,4,8,lambda u,v:nose(s*.512,mix(.387,.873,v),u*.031),s<0)
        strip(B,-.512,.512,.387,.873,.018)
        for k in range(17):
            z = .406+k*.028
            trace(T,[(-.503,z),(.503,z)],.007,.027)
        for k in range(-9,10):
            x = k*.052
            trace(T,[(x,.392),(x,.869)],.009,.033)
        trace(C,[(-.51,.872),(.51,.872)],.009,.038)
        trace(T,[(-.49,.377),(.49,.377)],.017,.032)
        for s in (-1,1):
            strip(B,min(s*.477,s*.912),max(s*.477,s*.912),.72,.865,.015)
            x = s*.722
            strip(B,x-.14,x+.14,.415,.645,.021,-s*.035)
            for k in range(4):
                z = .435+.049*k
                trace(T,[(x-.13-s*k*.008,z),(x+.13-s*k*.008,z+.007)],.012,.035)
            for k in range(3):
                x = (.571+.091*k)*s
                strip(A,x-.037,x+.037,.761,.817,.036)
                strip(L,x-.027,x+.027,.774,.808,.04)
            trace(L,[(.496*s,.833),(.81*s,.844),(.901*s,.837),(.839*s,.748),(.775*s,.745)],.011,.046)
            trace(C,[(.511*s,.866),(.515*s,.674),(.482*s,.39)],.01,.04)
        trace(C,[(-.105,.781),(0,.726),(.105,.781)],.015,.057)
    else:
        strip(T,-.92,.92,.857,1.016,.012)
        strip(D,-.917,.917,.878,.994,.017)
        trace(R,[(-.914,.982),(0,.972),(.914,.982)],.009,.038)
        strip(T,-.333,.333,.488,.692,.017)
        strip(B,-.269,.269,.518,.651,.026)
        # Embossed lettering on the rear placard.
        glyphs = [[(0,1),(1,1),(.5,1),(.5,0)],[(.5,0),(.5,1)],None,
                  [(0,0),(.47,1),(.53,1),(1,0)],[(0,0),(0,1),(1,0),(1,1)]]
        for k,g in enumerate(glyphs):
            trace(C,[(-.199+k*.085+.058*x,.552+.068*z) for x,z in (g or glyphs[0])],.004,.031)
        trace(C,[(.071,.576),(.102,.576)],.004,.031)
        for s in (-1,1):
            box(A,(s*.243,-2.47,.585),(.011,.009,.011),.004)
        trace(C,[(-.076,.814),(0,.777),(.076,.814)],.007,.025)
        for s in (-1,1):
            trace(B,[(s*.684,crown(y,.785)),(s*.769,1.026),(s*.769,.853),
                     (s*.751,.598),(s*.629,.518),(s*.351,.496),(0,.496)],.004,.003)
            sweep(B,[top(-2.44+i*.025,s*(.785+.007*i)) for i in range(19)],.0035)
            trace(T,[(s*.892,.421),(s*.841,.412),(s*.774,.396)],.02,.022)
        trace(C,[(-.45,.418),(.45,.418)],.011,.031)
        for s in (-1,1):
            trace(R,[(.424*s,.975),(.524*s,.906),(.789*s,.906),(.849*s,.981)],.013,.044)
            for i in range(8):
                x = (.526+.034*i)*s
                trace(R,[(x,.918),(x+.028*s,.963)],.006,.044)
            trace(D,[(.557*s,.473),(.816*s,.473)],.016,.023)
            for x in (.608,.753):
                a = nose(x*s,.335,.015)
                box(C,a,(.142,.105,.082),.033)
                box(B,(a[0],a[1]-.051,a[2]),(.128,.022,.069),.01)
            for x in (.228,.366):
                box(T,(x*s,-2.33,.266),(.021,.257,.117))
    for s in (-1,1):
        for z in ([.734,.857] if end>0 else [.89,.985]):
            sweep(B,[side(end*(2.44-i*.028),z+.003*i,s,.002) for i in range(12)],.004)
        z = .796 if end>0 else .946
        grid(B if end>0 else D,5,3,lambda u,v:nose(s*mix(.89,side(y,z+.121*(v-.5),s)[0]*s+.006,u),
                                                      z+.132*(v-.5),.008),s*end>0)
        grid(B if end>0 else D,15,3,lambda u,v:side(end*(2.44-.319*u),z+.038*u+
                                                      (.116-.114*u)*(v-.5),s,.005),s*end>0)
        sweep(L if end>0 else R,[side(end*(2.44-i*.019),z+.039+.0004*i,s,.01) for i in range(16)],.006)


for s in (-1,1):
    for axle in (-1,1):
        name = "Wheel"+("F" if axle>0 else "R")+("R" if s>0 else "L")
        owner = bpy.data.objects.new(name, None)
        owner.location = (s*.851,axle*1.46,.38)
        bpy.context.collection.objects.link(owner)

        def polar(x,r,a):
            return (s*x,r*cos(a),r*sin(a))

        def revolve(m,profile,n=56):
            grid(m,n,len(profile)-1,lambda u,v:polar(*profile[round(v*(len(profile)-1))],2*pi*u),s>0)

        tire = [(.101,.261),(.13,.272),(.141,.295),(.143,.329),(.139,.344),(.128,.364),
                (.112,.375),(.094,.379)]
        tread = []
        for x in [.072,.023,-.023,-.072]:
            tread.extend([(x+.006,.38),(x+.004,.371),(x-.004,.371),(x-.006,.38)])
        revolve(U,tire+tread+[(-x,r) for x,r in reversed(tire)])
        revolve(T,[(.142,.318),(.144,.321),(.142,.323)])
        revolve(C,[(.117,.244),(.136,.25),(.138,.267),(.134,.271),(.107,.273)])
        revolve(T,[(-.115,.26),(-.115,.246),(.128,.246)])
        revolve(A,[(.059,.024),(.059,.212),(.047,.212),(.047,.024)])
        for k in range(30):
            for r in (.171,.196):
                a = 2*pi*k/30+2*r
                grid(B,6,1,lambda u,v:polar(.0597,r+.004*v*cos(u*2*pi),
                                             a+.021*v*sin(u*2*pi)),s>0)
        revolve(T,[(.139,0),(.139,.068),(.12,.078),(.053,.081)])
        revolve(C,[(.14,.032),(.143,.036),(.139,.039)])
        for k in range(5):
            angle = 2*pi*k/5
            box(C,polar(.14,.053,angle),(.013,.014,.014),.004)
            for sign in (-1,1):
                def spoke(u,v):
                    x,w = [(.089,-1),(.136,-1),(.14,-.69),(.14,.69),(.136,1),(.089,1),(.089,-1)][round(u*6)]
                    r = .062+.195*v
                    angle1 = angle+sign*(.081+.163*v*v)+w*(.011+.005*v)/r
                    return polar(x-.019*sin(v*pi),r,angle1)
                grid(T,6,9,spoke,s>0)
                grid(C,1,9,lambda u,v:spoke((2+u)/6,v),s>0)
        owner = bpy.data.objects.new("Caliper"+name[-2:], None)
        owner.location = (s*.851,axle*1.46,.38)
        bpy.context.collection.objects.link(owner)
        box(D,(s*.075,.159,.025),(.045,.074,.191),.021)
        box(C,(s*.099,.163,.025),(.003,.007,.08),.001)


for (parent,mat),(verts,faces) in groups.items():
    mesh = bpy.data.meshes.new(mat)
    mesh.from_pydata(verts,[],faces)
    mesh.materials.append(materials[mat])
    mesh.update()
    mesh.polygons.foreach_set('use_smooth',[True]*len(faces))
    obj = bpy.data.objects.new(mat,mesh)
    obj.parent = parent
    bpy.context.collection.objects.link(obj)
bpy.ops.export_scene.gltf(filepath=os.path.abspath('assets/Titan.glb'), export_format='GLB')
