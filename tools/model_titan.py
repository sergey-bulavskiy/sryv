"""Blender 4.5 in background mode, run from project root to regenerate assets/Titan.glb."""
import bpy
import os
from math import sin, cos, pi, sqrt, exp, asin
from mathutils import Vector
from collections import defaultdict
from functools import lru_cache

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


def mix(a,b,t):
    return a+(b-a)*t


# Cross sections use metres. Each arch ends with a vertical return to the sill.
K = finish('Obsidian', 0x020304, .144, .36)
M = finish('Satin', 0x51575c, .288, .87)
F = finish('Projector', 0x0d1e26, .08, .68)
W = finish('Marker', 0xa12702, .275, .22, .58)


def bell(x):
    return exp(-x*x)


# Longitudinal section table in chassis metres. Measurements follow the
# 2997 mm wheelbase and 1820 mm roof envelope of the L461 dimension sheet.
# y, glass line, shoulder half-width, waist half-width, sill and lower crease.
stations = [
    (-2.19,1.311,.882,.937,.313,.60),
    (-1.84,1.344,.909,.985,.265,.57),
    (-1.50,1.341,.922,.991,.244,.552),
    (-1.14,1.309,.896,.965,.233,.535),
    (-.48,1.257,.871,.944,.228,.504),
    (.285,1.225,.865,.946,.228,.474),
    (.89,1.211,.874,.956,.226,.459),
    (1.21,1.202,.896,.974,.225,.452),
    (1.52,1.166,.912,.989,.227,.449),
    (1.85,1.111,.884,.967,.235,.45),
    (2.074,1.068,.829,.931,.266,.47),
]
half_base, radius, opening = 1.4985, .405, .455


def spline(y, table):
    # Shared cubic Hermite derivatives across all sections and guide curves.
    i = next((k for k in range(len(table)-1) if table[k+1][0]>=y),len(table)-2)
    a,b,c,d = table[max(0,i-1)],table[i],table[i+1],table[min(i+2,len(table)-1)]
    h = c[0]-b[0]
    t = min(1,max(0,(y-b[0])/h))
    return tuple(mix(q,r,t*t*(3-2*t)) + h*t*(1-t)*(
        (1-t)*(r-p)/(c[0]-a[0]) - t*(s-q)/(d[0]-b[0]))
        for p,q,r,s in list(zip(a,b,c,d))[1:])


@lru_cache(maxsize=16384)
def rails(y):
    return spline(y,stations)


def belt(y):
    return rails(y)[0]


def flank(y,z):
    h,w,b,f,c = rails(y)
    # Shoulder break, pinched door and rising rocker. Fade the door hollow
    # into the flared wheel housings as the surface approaches each axle.
    d = abs(y)-half_base
    r = sqrt(d*d+max(0,z-radius)**2)
    recess = 1-bell(d/.555)
    section = [(f,b-.108),(f+.056,b-.058),(f+.103,b-.062),
               (c-.034,b-.043-.028*recess),(c,b-.021-.018*recess),
               (c+.086,b-.012-.023*recess),
               (c+.47*(h-c),b+.001-.018*recess),
               (h-.185,b-.011-.022*recess),(h-.118,b-.013),
               (h-.09,b-.008),(h-.076,b-.007),
               (h-.039,mix(w,b,.72)),(h-.012,mix(w,b,.36)),(h,w)]
    x = spline(z,section)[0]
    arch = (.039+.027*bell((z-.4)/.31)+.035*recess)*bell((r-.456)/.157)
    return x+arch


def side(y,z,s,off=0):
    return s*(flank(y,z)+off),y,z


def samples(a,b,n):
    return [mix(a,b,i/n) for i in range(n+1)]


def section(y,f,k):
    upper = [.192,.145,.118,.098,.09,.076,.056,.039,.023,.012,.005,0]
    return mix(f,belt(y)-upper[0],k/20) if k<20 else belt(y)-upper[k-20]


for s in (-1,1):
    for a,b,n in [(-2.19,-half_base-opening,14),(-half_base+opening,half_base-opening,76),
                  (half_base+opening,2.074,9)]:
        def shell(u,v):
            y = mix(a,b,u)
            return side(y,section(y,radius,round(v*31)),s)
        grid(P,n,31,shell,s<0)
        grid(P,n,9,lambda u,v:side(mix(a,b,u),mix(rails(mix(a,b,u))[3],radius,v),s),s<0)
    for ax in (-half_base,half_base):
        def overarch(u,v):
            y = ax-opening*mix(cos(u*pi),1-2*u,min(1,v*1.6))
            return side(y,section(y,radius+opening*sin(u*pi),round(v*31)),s)
        grid(P,54,31,overarch,s<0)
        def lip(u,v):
            r = .442+.051*v
            return side(ax-r*cos(pi*u),radius+r*sin(pi*u),s,.012-.01*v**4)
        grid(T,54,5,lip,s<0)
        grid(B,54,1,lambda u,v:(mix(lip(u,0)[0],s*.62,v),*lip(u,0)[1:]),s>0)
        grid(B,54,1,lambda u,v:(s*.62,lip(u,0)[1],mix(.23,lip(u,0)[2],v)),s<0)
        for t in (-1,1):
            def foot(u,v):
                y = ax+t*(.442+.051*u)
                return side(y,mix(rails(y)[3],radius,v),s,.012-.01*u**4)
            grid(T,5,10,foot,s*t<0)
            grid(B,1,9,lambda u,v:(mix(foot(0,v)[0],s*.62,u),*foot(0,v)[1:]),s*t>0)
    grid(T,44,10,lambda u,v:side(2.045*u-1.0225,mix(rails(2.045*u-1.0225)[3],.344+.049*(1-u)**3,v),s,.006),s<0)
    sweep(M,[side(y,.319+.018*y*y-.022*y,s,.013) for y in samples(-1.025,1.025,42)],.009)
box(B,(0,0,.259),(1.43,4.32,.081),.035)


def ends(v):
    return -2.19+.45*v+.075*v**5, .98-.562*v-.126*v**5


def cabin(u,v,s,off=0):
    y = mix(*ends(v),u)
    h,w = rails(y)[:2]
    x = mix(w,.747+.02*sin(pi*u),v)+.03*sin(pi*v)
    z = mix(h,1.6375+.068*sin(pi*u)+.022*u,v)+.022*v**5+.009*v
    return s*(x+off),y,z


def roof(x,t):
    w,y,z = cabin(t,1,1)
    return (w*x,y,z+(.052-.015*t)*(1-x*x)+.025*sqrt(max(0,1-x*x)))


def crown(y,x):
    # Raised hood centre between two recessed channels, tapering at the nose.
    k = (y-.98)/1.094
    return (.062+.03*k)*(1-x*x)+(.039*bell((abs(x)-.808)/.101)
           -.019*bell((abs(x)-.675)/.085))*sin(pi*(.17+.75*k))


def screen(x,v,s):
    t = int(s>0)
    w,y,z = cabin(t,v,1)
    bulge = (1-x*x)*((.185 if s<0 else .13)*(1-v)+.048*sin(v*pi))
    bottom = crown(.98,x) if t else .045*(1-x*x)
    return x*w,y+s*bulge,z+mix(bottom,roof(x,t)[2]-cabin(t,1,1)[2],v)


def hood(x,t):
    y = mix(.98,2.074,t)
    h,w = rails(y)[:2]
    return x*w,y+.13*(1-x*x)*(1-t),h+crown(y,x)


grid(P,56,30,lambda u,v: roof(2*u-1,v))
for a,b in [(.085,.454),(.467,.921)]:
    grid(V,36,14,lambda u,v:Vector(roof((2*u-1)*.84,mix(a,b,v)))+Vector((0,0,.004)))
grid(P,80,40,lambda u,v:hood(2*u-1,v))
for s in (-1,1):
    def hood_edge(t):
        return hood(s*mix(.953,.795,t),t)
    sweep(B,[hood_edge(t) for t in samples(0,1,40)],.003)
    sweep(T,[Vector(screen(x+s*.398,.092+.052*x,1))+Vector((0,.005,.002))
             for x in samples(-.391,.391,21)],.009)
sweep(T,[Vector(screen(x,.15-.038*x,-1))+Vector((0,-.013,.008))
         for x in samples(-.57,.027,24)],.011)
box(T,(0,.248,1.479),(.27,.055,.079),.025)
box(T,(0,.229,1.545),(.036,.054,.127),.01,-.87)
for s in (-1,1):
    def window(u,v,offset=0):
        a = .067+.014*v+.063*max(0,1-v*4)**2+.047*max(0,4*v-3)**2
        b = .958-.045*max(0,1-v*6)**2-.048*max(0,5*v-4)**2
        return cabin(mix(a,b,u),.042+.84*v,s,offset)
    grid(G,40,22,lambda u,v:window(u,v),s<0)
    for a,b,m in [(0,.75,P),(.75,1,K)]:
        for i in (0,1):
            def pillar(u,v):
                p = Vector(cabin(i,.042+.84*v,s))
                return p.lerp(Vector(window(i,v)),mix(a,b,u))
            grid(m,6,22,pillar, (s<0) != bool(i))
    for a,b,m in [(0,.042,K),(.882,.936,K),(.936,1,P)]:
        grid(m,48,3,lambda u,v:cabin(u,mix(a,b,v),s),s<0)
    for y0,y1,w in [(-1.156,-1.23,.045),(-.157,-.235,.118)]:
        def upright(u,v):
            y = mix(y0,y1,v)+(u-.5)*w
            h = .042+.84*v
            a,b = ends(h)
            return cabin((y-a)/(b-a),h,s,.006)
        grid(K,4,20,upright,s<0)
        sweep(B,[upright(.43,v) for v in samples(0,1,18)],.003)
    for v in (0,1):
        sweep(M,[window(u,v,.006) for u in samples(0,1,36)],.008)
    for u in (0,1):
        sweep(M,[window(u,v,.006) for v in samples(0,1,28)],.007)
    for i in [0,1]:
        sweep(K,[cabin(i,v,s) for v in samples(0,1,32)],.004)
    for a,b,c,d,m in [(-1,-.923,0,1,P),(.923,1,0,1,P),(-.923,-.89,0,1,K),
                      (.89,.923,0,1,K),(-.89,.89,0,.092,K),(-.89,.89,.928,1,K),
                      (-.89,.89,.092,.928,G)]:
        grid(m,42 if b-a>1 else 4,18,lambda u,v:screen(mix(a,b,u),mix(c,d,v),s),s>0)
    sweep(T,[roof(.887*s,i/22) for i in range(23)],.018)
    sweep(M,[Vector(roof(.887*s,i/22))+Vector((.008*s,0,.013)) for i in range(23)],.008)
    for y0,y1,y2 in [(-1.156,-1.035,-.899),(-.157,-.139,-.166),(.915,.901,.869)]:
        sweep(B,[side(mix(y0,y1,t),mix(belt(y0),.82,t),s,.001) for t in samples(0,1,32)]+
              [side(mix(y1,y2,t),mix(.82,.325,t),s,.001) for t in samples(0,1,35)[1:]],.0033)
    for y in (-.897,.007):
        z = belt(y)-.152
        box(K,side(y,z,s,.002),(.024,.194,.035),.011)
        box(M,side(y,z,s,.014),(.015,.16,.022),.007)
    sweep(T,[(s*.86,.691,1.189),(s*.933,.635,1.247),(s*.991,.59,1.274)],.036)
    box(T,(s*.983,.61,1.302),(.238,.155,.112),.054)
    box(P,(s*.983,.614,1.329),(.24,.153,.079),.039)
    box(C,(s*.986,.531,1.306),(.195,.011,.078),.005)
    sweep(L,[(s*1.1005,.604,1.309),(s*1.077,.677,1.309),(s*.96,.694,1.309)],.0045)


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
# Spoiler follows the taper and camber of the rear glass.
def wing(u,v):
    x = 2*u-1
    return .761*x,-1.573-.367*v+.048*x*x,1.687+.074*(1-x*x)-.045*v**1.5


grid(P,44,6,wing)
grid(T,44,6,lambda u,v:Vector(wing(u,v))-Vector((0,0,.039)))
for i in [0,1]:
    grid(P,44,1,lambda u,v:Vector(wing(u,i))-Vector((0,0,.039*v)),i==1)
    grid(P,8,1,lambda u,v:Vector(wing(i,u))-Vector((0,0,.039*v)),i==0)
sweep(R,[Vector(wing(u,1))-Vector((0,.004,.026)) for u in samples(.256,.744,22)],.008)

# Fascia coordinate q follows the face, wraps the quarter-round corner and
# continues along the wing. Offsets follow the surface normal round the bend.
for end in (-1,1):
    E = 2.074 if end>0 else 2.19
    y = end*E
    h = belt(y)
    floor = rails(y)[3]

    z_offset = 0

    def nose(q,z,o=0):
        z += z_offset
        s = 1 if q>=0 else -1
        q = abs(q)
        if q>=1.15:
            return side(end*(E-(q-1.15)),z,s,o)
        width_at_z = flank(y,z)
        k = min(1,q/.639)
        a = max(0,(q-.639)/.511)*pi/2
        if end>0:
            depth = spline(z,[(.20,.141),(.292,.236),(.365,.291),(.485,.33),
                              (.628,.305),(.71,.301),(.83,.292),(.969,.282),(h,.245)])[0]
            # Form the grille pocket in the bumper itself. Keep the brow
            # and chin proud of the slats, with a soft return at each end.
            def ramp(t):
                t = min(1,max(0,t))
                return t*t*(3-2*t)
            depth -= .031*ramp((z-.68)/.081)*ramp((1.011-z)/.067)*ramp((.62-q)/.117)
        else:
            depth = spline(z,[(.20,.112),(.312,.241),(.422,.294),(.535,.334),
                              (.617,.307),(.702,.266),(.812,.261),(.97,.29),
                              (1.048,.271),(1.14,.263),(1.19,.274),(h,.207)])[0]
            # Recess the number plate between the shoulders of the tailgate.
            depth += .027*bell((z-.762)/.124)*(1-bell(q/.348))
        x = .639*k+(width_at_z-.639+o)*sin(a)
        return s*x,end*(E+(depth-.091*k*k+o)*cos(a)),z

    def trace(mat,path,r,o):
        pts = []
        for (x,z),(b,t) in zip(path,path[1:]):
            pts.extend(nose(mix(x,b,u),mix(z,t,u),o)
                       for u in samples(0,1,max(2,int(37*max(abs(x-b),abs(z-t)))) )[:-1])
        sweep(mat,pts+[nose(*path[-1],o)],r)

    def panel(mat,outline,o,rim=None):
        # Fill a convex loop in fascia space and roll a reveal around its edge.
        a = sum(p[0] for p in outline)/len(outline)
        b = sum(p[1] for p in outline)/len(outline)
        edges = list(zip(outline,outline[1:]+outline[:1]))
        reverse = end*sum(x*t-z*q for (x,z),(q,t) in edges)<0
        for (x,z),(q,t) in edges:
            grid(mat,max(2,int(abs(x-q)*36)),12 if abs(a)<.01 else 7,
                 lambda u,v:nose(mix(a,mix(x,q,u),v),mix(b,mix(z,t,u),v),o),reverse)
        if rim:
            trace(rim,outline+[outline[0]],.008,o+.002)

    def fascia(u,v):
        q = 2.3*u-1.15
        k = round(v*40)
        z = mix(floor,radius,k/9) if k<9 else section(y,radius,k-9)
        return nose(q,z)

    grid(P,120,40,fascia,end>0)
    # The upper return bridges the hood or tailgate to the fascia.
    def cap(u,v):
        q = (u*2-1)*1.15
        x = nose(q,h)[0]/flank(y,h)
        p = Vector(nose(q,h))
        a = Vector(hood(x,1) if end>0 else screen(x,0,-1))
        r = a.lerp(p,v)
        if end>0:
            # Match the longitudinal slope at the hood leading edge.
            r.z += v*(1-v)*(a.z-p.z-.27*(p.y-a.y))
        return r

    grid(P,120,10,cap,end<0)
    if end>0:
        q = .639+.511*asin((.795*flank(y,h)-.639)/(flank(y,h)-.639))*2/pi
        for sign in (-1,1):
            sweep(B,[cap(.5+sign*q/2.3,t) for t in samples(0,1,12)],.003)
    grid(T,114,10,lambda u,v:nose(u*2.3-1.15,floor+(.084+.129*sin(pi*u)**2)*v,.006),end>0)
    trace(M,[(-1.15,floor+.052),(-.78,floor+.048),(-.52,floor+.024),
             (.52,floor+.024),(.78,floor+.048),(1.15,floor+.052)],.011,.019)
    grid(B,66,2,lambda u,v:Vector(nose(2.3*u-1.15,floor)).lerp(Vector((1.81*u-.905,y,floor)),v),end<0)
    for s in (-1,1):
        def corner(u,v):
            yy = E-(E-half_base-.465)*u
            return side(end*yy,rails(end*yy)[3]+.084*v,s,.006)
        grid(T,14,5,corner,s*end>0)
    if end>0:
        grille = [(-.568,.944),(-.518,.975),(.518,.975),(.568,.944),(.504,.757),
                  (.444,.729),(-.444,.729),(-.504,.757)]
        panel(K,grille,.006,T)
        for i in range(-13,14):
            x = i*.037
            trace(T,[(x,.749),(x,.956)],.004,.01)
        for i in range(5):
            z = .756+i*.048
            a = .481+i*.016
            trace(T,[(-a,z),(0,z-.009),(a,z)],.007,.014)
            trace(M,[(-a,z+.007),(0,z-.002),(a,z+.007)],.0025,.02)
        trace(M,grille+[grille[0]],.005,.014)
        trace(C,[(-.095,.886),(0,.835),(.095,.886)],.011,.026)
        trace(M,[(-.061,.845),(0,.811),(.061,.845)],.005,.024)
        panel(B,[(-.604,.385),(-.495,.621),(.495,.621),(.604,.385),(.54,.363),(-.54,.363)],.008,T)
        for z in (.397,.448,.499,.55,.601):
            a=.57-.41*(z-.397)
            trace(T,[(-a,z),(0,z-.008),(a,z)],.006,.011)
        for s in (-1,1):
            def rim(m,path,o,border=None):
                panel(m,[(s*x,z) for x,z in path],o,border)
            def arc(m,path,r,o):
                trace(m,[(s*x,z) for x,z in path],r,o)
            rim(K,[(.554,.948),(.798,.969),(1.234,.995),(1.114,.909),(.808,.828),(.514,.817)],.009,T)
            for i in range(3):
                x = .589+i*.084
                rim(F,[(x,.861),(x+.065,.865),(x+.065,.918),(x,.913)],.016,M)
                arc(L,[(x+.013,.888),(x+.049,.89)],.009,.025)
            arc(L,[(.575,.936),(.791,.95),(1.144,.973),(1.072,.938),(.857,.857),(.556,.842)],.007,.016)
            arc(W,[(1.123,.949),(1.201,.988)],.004,.022)
            rim(K,[(.552,.623),(.584,.677),(.948,.699),(1.02,.656),
                   (.911,.405),(.833,.378),(.676,.385)],.012,T)
            for i in range(4):
                z = .434+i*.056
                arc(T,[(.668-.023*i,z),(.896+.017*i,z+.01)],.014,.024)
            arc(M,[(.596,.657),(.862,.668),(.921,.644),(.835,.421),(.746,.405)],.009,.032)
    else:
        # Tail lamps sit directly under the rear shoulder.
        z_offset = .123
        panel(K,[(-.984,1.049),(0,1.032),(.984,1.049),(.897,.904),(-.897,.904)],.009,T)
        trace(R,[(-.875,1.022),(0,.996),(.875,1.022)],.008,.022)
        trace(M,[(-.672,.903),(0,.881),(.672,.903)],.006,.017)
        trace(C,[(-.078,.971),(0,.938),(.078,.971)],.008,.024)
        plate = [(-.331,.728),(.331,.728),(.377,.711),(.353,.588),
                 (.315,.548),(-.315,.548),(-.353,.588),(-.377,.711)]
        panel(T,plate,.008,K)
        box(B,(0,-2.476,.758),(.543,.027,.131),.012)
        glyphs = [[(.5,1),(.5,0)],[(.5,0),(.5,1)],[(.5,1),(.5,0)],
                  [(0,0),(.47,1),(.53,1),(1,0)],[(0,0),(0,1),(1,0),(1,1)]]
        for k,g in enumerate(glyphs):
            left = -.199+k*.085
            sweep(C,[(left+.058*x,-2.493,.724+.068*z) for x,z in g],.004)
            if k in (0,2):
                sweep(C,[(left,-2.493,.792),(left+.058,-2.493,.792)],.004)
        sweep(C,[(.071,-2.491,.748),(.102,-2.491,.748)],.004)
        trace(M,[(-.68,.229),(-.46,.216),(.46,.216),(.68,.229)],.017,.032)
        for s in (-1,1):
            panel(D,[(s*x,z) for x,z in [(.461,1.02),(.9,1.049),(1.32,1.071),
                                        (1.149,.957),(.848,.914),(.536,.924)]],.013,K)
            trace(R,[(.447*s,1.01),(.831*s,1.021),(1.272*s,1.057)],.01,.028)
            trace(R,[(.498*s,.997),(.553*s,.945),(.831*s,.936),(1.13*s,.975)],.008,.028)
            # Raised light guides follow the corner in fascia coordinates.
            for i in range(9):
                x = .579+.054*i
                z = .956+.037*max(0,(x-.795)/.25)
                grid(R,3,4,lambda u,v:nose(s*(x+.021*u+.026*v),z+.036*v,.031),s<0)
            trace(B,[(s*.86,h-z_offset),(s*.816,1.048),(s*.816,.854),
                     (s*.741,.598),(s*.599,.531),(s*.351,.517),(0,.517)],.003,.003)
            trace(D,[(.578*s,.458),(.889*s,.469),(1.08*s,.505)],.014,.014)
            trace(W,[(.65*s,.46),(.88*s,.469),(1.025*s,.495)],.005,.027)
            panel(T,[(s*x,z) for x,z in [(.469,.385),(.885,.392),(.907,.284),(.525,.278)]],.017)
            for x in (.608,.753):
                outline = [(s*(x+a),.33+b) for a,b in [(-.061,.019),(-.044,.034),(.048,.034),
                          (.062,.022),(.056,-.019),(.041,-.036),(-.05,-.036),(-.061,-.023)]]
                panel(B,outline,.029)
                trace(M,outline+[outline[0]],.008,.035)
            for x in (.156,.306,.441):
                box(T,(x*s,-2.31,.348),(.017,.259,.102))

for s in (-1,1):
    for axle in (-1,1):
        name = "Wheel"+("F" if axle>0 else "R")+("R" if s>0 else "L")
        owner = bpy.data.objects.new(name, None)
        owner.location = (s*.851,axle*half_base,radius)
        bpy.context.collection.objects.link(owner)

        def polar(x,r,a):
            return (s*x,r*cos(a),r*sin(a))

        def revolve(m,profile,n=56):
            grid(m,n,len(profile)-1,lambda u,v:polar(*profile[round(v*(len(profile)-1))],2*pi*u),s>0)

        # Bead, stamped sidewall rings, shoulder and four circumferential grooves.
        tire = [(.101,.255),(.127,.263),(.136,.273),(.138,.278),(.14,.28),(.138,.284),
                (.143,.299),(.145,.318),(.144,.337),(.14,.35),(.128,.366),
                (.12,.372),(.1,.378)]
        tread = []
        for x in [.072,.023,-.023,-.072]:
            tread.extend([(x+.006,.38),(x+.004,.371),(x-.004,.371),(x-.006,.38)])
        revolve(U,tire+tread+[(-x,r) for x,r in reversed(tire)],72)
        for r in (.287,.338):
            revolve(U,[(.141,r-.003),(.145,r),(.141,r+.003)],72)
        revolve(M,[(.116,.24),(.134,.249),(.137,.26),(.134,.266),(.107,.268)],80)
        revolve(T,[(-.115,.26),(-.115,.237),(.128,.237),(.135,.249)],80)
        revolve(C,[(.133,.251),(.139,.252),(.139,.257),(.134,.26)],80)
        revolve(A,[(.059,.024),(.059,.212),(.047,.212),(.047,.024)])
        for k in range(24):
            for r in (.164,.189):
                a = 2*pi*k/24+2*r
                grid(B,6,1,lambda u,v:polar(.0597,r+.003*v*cos(u*2*pi),
                                             a+.017*v*sin(u*2*pi)),s>0)
        revolve(T,[(.124,0),(.124,.064),(.119,.077),(.103,.082),(.053,.081)])
        revolve(M,[(.125,.03),(.13,.033),(.13,.037),(.12,.039)])
        sweep(M,[(s*.127,y,z) for y,z in [(-.022,.008),(0,-.006),(.022,.008)]],.003)
        for k in range(5):
            angle = 2*pi*k/5
            box(M,polar(.121,.055,angle+pi/5),(.016,.017,.017),.006)
            for sign in (-1,1):
                def spoke(u,v):
                    depth,w = [(0,-1),(.89,-1),(1,-.81),(1,.81),(.89,1),(0,1),(0,-1)][round(u*6)]
                    r = .056+.195*v
                    center = angle+.092*v+sign*(.155+.134*v+.052*sin(v*pi))
                    width = .016+.007*sin(pi*v)+.012*v**6
                    x = .117+.029*sin(pi*v*.79)-.039*(1-depth)+.004*w
                    return polar(x,r,center+w*width/r)
                grid(T,6,8,spoke,s>0)
                def facet(u,v):
                    p = Vector(spoke((2+u*(.87-.46*v))/6,v))
                    p.x += s*.001
                    return p
                grid(M,1,8,facet,s>0)
                sweep(C,[facet(.08,v) for v in samples(.08,1,7)],.0015,4)
        owner = bpy.data.objects.new("Caliper"+name[-2:], None)
        owner.location = (s*.851,axle*half_base,radius)
        bpy.context.collection.objects.link(owner)
        box(D,(s*.075,.159,.025),(.045,.074,.191),.021)
        box(C,(s*.099,.163,.025),(.003,.007,.08),.001)


# Fit rims within the fixed rolling radius.
def fit(x,y,z):
    r = sqrt(y*y+z*z)
    factor = 1.17 if r<.26 else mix(1.17,radius/.38,(r-.26)/.12)
    return (x,y*factor,z*factor)


for (parent,mat),(verts,faces) in groups.items():
    if parent:
        verts = [fit(*p) for p in verts]
    mesh = bpy.data.meshes.new(mat)
    mesh.from_pydata(verts,[],faces)
    mesh.materials.append(materials[mat])
    mesh.update()
    mesh.polygons.foreach_set('use_smooth',[True]*len(faces))
    obj = bpy.data.objects.new(mat,mesh)
    obj.parent = parent
    bpy.context.collection.objects.link(obj)
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from vehicle_finish import bake_vehicle
bake_vehicle()
dest = Path("builds/models-0.14/Titan.blend").resolve()
dest.parent.mkdir(parents=True,exist_ok=True)
bpy.ops.wm.save_as_mainfile(filepath=str(dest))
bpy.ops.export_scene.gltf(export_vertex_color='ACTIVE',filepath=os.path.abspath('assets/Titan.glb'), export_format='GLB')
