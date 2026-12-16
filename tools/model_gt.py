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


from math import exp

def ease(a):
    t=min(1,max(0,a))
    return t*t*(3-2*t)

# Each station spans the whole half-body. The rails run from the centre
# line via the roof edge and glass sill to the fender peak and outer roll.
# Y, centre Z, roof X/Z, sill X/Z, shoulder X/Z, outer X
stations=[
    (-2.196,.81,.515,.811,.693,.812,.768,.804,.841),
    (-2.148,.853,.516,.858,.71,.867,.79,.859,.885),
    (-1.98,.867,.506,.883,.716,.893,.804,.892,.937),
    (-1.68,.887,.508,.925,.736,.924,.819,.936,.975),
    (-1.32,.944,.534,.987,.755,.942,.843,.959,.986),
    (-1.02,1.042,.584,1.031,.768,.908,.853,.933,.969),
    (-.73,1.122,.609,1.075,.781,.865,.845,.885,.934),
    (-.42,1.183,.618,1.129,.792,.829,.841,.843,.911),
    (-.085,1.206,.614,1.155,.794,.797,.844,.815,.9),
    (.195,1.189,.612,1.138,.79,.784,.85,.803,.904),
    (.39,1.138,.622,1.085,.785,.78,.85,.802,.913),
    (.69,.995,.663,.943,.783,.781,.852,.814,.936),
    (.948,.856,.715,.834,.782,.791,.852,.833,.96),
    (1.094,.794,.71,.809,.781,.809,.853,.848,.975),
    (1.325,.74,.63,.781,.763,.827,.84,.859,.98),
    (1.624,.675,.598,.714,.745,.795,.824,.827,.963),
    (1.947,.595,.535,.631,.723,.707,.801,.743,.934),
    (2.168,.536,.513,.565,.699,.615,.768,.648,.913),
    (2.32,.484,.485,.506,.635,.547,.747,.568,.882),
    (2.392,.449,.471,.458,.62,.483,.715,.499,.847),
    (2.409,.424,.465,.431,.615,.451,.705,.465,.818)]
rear,front=stations[0][0],stations[-1][0]

def side(s,p,dx=0):
    return s*(p[0]+dx),p[1],p[2]

def section(y):
    c,x,h,b,l,u,g,w=profile(stations,y)
    # The windshield edge sweeps back towards the door, the nose wraps
    # around in plan. Use the same coordinates on both adjoining patches.
    rake=.16*ease((y-.14)/.91)*(1-ease((y-1.08)/.63))
    wrap=-.24*ease((y-1.79)/.62)+.134*ease((-y-1.75)/.446)
    def roof(f):
        hood=ease((y-1.04)/.28)*ease((2.38-y)/.33)
        scallop=.035*hood*(exp(-((f-.67)/.218)**2)-exp(-(.33/.218)**2)*f**6)
        scallop+=.032*ease((-y-.65)/.59)*ease((y+1.94)/.43)*(1-f**4)
        return x*f,y-rake*f*f+wrap*(x*f/w)**3,c+(h-c)*(.81*f*f+.19*f**4)-scallop
    # Blend the hood and both inner wing patches into a single arc,
    # matching the hood tangent at x and flattening at the crest.
    def wing(xx,z):
        f=(xx-x)/(u-x)
        arc=h+(g-h)*ease(f)+(u-x)*2.38*(h-c)/x*f*(1-f)**2
        return z+(arc-z)*ease((y-1.07)/.34)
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
        return xx,y+wrap*(xx/w)**3,g-.086*(1-cos(a))
    return roof,pillar,shoulder,roll

def arch(y):
    d=abs(abs(y)-1.325)
    return .36066+sqrt(max(0,.393**2-d*d)) if d<=.393001 else .36066

def flank(y,z):
    x,v,h=outer[y] if y in outer else section(y)[3](1)
    # A continuous hollow leads from the front arch to the intake. Keep
    # the wheel shoulders convex instead of adding a second arch ridge.
    sill=ease((z-.125)/.23)
    door=exp(-((y+.049)/.79)**4)
    flow=.385+.164*y+.086*y*y
    hollow=exp(-((z-flow)/.165)**2)
    cove=exp(-((y+.653)/.251)**2-((z-.586)/.172)**2)
    inset=.073*(1-sill)+.025*ease((h-z)/.33)
    inset+=.101*door*hollow+.088*cove-.013*exp(-((z-.213)/.049)**2)
    return x-inset*ease((h-z)/.143),v,z

arcs=[[ax+.393*sin(a) for a in span(-pi/2,pi/2,52)] for ax in (-1.325,1.325)]
runs=[span(rear,-1.718,30),span(-.932,.932,112),span(1.718,front,48)]
ys=sorted(set(round(y,8) for run in arcs+runs for y in run)|
          {-1.53,-1.47,-.99,-.92,-.61,-.58,-.54,-.48,-.78,-.737,-.693,.21,.252,.894,.945,1.035,1.07,1.325})
sections={y:section(y) for y in ys}
outer={y:sections[y][3](1) for y in ys}
def paint_patch(s,k,lo,hi,m,start=0,end=1,count=10):
    rows=[]
    for y in ys:
        if not lo<=y<=hi:continue
        row=[]
        for f in span(start,end,count):
            # Sweep the quarter glass back towards the rising beltline.
            if k==1:
                f+=.856*ease((-.194-y)/.606)*ease((y+1.31)/.53)*(1-f)*(1-(1-f)**8)
            pos=sections[y][k](f)
            if k==1 and y<-.48:
                # Round off the end of the quarter light into the buttress.
                shift=.024*ease((-.48-y)/.22)*ease((y+1.09)/.34)*(4*f-3)
                pos=pos[0],pos[1]+shift*4*f*(1-f),pos[2]
            row.append(side(s,pos))
        rows.append(row)
    surface(m,rows,(s*.4 if k else 0,0,1))

for s in (-1,1):
    for lo,hi,m in [(rear,-1.53,P),(-1.53,-1.47,B),(-1.47,-.61,G),(-.61,-.58,B),
                    (-.58,.21,P),(.21,.252,B),(.252,1.035,G),(1.035,1.07,B),(1.07,front,P)]:
        paint_patch(s,0,lo,hi,m,count=28)
    for lo,hi,m in [(rear,-.92,P),(-.92,-.78,P),(-.78,-.737,P),(-.737,-.693,B),
                    (-.693,.894,G),(.894,.945,B),(.945,front,P)]:
        if m==P:
            paint_patch(s,1,lo,hi,m,count=18)
        else:
            paint_patch(s,1,lo,hi,P,0,.057,3)
            paint_patch(s,1,lo,hi,B,.057,.118,2)
            paint_patch(s,1,lo,hi,m,.118,.938,9)
            paint_patch(s,1,lo,hi,B,.938,1,2)
    paint_patch(s,2,rear,front,P,count=8)
    paint_patch(s,3,rear,front,P,count=12)
    surface(P,[[side(s,flank(y,arch(y)+(outer[y][2]-arch(y))*t))
                for t in span(0,1,20)] for y in ys],(s,0,0))
    for run in runs:
        surface(P,[[side(s,flank(y,z)) for z in span(.135,.36066,8)] for y in run],(s,0,0))
    for arc in arcs:
        edge=[flank(arc[0],z) for z in span(.135,.36066,7)[:-1]]
        edge+=[flank(y,arch(y)) for y in arc]
        edge+=[flank(arc[-1],z) for z in span(.36066,.135,7)[1:]]
        tube(P,[side(s,p) for p in edge],.006)
        surface(K,[[side(s,p,d) for d in (0,-.34)] for p in edge],(0,0,-1))
        surface(K,[[side(s,(.61,y,z)) for z in (.135,arch(y))] for y in arc],(s,0,0))
    surface(C,[[side(s,flank(y,z),dx) for z,dx in [(.16,-.16),(.103,-.015),(.121,.024),(.155,.019),(.21,-.012)]]
               for y in span(-.931,.931,32)],(s,0,0))
    tube(P,[side(s,sections[y][0](1)) for y in ys if -.58<=y<=1.07],.012,10)

# Close the ends with curved bumper sections pulled from the fender rails.
def bumper(e,t,z,depth=0):
    end=front if e==1 else rear
    x,y,_=flank(end,z)
    return x*t,end+(y-end)*abs(t)**3+e*(depth-.027*exp(-((z-.27)/.117)**2)*(1-t**4)),z

for e,end in [(1,front),(-1,rear)]:
    rim=[fn(f) for fn,n in zip(sections[end],(28,18,8,12)) for f in span(0,1,n)[:-1]]+[outer[end]]
    for s in (-1,1):
        surface(P,[[tuple(a+(b-a)*ease(f/.26) for a,b in zip((s*x,y,z+(.135-z)*f),bumper(e,s*x/outer[end][0],z+(.135-z)*f))) for x,y,z in rim]
                   for f in span(0,1,26)],(0,e,0))
        surface(C,[[bumper(e,s*t,z,d) for t in span(0,1,32)]
                   for z,d in [(.17,-.05),(.14,.001),(.113,0),(.098,-.06),(.12,-.29)]],(0,e,0))
oval(K,(0,0,.236),(.651,2.035,.119),32,8,.22)
flush('Body')


def fascia(e,t,z,d=.01):
    return bumper(e,t,z,d)

for s in (-1,1):
    # Two radiator apertures around a narrow, deep centre tunnel.
    def mouth(u,v,d):
        t=.123+.047*(1-v)+(.785-.082*v)*u-.054*(2*v-1)**6*u**5
        z=.14+.218*v+.047*u**3-.018*(1-u)*v-.021*(2*v-1)*u**8
        return fascia(1,s*t,z,d)
    surface(K,[[mouth(u,v,.013) for u in span(0,1,44)] for v in span(0,1,16)],(0,1,0))
    for j in range(2):
        for i in range(-9,33):
            line=[mouth((i+(v if j else 1-v)*10)/32,v,.016) for v in span(.01,.99,32)
                  if 0<(i+(v if j else 1-v)*10)<32]
            if len(line)>1:tube(C,line,.0019,4)
        tube(P,[mouth(u,j,.021) for u in span(0,1,40)],.011,10)
        tube(P,[mouth(j,v,.02) for v in span(0,1,24)],.013,10)
    surface(K,[[fascia(1,s*(.138-.05*v)*u,.14+.2*v,.012) for u in span(0,1,12)]
               for v in span(0,1,12)],(0,1,0))
    for z in (.164,.202):
        tube(C,[fascia(1,s*u,z,.018) for u in span(0,.122,10)],.008)
    # Headlamp beds follow the rolled shoulder instead of facing dead ahead.
    def lamp(v,f,d):
        y=2.29-.675*v
        a=.095+.9*v
        # Across the crest: the inner edge follows the hood, the outer edge
        # turns down onto the fender so both lamps read in three-quarter view.
        t=-.113+.146*ease(v**.66)+(.111-.076*v)*sin(pi*a)**.34*(2*f-1)
        patches=section(y)
        c,x,h,l,b,u,g,w=profile(stations,y)
        if t<l-u:
            px,b,z=patches[1](max(0,(u+t-x)/(l-x)))
        elif t<0:
            px,b,z=patches[2](1+t/(u-l))
        else:
            from math import asin
            px,b,z=patches[3](2*asin(min(.999,t/(w-u)))/pi)
        return s*px,b+.28*d,z+d
    for material,d,start,end in [(K,.006,0,1),(A,.008,.046,.968),(B,.01,.078,.933)]:
        surface(material,[[lamp(v,u,d) for u in span(start,end,18)]
                          for v in span(.0,1,70)],(s,1,1))
    # Recessed projector lenses and the individual diodes up each wing.
    for v0,f0,width,length in [(.225,.52,.294,.098),(.083,.54,.243,.058)]:
        for m,ri,ro,d0,d1 in [(S,.86,1,.021,.014),(A,.7,.86,.016,.021),
                              (B,.02,.7,.033,.016),(H,.001,.34,.036,.032)]:
            surface(m,[[lamp(v0+length*r*sin(a),f0+width*r*cos(a),d0+(d1-d0)*(r-ri)/(ro-ri))
                        for a in span(0,2*pi,36)[:-1]] for r in span(ri,ro,4)],(s,1,1),True,True)
    for v in span(.362,.881,11):
        for m,w,h,d in [(A,.237,.018,.014),(H,.154,.011,.018)]:
            surface(m,[[lamp(v+h*j,.49+w*u,d) for u in span(-1,1,6)] for j in (-1,1)],(s,1,1))
    # Panel cut lines return into the shoulder and lower sill.
    tube(K,[side(s,section(y)[0](.87-.18*(y-1.08))) for y in span(1.075,2.26,65)],.003)
    tube(K,[side(s,section(2.26)[0](t)) for t in span(0,.658,40)],.003)
    def seam(y0,y1,z0,z1):
        return [side(s,flank(y0+(y1-y0)*f,z0+(z1-z0)*f),.002) for f in span(0,1,16)[:-1]]
    outline=[(.81,.727),(.821,.5),(.749,.254),(.707,.219),(-.265,.215),(-.349,.246),(-.532,.669),(-.592,.774)]
    tube(K,[p for (a,b),(c,d) in zip(outline,outline[1:]) for p in seam(a,c,b,d)],.003)
    oval(T,side(s,flank(-.398,.684),.004),(.012,.077,.014),18,6,.45)
    # Negative space in the flank curls around a rear shoulder intake.
    def duct(u,v,d):
        y=-1.023+.421*u+.128*(1-v)+.012*(1-v)**3
        z=.719-.076*u+.076*v-.249*(1-v)*u**.88+.021*sin(pi*u)
        return side(s,flank(y,z),d)
    surface(K,[[duct(u,v,.009) for v in span(0,1,24)] for u in span(0,1,40)],(s,0,0))
    surface(C,[[duct(u,v,d) for v,d in [(.69,.009),(.86,.031),(.99,.026),(1.05,.001)]]
               for u in span(0,1,38)],(s,0,0))
    surface(P,[[duct(u,v,d*sin(pi*u)+.009) for v,d in [(.5,.001),(.54,.024),(.58,.029),(.61,.002)]]
               for u in span(0,1,38)],(s,0,0))
    tube(B,[side(s,section(y)[1](.917),.003) for y in span(-.755,.915,78)],.009)
    tube(B,[(s*.772,.687,.812),(s*.839,.646,.876),(s*.94,.62,.892)],.019,12)
    oval(B,(s*.923,.603,.91),(.1154,.069,.042),24,10,.74)
    oval(P,(s*.923,.611,.934),(.115,.062,.032),24,10,.84)
    oval(A,(s*.923,.547,.916),(.097,.009,.031),20,8,.69)
    # Upper tunnels taper into the circular rear lamp pockets.
    def vent(u,v,d):
        t=.38+.472*u+.108*(1-v)**2+.03*v**5*(1-u)
        z=.617+.126*v+.014*u-.033*u*(1-v)
        return fascia(-1,s*t,z,d)
    for m,lo,hi,d in [(C,0,1,.013),(K,.22,.93,.018)]:
        surface(m,[[vent(u,v,d) for u in span(0,1,32)] for v in span(lo,hi,12)],(0,-1,0))
    tube(P,[vent(u,1,.02) for u in span(0,1,36)],.009,10)
    # Centre vent beneath the integrated spoiler and a folded bumper edge.
    def slot(u,v,d):
        return fascia(-1,s*u*(.40-.068*v),.565+.058*v-.011*u*u,d)
    surface(K,[[slot(u,v,.01) for u in span(0,1,22)] for v in span(0,1,5)],(0,-1,0))
    tube(B,[slot(u,0,.014) for u in span(0,1,24)],.009)
    tube(R,[fascia(-1,s*u,.778,.01) for u in span(0,.235,20)],.005)
    tube(K,[fascia(-1,s*u,.52+.039*u**3,.004) for u in span(0,.985,48)],.003)
    # Engine cover shut line, louvres on each buttress and glass surround.
    tube(K,[side(s,section(y)[0](1)) for y in span(-2.086,-.596,92)],.003)
    tube(K,[side(s,section(-2.086)[0](u)) for u in span(0,1,32)],.003)
    def louvre(y,u):
        return Vector(side(s,section(y)[1](u)))+Vector((0,0,.003))
    for y0 in (-1.605,-1.682,-1.759,-1.836):
        surface(B,[[louvre(y,u) for u in span(.08,.81,12)]
                   for y in span(y0,y0+.042,5)],(0,0,1))
        tube(C,[louvre(y0+.04,u) for u in span(.08,.81,14)],.005)
    def valance(t,v,d):
        top=.238+.14*ease((t-.358)/.108)-.028*t-.113*ease((t-.815)/.168)
        return fascia(-1,s*t,.119+v*(top-.119),d)
    surface(C,[[valance(t,v,.014) for t in span(0,.979,84)]
               for v in span(0,1,14)],(0,-1,0))
    tube(P,[valance(t,1,.021) for t in span(.4,.978,45)],.012)
    for t in (.115,.292,.467,.784):
        x,y,z=valance(t,.22,.021)
        surface(C,[[(x+dx,y+dy,h) for dx,h in [(-w,.091),(w,.091),(w,top),(-w,top)]]
                   for dy,w,top in [(-.026,.0002,.19),(-.015,.009,.21),(.25,.009,.177),(.38,.001,.095)]],
                (0,0,-1),False,True)
    for i in range(2):
        for j in range(4):
            oval(D,fascia(-1,s*(.014+.027*i),.138+j*.025,.024),(.007,.009,.007),8,4)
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

# Round the lower corners in plan and pull the diffuser forward under the tail.
for obj in bpy.context.scene.objects:
    for v in obj.data.vertices:
        x,y,z=v.co
        a=ease((abs(y)-1.77)/.415)
        if y<0:
            # Sculpt the sockets, deck lip and belt crease across all trim.
            v.co.z+=a*.025*ease((z-.725)/.078)*ease((-y-2.038)/.091)
            r=sqrt((abs(x)-.663)**2+(z-.68)**2)
            v.co.y+=a*(.075*ease((.195-r)/.095)+.016*exp(-((z-.531)/.072)**2))
            v.co.z+=a*.022*ease((z-.727)/.145)*ease((abs(x)-.32)/.31)
            # Roll the outer corners forward and form a lip above the lamps.
            corner=max(0,(abs(x)-.53)/.36)
            v.co.y+=a*(.108*corner**2-.019*ease((z-.699)/.078)*ease((.866-z)/.067))
            v.co.y+=a*(.129*ease((.517-z)/.41)+.034*ease((z-.721)/.101))
        else:
            v.co.y-=a*(.043*ease((.377-z)/.148)-.015*ease((.207-z)/.102))
        v.co.y+=.02816*ease((-y-1.8)/.382)-.005*ease((y-1.8)/.58)
    obj.data.update()

# Join the adjoining painted patches for uninterrupted specular highlights.
import bmesh
body=bpy.data.objects['Body'].data
bm=bmesh.new()
bm.from_mesh(body)
skin=[v for v in bm.verts if all(body.materials[f.material_index]==mats[P] for f in v.link_faces)]
bmesh.ops.remove_doubles(bm,verts=skin,dist=.00001)
corners=[v for v in bm.verts if v.co.y<-1.95 and abs(v.co.x)>.54 and v.co.z>.387
         and not v.is_boundary and all(body.materials[f.material_index]==mats[P] for f in v.link_faces)]
for _ in range(5):
    bmesh.ops.smooth_vert(bm,verts=corners,factor=.4,use_axis_x=True,use_axis_y=True,use_axis_z=True)
bm.to_mesh(body)
bm.free()
body.update()

# Turned parts retain circular sections even on a deeply curved fascia.
for s in (-1,1):
    def bezel(m,x,y,z,profile_points):
        surface(m,[[(s*(x+r*cos(a)),y+d+(.53 if z>.5 else .21)*r*cos(a),z+r*sin(a))
                    for a in span(0,2*pi,72)[:-1]] for r,d in profile_points],(0,-1,0),True,True)
    for material,profile_points in [
        (P,[(.15,.096),(.142,.062),(.135,.019),(.124,.002),(.118,.006),(.116,.023)]),
        (K,[(.116,.023),(.112,.048),(.001,.048)]),
        (D,[(.109,.037),(.105,.022),(.096,.015),(.064,.017),(.054,.03)]),
        (R,[(.098,.017),(.095,.012),(.085,.012),(.081,.016)]),
        (A,[(.057,.029),(.054,.024),(.051,.026)]),
        (B,[(.051,.026),(.043,.027),(.001,.022)])]:
        bezel(material,.663,-2.116,.68,profile_points)
    for material,profile_points in [
        (K,[(.097,.098),(.093,.017),(.001,.017)]),
        (A,[(.079,.066),(.077,-.002),(.071,-.004),(.065,.012)]),
        (S,[(.077,-.002),(.074,-.005),(.071,-.004)])]:
        bezel(material,.438,-2.107,.277,profile_points)
flush('Optics')

for s,lr in [(-1,'L'),(1,'R')]:
    for y,fr in [(1.325,'F'),(-1.325,'R')]:
        track=.8395 if fr=='F' else .8245
        pivot=(s*track,y,.36066)
        def hub(r,d,a):
            return s*(track+d*(.86 if fr=='F' else 1.02)),y+r*1.04539*cos(a),.36066+r*1.04539*sin(a)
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
        for a in span(0,2*pi,6)[:-1]:
            for k in (-1,1):
                spoke=[(.054,.214,.091,.149),(.106,.133,.122,.151),(.196,.061,.15,.227),(.246,.066,.136,.325)]
                surface(A,[[hub(r,d,a+u+shift*k*.69) for u,d in [(-w,h),(w,h),(w,h-.029),(-w,h-.029)]] for r,w,h,shift in spoke],(s,0,0),False,True)
                surface(S,[[hub(r,h+.002,a+u+shift*k*.69) for u in (-w*.59,w*.59)] for r,w,h,shift in spoke],(s,0,0))
            oval(S,hub(.043,.097,a+.575),(.009,.009,.009),8,4)
        for a in span(0,2*pi,14)[:-1]:
            for j in range(3):
                oval(K,hub(.178-j*.019,.05,a+.092*j),(.002,.006,.006),6,4)
        oval(A,hub(0,.093,0),(.009,.023,.023))
        flush('Wheel'+fr+lr,pivot)
        oval(Y,hub(.166,.071,pi),(.026,.037,.091),12,6,.6)
        flush('Pad'+fr+lr,pivot)



import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from vehicle_finish import bake_vehicle
bake_vehicle()
folder=Path(__file__).resolve().parents[1]/'builds/models-0.16'
folder.mkdir(exist_ok=True,parents=True)
bpy.ops.wm.save_as_mainfile(filepath=str(folder/'Iskra.blend'),compress=True)
bpy.ops.export_scene.gltf(filepath=str(Path(__file__).resolve().parents[1]/'assets/Iskra.glb'),
    export_format='GLB',export_vertex_color='ACTIVE',export_yup=True,export_animations=False)
