"""Blender 4.5 in background mode, run from project root to regenerate assets/Titan.glb."""
import bpy
import bmesh
import os
import sys
from pathlib import Path
from math import sin, cos, pi, sqrt, exp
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
H = finish('Cognac', 0x27140b, .57)
A = finish('Rotor', 0x292827, .48, .82)
Q = finish('Privacy', 0x010203, .32, alpha=.68)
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
    (-2.19,1.311,.894,.947,.313,.605),
    (-1.84,1.328,.912,.971,.265,.586),
    (-1.50,1.328,.919,.978,.244,.572),
    (-1.14,1.316,.909,.971,.233,.557),
    (-.48,1.294,.896,.961,.228,.538),
    (.285,1.262,.894,.959,.228,.518),
    (.89,1.223,.903,.968,.226,.503),
    (1.21,1.195,.91,.974,.225,.494),
    (1.52,1.162,.913,.976,.227,.486),
    (1.85,1.118,.894,.966,.235,.478),
    (2.074,1.068,.85,.944,.266,.47),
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
    # The lower swage dies out before the arch. The upper highlight runs
    # uninterrupted from the headlamp to the shoulder of the tailgate.
    d = abs(y)-half_base
    r = sqrt(d*d+max(0,z-radius)**2)
    inset = 1/(1+exp((abs(y)-.893)*26))
    section = [(f,b-.075),(f+.021,b-.046),(f+.048,b-.031),
               (f+.094,b-.022-.006*inset),(mix(f+.094,c-.073,.56),b-.015-.016*inset),
               (c-.073,b-.011-.019*inset),(c-.017,b-.007-.006*inset),
               (c,b-.006+.003*inset),(c+.015,b-.005+.003*inset),
               (c+.065,b-.002-.006*inset),(h-.308,b+.006-.003*inset),
               (h-.207,b+.008),(h-.148,b+.005),(h-.098,b-.005),
               (h-.087,b-.011),(h-.034,mix(w,b,.51)),(h-.01,w+.021),(h,w)]
    arch = (.028+.018*bell((z-.36)/.234))*bell((r-.45)/.119)
    tail = .012*bell((z-1.203)/.066)/(1+exp((y+1.997)*36))
    return spline(z,section)[0]+arch-tail*min(1,max(0,(h-z)/.053))


def side(y,z,s,off=0):
    return s*(flank(y,z)+off),y,z


def samples(a,b,n):
    return [mix(a,b,i/n) for i in range(n+1)]


def section(y,f,k):
    upper = [.217,.181,.15,.129,.111,.098,.092,.087,.078,.062,.047,.034,.023,.014,.006,0]
    h = belt(y)
    if k>=32:
        return h-upper[k-32]
    return mix(f,h-upper[0],k/32)


def oval(t,power=.62):
    # A superellipse has no crease between the end radius and the straight.
    a = 2*pi*t
    def shape(x):
        return (1 if x>0 else -1)*abs(x)**power
    return shape(cos(a)),shape(sin(a))


def pan_height(y):
    # Bring the floor up to the rear valance inside the wheel wells.
    return rails(y)[3]+.044*bell((y+1.876)/.286)*min(1,(y+2.19)/.17)


def split_skin(s,rows,point,cuts,counts):
    # Lay the jambs into the panel topology. Each cut has two rolled edges
    # and a six millimetre gap with a dark return, all sharing the same rails.
    parameters = []
    for row in range(rows+1):
        v = row/rows
        limits = [(0.,0.)]
        for cut in cuts:
            target = cut(v)
            a,b = 0.,1.
            for _ in range(18):
                c = (a+b)/2
                if point(c,v)[0]<target:
                    a = c
                else:
                    b = c
            mid = (a+b)/2
            span = (point(mid+.001,v)[0]-point(mid-.001,v)[0])/.002
            for dy,dx in [(-.01,0),(-.003,-.00075),(.003,-.00075),(.01,0)]:
                limits.append((mid+dy/span,dx))
        limits.append((1.,0.))
        parameters.append(limits)
    for i in range(len(parameters[0])-1):
        def patch(u,v):
            row = parameters[round(v*rows)]
            a,da = row[i]
            b,db = row[i+1]
            y,z = point(mix(a,b,u),v)
            return side(y,z,s,mix(da,db,u))
        n = counts[i//4] if i%4==0 else 1
        grid(B if i%4==2 else P,n,rows,patch,s<0)


for s in (-1,1):
    for a,b,n in [(-2.19,-half_base-opening,14),(-half_base+opening,half_base-opening,76),
                  (half_base+opening,2.074,9)]:
        def shell(u,v):
            y = mix(a,b,u)
            k = round(v*56)
            z = mix(rails(y)[3],radius,k/9) if k<9 else section(y,radius,k-9)
            return y,z
        if a<0<b:
            def middle(t):
                z = shell(.39,t)[1]
                v = (z-.225)/(belt(-.278)-.225)
                return -.231-.047*v+.017*sin(pi*v)
            def leading(t):
                z = shell(.939,t)[1]
                v = (z-.225)/(belt(.915)-.225)
                return .912+.027*sin(pi*v)
            split_skin(s,56,shell,[middle,leading],[31,44,6])
        else:
            split_skin(s,56,shell,[],[n])
    for ax in (-half_base,half_base):
        def overarch(u,v):
            y = ax-opening*mix(cos(u*pi),1-2*u,min(1,v*1.6))
            return y,section(y,radius+opening*sin(u*pi),round(v*47))
        if ax<0:
            split_skin(s,47,overarch,[lambda t:-1.516+.119*(1-t)**1.9],[28,28])
        else:
            split_skin(s,47,overarch,[],[54])
        def lip(u,v):
            r = .441+.029*v
            return side(ax-r*cos(pi*u),radius+r*sin(pi*u),s,.005*sin(pi*v)+.002)
        grid(T,54,5,lip,s<0)
        grid(B,54,1,lambda u,v:(mix(lip(u,0)[0],s*.62,v),*lip(u,0)[1:]),s>0)
        def liner(u,v):
            _,y,z = lip(u,0)
            return s*.62,y,mix(pan_height(y),z,v)
        grid(B,54,1,liner,s<0)
        for t in (-1,1):
            def foot(u,v):
                y = ax+t*(.441+.029*u)
                return side(y,mix(rails(y)[3],radius,v),s,.005*sin(pi*u)+.002)
            grid(T,5,10,foot,s*t<0)
            def liner_end(u,v):
                x,y,z = foot(0,v)
                return mix(x,s*.62,u),y,mix(z,mix(pan_height(y),radius,v),u)
            grid(B,3,9,liner_end,s*t>0)
    grid(T,44,5,lambda u,v:side(2.045*u-1.0225,mix(rails(2.045*u-1.0225)[3],.27,v),s,.002),s<0)
# Continuous dark belly pan with a rolled edge under each sill.
def underfloor(u,v):
    y = mix(-2.19,2.074,v)
    x = 2*u-1
    k = min(1,max(0,(abs(abs(y)-half_base)-.441)/.179))
    width = .62+.204*k*k*(3-2*k)
    return x*width,y,pan_height(y)+.007*x**6*k


grid(B,20,88,underfloor,True)
for s in (-1,1):
    for a,b,n in [(-2.19,-half_base-opening,14),(-half_base+opening,half_base-opening,76),
                  (half_base+opening,2.074,9)]:
        def sill(u,v):
            y = mix(a,b,u)
            x,_,z = underfloor((s+1)/2,(y+2.19)/4.264)
            return Vector((x,y,z)).lerp(Vector(side(y,rails(y)[3],s)),v)
        grid(B,n,2,sill,s<0)



def ends(v):
    # The D-pillar runs below a cantilevered roof. The top of the A-pillar
    # rolls back before meeting the header instead of ending in a sharp miter.
    return -2.19+.45*v+.034*v**6, .98-.646*v-.135*v**7


def cabin(u,v,s,off=0):
    y = mix(*ends(v),u)
    h,w = rails(y)[:2]
    band = sin(pi*u)
    x = mix(w,.715+.025*band,v)+.019*sin(pi*v)+.048*(v-v**8)
    z = mix(h,1.665+.047*band+.031*u,v)+.025*v*(1-v**8)
    return s*(x+off),y,z


def roof(x,t):
    # The edges curve in plan as well as in elevation. A single section
    # drives both headers, the opening for the roof glass and the spoiler.
    w,y,z = cabin(t,1,1)
    k = 1-x*x
    return w*x,y+k*mix(-.105,.096,t),z+.033*k+.023*(1-x**8)


def crown(y,x):
    # Raised hood centre between two recessed channels, tapering at the nose.
    k = (y-.98)/1.094
    return (.062+.03*k)*(1-x*x)+(.022*bell((abs(x)-.808)/.108)
           -.008*bell((abs(x)-.675)/.085))*sin(pi*(.17+.75*k))


def screen(x,v,s):
    t = int(s>0)
    w,y,z = cabin(t,v,1)
    bow = mix(.185,.105,v) if s<0 else mix(.13,.096,v)
    bulge = (1-x*x)*(bow+.025*sin(v*pi))
    bottom = crown(.98,x) if t else .035*(1-x*x)
    return x*w,y+s*bulge,z+mix(bottom,roof(x,t)[2]-cabin(t,1,1)[2],v)


def hood(x,t):
    y = mix(.98,2.074,t)
    h,w = rails(y)[:2]
    return x*w,y+.13*(1-x*x)*(1-t),h+crown(y,x)


# Flush panoramic glazing. All adjoining runs share their perimeter vertices.
for left,right,n in [(-1,-.834,9),(-.834,.834,48),(.834,1,9)]:
    for a,b,steps in [(0,.106,6),(.106,.478,17),(.478,.489,2),(.489,.915,19),(.915,1,6)]:
        mat = V if n==48 and steps>10 else K
        grid(mat,n,steps,lambda u,v:roof(mix(left,right,u),mix(a,b,v)))
grid(B,34,26,lambda u,v:Vector(roof(2*u-1,v))-Vector((0,0,.033)),True)
grid(P,80,40,lambda u,v:hood(2*u-1,v))
for s in (-1,1):
    def bonnet_vent(u,v):
        x = .761+.053*v
        t = .153+.216*u-.027*v
        return Vector(hood(s*x,t))+Vector((0,.0,.0015))
    grid(T,12,4,bonnet_vent,s>0)
    for k in range(3):
        sweep(K,[bonnet_vent(t,.18+.309*k) for t in samples(.05,.96,12)],.0018)
    sweep(T,[Vector(screen(x+s*.398,.083+.051*x,1))+Vector((0,.004,.002))
             for x in samples(-.391,.391,21)],.006)
    sweep(B,[roof(s*.904,t) for t in samples(0,1,44)],.002)
box(T,(0,.273,1.514),(.247,.041,.067),.019)
box(T,(0,.308,1.578),(.028,.039,.127),.01,.31)
for s in (-1,1):
    def wall(y,v,off=0):
        a,b = ends(v)
        return cabin((y-a)/(b-a),v,s,off)

    def partition(i,t):
        v = .029+.823*t
        a,b = ends(v)
        heel = max(0,1-t*6)**2
        head = max(0,6*t-5)**2
        return [a,a+.066+.026*heel+.053*head,
                -1.544+.345*t,-1.493+.35*t,
                -.345-.099*t,-.216-.104*t,
                b-.072-.036*heel-.062*head,b][i]

    # Recess each window independently between the structural pillars.
    for i in range(7):
        def pane(u,v):
            y = mix(partition(i,v),partition(i+1,v),u)
            return wall(y,.029+.823*v,-.004*(i%2))

        n = [6,15,4,36,6,36,6][i]
        grid(G if i%2 else K,n,24,pane,s<0)
        if i in (1,3):
            grid(Q,n,24,lambda u,v:Vector(pane(u,v))-Vector((s*.012,0,0)),s<0)
        if i%2:
            for j in (0,1):
                sweep(K,[pane(j,v) for v in samples(0,1,24)],.004,8)
                sweep(K,[pane(u,j) for u in samples(0,1,n)],.004,8)
        else:
            grid(B,n,24,lambda u,v:Vector(pane(u,v))-Vector((s*.026,0,0)),s>0)
            if i in (2,4):
                sweep(B,[pane(.5,v) for v in samples(0,1,24)],.002)
    for a,b,n in [(0,.029,3),(.852,1,12)]:
        grid(K,76,n,lambda u,v:cabin(u,mix(a,b,v),s),s<0)
    sweep(B,[cabin(u,.008,s,.001) for u in samples(0,1,70)],.003)
    sweep(B,[cabin(u,.908,s,.001) for u in samples(0,1,70)],.002)
    for i in (0,1):
        sweep(K,[cabin(i,v,s) for v in samples(0,1,36)],.003)
    # Curved frit borders and privacy backing inside the heated backlight.
    def span(t):
        return (.915 if s>0 else .946)-.046*max(0,1-7*t)**2-.059*max(0,7*t-6)**2
    for a,b,n in [(0,.071,4),(.071,.929,26),(.929,1,5)]:
        for i in range(3):
            def windshield(u,v):
                t = mix(a,b,v)
                w = span(t)
                x = mix([-1,-w,w][i],[-w,w,1][i],u)
                return screen(x,t,s)
            glass = i==1 and n==26
            grid(G if glass else K,56 if i==1 else 8,n,windshield,s>0)
            if glass and s<0:
                grid(Q,56,n,lambda u,v:Vector(windshield(u,v))+Vector((0,.012,0)))
            if glass:
                for j in (0,1):
                    sweep(K,[windshield(j,v) for v in samples(0,1,n)],.0024)
    # The side vent lies on the same clamshell seam as the headlamp tip.
    def blade(u,v):
        y = .969+.015*v+u*(.158+.13*v)
        return side(y,belt(y)-.193+.099*v,s,.004)
    grid(K,16,6,blade,s<0)
    sweep(M,[blade(u,.59) for u in samples(.08,.98,14)],.0024)
    sweep(B,[side(y,belt(y)-.091,s,.0014) for y in samples(.916,2.074,74)],.0018)
    sweep(B,[side(y,belt(y)-.09,s,.001) for y in samples(-2.187,.916,108)],.0011)

    sweep(B,[side(y,.349-.024*y,s,.001) for y in samples(-1.023,1.022,63)],.0016)
    if s>0:
        def fuel(u,v):
            dy,dz = oval(u,.58)
            return side(-1.79+(.14+.003*v)*dy,1.109+(.097+.003*v)*dz,s,.0017)
        grid(B,48,1,fuel,s>0)
    for y in (-1.196,-.07):
        def handle(u,v):
            a,b = oval(u,.49)
            t = y+(.091+.004*v)*a
            return side(t,belt(t)-.15+(.014+.004*v)*b,s,.0024-.0008*v)
        grid(B,32,1,handle,s>0)
        grid(P,32,1,lambda u,v:Vector(handle(u,0)).lerp(
             Vector(side(y,belt(y)-.15,s,.0036)),v),s<0)

    # Sculpted mirror cap, glass and a continuous lower housing.
    sweep(K,[(s*.86,.681,1.233),(s*.925,.646,1.26),(s*.977,.596,1.266)],.029,12)
    def mirror(u,v):
        a,b = oval(u,.62)
        # depth, scale, height of the centre
        d,k,z = [(.0,.01,1.325),(.005,.88,1.325),(.014,.956,1.327),
                 (.025,1,1.328),(.056,1,1.327),(.109,.932,1.326),
                 (.143,.78,1.32),(.161,.42,1.313),(.167,.001,1.312)][round(8*v)]
        return s*(.9995+.103*k*a+.009*b*k),.52+d-.018*a*k,z+.085*k*b
    for i,mat in enumerate([C,K,K,K,T,K,K,K]):
        grid(mat,48,1,lambda u,v:mirror(u,(v+i)/8),s>0)
    def signal(u):
        t = .897+.036*u
        return Vector(mirror(t,4/8)).lerp(Vector(mirror(t,5/8)),u)
    sweep(L,[signal(u) for u in samples(0,1,18)],.0026)

    # Door cards, contoured seat cushions, adjustable headrests.
    box(B,(.797*s,-.39,.832),(.11,2.77,.6),.05)
    for y in (-1.139,-.086):
        x = s*.423
        rear = y<-.6
        top = 1.174 if rear else 1.224
        box(H,(x,y+.193,.626),(.562,.534,.162),.06)
        def seat(u,v):
            a,b = oval(u,.74)
            w,d,t = [(.24,.091,.0),(.261,.101,.18),(.242,.092,.54),
                     (.244,.093,.82),(.213,.092,.956),(.17,.077,.991),(.0,0,1)][round(v*6)]
            z = mix(.668,top,t)
            return x+w*a,y-.107*t+d*b+.23*w*a*a,z
        grid(H,28,6,seat)
        for t in (-1,1):
            box(T,(x+.064*t,y-.105,top+.011),(.014,.014,.078))
        def rest(u,v):
            a,b = oval(u,.68)
            w,d,h = [(0,0,.0),(.104,.063,.001),(.13,.078,.099),
                     (.137,.08,.28),(.128,.073,.81),(.112,.064,.938),
                     (.084,.055,.986),(0,0,1)][round(v*7)]
            z = top+(.005 if rear else .026)+(.149 if rear else .184)*h
            return x+w*a,y-.101+d*b-.024*h,z
        grid(H,24,7,rest)

# Centre section and luggage cover close the sightline below the backlight.
box(H,(0,-1.206,.944),(.437,.184,.441),.058,-.15)
box(H,(0,-1.249,1.202),(.235,.146,.132),.058)
box(B,(0,-1.67,1.211),(1.72,.749,.061),.018)
box(T,(0,.694,1.004),(1.621,.461,.221),.067)
box(T,(0,.446,1.092),(.464,.061,.274),.022)
box(B,(0,-.26,.526),(1.62,3.586,.136))
box(T,(0,.114,.73),(.258,.891,.33),.062)
box(T,(0,-1.62,1.077),(1.608,.721,.119))
sweep(B,[(-.406+.18*cos(i*pi/20),.342-.045*sin(i*pi/20),1.05+.173*sin(i*pi/20))
         for i in range(41)],.018,10)
box(T,(-.406,.342,1.05),(.316,.068,.084),.033)
# Continuation of the roof above the rear header. The tapered end caps
# return to the glass rather than leaving a thin sheet in silhouette.
def wing(u,v):
    x = 2*u-1
    p = Vector(roof(x,0))
    p.y -= (.428-.075*(1-x*x)-.024*x**10)*v
    p.z -= .028*v+.019*v**3
    p.x += .033*x*v
    return p


def lower_wing(u,v):
    p = wing(u,v)
    p.z -= .078-.051*v**2
    p.y += .092*(1-v)**3
    p.x -= .013*(2*u-1)*v**2
    return p


grid(K,52,15,wing,True)
grid(T,52,15,lower_wing)
for i in [0,1]:
    grid(K,52,3,lambda u,v:wing(u,i).lerp(lower_wing(u,i),v),i==1)
    grid(K,15,3,lambda u,v:wing(i,u).lerp(lower_wing(i,u),v),i==0)
sweep(R,[Vector(wing(u,1))-Vector((0,.002,.018)) for u in samples(.256,.744,28)],.006)
for s in (-1,1):
    def fin(u,v):
        # The twin aerial fairings have a low, rising leading edge.
        a,b = oval(u,.77)
        length,width,cy,z = [(.122,.032,-1.477,1.738),(.117,.032,-1.479,1.765),
                             (.082,.03,-1.512,1.796),(.061,.026,-1.535,1.814),
                             (.05,.021,-1.542,1.82),(.004,.003,-1.543,1.821)][round(5*v)]
        return .094*s+width*a,cy+length*b,z
    grid(K,24,5,fin)
    grid(K,24,1,lambda u,v:Vector(fin(u,1)).lerp(Vector((s*.094,-1.543,1.821)),v))


# Fascia coordinate q follows the face, wraps the quarter-round corner and
# continues along the wing. Offsets follow the surface normal round the bend.
for end in (-1,1):
    E = 2.074 if end>0 else 2.19
    y = end*E
    h = belt(y)
    floor = rails(y)[3]

    def ease(t):
        t = min(1,max(0,t))
        return t*t*(3-2*t)

    @lru_cache(maxsize=16384)
    def edge(z):
        x = flank(y,z)
        return x,(x-flank(y-end*.003,z))/.003

    openings = [(.865,1.016,.479,.548),(.589,.706,.523,.624),
                (.325,.462,.706,.56)]

    def reveal(q,z):
        # Press the three grilles into the painted part and form the deep
        # upright ducts on each side of the lower air dam.
        depth = 0.
        for bottom,top,lo,hi in openings:
            t = (z-bottom)/(top-bottom)
            x = mix(lo,hi,t)
            depth += .038*ease((x-q+.012)/.035)*ease((t+.055)/.24)*ease((1.07-t)/.26)
        k = (.873-q)/.141
        l = (.574-z)/.155
        side_duct = .069*ease((1.055-k**4-l**4)/.87)
        return depth+side_duct

    def nose(q,z,o=0,pressed=False):
        s = 1 if q>=0 else -1
        q = abs(q)
        if q>=1.15:
            return side(end*(E-(q-1.15)),z,s,o)
        width_at_z,slope = edge(z)
        k = min(1,q/.639)
        a = max(0,(q-.639)/.511)*pi/2
        if end>0:
            depth = .00885+spline(z,[(.20,.145),(.266,.246),(.309,.337),(.328,.34),
                              (.411,.334),(.49,.329),(.571,.326),(.692,.326),
                              (.735,.325),(.813,.317),(.863,.308),(.93,.303),
                              (.999,.302),(1.029,.302),(1.053,.297),(h,.282)])[0]
            if pressed:
                depth -= reveal(q,z)
            depth += .015*bell((q-.913)/.132)*bell((z-.625)/.165)
        else:
            depth = spline(z,[(.20,.08),(.313,.225),(.39,.293),(.492,.335),
                              (.543,.339),(.617,.337),(.695,.329),(.866,.333),
                              (1.016,.3465),(1.044,.3465),(1.065,.327),
                              (1.145,.309),(1.231,.302),(1.276,.292),(h,.252)])[0]
            # Rounded tailgate corners, sculpted recess and turned under skirt.
            recess = ease((.866-z)/.048)*ease((z-.572)/.066)
            depth -= .044*recess*ease((.518-q+.635*(.793-z))/.061)
            depth -= .019*ease((.57-z)/.024)*ease((.822-q)/.136)
            depth -= .028*ease((.63-z)/.242)*ease((q-.68)/.31)
            width_at_z -= .029*sin(a)**2*cos(a)**2*ease((.596-z)/.214)
        # Match the longitudinal tangent at the quarter and the slope of
        # the central bow. Both ends are tangent to the adjacent fender.
        drop = .065 if end>0 else .052
        reach = depth-.0095-drop*k*k
        x = .639*k+(width_at_z-.639+o)*sin(a)+slope*reach*cos(a)*sin(a)**3
        run = (reach+o)*cos(a)-2*drop*(width_at_z-.639)*sin(a)*cos(a)**2/.639
        return s*x,end*(E+run),z

    def trace(mat,path,r,o):
        pts = []
        for (x,z),(b,t) in zip(path,path[1:]):
            pts.extend(nose(mix(x,b,u),mix(z,t,u),o)
                       for u in samples(0,1,max(2,int(37*max(abs(x-b),abs(z-t)))) )[:-1])
        sweep(mat,pts+[nose(*path[-1],o)],r)

    def seam(path,width=.004):
        # Flatten the seam against the skin. A cylindrical cord would cast
        # a broken shadow on sparse vertices when the contact pass runs.
        for (x,z),(q,t) in zip(path,path[1:]):
            scale = width/sqrt((q-x)**2+(t-z)**2)
            def line(u,v):
                return nose(mix(x,q,u)-(t-z)*(v-.5)*scale,
                            mix(z,t,u)+(q-x)*(v-.5)*scale,.0015)
            grid(B,max(2,int(76*max(abs(q-x),abs(t-z)))),1,line,end>0)

    def fascia(u,v):
        q = 2.3*u-1.15
        return nose(q,mix(floor,h,v),pressed=True)

    grid(P,144,102 if end>0 else 88,fascia,end>0)
    # The upper return bridges the hood or tailgate to the fascia.
    def cap(u,v):
        q = (u*2-1)*1.15
        x = nose(q,h)[0]/flank(y,h)
        p = Vector(nose(q,h))
        a = Vector(hood(x,1) if end>0 else screen(x,0,-1))
        r = a.lerp(p,v)
        if end<0:
            r.z += v*(1-v)*.016*(1-x*x)
        if end>0:
            # Match the longitudinal slope at the hood leading edge.
            r.z += v*(1-v)*(a.z-p.z-.27*(p.y-a.y))
        return r

    grid(P,144,10,cap,end<0)
    if end<0:
        for sign in (-1,1):
            sweep(B,[cap(.5+sign*.858/2.3,t) for t in samples(0,1,16)],.003)

    def underside(u,v):
        x,r,z = nose(2.3*u-1.15,floor)
        return x,mix(r,y,v),z
    grid(B,66,2,underside,end<0)
    def chin(u,v):
        q = 2.3*u-1.15
        height = .062 if end>0 else .032+.19*ease((.971-abs(q))/.285)
        return nose(q,floor+height*v,.003)
    grid(T,112,12,chin,end>0)
    for s in (-1,1):
        def corner(u,v):
            yy = E-(E-half_base-.465)*u
            return side(end*yy,rails(end*yy)[3]+(.062 if end>0 else .032)*v,s,.006)
        grid(T,14,5,corner,s*end>0)
    if end>0:
        # Follow the shallow bow of the hood. The main grille carries four
        # staggered rows of slim satin links above two darker diamond meshes.
        for index,(bottom,top,lo,hi) in enumerate(openings):
            def grille(u,v,o):
                ends = .024*max(0,1-v*5)**2+.013*max(0,v*6-5)**2
                q = (2*u-1)*(mix(lo,hi,v)-ends)
                z = mix(bottom,top,v)+.012*(2*u-1)**2
                # Keep the mesh behind the brow and toe even at the last row.
                o = min(o,.007+.42*reveal(abs(q),z))
                return nose(q,z,o,True)
            grid(B,60,14,lambda u,v:grille(u,v,.005),True)
            for j in (0,1):
                sweep(K,[grille(u,j,.007) for u in samples(0,1,65)],.005)
                sweep(K,[grille(j,v,.007) for v in samples(0,1,16)],.004)

            if index==0:
                for i in range(4):
                    v = .13+.24*i
                    for j in range(-4,5):
                        u = .5+.119*(j-.5*(i%2))
                        a,b = max(.01,u-.053),min(.99,u+.053)
                        if b-a<.025:
                            continue
                        def link(t,k):
                            x = mix(a,b,t)
                            y = v+.068*(k-.5)
                            return grille(x,y,.021)
                        grid(T,7,2,link,True)
                        sweep(M,[link(t,1) for t in samples(0,1,7)],.0026)
                        sweep(T,[link(t,0) for t in samples(0,1,7)],.003)
                        for t in (0,1):
                            sweep(M,[link(t,0),link(t,1)],.002)
            else:
                for i in range(6):
                    for j in range(21):
                        a,b = j/21,(j+1)/21
                        low,high = (i+.32)/6.64,(i+1.32)/6.64
                        for direction in (-1,1):
                            def lattice(u,v):
                                t = u if direction>0 else 1-u
                                return grille(mix(a,b,t),mix(low,high,u)+.022*(2*v-1),.019+.004*sin(pi*v))
                            grid(T,2,2,lattice,direction>0)

        for s in (-1,1):
            def arc(m,path,r,o):
                trace(m,[(s*x,z) for x,z in path],r,o)

            def head(u,v):
                q = mix(.493+.051*v,1.073+.151*v,u)
                z = .898+.115*v+(.048-.04*v)*u*u+.014*u**6
                return nose(s*q,z,.006)
            grid(K,48,8,head,s>0)
            for j in (0,1):
                sweep(T,[head(u,j) for u in samples(0,1,48)],.002)
            for i in range(3):
                x = .547+i*.109
                z = .931+.006*i
                def lens(u,v):
                    a,b = oval(u,.62)
                    k,o = [(.0,.015),(.56,.017),(.75,.014),(.79,.014),
                           (.87,.016),(1,.009)][round(5*v)]
                    return nose(s*(x+.053+.049*k*a),z+.033+.028*k*b,o)
                for j,mat in enumerate((F,F,K,T,K)):
                    grid(mat,24,1,lambda u,v:lens(u,(j+v)/5),s<0)
                arc(M,[(x+.031,z+.047),(x+.057,z+.051),(x+.07,z+.049)],.0018,.017)
                arc(C,[(x+.053,z+.042),(x+.062,z+.042)],.0017,.017)
            arc(L,[(.525,.912),(.687,.919)],.0072,.014)
            arc(L,[(.708,.921),(.876,.937),(.932,.947),(.966,.96),(.984,.99)],.007,.014)
            arc(W,[(1.062,.992),(1.171,1.02)],.003,.012)
            arc(B,[(.542,1.019),(.883,1.025),(1.232,1.046)],.002,.003)

            def scooped(u,v):
                k = max(0,1-3*v)**2
                q = mix(.762+.037*k,.992-.044*k,u)
                z = .466+.191*v+.042*(1-u)**3-.014*u*(1-v)
                return nose(s*q,z,.004,True)
            grid(K,18,16,scooped,s>0)
            for j in range(5):
                sweep(T,[scooped(u,.179+.152*j) for u in samples(0,1,14)],.0033)
            def brow(u,v):
                q = mix(.583+.042*v,.991-.02*v**5,u)
                z = .647+.062*v+.008*u
                return nose(s*q,z,.005,True)
            grid(T,30,6,brow,s>0)
            def vane(u,v):
                q = mix(.638+.043*v,.964,u)
                return nose(s*q,.519+.031*v+.007*u,.009)
            grid(K,20,3,vane,s>0)
            sweep(M,[vane(u,.88) for u in samples(0,1,20)],.0028)
            arc(K,[(.741,.365),(.968,.384),(1.088,.402)],.008,.003)
            arc(T,[(.002,.304),(.509,.304),(.597,.29),(.979,.31)],.006,.003)
            arc(B,[(0,1.017),(.55,1.027)],.002,.002)
    else:
        # A continuous smoked finisher, rolled round the tail corners.
        def lamp_strip(u,v):
            q = (2*u-1)*(.974+.163*v)
            z = 1.143+.098*v+.008*(min(abs(q),.95)/.95)**2
            return nose(q,z,.003)
        grid(K,96,7,lamp_strip)
        for j in (0,1):
            sweep(B,[lamp_strip(u,j) for u in samples(0,1,86)],.0023)
        box(K,(0,-2.465,.739),(.535,.032,.127),.01)
        glyphs = [[(.5,1),(.5,0)],[(.5,0),(.5,1)],[(.5,1),(.5,0)],
                  [(0,0),(.425,1),(.575,1),(1,0)],[(0,0),(0,1),(1,0),(1,1)]]
        for k,g in enumerate(glyphs):
            left = -.199+k*.085
            sweep(C,[(left+.058*x,-2.482,.7+.068*z) for x,z in g],.004)
            if k in (0,2):
                sweep(C,[(left,-2.482,.768),(left+.058,-2.482,.768)],.004)
        sweep(C,[(.071,-2.482,.724),(.102,-2.482,.724)],.004)
        for s in (-1,1):
            def arc(m,path,r,o):
                points = [(s*x,z) for x,z in path]
                if m==B and r<.003:
                    seam(points,2*r)
                else:
                    trace(m,points,r,o)
            def optic(u,v):
                q = mix(.526,1.148+.144*v,u)
                z = 1.152+.081*v+.012*u*u+.021*u**5
                return nose(s*q,z,.005)
            grid(D,42,8,optic,s<0)
            # Low-profile guides follow the lens instead of standing proud
            # around the corner when seen from directly behind.
            def guide(u,v):
                q = .536+.414*u
                return nose(s*q,1.16+.014*v+.008*u**2,.007)
            grid(R,24,2,guide,s<0)
            grid(R,2,4,lambda u,v:nose(s*(.536+.015*u),1.174+.047*v,.007),s<0)
            for i in range(3):
                def repeater(u,v):
                    q = .957+.069*i+.028*u+.056*v
                    return nose(s*q,1.173+.005*i+.046*v,.007)
                grid(R,3,5,repeater,s<0)

            # The liftgate ends at the upper edge of the license pocket.
            arc(B,[(.858,h),(.857,1.246),(.857,1.139),(.847,1.064),
                   (.843,.966),(.837,.931),(.815,.906),(.739,.863),
                   (.69,.851),(.453,.851),(.391,.858),(0,.858)],.0023,.0018)
            arc(B,[(.841,.94),(.89,.884),(.964,.849),(1.064,.821),(1.365,.734),(1.503,.704)],.002,.002)
            arc(B,[(.584,.638),(.47,.816),(.444,.841),(.404,.856)],.0025,.0018)
            arc(B,[(.591,.63),(.876,.624),(1.284,.562),(1.4,.554)],.0018,.0016)
            def reflector(u,v):
                q = mix(.584+.014*v,.914-.024*(1-v),u)
                return nose(s*q,.622+.024*v-.007*u,.005)
            grid(D,24,3,reflector,s<0)
            arc(R,[(.674,.632),(.863,.628)],.003,.009)
            # Deep double exhaust outlets, with a folded satin steel lip.
            for x in (.47,.64):
                def tailpipe(u,v):
                    a,b = oval(u,.49)
                    k,offset = [(.002,.006),(.85,.008),(.87,.026),(.9,.034),
                                (.96,.037),(1,.034),(1.02,.022),(1.02,.004)][round(7*v)]
                    q = x+k*(.075*a-.016*b)
                    return nose(s*q,.411+.051*k*b,offset)
                for j,mat in enumerate((B,B,T,M,M,M,T)):
                    grid(mat,32,1,lambda u,v:tailpipe(u,(j+v)/7),s>0)
            arc(K,[(0,.549),(.617,.549),(.684,.542),(.733,.505),(.828,.405),
                   (.907,.35)],.008,.009)
            for x in (.154,.307):
                arc(T,[(x,.341),(x,.466)],.008,.011)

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

        # Section in actual metres. Tyre OD 810 mm, rim bead seat 23 inches.
        tire = [(.108,.286),(.124,.294),(.132,.299),(.134,.308),
                (.14,.32),(.144,.339),(.143,.354),(.14,.366),(.133,.38),
                (.127,.389),(.115,.397),(.097,.402)]
        tread = []
        for x in [.073,.024,-.024,-.073]:
            tread.extend([(x+.006,radius),(x+.004,.398),(x-.004,.398),(x-.006,radius)])
        revolve(U,tire+tread+[(-x,r) for x,r in reversed(tire)],88)
        for r,x in [(.316,.139),(.353,.1435)]:
            revolve(U,[(x-.001,r-.002),(x+.001,r),(x-.001,r+.002)],88)
        for i in range(52):
            def groove(u,v):
                x,r = [(.141,.367),(.134,.381),(.128,.39),(.116,.398),(.096,.403)][round(u*4)]
                return polar(x,r,2*pi*i/52+.034*u+.013*v)
            grid(B,4,1,groove,s>0)

        # Outer bead and recessed barrel, with a narrow turned face.
        revolve(K,[(-.126,.294),(-.126,.27),(.106,.27),(.126,.278),(.136,.293),
                   (.135,.302),(.129,.308),(.119,.306)],88)
        revolve(M,[(.136,.294),(.138,.297),(.137,.301),(.134,.302)],88)
        revolve(A,[(.062,.02),(.062,.203),(.055,.209),(.044,.209),(.044,.02)])
        revolve(T,[(.068,.011),(.068,.102),(.062,.121),(.059,.121)])
        for k in range(28):
            for r in (.153,.183):
                a = 2*pi*k/28+2*r
                grid(B,6,1,lambda u,v:polar(.0627,r+.003*v*cos(u*2*pi),
                                             a+.017*v*sin(u*2*pi)),s>0)
        revolve(K,[(.126,0),(.126,.055),(.12,.071),(.084,.08),(.058,.083)])
        revolve(M,[(.126,.029),(.129,.032),(.129,.035),(.126,.037)])
        revolve(T,[(.13,0),(.13,.027),(.127,.03)])
        for k in range(5):
            angle = 2*pi*k/5
            lug = angle+pi/5
            for x,r,mat in [(.126,.014,B),(.128,.009,M)]:
                def bolt(u,v):
                    cx,cy,cz = polar(x,.056,lug)
                    return cx,cy+r*v*cos(2*pi*u),cz+r*v*sin(2*pi*u)
                grid(mat,8,1,bolt,s>0)

            # A broad forked root twists into two narrower concave blades.
            # Satin machining is confined to the leading bevel of each arm.
            for sign in (-1,1):
                def spoke(u,v):
                    depth,w = [(0,-1),(.78,-1),(.94,-.96),(1,-.72),
                               (.99,.15),(.93,.91),(.84,1),(0,1),(0,-1)][round(u*8)]
                    r = .062+.225*v
                    center = angle+sign*(.177+.142*(1-exp(-5*v))-.029*v)
                    width = .014+.007*sin(pi*v)+.026*v**4
                    x = .117+.028*sin(pi*v*.79)-.041*(1-depth)+.004*w*sign
                    return polar(x,r,center+w*width/r)
                grid(K,8,10,spoke,s>0)
                def facet(u,v):
                    a = 2.26+u*(.65-.22*v)
                    p = Vector(spoke(2/8,v)).lerp(Vector(spoke(3/8,v)),a-2)
                    p.x += s*.001
                    return p
                grid(M,1,10,facet,s>0)
        owner = bpy.data.objects.new("Caliper"+name[-2:], None)
        owner.location = (s*.851,axle*half_base,radius)
        bpy.context.collection.objects.link(owner)
        box(D,(s*.075,.164,.015),(.042,.073,.193),.02)
        box(C,(s*.097,.16,.015),(.003,.006,.078),.001)


for (parent,mat),(verts,faces) in groups.items():
    mesh = bpy.data.meshes.new(mat)
    mesh.from_pydata(verts,[],faces)
    # Weld the shared rails and collapse the poles of radial fans.
    bm = bmesh.new()
    bm.from_mesh(mesh)
    bmesh.ops.remove_doubles(bm, verts=bm.verts[:], dist=.000001)
    bm.to_mesh(mesh)
    bm.free()
    mesh.materials.append(materials[mat])
    mesh.update()
    mesh.polygons.foreach_set('use_smooth',[True]*len(faces))
    obj = bpy.data.objects.new(mat,mesh)
    obj.parent = parent
    bpy.context.collection.objects.link(obj)

sys.path.insert(0, str(Path(__file__).resolve().parent))
from vehicle_finish import bake_vehicle
bake_vehicle()
dest = Path("builds/models-0.17/Titan.blend").resolve()
dest.parent.mkdir(parents=True,exist_ok=True)
bpy.ops.wm.save_as_mainfile(filepath=str(dest))
bpy.ops.export_scene.gltf(export_vertex_color='ACTIVE',filepath=os.path.abspath('assets/Titan.glb'), export_format='GLB')
