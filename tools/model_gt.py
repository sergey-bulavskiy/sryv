"""Iskra GT. Blender 4.5: blender -b -P tools/model_gt.py."""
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

P=mat('Paint','940d21',.48,.21)
G=mat('Glass','152431',.31,.095,0,.69)
B=mat('Piano black','101317',.32,.19)
C=mat('Carbon','23262b',.33,.36)
K=mat('Cavity','060709',0,.75)
R=mat('BrakeLight','ff1021',.18,.21,2.4)
Q=mat('Projector','18232a',.32,.139)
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

from bisect import bisect_right
from functools import lru_cache


@lru_cache(None)
def rail_curvature(knots):
    # Solve once for the second derivatives of all station curves. Unlike
    # per-segment tangent limiting this keeps highlight motion C2 at knots.
    import numpy as np
    y,*columns=zip(*knots)
    h=np.diff(y)
    n=len(y)
    system=np.eye(n)
    rhs=np.zeros((n,len(columns)))
    for i in range(1,n-1):
        a,b=h[i-1:i+1]
        system[i,i-1:i+2]=a,2*(a+b),b
        for j,q in enumerate(columns):
            rhs[i,j]=6*((q[i+1]-q[i])/b-(q[i]-q[i-1])/a)
    return y,np.linalg.solve(system,rhs).tolist()


def profile(knots,y):
    sites,curv=rail_curvature(knots)
    i=max(0,min(len(sites)-2,bisect_right(sites,y)-1))
    a,b=knots[i:i+2]
    h=b[0]-a[0]
    t=(y-a[0])/h
    u=1-t
    return [u*x+t*z+h*h/6*((u**3-u)*m+(t**3-t)*n)
            for x,z,m,n in zip(a[1:],b[1:],curv[i],curv[i+1])]


from math import exp

def ease(a):
    t=min(1,max(0,a))
    return t*t*(3-2*t)

# Each station spans the whole half-body. The rails run from the centre
# line via the roof edge and glass sill to the fender peak and outer roll.
# Y, centre Z, roof X/Z, sill X/Z, shoulder X/Z, outer X
stations=(
    (-2.195,.824,.456,.831,.674,.841,.784,.842,.878),
    (-2.144,.845,.465,.852,.68,.863,.792,.866,.903),
    (-1.995,.86,.475,.871,.696,.889,.797,.899,.947),
    (-1.7,.896,.499,.921,.723,.946,.801,.958,.976),
    (-1.345,.960,.539,1.005,.741,.982,.815,.989,.985),
    (-1.006,1.062,.571,1.055,.759,.974,.829,.978,.966),
    (-.693,1.146,.594,1.095,.774,.932,.839,.938,.923),
    (-.38,1.193,.605,1.137,.786,.870,.842,.878,.893),
    (-.107,1.206,.612,1.148,.792,.831,.84,.838,.887),
    (.136,1.19,.617,1.126,.795,.803,.84,.811,.895),
    (.353,1.129,.636,1.067,.794,.789,.841,.798,.912),
    (.675,.977,.671,.934,.79,.78,.84,.794,.944),
    (.938,.856,.701,.821,.78,.785,.835,.811,.966),
    (1.107,.797,.69,.79,.766,.802,.829,.838,.976),
    (1.325,.744,.612,.779,.736,.831,.809,.855,.981),
    (1.614,.671,.563,.719,.711,.796,.788,.832,.966),
    (1.921,.591,.517,.63,.684,.703,.77,.744,.939),
    (2.151,.52,.486,.54,.66,.599,.753,.634,.91),
    (2.29,.47,.461,.483,.646,.516,.744,.557,.883),
    (2.376,.43,.455,.442,.635,.467,.737,.492,.86),
    (2.409,.389,.451,.397,.626,.421,.73,.441,.845))
rear,front=stations[0][0],stations[-1][0]

def side(s,p,dx=0):
    return s*(p[0]+dx),p[1],p[2]

# Front glass outline in unwrapped wing coordinates. Each row gives
# distance up the headlamp and the two edges across the fender.
lamp_edges=((0,.563,.696),(.061,.565,.742),(.179,.612,.785),
            (.355,.691,.813),(.566,.755,.835),(.789,.774,.843),(1,.781,.839))
def lamp_profile(v):
    a,b=profile(lamp_edges,max(0,min(1,v)))
    corner=.013*(1-ease(v/.033))+.004*ease((v-.99)/.01)
    return a+corner,b-corner


def lamp_cut(x,y):
    if y<1.447 or y>2.376:return 0
    v=(2.334-y)/.849
    lo,hi=lamp_profile(v)
    return .015*ease((x-lo+.022)/.037)*ease((hi-x+.022)/.037)*ease((v+.028)/.052)*ease((1.026-v)/.05)


@lru_cache(None)
def section(y,cut=True):
    c,x,h,b,l,u,g,w=profile(stations,y)
    # The windshield edge sweeps back towards the door, the nose wraps
    # around in plan. Use the same coordinates on both adjoining patches.
    rake=.129*ease((y-.03)/1.07)*(1-ease((y-1.10)/.82))
    wrap=-.251*max(0,(y-1.582)/.827)**2.1+.213*max(0,(-y-1.721)/.474)**1.39
    def roof(f):
        hood=ease((y-1.04)/.44)*ease((2.26-y)/.31)
        scallop=.037*hood*exp(-((f-.629)/.197)**2)*(1-f**12)
        scallop+=.032*ease((-y-.65)/.59)*ease((y+1.94)/.43)*(1-f**4)
        return x*f,y-rake*f*f+wrap*(x*f/w)**3,c+(h-c)*(.81*f*f+.19*f**4)-scallop
    # Blend the hood and both inner wing patches into a single arc,
    # matching the hood tangent at x and flattening at the crest.
    def wing(xx,z):
        f=(xx-x)/(u-x)
        arc=h+(g-h)*ease(f)+(u-x)*2.38*(h-c)/x*f*(1-f)**2
        return z+(arc-z)*ease((y-1.07)/.34)-(lamp_cut(xx,y) if cut else 0)
    def pillar(f):
        crown=sin(pi*f)*ease((h-l)/.24)
        xx=x+(b-x)*f+.016*crown
        return xx,y-rake+wrap*(xx/w)**3,wing(xx,h+(l-h)*f+.009*crown)
    def shoulder(f):
        xx=b+(u-b)*f
        return xx,y-rake*(1-f)+wrap*(xx/w)**3,wing(xx,l+(g-l)*(.5-.5*cos(pi*f)))
    def roll(f):
        a=f*pi/2
        xx=u+(w-u)*sin(a)
        drop=.062+.035*ease((y-1.5)/.43)-.029*ease((y-2.193)/.202)
        return xx,y+wrap*(xx/w)**3,g-drop*(1-cos(a))-(lamp_cut(xx,y) if cut else 0)
    return roof,pillar,shoulder,roll


def wing_point(y,x):
    # Evaluate the uncut wing in its own coordinates. Used for the lamp
    # cover, the trim and the bonnet seams, including the outer roll.
    from math import asin
    rails=section(y,False)
    _,a,_,b,_,u,_,w=profile(stations,y)
    if x<a:return rails[0](x/a)
    if x<b:return rails[1]((x-a)/(b-a))
    if x<u:return rails[2]((x-b)/(u-b))
    return rails[3](2*asin(min(1,(x-u)/(w-u)))/pi)

def arch(y):
    d=abs(abs(y)-1.325)
    return .36066+sqrt(max(0,.393**2-d*d)) if d<=.393001 else .36066

def soft_min(a,b,w):
    return min(a,b)-.25*max(0,w-abs(a-b))**2/w


def inlet_distance(y,z):
    # Signed distances to the three sides of the sculpted inlet.
    upper=.875-z-.12*(y+.791)**2
    lower=z-.611+.517*(y+.478)
    forward=-y-.461-.57*(z-.611)
    return soft_min(soft_min(upper,lower,.044),forward,.064)


def flank(y,z):
    x,v,h=outer[y] if y in outer else section(y)[3](1)
    # Along the door skin a tapered shoulder grows out of a single crease.
    door=exp(-((y+.015)/.808)**6)
    crease=.587-.028*y
    depression=.601-.305*(y-.147)
    channel=ease((depression-z)/.16)*ease((z-crease+.064)/.204)
    channel*=ease((y+1.287)/.753)
    # The outer intake lip rolls in towards a deep dark floor.
    inlet=ease((inlet_distance(y,z)+.023)/.061)
    inset=.048*(1-ease((z-.125)/.26))+.009*ease((h-z)/.41)
    inset+=door*(.019+.044*exp(-((z-.29+.053*y)/.171)**2))
    inset+=.062*channel+.099*inlet
    inset-=.008*exp(-((z-crease)/.053)**2)*exp(-((y-.08)/.788)**6)
    inset-=.024*exp(-((z-.164-.064*ease((.8-y)/1.46))/.054)**2)*door
    quarter=ease((-y-1.723)/.344)
    inset*=1-.70*quarter
    inset+=quarter*(.037*ease((.39-z)/.245)-.019*exp(-((z-.483)/.142)**2))
    # The lower quarter and the diffuser roll under the tail together.
    v+=.076*ease((-y-1.735)/.46)*ease((.48-z)/.36)
    return x-inset*ease((h-z)/.068),v,z


def rounded_path(points,divisions=10,loop=False):
    # Quadratic fillets, with the supplied corner weights measuring how
    # far the arc extends down its shorter adjacent edge.
    pts=[Vector((y,z)) for y,z,r in points]
    path=[]
    for j,p in enumerate(pts):
        if not loop and j in [0,len(pts)-1]:
            path.append(p)
            continue
        a,b=pts[j-1]-p,pts[(j+1)%len(pts)]-p
        r=min(points[j][2],.485*min(a.length,b.length))
        path.extend(p+r*((1-u)**2*a.normalized()+u*u*b.normalized())
                    for u in span(0,1,divisions))
    return path


def contour(points,loop=False,step=.009):
    path=rounded_path(points,loop=loop)
    if loop:path.append(path[0])
    result=[path[0]]
    for a,b in zip(path,path[1:]):
        result.extend(a.lerp(b,k) for k in span(0,1,1+int((a-b).length/step))[1:])
    return result[:-1] if loop else result


arcs=[[ax+.393*sin(a) for a in span(-pi/2,pi/2,52)] for ax in (-1.325,1.325)]
runs=[span(rear,-1.718,30),span(-.932,.932,122),span(1.718,front,48)]
ys=sorted(set(round(y,8) for run in arcs+runs for y in run)|
          {-1.53,-1.47,-.99,-.92,-.61,-.58,-.54,-.48,-.78,-.737,-.693,-.52,-.502,.21,.252,.894,.945,1.035,1.07,1.325})
sections={y:section(y) for y in ys}
outer={y:sections[y][3](1) for y in ys}
def paint_patch(s,k,lo,hi,m,count):
    rows=[[side(s,sections[y][k](f)) for f in span(0,1,count)]
          for y in ys if lo<=y<=hi]
    surface(m,rows,(s*.4 if k else 0,0,1))


def pillar_rows(y):
    # All stations share the same 18 intervals. Move the glass vertices
    # to the tapered quarter light without creating seams in the metal.
    rise=min(1,max(0,(-.233-y)/.506))**1.28
    taper=.953*rise
    belt=.951+taper*.028
    lower=.113+taper*.874
    top=.052+taper*.842
    fractions=(span(0,top,5)[:-1]+[top]+span(lower,belt,11)+[1.])
    blend=ease((y+1.336)/.599)*ease((1.265-y)/.32)
    return [sections[y][1](j/18+blend*(t-j/18)) for j,t in enumerate(fractions)]


pillars={y:pillar_rows(y) for y in ys}
for s in (-1,1):
    for lo,hi,m in [(rear,-1.53,P),(-1.53,-1.47,B),(-1.47,-.61,G),(-.61,-.58,B),
                    (-.58,.21,P),(.21,.252,B),(.252,1.035,G),(1.035,1.07,B),(1.07,front,P)]:
        paint_patch(s,0,lo,hi,m,count=28)
    for lo,hi,m in [(rear,-.737,P),(-.737,-.693,B),(-.693,-.52,G),(-.52,-.502,B),
                    (-.502,.894,G),(.894,.945,B),(.945,front,P)]:
        trim=P if m==P else B
        for material,a,b in [(P,0,5),(trim,5,6),(m,6,17),(trim,17,18)]:
            surface(material,[[side(s,p) for p in pillars[y][a:b+1]] for y in ys if lo<=y<=hi],
                    (s*.4,0,1))
    paint_patch(s,2,rear,front,P,count=8)
    paint_patch(s,3,rear,front,P,count=12)
    # The upper and lower portions share arch endpoints, including every
    # station added for the glazing. A rolled return continues the paint
    # into the wheel well without a separate, intersecting trim cylinder.
    surface(P,[[side(s,flank(y,arch(y)+(outer[y][2]-arch(y))*t))
                for t in span(0,1,36)] for y in ys if abs(y)<=1.718],(s,0,0))
    surface(P,[[side(s,flank(y,z)) for z in span(.135,.36066,8)]
               for y in ys if abs(y)<=.932],(s,0,0))
    for axle in (-1.325,1.325):
        arc=[y for y in ys if abs(y-axle)<=.393001]
        edge=[flank(arc[0],z) for z in span(.135,.36066,8)[:-1]]
        edge+=[flank(y,arch(y)) for y in arc]
        edge+=[flank(arc[-1],z) for z in span(.36066,.135,8)[1:]]
        def lip(p,d,r):
            x,y,z=p
            return s*(x-d),y-r*(y-axle)/.393,z-r*max(0,z-.36066)/.393
        surface(P,[[lip(p,d,r) for d,r in [(0,0),(.0008,.003),(.0038,.005),(.009,.0054)]]
                   for p in edge],(s,0,0))
        surface(K,[[lip(p,d,.0054) for d in (.009,.34)] for p in edge],(0,1,0))
        surface(K,[[side(s,(.61,y,z)) for z in (.135,arch(y))] for y in arc],(s,0,0))
    # Painted rocker rising above the black lower blade near the rear arch.
    def rocker(y,t,d):
        z=.123+t*(.054+.068*exp(-((y+.351)/.351)**2))
        return side(s,flank(y,z),d)
    surface(P,[[rocker(y,t,d) for t,d in [(0,.012),(.073,.021),(.25,.023),(.89,.016),(1,-.002)]]
               for y in span(-.931,.931,50)],(s,0,0))
    surface(C,[[rocker(y,t,d) for t,d in [(.28,-.04),(.11,.033),(.035,.036),(-.088,.026),(-.13,-.17)]]
               for y in span(-.931,.931,50)],(s,0,0))


# The nose is an open scoop. All rows finish on the outer wing's edge.
# u runs from the centre to the outer corner. Every cross-section passes
# through the upper lip, recessed radiator and lower return.
nose_rim=[fn(f) for fn,n in zip(sections[front],(28,18,8,12))
          for f in span(0,1,n)[:-1]]+[outer[front]]
nose_fractions=[x/outer[front][0] for x,y,z in nose_rim]
grille_edge=nose_fractions[49]


def nose_row(t,v):
    # v runs from the top of the recessed panel down to the chin.
    u=min(t/grille_edge,1)
    sidewall=ease((t-grille_edge)/.083)
    exterior=ease((t-grille_edge-.078)/(.922-grille_edge))
    upper=.321+.078*t*t-.074*ease((t-.749)/.199)
    lower=.114+.024*t*t+.052*ease((t-.715)/.235)
    height=(1-v)*upper+v*lower
    z=height+exterior*((.325-.19*v)-height)
    x,_,_=flank(front,z)
    x=t*x+.049*u**2*v*(1-ease((t-.815)/.185))-.027*u**5*(1-v)*(1-exterior)
    y=front-.251*t**2.64-.054*v*(1-t*t)
    y+=.009*ease((v-.65)/.35)*ease((t-.73)/.18)*(1-exterior)
    return x,y,z,1-sidewall


def radiator(t,v,d=0):
    x,y,z,c=nose_row(t,v)
    return x,y-c*(.131-.054*t*t-d),z


def nose_layers(t,rim):
    xt,yt,zt,c=nose_row(t,0)
    xb,yb,zb,_=nose_row(t,1)
    rows=[rim]
    for f,r,dy in [(.21,.04,.0007),(.41,.084,.001),(.596,.129,-.001),
                   (.765,.133,-.006),(.91,.077,-.019),(1,0,-.045)]:
        rows.append((rim[0]+f*(xt-rim[0]),rim[1]+f*(yt-rim[1])+c*dy,
                     rim[2]+f*(zt-rim[2])+c*r*.055))
    rows.extend(radiator(t,v) for v in span(0,1,16))
    for f,d,z in [(0,.039,.0),(.02,.012,-.002),(.175,.0,-.007),(.381,.003,-.012),
                  (.565,.021,-.016),(.802,.112,-.018),(1,.248,-.003)]:
        # Raise and widen the outer ends of the chin as part of the skin.
        wing=max(0,zb-.114-.024*t*t)
        blend=c+(1-c)*ease(f/.48)
        rows.append((xb-.029*f*t,yb-d*blend,zb+z-wing*ease(f/.58)))
    return rows


for s in (-1,1):
    strips=[nose_layers(t,rim) for t,rim in zip(nose_fractions,nose_rim)]
    start=len(ids)
    surface(P,[[side(s,p) for p in row] for row in zip(*strips)],(0,1,1))
    width=len(strips)-1
    for i in range(len(strips[0])-1):
        for j in range(width):
            if 6<=i<=23 and nose_fractions[j]<grille_edge:ids[start+i*width+j]=K
            if i>=27:ids[start+i*width+j]=C


# Tail surfaces share an analytic plan and a signed distance field. The
# deck, casting, lens rings and dark liners use these same coordinates.
lamp_x,lamp_z=.755,.679


def tunnel_distance(x,z):
    upper=.717+.138*(x-.391)-z
    lower=z-.589-.008*(x-.553)
    inside=x-.379-1.074*(.709-z)
    d=soft_min(soft_min(upper,lower,.029),inside,.051)
    d=min(d,lamp_x-x)
    circle=.1025-sqrt((x-lamp_x)**2+(z-lamp_z)**2)
    return -soft_min(-circle,-d,.028)


def diffuser_height(x):
    return .205+.101*ease((x-.278)/.098)+.012*x-.188*ease((x-.666)/.154)


def tail_y(x,z,recessed=True):
    w,_,_=flank(rear,z)
    t=x/w
    deck=.035*ease((.804-z)/.052)
    bumper=.076*ease((.48-z)/.36)
    waist=.013*ease((.532-z)/.089)-.021*exp(-((z-.494)/.054)**2)
    y=rear+.213*t**3+bumper+(deck+waist)*(1-t**4)
    if not recessed:return y
    # Pressed plate pocket, integrated spoiler outlet and lamp openings.
    plate=ease((.444-x-.196*(z-.37))/.061)*ease((.496-z)/.04)*ease((z-.275)/.069)
    slot=ease((.351-x-.839*(z-.554))/.052)*ease((.601-z)/.021)*ease((z-.532)/.041)
    tunnel=ease((tunnel_distance(x,z)+.017)/.045)
    apron=ease((diffuser_height(x)-z+.023)/.057)*ease((.837-x)/.057)
    return y+.035*plate+.06*slot+.085*tunnel+.077*apron


def tail(s,x,z,d=0,recessed=True):
    return s*x,tail_y(x,z,recessed)-d,z


rear_rim=[fn(f) for fn,n in zip(sections[rear],(28,18,8,12))
          for f in span(0,1,n)[:-1]]+[outer[rear]]
def tail_column(p):
    x,y,z=p
    t=x/outer[rear][0]
    strip=[p]
    for f in span(0,1,77)[1:]:
        h=z+(.135-z)*f
        w=flank(rear,h)[0]
        strip.append(tail(1,t*w,h))
    return strip


for s in (-1,1):
    surface(P,[[side(s,p) for p in tail_column(q)] for q in rear_rim],(0,-1,0))
    surface(C,[[tail(s,t*flank(rear,h)[0],h,d) for t in span(0,1,42)]
               for h,d in [(.157,-.041),(.135,.001),(.117,-.014),(.109,-.15)]],(0,-1,-1))
# Match the differently spaced loops on each bumper to the wing. Each
# bridge vertex coincides exactly with one point on the adjoining strip.
def join_side(s,rail,cap):
    a=sorted(rail,key=lambda p:p[2])
    b=sorted(set(cap),key=lambda p:p[2])
    i=j=0
    while i<len(a)-1 or j<len(b)-1:
        points=[a[i],b[j]]
        if j==len(b)-1 or (i<len(a)-1 and a[i+1][2]<=b[j+1][2]):
            i+=1
            points.append(a[i])
        else:
            j+=1
            points.append(b[j])
        p,q,r=[Vector(side(s,pt)) for pt in points]
        if (q-p).cross(r-p).x*s<0:p,q=q,p
        base=len(verts)
        verts.extend([p,q,r])
        faces.append((base,base+1,base+2))
        ids.append(P)
        smooth.append(True)


for s in (-1,1):
    for e,cap in [(1,nose_layers(1,nose_rim[-1])[:24]),(-1,tail_column(rear_rim[-1]))]:
        side_rows=[]
        for y in sorted((p for p in ys if rear<p<front and p*e>=1.718),key=abs):
            hi=outer[y][2]
            split=.36066+(.135+(hi-.135)*8/44-.36066)*ease((abs(y)-1.718)/.33)
            levels=span(.135,split,8)[:-1]+span(split,hi,36)
            side_rows.append([flank(y,z) for z in levels])
        surface(P,[[side(s,p) for p in row] for row in side_rows],(s,0,0))
        join_side(s,side_rows[-1],cap)
oval(K,(0,0,.236),(.651,2.035,.119),32,8,.22)
flush('Body')


for s in (-1,1):
    # Diamond radiator guard in the deep side tunnels.
    def mouth(u,v,d):
        return side(s,radiator(.186+(grille_edge+.007-.186)*u,v,d))
    for sign in (-1,1):
        for i in range(-10,30):
            line=[mouth((i+(v if sign==1 else 1-v)*10)/30,v,.004)
                  for v in span(0,1,23) if 0<(i+(v if sign==1 else 1-v)*10)<30]
            if len(line)>1:tube(C,line,.00145,4)
    for v in (.536,.8):
        tube(C,[side(s,radiator(t,v,.018)) for t in span(0,.193,10)],.008)
    # Streamlined struts frame the central channel and tie both lips.
    surface(P,[[side(s,radiator(.157+.006*(1-v)+dx,v,d)) for dx,d in
                [(-.052,-.022),(-.029,.094),(-.023,.116),(-.015,.119),
                 (.004,.115),(.053,.002),(.054,-.023)]]
               for v in span(-.04,1.08,22)],(-s,0,0),True,True)
    # The seal turns down into the recessed fender. The dark chrome
    # reflector follows the outer contour, including the rising tail.
    def lamp(v,f,d):
        a,b=lamp_profile(v)
        x=a+(b-a)*f
        x,y,z=wing_point(2.334-.849*v,x)
        return s*x,y+.31*d,z+d+.0025*sin(pi*f)
    for m,steps in [(K,[(-.008,-.007),(.0,.001),(.043,.001)]),
                    (A,[(.043,.001),(.058,.0021),(.079,-.001)]),
                    (Q,[(.079,-.001),(.297,-.001),(.5,-.001),(.703,-.001),(.921,-.001)]),
                    (A,[(.921,-.001),(.942,.0021),(.957,.001)]),
                    (K,[(.957,.001),(1,.001),(1.008,-.007)])]:
        surface(m,[[lamp(v,u,d) for u,d in steps] for v in span(0,1,80)],(0,0,1))
    for v in [0,1]:
        surface(K,[[lamp(v,u,d) for u in span(0,1,11)] for d in (-.009,.002)],(0,1-2*v,0))
    # Forward-facing projector in a shallow elliptical bezel, with a
    # separate low reflector and a chain of daylight running lights.
    def projector(a,r,d):
        dx=.04*r*cos(a)
        v=.224+(.038*r*sin(a)-.36*dx)/.708
        left,right=lamp_profile(v)
        return lamp(v,(.705+dx-left)/(right-left),d)
    for m,ri,ro,d0,d1 in [(C,.9,1,.003,.001),(A,.8,.9,.006,.003),
                          (S,.752,.8,.006,.006),(Q,.001,.752,.013,.005),
                          (H,.001,.328,.016,.013)]:
        surface(m,[[projector(a,r,d0+(d1-d0)*(r-ri)/(ro-ri))
                   for a in span(0,2*pi,44)[:-1]] for r in span(ri,ro,3)],(0,0,1),True,True)
    for m,ri,ro in [(A,.81,1),(C,.001,.81)]:
        surface(m,[[lamp(.083+.037*r*sin(a),.40+.263*r*cos(a),.005-.003*r)
                    for a in span(0,2*pi,32)[:-1]] for r in span(ri,ro,4)],(0,0,1),True,True)
    for v in span(.341,.938,11):
        for m,w,h,d in [(A,.139,.017,.0022),(H,.091,.009,.003)]:
            surface(m,[[lamp(v+h*j,.58+w*u,d) for u in span(-1,1,6)] for j in (-1,1)],(0,0,1))
    # The bonnet follows the inside of the lights and returns across
    # the nose just behind their lower tips.
    def hood_edge(y):
        return profile(((1.07,.696),(1.26,.751),(1.485,.781)),y)[0]
    tube(K,[side(s,wing_point(y,hood_edge(y))) for y in span(1.071,1.485,52)],.0024)
    hood_end=2.215
    tube(K,[side(s,wing_point(hood_end,x)) for x in span(0,lamp_profile((2.334-hood_end)/.849)[0],78)],.0023)
    tube(K,[side(s,section(1.485)[3](f)) for f in span(.12,1,28)],.0021)
    tube(K,[side(s,flank(1.485,z)) for z in span(section(1.485)[3](1)[2],
                                              arch(1.485),12)],.0021)
    for material,r,w,d in [(B,.085,.014,.0025),(Y,.077,.009,.004)]:
        surface(material,[[side(s,flank(y,.393+.063*(y-1.845)+v*w),d) for v in (-1,1)]
                          for y in span(1.87-r,1.87+r,15)],(s,0,0))
    # The rear door seam meets the sill and lower inlet at the waist.
    outline=[(.848,.742,0),(.86,.61,.094),(.818,.183,.027),(-.206,.224,.051),
             (-.277,.256,.025),(-.417,.588,.074),(-.393,.733,.072),(-.364,.814,0)]
    tube(K,[side(s,flank(y,z),.001) for y,z in contour(outline)],.0024)
    oval(B,side(s,flank(-.258,.633),.003),(.011,.078,.016),24,8,.52)
    oval(P,side(s,flank(-.258,.638),.009),(.014,.073,.014),24,8,.54)
    # Sweep rays out from the throat to the same rounded triangle used
    # to form the recess in the surrounding panel.
    throat=Vector((-.687,.793))
    boundary=[]
    for a in span(0,2*pi,104)[:-1]:
        ray=Vector((cos(a),sin(a)))
        lo,hi=0,.48
        for _ in range(13):
            r=(lo+hi)*.5
            if inlet_distance(*(throat+r*ray))>.005:lo=r
            else:hi=r
        boundary.append(throat+lo*ray)
    def duct(p,f):
        y,z=throat.lerp(p,f)
        return side(s,flank(y,z),.007)
    surface(K,[[duct(p,f) for p in boundary] for f in span(.001,1,23)],(s,0,0),True,True)
    # The lateral wing has a rounded leading edge and a sharp trailing edge.
    surface(P,[[side(s,(.919-.077*u+d,-.903+.372*u,.795-.015*u+z))
                for d,z in [(-.174,-.005),(-.048,-.014),(-.004,-.008),(.002,.003),
                            (-.006,.015),(-.055,.023),(-.115,.016),(-.174,.008)]]
               for u in span(0,1,23)],(0,0,-1),True,True)

    # Streamlined mirror on a tapering support, joined to the door
    # beneath the window. The reflective insert sits inside a rolled lip.
    def stem(u,v):
        x=.827+.115*u
        y=.724-.176*u
        z=.706+.177*u-.034*u*u
        return s*(x+(.029-.012*u)*cos(v)),y+(.082-.029*u)*sin(v),z-.017*cos(v)
    surface(P,[[stem(u,v) for v in span(0,2*pi,24)[:-1]]
               for u in span(0,1,16)],(s,0,-1),True,True)
    def mirror(a,r,d):
        # Exponent below one rounds the corners of a trapezoidal housing.
        x=cos(a)*abs(cos(a))**(-.26) if cos(a) else 0
        z=sin(a)*abs(sin(a))**(-.28) if sin(a) else 0
        return (s*(.92725+.1135*r*x+.013*r*z-.023*d),
                .466+.036*r*x+.132*d,
                .875+.014*r*x+.058*r*z*(1-.18*x)-.009*d)
    for m,steps in [(P,[(.0001,1.07),(.28,1.04),(.56,.94),(.78,.765),(.92,.537),
                         (.99,.342),(1,.199),(.977,.084),(.926,.026)]),
                    (B,[(.926,.026),(.873,0),(.823,.014),(.802,.066)]),
                    (A,[(.802,.066),(.53,.052),(.28,.047),(.0001,.043)])]:
        surface(m,[[mirror(a,r,d) for a in span(0,2*pi,44)[:-1]] for r,d in steps],
                (0,1 if m==P else -1,0),True,True)
    # Annular recess flowing directly into the lateral cooling tunnel.
    tunnel_centre=Vector((.696,.685))
    perimeter=[]
    for a in span(0,2*pi,128)[:-1]:
        ray=Vector((cos(a),sin(a)))
        lo,hi=0,.4
        for _ in range(14):
            r=(lo+hi)*.5
            if tunnel_distance(*(tunnel_centre+r*ray))>.001:lo=r
            else:hi=r
        perimeter.append(tunnel_centre+lo*ray)
    for material,steps in [(B,[(1,-.002),(.972,-.005),(.917,-.02)]),
                            (C,[(.917,-.02),(.812,-.035)]),
                            (K,[(.812,-.035),(.715,-.045),(.501,-.054),(.001,-.054)])]:
        surface(material,[[tail(s,*tunnel_centre.lerp(p,f),d,False) for p in perimeter]
                          for f,d in steps],(0,-1,0),True,True)
    def slot(u,v):
        x=u*(.327-.053*v)
        z=.546+.047*v-.008*u*u
        return tail(s,x,z,.004)
    surface(K,[[slot(t,v) for t in span(0,1,44)] for v in span(0,1,11)],(0,-1,0))
    surface(R,[[Vector(side(s,section(y)[0](t)))+Vector((0,0,.0014)) for t in span(0,.386,28)]
                for y in span(-2.187,-2.163,4)],(0,-1,1))
    corner_x=flank(rear,.557)[0]
    waist=[tail(s,x,.497+.06*(x/corner_x)**5,.001) for x in span(0,corner_x,95)[:-1]]
    waist.extend(side(s,flank(y,.557+.032*(1-exp(-(y-rear)/.174))),.001)
                 for y in span(rear,-1.624,54))
    tube(K,waist,.00185)
    for m,w,h,dx in [(B,.098,.009,.002),(D,.091,.006,.003)]:
        surface(m,[[side(s,flank(y,.481-.022*(y+1.91)+h*j),dx) for j in (-1,1)]
                   for y in span(-1.936-w,-1.936+w,21)],(s,0,0))
    # Engine cover shut line, louvres on each buttress and glass surround.
    tube(K,[side(s,section(y)[0](1)) for y in span(-1.898,-.596,92)],.0022)
    tube(K,[side(s,section(-1.898)[0](u)) for u in span(0,1,42)],.0022)
    tube(K,[side(s,section(-1.898)[1](u)) for u in span(0,.915,29)],.0022)
    tube(K,[side(s,section(y)[1](.915)) for y in span(-2.195,-1.898,48)],.0022)
    def louvre(y,u):
        return Vector(side(s,section(y)[1](u)))+Vector((0,0,.003))
    for y0 in (-1.596,-1.675,-1.754):
        surface(B,[[louvre(y,u) for u in span(.08,.81,12)]
                   for y in span(y0,y0+.042,5)],(0,0,1))
        tube(C,[louvre(y0+.04,u) for u in span(.08,.81,14)],.005)
    # Smooth return into a black diffuser with paired exhaust outlets.
    def valance(x,v,d=0):
        z=.105+(diffuser_height(x)-.105)*v
        return tail(s,x,z,d,False)
    surface(C,[[valance(x,v,d) for x in span(0,.804,100)]
               for v,d in [(0,-.08),(.153,-.046),(.516,-.033),(.91,-.017),(.981,-.009),(1,.003)]],
            (0,-1,0))
    for x in (.103,.258,.482,.684):
        _,y,_=valance(x,.3,-.03)
        surface(C,[[(s*x+dx,y+dy,h) for dx,h in [(-w,.083),(w,.083),(w,top),(-w,top)]]
                   for dy,w,top in [(-.041,.001,.153),(-.029,.008,.182),(.205,.009,.166),(.38,.001,.098)]],
                (0,0,-1),False,True)
    for material,start,end in [(D,.448,.715),(R,.464,.686)]:
        surface(material,[[tail(s,x,.326+.013*x+dz,.006 if material==R else .003)
                          for x in span(start,end,24)]
                          for dz in ((-.008,.008) if material==D else (-.003,.003))],(0,-1,0))
    if s==1:
        oval(C,(0,-2.086,.145),(.064,.038,.06),20,8,.368)
    for i in range(2):
        for j in range(4):
            oval(D,(s*(.011+.022*i),-2.124,.111+j*.022),(.006,.005,.006),10,5)
    # Lined engine bay and opaque bulkhead separate the rear cover from
    # the cabin. The roof and screen rails give the inner trim its fit.
    def bay(y,t,z):
        x,b,h=section(y)[0](t)
        return s*x,b,.47+z*(h-.474)
    for y,direction in [(-.615,(0,-1,0)),(-1.486,(0,1,0))]:
        surface(B,[[bay(y,t,f) for t in span(0,1,28)] for f in (0,1)],direction)
    surface(C,[[bay(y,1,f) for f in (0,1)] for y in span(-1.49,-.61,38)],(-s,0,0))
    surface(K,[[bay(y,t,0) for t in (0,1)] for y in span(-1.49,-.61,26)],(0,0,1))
    # Ribbed induction plenums visible beneath the engine cover.
    oval(B,(s*.229,-1.21,.679),(.285,.507,.111),24,10,.42)
    oval(P,(s*.165,-1.211,.787),(.099,.303,.043),28,10,.5)
    for dx in (-.038,0,.038):
        tube(A,[(s*(.165+dx),y,.83) for y in span(-1.444,-.988,14)],.005)
    for y in span(-1.403,-.999,5):
        tube(A,[(s*x,y,z) for x,z in [(.203,.759),(.276,.801),(.326,.8),(.358,.761)]],.018,12)
    # Side bolster, seat and deep cockpit under the transparent canopy.
    oval(L,(s*.36,-.24,.61),(.235,.12,.333),16,10,.44)
    oval(B,(s*.36,-.26,.94),(.128,.08,.102),16,10,.54)
    oval(L,(s*.36,.081,.345),(.243,.387,.09),16,8,.5)
    for u in (-.19,.19):
        oval(B,(s*.36+u,-.157,.619),(.046,.08,.295),12,8,.62)
oval(B,(0,.792,.69),(.751,.277,.087),26,9,.53)
oval(C,(0,-.741,.65),(.735,.195,.205),22,8,.5)
oval(L,(0,.056,.474),(.122,.56,.112),16,8,.4)
tube(B,[(-.364+.16*cos(a),.426+.049*sin(a),.716+.147*sin(a)) for a in span(0,2*pi,42)],.019)
oval(B,(-.364,.44,.715),(.087,.043,.057))
flush('Trim')

# Join the adjoining painted patches for uninterrupted specular highlights.
import bmesh
body=bpy.data.objects['Body'].data
bm=bmesh.new()
bm.from_mesh(body)
skin=[v for v in bm.verts if all(body.materials[f.material_index]==mats[P] for f in v.link_faces)]
bmesh.ops.remove_doubles(bm,verts=skin,dist=.00001)
# Relax only the split corners, preserving the leading edge and the
# grille footprint. This equalises the spacing at the fender return.
corners=[v for v in bm.verts if .56<abs(v.co.x) and v.co.y>2.066 and v.co.z<.429
         and not v.is_boundary and all(body.materials[f.material_index]==mats[P] for f in v.link_faces)]
for _ in range(5):
    bmesh.ops.smooth_vert(bm,verts=corners,factor=.486,use_axis_x=True,use_axis_y=True,use_axis_z=True)
bm.to_mesh(body)
bm.free()
body.update()

# Separate turned light housings conform to the plan radius of the tail.
for s in (-1,1):
    def optic(x,z,d):
        return s*(lamp_x+x),tail_y(lamp_x,lamp_z,False)+.287*x+d,lamp_z+z
    for material,steps in [
        (K,[(.10,.049),(.098,.021),(.096,.009),(.094,.002),(.073,.032),(.001,.036)]),
        (D,[(.094,.013),(.093,-.002),(.089,-.007),(.077,-.009),(.056,-.004),(.048,.011)]),
        (R,[(.084,-.008),(.081,-.011),(.076,-.011),(.073,-.009)]),
        (A,[(.051,.004),(.049,.001),(.046,.002)]),
        (Q,[(.046,.002),(.037,.003),(.001,-.001)])]:
        surface(material,[[optic(r*cos(a),r*sin(a),d)
                           for a in span(0,2*pi,76)[:-1]] for r,d in steps],(0,-1,0),True,True)
    for a in span(0,2*pi,7)[:-1]:
        surface(B,[[optic(.032*cos(a)+r*cos(b),.032*sin(a)+r*sin(b),d)
                    for b in span(0,2*pi,16)[:-1]]
                   for r,d in [(.012,.002),(.01,-.002),(.005,-.001)]],(0,-1,0),True,True)
    for material,steps in [
        (K,[(.077,.106),(.073,.035),(.064,.021),(.001,.038)]),
        (A,[(.064,.093),(.063,.008),(.061,-.002),(.054,.0),(.051,.021)]),
        (S,[(.062,.003),(.06,-.003),(.056,-.003),(.054,0)])]:
        surface(material,[[(s*(.372+r*cos(a)),-2.102+d,.216+r*sin(a)) for a in span(0,2*pi,64)[:-1]]
                          for r,d in steps],(0,-1,0),True,True)
flush('Optics')

for s,lr in [(-1,'L'),(1,'R')]:
    for y,fr in [(1.325,'F'),(-1.325,'R')]:
        track=.8395 if fr=='F' else .8245
        pivot=(s*track,y,.36066)
        def hub(r,d,a):
            return s*(track+d*(.86 if fr=='F' else 1.02)),y+r*1.04539*cos(a),.36066+r*1.04539*sin(a)
        def lathe(m,points,out,n=72):
            surface(m,[[hub(r,d,a) for a in span(0,2*pi,n)[:-1]] for r,d in points],out,True,True)
        # Radial profile of the tyre, including bead, sidewall and shoulder.
        tyre=[(.247,.116),(.252,.136),(.259,.14),(.264,.14),(.274,.145),
              (.292,.146),(.311,.143),(.323,.137),(.334,.127),(.342,.114),(.345,.099)]
        lathe(T,tyre+[(r,-d) for r,d in reversed(tyre)]+[tyre[0]],(s,0,0))
        for d in (-.072,-.021,.021,.072):
            lathe(K,[(.34525,d-.004),(.34525,d+.004)],(0,1,0))
        for r,d in [(.268,.1425),(.308,.1445),(.314,.142)]:
            lathe(T,[(r-.0016,d-.001),(r,d+.001),(r+.001,d)],(s,0,0))
        for a in span(0,2*pi,48)[:-1]:
            surface(K,[[hub(r,d,a+q+j) for j in (-.005,.005)]
                       for r,d,q in [(.331,.1315,0),(.3426,.114,.009),(.3456,.097,.022),(.3454,.077,.055)]],
                    (s,cos(a),sin(a)))
        # Machined rim and a deep barrel, with the brakes sitting behind.
        lathe(A,[(.23,.117),(.241,.14),(.252,.142),(.255,-.126),(.232,-.126),(.23,.117)],(s,0,0))
        lathe(S,[(.232,.129),(.239,.139),(.247,.145),(.253,.144),(.256,.14),(.257,.133)],(s,0,0))
        lathe(C,[(.042,.05),(.187,.05),(.191,.048),(.191,.029),(.042,.029)],(s,0,0))
        lathe(A,[(.107,.051),(.186,.051)],(s,0,0))
        lathe(B,[(.04,.071),(.084,.071),(.104,.052)],(s,0,0))
        lathe(S,[(.026,.108),(.054,.11),(.061,.108),(.07,.1),(.074,.071)],(s,0,0))
        lathe(A,[(.001,.113),(.02,.113),(.025,.11),(.026,.106)],(s,0,0))
        lathe(B,[(.023,.113),(.026,.113)],(s,0,0))
        # Five forked spokes. Varying the rim offset and cross-section
        # through the fork creates the dished face and rolled bright edges.
        spoke=[(.047,.018,.108,.216),(.064,.021,.111,.251),(.079,.016,.116,.232),
               (.104,.012,.123,.193),(.146,.010,.135,.153),(.194,.011,.141,.129),
               (.217,.012,.141,.115),(.23,.013,.139,.11),(.241,.016,.137,.106)]
        for a in span(0,2*pi,5)[:-1]:
            for k in (-1,1):
                def tine(row,u,d):
                    r,w,h,angle=row
                    return hub(r,h+d,a+k*(angle+u*w/r))
                for m,edge in [
                    (S,[(-1,-.006),(-.923,-.002),(-.702,0),(.423,.001),(.853,-.001),
                        (1,-.005),(1.032,-.012)]),
                    (A,[(1.032,-.012),(1.081,-.037),(-1.01,-.037),(-1,-.006)])]:
                    surface(m,[[tine(row,u,d) for u,d in edge] for row in spoke],
                            (s,0,0))
            oval(B,hub(.046,.111,a),(.003,.011,.011),12,4)
            oval(S,hub(.046,.115,a),(.006,.0075,.0075),6,4,.54)
        for a in span(0,2*pi,19)[:-1]:
            for j in range(3):
                r=.174-j*.017
                theta=a+.082*j
                surface(K,[[hub(r+size*cos(b),.0517,theta+size*sin(b)/r)
                            for b in span(0,2*pi,7)[:-1]] for size in (.0001,.0036)],(s,0,0),True,True)
        flush('Wheel'+fr+lr,pivot)
        # Calipers stay on the hub while the wheel turns. Both face the
        # centre of the wheelbase and fit inside the tapered wheel barrel.
        def caliper(a,f,d):
            width=1-.32*ease((abs(a)-.36)/.12)
            r=.174+f*.036*width
            return hub(r,d,a+(pi if fr=='F' else 0))
        surface(Y,[[caliper(a,f,d-.015*ease((abs(a)-.402)/.078))
                    for f,d in [(-1,.067),(-.96,.079),(-.81,.086),(.64,.087),
                                (.926,.081),(1,.068),(1,.005),(.76,-.006),(-1,-.006)]]
                   for a in span(-.48,.48,18)],(s,0,0),True,True)
        for a in (-.47,.47):
            surface(Y,[[caliper(a,f,d) for f in (-.93,.91)] for d in (.001,.066)],
                    (0,0,(-1 if fr=='F' else 1)*a))
        flush('Pad'+fr+lr,pivot)



import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from vehicle_finish import bake_vehicle
bake_vehicle()
folder=Path(__file__).resolve().parents[1]/'builds/models-0.17'
folder.mkdir(exist_ok=True,parents=True)
bpy.ops.wm.save_as_mainfile(filepath=str(folder/'Iskra.blend'),compress=True)
bpy.ops.export_scene.gltf(filepath=str(Path(__file__).resolve().parents[1]/'assets/Iskra.glb'),
    export_format='GLB',export_vertex_color='ACTIVE',export_yup=True,export_animations=False)
