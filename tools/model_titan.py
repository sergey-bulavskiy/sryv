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


# Cross sections use metres. Each arch ends with a vertical return to the sill.
E = 2.115
K = finish('Obsidian', 0x020304, .144, .36)
M = finish('Satin', 0x51575c, .288, .87)
F = finish('Projector', 0x0d1e26, .08, .68)
W = finish('Marker', 0xa12702, .275, .22, .58)


def bell(x):
    return exp(-x*x)


def belt(y):
    return 1.133-.026*y-.072*max(0,y-.92)**2-.075*max(0,-y-1.64)**2


def width(y):
    return .968+.039*bell((abs(y)-1.48)/.54)-.026*max(0,abs(y)-1.72)


def flank(y,z):
    h = belt(y)
    d = sqrt((abs(y)-1.46)**2+max(0,z-.38)**2)
    a = line(z,[(.20,-.085),(.265,-.04),(.315,-.021),(.342,-.026),
                (.37,-.049),(.405,-.057),(.46,-.054),(.56,-.037),
                (.68,-.016),(h-.174,-.004),(h-.135,-.005),
                (h-.112,-.001),(h-.099,.006),(h-.088,.007),
                (h-.05,-.001),(h-.025,-.016),(h-.009,-.038),(h,-.082)])
    return width(y)+a+(.036+.021*bell((z-.46)/.22))*bell((d-.438)/.121)


def side(y,z,s,off=0):
    return s*(flank(y,z)+off),y,z


def crown(y,u):
    return (.052*(1-u*u)+(.022*bell((abs(u)-.749)/.102)-
            .006*bell((abs(u)-.64)/.06))*min(1,max(0,y)))


def top(y,u):
    h = belt(y)
    return (u*flank(y,h), y, h+crown(y,u))


def samples(a,b,n):
    return [mix(a,b,i/n) for i in range(n+1)]


# Uniformly space the upper rows of the side skin while keeping lower rows
# perpendicular to the wheel arch. The lower returns use separate quads so
# the vertical ends of the openings never create overlapping triangles.
shoulder = [.174,.135,.112,.099,.088,.05,.025,.009,0]


def section(y,f,k):
    return mix(f,belt(y)-.174,k/20) if k<20 else belt(y)-shoulder[k-20]


for s in (-1,1):
    for a,b,n in [(-E,-1.885,10),(-1.035,1.035,74),(1.885,E,10)]:
        def shell(u,v):
            y = mix(a,b,u)
            return side(y,section(y,.38,round(v*28)),s)
        grid(P,n,28,shell,s<0)
        grid(P,n,10,lambda u,v:side(mix(a,b,u),mix(.2,.38,v),s),s<0)
    for ax in (-1.46,1.46):
        def overarch(u,v):
            y = ax-.425*mix(cos(u*pi),1-2*u,min(1,v*1.4))
            f = .38+.425*sin(u*pi)
            return side(y,section(y,f,round(v*28)),s)
        grid(P,48,28,overarch,s<0)
        def lip(u,v):
            angle = pi*u
            r = .413+.064*v
            return side(ax-r*cos(angle),.38+r*sin(angle),s,.014-.013*v**4)
        grid(T,48,5,lip,s<0)
        grid(B,48,1,lambda u,v:(mix(lip(u,0)[0],s*.62,v),*lip(u,0)[1:]),s>0)
        grid(B,48,1,lambda u,v:(s*.62,lip(u,0)[1],mix(.206,lip(u,0)[2],v)),s<0)
        sweep(T,[lip(u,.18) for u in samples(0,1,49)],.005)
        for t in (-1,1):
            grid(T,5,10,lambda u,v:side(ax+t*(.413+.064*u),.2+.18*v,s,.014-.013*u**4),s*t<0)
            grid(B,1,1,lambda u,v:(s*(.99-.37*u),ax+t*.413,.20+.18*v),s*t>0)
    grid(T,34,10,lambda u,v:side(2*u-1,.201+.126*v,s,.005),s<0)
    sweep(M,[side(y,.293+.025*y*y,s,.013) for y in samples(-1,1,38)],.009)
box(B,(0,0,.235),(1.43,4.54,.085),.035)

# Side glass and roof meet the two curved screens along shared boundary curves.
def cabin(u,v,s,off=0):
    y = mix(-E+.378*v,1.056-.707*v-.089*v**6,u)
    x = mix(flank(y,belt(y))-.023,.763,v)+.031*sin(v*pi)
    z = mix(belt(y)+.001,1.645+.036*sin(pi*u)+.014*u,v)
    return s*(x+off),y,z


def roof(x,t):
    _,y,z = cabin(t,1,1)
    return (.763*x,y,z+.065*sqrt(max(0,1-x*x)))


def screen(x,v,s):
    t = int(s>0)
    w,y,z = cabin(t,v,1)
    bulge = (1-x*x)*((.257 if s<0 else .109)*(1-v)+.068*sin(v*pi))
    return x*w,y+s*bulge,z+mix(crown(y,.975*x)-.001,.065*sqrt(max(0,1-x*x)),v)


grid(P,56,22,lambda u,v: roof(2*u-1,v))
for a,b in [(.085,.454),(.467,.921)]:
    grid(V,36,14,lambda u,v:Vector(roof((2*u-1)*.84,mix(a,b,v)))+Vector((0,0,.004)))
grid(P,64,30,lambda u,v:top(mix(1.056,E,v),2*u-1))
for s in (-1,1):
    grid(P,4,50,lambda u,v:top(mix(-E,1.056,v),s*mix(.966,1,u)),s<0)
    sweep(B,[top(y,s*mix(.94,.776,y-1.056)) for y in samples(1.056,E,35)],.003)
    sweep(T,[Vector(screen(x+s*.398,.092+.052*x,1))+Vector((0,.012,.008))
             for x in samples(-.391,.391,21)],.009)
sweep(T,[Vector(screen(x,.15-.038*x,-1))+Vector((0,-.013,.008))
         for x in samples(-.57,.027,24)],.011)
box(T,(0,.248,1.479),(.27,.055,.079),.025)
box(T,(0,.229,1.545),(.036,.054,.127),.01,-.87)
for s in (-1,1):
    def window(u,v,offset=0):
        a = .095+.044*v+.063*max(0,1-v*4)**2+.047*max(0,4*v-3)**2
        b = .957-.045*max(0,1-v*6)**2-.048*max(0,5*v-4)**2
        return cabin(mix(a,b,u),.058+.846*v,s,offset)
    grid(G,40,22,lambda u,v:window(u,v),s<0)
    for a,b,m in [(0,.75,P),(.75,1,K)]:
        for i in (0,1):
            def pillar(u,v):
                p = Vector(cabin(i,.058+.846*v,s))
                return p.lerp(Vector(window(i,v)),mix(a,b,u))
            grid(m,6,22,pillar, (s<0) != bool(i))
    for a,b,m in [(0,.058,K),(.904,.945,K),(.945,1,P)]:
        grid(m,48,3,lambda u,v:cabin(u,mix(a,b,v),s),s<0)
    for y0,y1,w in [(-1.156,-1.23,.045),(-.157,-.235,.118)]:
        def upright(u,v):
            y = mix(y0,y1,v)+(u-.5)*w
            h = .058+.846*v
            return cabin((y+E-.378*h)/(1.056+E-1.085*h-.089*h**6),h,s,.006)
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
    for y0,y1,y2 in [(-1.156,-1.043,-.901),(-.157,-.139,-.166),(.902,.862,.82)]:
        sweep(B,[side(mix(y0,y1,t),mix(belt(y0),.82,t),s,.001) for t in samples(0,1,32)]+
              [side(mix(y1,y2,t),mix(.82,.325,t),s,.001) for t in samples(0,1,35)[1:]],.0033)
    for y in (-.897,.007):
        z = belt(y)-.167
        box(K,side(y,z,s,.002),(.024,.194,.035),.011)
        box(M,side(y,z,s,.014),(.015,.16,.022),.007)
    sweep(T,[(s*.86,.691,1.116),(s*.933,.635,1.187),(s*.991,.59,1.214)],.036)
    box(T,(s*.983,.61,1.233),(.238,.155,.112),.054)
    box(P,(s*.983,.614,1.26),(.24,.153,.079),.039)
    box(C,(s*.986,.531,1.237),(.195,.011,.078),.005)
    sweep(L,[(s*1.102,.604,1.24),(s*1.077,.677,1.24),(s*.96,.694,1.24)],.0045)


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
    return .784*x,-1.653-.281*v+.066*x*x,1.668+.066*(1-x*x)-.033*v


grid(P,44,6,wing)
grid(T,44,6,lambda u,v:Vector(wing(u,v))-Vector((0,0,.039)))
for i in [0,1]:
    grid(P,44,1,lambda u,v:Vector(wing(u,i))-Vector((0,0,.039*v)),i==1)
    grid(P,8,1,lambda u,v:Vector(wing(i,u))-Vector((0,0,.039*v)),i==0)
sweep(R,[Vector(wing(u,1))-Vector((0,.004,.026)) for u in samples(.256,.744,22)],.008)

# Fascia coordinate q follows the face, wraps the quarter-round corner and
# continues along the wing. Offsets follow the surface normal round the bend.
for end in (-1,1):
    y = end*E
    h = belt(y)

    def nose(q,z,o=0):
        s = 1 if q>=0 else -1
        q = abs(q)
        if q>=1.15:
            return side(end*(E-(q-1.15)),z,s,o)
        width_at_z = flank(y,z)
        k = min(1,q/.72)
        a = max(0,(q-.72)/.43)*pi/2
        depth = line(z,[(.20,.232),(.257,.297),(.32,.323),(.409,.337),
                        (.448,.335),(.496,.31),(.573,.297),(.734,.303),
                        (.804,.304),(.894,.293),(h,.267)])
        if end<0:
            depth += .018*bell((z-.464)/.096)-.014*bell((z-.662)/.105)
        x = .72*k+(width_at_z-.72+o)*sin(a)
        return s*x,end*(E+(depth-.048*k*k+o)*cos(a)),z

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
        for (x,z),(q,t) in zip(outline,outline[1:]+outline[:1]):
            grid(mat,max(2,int(abs(x-q)*36)),5,
                 lambda u,v:nose(mix(a,mix(x,q,u),v),mix(b,mix(z,t,u),v),o))
        if rim:
            trace(rim,outline+[outline[0]],.008,o+.002)

    def fascia(u,v):
        q = 2.3*u-1.15
        k = round(v*38)
        z = mix(.2,.38,k/10) if k<10 else section(y,.38,k-10)
        return nose(q,z)

    grid(P,120,38,fascia,end>0)
    # The upper return bridges the hood or tailgate to the fascia.
    def cap(u,v):
        q = (u*2-1)*1.15
        x = nose(q,h)[0]/flank(y,h)
        p = Vector(nose(q,h))
        a = Vector(top(y,x) if end>0 else screen(x,0,-1))
        r = a.lerp(p,v)
        if end>0:
            r.z += -.006*v*(1-v)*(1-x*x)
        return r

    grid(P,120,10,cap,end<0)
    grid(T,114,10,lambda u,v:nose(u*2.3-1.15,mix(.2,.315+.111*sin(pi*u)**2,v),.006),end>0)
    trace(T,[(-1.39,.252),(-1.145,.252),(-.78,.254),(-.523,.246),(.523,.246),(.78,.254),(1.145,.252),(1.39,.252)],.026,.018)
    grid(B,66,2,lambda u,v:Vector(nose(2.3*u-1.15,.202)).lerp(Vector((1.81*u-.905,y,.202)),v),end<0)
    for s in (-1,1):
        grid(T,14,5,lambda u,v:nose(s*mix(1.15,1.373,u),mix(.2,.315,v),.006))
    if end>0:
        grille = [(-.536,.866),(-.473,.903),(.473,.903),(.536,.866),(.497,.555),
                  (.437,.515),(-.437,.515),(-.497,.555)]
        panel(B,grille,.011,T)
        for i in range(-10,11):
            x = i*.046
            trace(T,[(x,.536),(x,.882)],.008,.023)
        for i in range(7):
            z = .541+i*.054
            a = .466+i*.008
            trace(T,[(-a,z),(0,z-.009),(a,z)],.012,.03)
            trace(M,[(-a,z+.007),(0,z-.002),(a,z+.007)],.003,.041)
        trace(M,grille+[grille[0]],.009,.038)
        trace(C,[(-.095,.792),(0,.741),(.095,.792)],.013,.052)
        trace(M,[(-.061,.751),(0,.717),(.061,.751)],.006,.052)
        panel(B,[(-.534,.398),(-.47,.449),(.47,.449),(.534,.398),(.477,.305),(-.477,.305)],.016,T)
        for z in (.334,.372,.41):
            trace(T,[(-.48,z),(.48,z)],.009,.028)
        trace(M,[(-.702,.266),(-.507,.29),(.507,.29),(.702,.266)],.014,.033)
        for s in (-1,1):
            def rim(m,path,o,border=None):
                panel(m,[(s*x,z) for x,z in path],o,border)
            def arc(m,path,r,o):
                trace(m,[(s*x,z) for x,z in path],r,o)
            rim(K,[(.524,.869),(.758,.887),(1.254,.898),(1.115,.824),(.82,.743),(.514,.752)],.009,T)
            for i in range(3):
                x = .563+i*.087
                rim(F,[(x,.777),(x+.07,.777),(x+.07,.832),(x,.832)],.016,M)
                arc(L,[(x+.013,.805),(x+.049,.805)],.009,.025)
            arc(L,[(.537,.849),(.791,.863),(1.145,.879),(1.071,.844),(.857,.776)],.007,.016)
            arc(L,[(.554,.765),(.799,.762)],.004,.016)
            arc(W,[(1.123,.849),(1.213,.889)],.004,.024)
            rim(B,[(.554,.624),(.608,.684),(.878,.695),(.973,.657),
                   (.897,.36),(.833,.321),(.614,.329)],.015,T)
            for i in range(5):
                z = .382+i*.055
                arc(T,[(.619-.008*i,z),(.843+.014*i,z+.01)],.014,.026)
            arc(M,[(.596,.657),(.843,.661),(.894,.642),(.829,.381),(.784,.352)],.009,.039)
            arc(B,[(1.157,.743),(1.029,.694),(.96,.612)],.003,.004)
    else:
        panel(K,[(-.984,1.049),(0,1.032),(.984,1.049),(.897,.904),(-.897,.904)],.009,T)
        trace(R,[(-.875,1.022),(0,.996),(.875,1.022)],.007,.019)
        trace(M,[(-.672,.903),(0,.881),(.672,.903)],.006,.017)
        trace(C,[(-.078,.971),(0,.938),(.078,.971)],.008,.024)
        panel(T,[(-.39,.716),(.39,.716),(.306,.555),(-.306,.555)],.009)
        box(B,(0,-2.409,.635),(.543,.027,.131),.012)
        glyphs = [[(0,1),(1,1),(.5,1),(.5,0)],[(.5,0),(.5,1)],None,
                  [(0,0),(.47,1),(.53,1),(1,0)],[(0,0),(0,1),(1,0),(1,1)]]
        for k,g in enumerate(glyphs):
            sweep(C,[(-.199+k*.085+.058*x,-2.424,.601+.068*z) for x,z in (g or glyphs[0])],.004)
        sweep(C,[(.071,-2.424,.625),(.102,-2.424,.625)],.004)
        trace(M,[(-.68,.275),(-.46,.298),(.46,.298),(.68,.275)],.017,.032)
        for s in (-1,1):
            panel(D,[(s*x,z) for x,z in [(.461,1.02),(.9,1.049),(1.32,1.071),
                                        (1.149,.957),(.848,.914),(.536,.924)]],.013,K)
            trace(R,[(.422*s,1.007),(.831*s,1.019),(1.272*s,1.057)],.008,.019)
            trace(R,[(.5*s,.991),(.554*s,.946),(.831*s,.939),(1.13*s,.975)],.008,.025)
            for i in range(10):
                x = (.57+.037*i)*s
                trace(R,[(x,.961),(x+.028*s,.991)],.004,.024)
            trace(B,[(s*.86,h),(s*.816,1.048),(s*.816,.854),
                     (s*.741,.598),(s*.599,.531),(s*.351,.517),(0,.517)],.003,.003)
            trace(D,[(.641*s,.463),(.931*s,.467),(1.051*s,.49)],.012,.008)
            trace(W,[(.728*s,.463),(.922*s,.467)],.004,.019)
            panel(T,[(s*x,z) for x,z in [(.469,.385),(.885,.392),(.907,.284),(.525,.278)]],.017)
            for x in (.608,.753):
                outline = [(s*(x+a),.33+b) for a,b in [(-.061,.019),(-.044,.034),(.048,.034),
                          (.062,.022),(.056,-.019),(.041,-.036),(-.05,-.036),(-.061,-.023)]]
                panel(B,outline,.029)
                trace(M,outline+[outline[0]],.008,.035)
            for x in (.156,.306,.441):
                box(T,(x*s,-2.31,.253),(.017,.259,.102))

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
        owner.location = (s*.851,axle*1.46,.38)
        bpy.context.collection.objects.link(owner)
        box(D,(s*.075,.159,.025),(.045,.074,.191),.021)
        box(C,(s*.099,.163,.025),(.003,.007,.08),.001)


# Fit the body stations to the final chassis. Keep wheel centres symmetric
# about the physics origin and scale the tyres uniformly in the rolling plane.
half_base = 1.4985
radius = .405


def coachwork(x,y,z):
    y = line(y,[(-2.50,-2.563),(-1.46,-half_base),(1.46,half_base),(2.47,2.408)])
    z = line(z,[(0,0),(.38,radius),(.815,.871),(1.145,1.261),
                (1.405,1.505),(1.758,1.822),(2,2.064)])
    # Tuck the wheel arch shoulders in, keeping the side mirrors outboard.
    return x*(.97+.029*min(1,max(0,(z-1.14)/.14))),y,z


for pivot, material in groups:
    if pivot:
        pivot.location.y = half_base if pivot.location.y>0 else -half_base
        pivot.location.z = radius


for (parent,mat),(verts,faces) in groups.items():
    if parent:
        verts = [(x,y*radius/.38,z*radius/.38) for x,y,z in verts]
    else:
        verts = [coachwork(*p) for p in verts]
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
bpy.ops.export_scene.gltf(export_vertex_color='ACTIVE',filepath=os.path.abspath('assets/Titan.glb'), export_format='GLB')
