"""Original Vikhr fastback. Run Blender -b -t 4 -P tools/model_rs.py.
Append -- --clay for three monochrome body previews without export.
Photographs https://newsroom.porsche.com/en/press-kits/718-spyder-cayman-gt4/highlights.html
Visual reference https://www.cgtrader.com/3d-models/car/sport-car/porsche-718-cayman-gt4-2020
Dimensions https://newsroom.porsche.com/dam/jcr%3A2ce145ce-3b81-4e71-be41-2b617187ba6d/S19_2630.pdf
"""
import bpy
import bmesh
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
    if alpha<1:
        m.surface_render_method='BLENDED'
        # Omit the inside face of the far windows. Their studio reflections
        # otherwise blend over the near backlight at three-quarter angles.
        m.use_backface_culling=True
    mats.append(m)
    return len(mats)-1

P=mat('Paint','e94116',.48,.21)
G=mat('Glass','152431',.58,.11,0,.88)
Q=mat('Rear tint','101922',.09,.122,0,.946)
B=mat('Piano black','101317',.32,.19)
I=mat('Projector','151e29',.52,.118)
C=mat('Carbon','23262b',.33,.36)
K=mat('Cavity','060709',0,.75)
R=mat('BrakeLight','ff1021',.18,.21,2.4)
D=mat('Lens','510616',.28,.165,.105)
H=mat('DRL','def6ff',.1,.15,3)
S=mat('Machined alloy','c8cbd0',.87,.24)
A=mat('Titanium','63666a',.78,.31)
F=mat('Forged graphite','444953',.79,.258)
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

def join_panels(mesh):
    # The patch grid has duplicate perimeter vertices where rails meet.
    # Join coincident edges but keep hard folds and gasket reveals sharp.
    bm=bmesh.new()
    bm.from_mesh(mesh)
    bmesh.ops.delete(bm,geom=[v for v in bm.verts if not v.link_faces],context='VERTS')
    bmesh.ops.remove_doubles(bm,verts=bm.verts[:],dist=.000009)
    bm.normal_update()
    for edge in bm.edges:
        if len(edge.link_faces)==2:
            a,b=edge.link_faces
            if a.material_index!=b.material_index or a.normal.dot(b.normal)<.861:
                edge.smooth=False
    bm.to_mesh(mesh)
    bm.free()
    mesh.update()

def flush(name,pivot=(0,0,0)):
    if G in ids:
        # Keep transparent glazing on its own shadow-free draw object.
        glazing=[i for i,k in enumerate(ids) if k in (G,Q)]
        glass=[faces[i] for i in glazing]
        remap={v:i for i,v in enumerate(sorted(set(v for f in glass for v in f)))}
        mesh=bpy.data.meshes.new("Windows")
        mesh.from_pydata([verts[v] for v in remap],[],[[remap[v] for v in f] for f in glass])
        mesh.materials.append(mats[G])
        mesh.materials.append(mats[Q])
        mesh.polygons.foreach_set('material_index',[int(ids[i]==Q) for i in glazing])
        mesh.polygons.foreach_set('use_smooth',[True]*len(glass))
        join_panels(mesh)
        obj=bpy.data.objects.new("Windows",mesh)
        bpy.context.collection.objects.link(obj)
        keep=[i for i,k in enumerate(ids) if k not in (G,Q)]
        for group in (faces,ids,smooth): group[:]=[group[i] for i in keep]
    mesh=bpy.data.meshes.new(name)
    mesh.from_pydata([v-Vector(pivot) for v in verts],[],faces)
    used=sorted(set(ids))
    for k in used: mesh.materials.append(mats[k])
    mesh.polygons.foreach_set('material_index',[used.index(i) for i in ids])
    mesh.polygons.foreach_set('use_smooth',smooth)
    mesh.update()
    if name in ('Shell','Vortex'):
        join_panels(mesh)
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

def rail_curvature(rows):
    # Natural cubic splines. Solve the tridiagonal system once for each
    # guide so the tangent and curvature are continuous across stations.
    n=len(rows)
    step=[b[0]-a[0] for a,b in zip(rows,rows[1:])]
    result=[]
    for column in range(1,len(rows[0])):
        slope=[(b[column]-a[column])/h for a,b,h in zip(rows,rows[1:],step)]
        upper=[0.]*n
        curve=[0.]*n
        for i in range(1,n-1):
            main=2*(step[i-1]+step[i])-step[i-1]*upper[i-1]
            upper[i]=step[i]/main
            curve[i]=(6*(slope[i]-slope[i-1])-step[i-1]*curve[i-1])/main
        for i in range(n-2,0,-1):
            curve[i]-=upper[i]*curve[i+1]
        result.append(curve)
    return list(zip(*result))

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

curvature=rail_curvature(rails)

@lru_cache(None)
def section(y):
    i=next((k for k in range(len(rails)-1) if rails[k+1][0]>=y),len(rails)-2)
    a,b=rails[i:i+2]
    h=b[0]-a[0]
    v=(y-a[0])/h
    u=1-v
    return [u*x+v*z+h*h*((u**3-u)*c+(v**3-v)*d)/6
            for x,z,c,d in zip(a[1:],b[1:],curvature[i],curvature[i+1])]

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

# Side sculpting. Use the same coordinates for the cut in the quarter
# panel and the vertical run of the door seam. Air enters behind the lip
# and the painted ramp rolls back onto the fender toward the rear axle.
def inlet_edge(z):
    t=clamp((z-.254)/.425)
    return -.303-.265*t-.049*sin(pi*t)

def intake(z):
    t=clamp((z-.254)/.425)
    t=t*t*(3-2*t)
    spread=.093+.102*sin(pi*t*.83)
    depth=.089*eased((z-.246)/.154)*eased((.685-z)/.067)
    gap=.008+.041*eased((z-.272)/.151)*eased((.672-z)/.049)
    return spread,depth,gap

def bodyside(y,z):
    w,v,h=shoulder(y,1)
    d=max(0,h-z)
    r=sqrt((abs(y)-1.242)**2+max(0,z-.345)**2)
    belly=eased((.962-abs(y))/.428)
    x=w-.047*eased(d/.59)-.014*eased((.24-z)/.106)
    x+=.005*eased((.448-r)/.065)*eased(d/.064)
    # A shallow waist with a crease running from the door into the intake.
    crease=.658-.012*y-.021*y*y
    x-=belly*eased((z-.217)/.167)*(
        .013*eased((crease-z+.016)/.036)+.023*eased((crease-z)/.175))
    x+=.013*belly*exp(-((z-.186)/.038)**2)
    x+=.013*exp(-((y+.689)/.235)**2)*eased((z-.231)/.145)*eased(d/.131)
    dist=inlet_edge(z)-y
    spread,depth,gap=intake(z)
    # The door bends in ahead of the duct. The trailing lip stands proud
    # so the throat faces oncoming air and fades into the rear haunch.
    lip=eased((dist-.008)/gap)
    ramp=1-eased((dist-.008-gap)/(spread-gap))
    inlet=eased((dist+.166)/.174)
    x+=depth*(.322*ramp*lip-.519*inlet*(1-lip))
    taper=eased((abs(y)-1.67)/.47)
    return x-.021*taper*eased(d/.28),v+(.080 if y<0 else -.029)*taper*eased((.43-z)/.3),z

def flank(y,f):
    low=opening(y)
    return bodyside(y,low+(shoulder(y,1)[2]-low)*f)

# Headlamp opening is part of the fender topology. Its perimeter rails
# are shared with the gasket and reflector instead of floating above paint.
lamp_y=1.865
lamp_length=.198
lamp_lo=lamp_y-lamp_length
lamp_hi=lamp_y+lamp_length
lamp_rows=[lamp_y-lamp_length*cos(a) for a in span(0,pi,50)]
lamp_rows[0]=lamp_lo
lamp_rows[-1]=lamp_hi

def lamp_profile(v):
    return .674-.042*v-.013*v*v,.142*(1+.055*v+.124*v*v)

def lamp_bounds(y):
    f=clamp(.5+(y-lamp_y)/(2*lamp_length))*2-1
    mid,radius=lamp_profile(f)
    half=radius*sqrt(max(0,1-f*f))
    return mid-half,mid+half

def wing_skin(y,x):
    _,a,_,c,_,k,_,w=section(y)
    if x<c:
        return window(y,(x-a)/(c-a))
    if x<k:
        return deck(y,(x-c)/(k-c))
    # Solve the outer shoulder along its actual Bezier rail. The
    # extra samples near the vertical tangent keep the rim continuous.
    lo,hi=0.,1.
    for _ in range(19):
        u=(lo+hi)*.5
        if bez(k,k+(w-k)*.64,w-.004,w,u)<x:
            lo=u
        else:
            hi=u
    return shoulder(y,(lo+hi)*.5)

def front_fender(s):
    def row(y,inner):
        _,a,_,_,_,_,_,w=section(y)
        left,right=lamp_bounds(y)
        if inner:
            return [side(s,wing_skin(y,x)) for x in span(a,left,19)]
        return [side(s,wing_skin(y,right+(w-right)*sin(t))) for t in span(0,pi/2,27)]
    for inner in (True,False):
        surface(P,[row(y,inner) for y in runs[2]],(0,0,1))
    # The centre of the lens is very slightly crowned. Trim and optical
    # rings take the same displacement so none can intersect the cover.
    def lens(u,v,h=0):
        y=lamp_y+lamp_length*v
        mid,radius=lamp_profile(v)
        x=mid+radius*u
        x,q,z=wing_skin(y,x)
        rise=h+.011*max(0,1-u*u-v*v)
        return s*x,q+.37*rise,z+.93*rise
    def outline(r,d):
        return [lens(r*cos(a),r*sin(a),d) for a in span(0,2*pi,100)[:-1]]
    for m,cross in [
            (K,[(1,0),(.988,-.002),(.957,-.002)]),
            (A,[(.957,-.002),(.949,.001),(.939,.001)]),
            (I,[(.939,.001),(.903,.002),(.844,.002)])]:
        surface(m,[outline(r,d) for r,d in cross],(0,1,1),True,True)
    surface(I,[outline(r,.002) for r in span(.844,.001,15)],(0,1,1),True,True)
    # A recessed projector with a silver retaining ring, dark iris and
    # a small bright core. Its axis follows the curvature at this station.
    def optic(a,r,d):
        u=.055+.355*r*cos(a)
        v=-.102+.276*r*sin(a)+.014*u
        return lens(u,v,d)
    for m,cross in [
            (B,[(1,.002),(.922,.006)]),
            (A,[(.922,.006),(.883,.009),(.804,.009)]),
            (K,[(.804,.009),(.657,.007)]),
            (S,[(.657,.007),(.612,.009)]),
            (I,[(.612,.009),(.43,.012),(.276,.013)]),
            (H,[(.276,.013),(.001,.014)])]:
        surface(m,[[optic(a,r,d) for a in span(0,2*pi,44)[:-1]] for r,d in cross],(0,1,1),True,True)
    # Four small flat optics angle forward independently of the steep
    # inside curve. Each sits in its own tapered dark recess.
    for i in (-1,1):
        for j in (-1,1):
            center=Vector(lens(i*.449+.052,j*.391-.033,.0055))
            def module(t,u,d):
                return center+Vector((s*(.023*t+.002*u),-.003*t+.007*u+.63*d,.002*t-.005*u+.79*d))
            rim=[(-1,-.72),(-.86,-1),(.89,-1),(1,-.77),(1,.72),(.88,1),(-.88,1),(-1,.72)]
            for m,parts in [(B,[(1.14,-.014),(1.095,.001)]),
                            (A,[(1.095,.001),(.927,.0022)]),
                            (H,[(.927,.0022),(.001,.0022)])]:
                direction=(-s,-.45,.64) if m==B else (0,1,1)
                surface(m,[[module(t*r,u*r,d) for t,u in rim] for r,d in parts],direction,True,True)

arcs=[[e*1.242+.376*sin(a) for a in span(-pi/2,pi/2,40)] for e in (-1,1)]
runs=[span(-2.14,-1.618,22),span(-.866,.866,72),span(1.618,lamp_lo,5)[:-1]+lamp_rows+span(lamp_hi,2.19,15)[1:]]
ys=runs[0][:-1]+arcs[0][:-1]+runs[1][:-1]+arcs[1][:-1]+runs[2]
ts=span(0,.56,19)[:-1]+span(.56,.72,10)[:-1]+span(.72,.82,6)[:-1]+span(.82,1,13)
fs=span(0,1,21)
# A continuous floor with returns at the wheel wells and each axle.
pan=[(-2.039,.612,.112),(-1.916,.713,.112),(-1.62,.755,.108),
     (-1.615,.554,.108),(-.867,.554,.108),(-.865,.739,.106),
     (.865,.739,.106),(.867,.554,.108),(1.615,.554,.108),
     (1.62,.768,.108),(1.883,.748,.107),(1.951,.688,.108),(2.074,.56,.109)]
surface(K,[[(-w,y,z+.171)]+[(x,y,z) for x in span(-w,w,18)]+[(w,y,z+.171)]
           for y,w,z in pan],(-1,0,0),False)
for y,w,z in [pan[0],pan[-1]]:
    surface(K,[[(x,y,h) for x in span(-w,w,18)] for h in (z,z+.171)],(0,y,0))

for s in (-1,1):
    # The corner fillets flow into the roof rails. Split the dark frit
    # from the glass, preserving identical vertices along the boundary.
    panes=[(-2.14,-1.38,P),(-1.38,-1.315,B),(-1.315,-.62,G),
           (-.62,-.577,B),(-.577,.093,P),(.093,.14,B),
           (.14,.621,G),(.621,.688,B),(.688,2.19,P)]
    corners=[(-1.38,.096),(-.577,-.115),(.093,.126),(.688,-.092)]
    points=[y+width*(1-cos(a)) for y,width in corners for a in span(0,pi/2,10)]
    for lo,hi,m in panes:
        path=sorted(set([lo,hi]+[y for y in ys+points if lo+.00001<y<hi-.00001]))
        def section_row(y,i,n):
            extent=.956
            for y0,width in corners:
                part=(y-y0)/width
                if -.167<part<1.0:
                    arc=1-sqrt(1-clamp(1-part)**2)
                    extent-=.138*arc*eased((part+.167)/.167)
            div=[0,extent-.03,extent,1]
            return [side(s,crown(y,u)) for u in span(div[i],div[i+1],n)]
        for i,metal in enumerate([m,B if m==G else m,P]):
            # The engine cover has darker glass to subdue the bands where
            # the two transparent panes overlap around the seat headrests.
            finish=Q if metal==G and hi<0 else metal
            surface(finish,[section_row(y,i,[26,3,7][i]) for y in path],(0,0,1))
    # Round off the corners of the quarterlight within the same surface
    # as the pillar. A narrow reveal follows the recessed glass all around.
    def bounds(y):
        rear=clamp((-.50-y)/.452)
        front=clamp((y-.34)/.22)
        top=.084+.095*rear**2+.081*front**2
        base=.932-.398*rear**2-.125*front**2
        for frac in [clamp((-.894-y)/.058),clamp((y-.513)/.047)]:
            trim=(base-top-.104)*.5*(1-sqrt(1-frac**2))
            top+=trim
            base-=trim
        return top,base
    tips=[a+dirn*r*(1-cos(t)) for a,dirn,r in [(-.952,1,.058),(.56,-1,.047)] for t in span(0,pi/2,12)]
    for lo,hi,m in [(-2.14,-.952,P),(-.952,-.935,B),(-.935,-.553,G),(-.553,-.511,B),(-.511,.536,G),(.536,.56,B),(.56,1.618,P)]:
        path=sorted(set([lo,hi]+[y for y in ys+tips if lo+.00001<y<hi-.00001]))
        for i,metal in enumerate([P,B,m,B,P] if m!=P else [P]*5):
            def quarter(y,f):
                a,b=bounds(y)
                div=[0,a,a+.036,b-.036,b,1]
                u=div[i]+f*(div[i+1]-div[i])
                # Keep the roof and shoulder boundaries on their exact rails.
                lean=.084*(u-.48)*sin(pi*u)**.52*eased((.309-abs(y+.532))/.207)
                x,q,z=window(y+lean,u)
                depth=.007*eased((u-a)/.036)*eased((b-u)/.036)*eased((y+.952)/.017)*eased((.56-y)/.024)
                return side(s,(x-depth,q,z-.003*depth/.007))
            surface(metal,[[quarter(y,f) for f in span(0,1,[5,2,8,2,5][i])] for y in path],(s,0,.15))
    surface(P,[[side(s,skin(y,t)) for t in ts if t>=.72] for y in ys if y<=1.618001],(0,0,1))
    front_fender(s)
    surface(P,[[side(s,flank(y,f)) for f in fs] for y in ys if y<=-.86599],(s,0,0))
    surface(P,[[side(s,flank(y,f)) for f in fs] for y in ys if y>=.86599],(s,0,0))
    # More rows at the upper and lower folds, and columns aligned with
    # the curved reveal: no rectangular patch laid over the painted door.
    def blade(z,i):
        cut=inlet_edge(z)
        spread,depth,gap=intake(z)
        edges=[-.866,cut-spread-.008,cut-gap-.008,cut-.008,cut+.031,.866]
        return [side(s,bodyside(y,z)) for y in span(edges[i],edges[i+1],[8,12,8,4,43][i])]
    for i in range(5):
        for lo,hi,n in [(.135,.275,13),(.275,.345,6),(.345,.598,19),(.598,.66,9),(.66,.711,8)]:
            mat_id=K if i==2 and lo in (.275,.345,.598) else P
            surface(mat_id,[blade(z,i) for z in span(lo,hi,n)],(s,0,0))
    surface(P,[[side(s,bodyside(y,z)) for z in span(.711,shoulder(y,1)[2],5)] for y in runs[1]],(s,0,0))
    for run in (runs[0],runs[2]):
        surface(P,[[side(s,bodyside(y,z)) for z in span(.135,.345,9)] for y in run],(s,0,0))
    for arc in arcs:
        leg=span(.135,.275,13)[:-1]+span(.275,.345,6)
        start=leg if arc[0]>0 else span(.135,.345,9)
        finish=leg if arc[-1]<0 else span(.135,.345,9)
        edge=[bodyside(arc[0],z) for z in start[:-1]]
        edge+=[flank(y,0) for y in arc]
        edge+=[bodyside(arc[-1],z) for z in reversed(finish[:-1])]
        tube(P,[side(s,p) for p in edge],.0032,8)
        surface(K,[[side(s,p,d) for d in (0,-.339)] for p in edge],(0,0,-1))
        surface(K,[[side(s,(.55,y,z)) for z in (.135,opening(y)+.002)] for y in arc],(s,0,0))
    # Rolled side skirt, closed at the wheel wells.
    for m,cross in [(C,[(-.16,.11),(.041,.11),(.047,.122)]),
                    (P,[(.047,.122),(.047,.134),(.031,.153),(-.043,.182)])]:
        surface(m,[[side(s,(.803-.017*cos(3*y)+dx,y,z)) for dx,z in cross]
                   for y in span(-.866,.866,34)],(s,0,-.5))
    for y in (-.866,.866):
        surface(K,[[side(s,(.803-.017*cos(3*y)+dx,y,z)) for dx in (-.16,w)]
                   for z,w in [(.11,.041),(.122,.047),(.134,.047),(.153,.031),(.182,-.043)]],(0,y,0))
    # Clamshell shut lines and door perimeter.
    # Taper the luggage lid above the nose.
    line=[side(s,crown(y,.98-.111*(y-.688))) for y in span(.688,1.888,60)]
    line+=[side(s,crown(1.888+.154*sin(a),.602+.245*cos(a))) for a in span(0,pi/2,20)[1:]]
    line+=[side(s,crown(2.042+.025*(1-u*u),.602*u)) for u in span(1,0,20)[1:]]
    tube(K,line,.0022)
    # Hatch seam follows the backlight before turning around the uprights.
    tube(K,[side(s,window(y,.095+.29*eased((-y-1.305)/.48))) for y in span(-.58,-2.14,84)],.003)
    for y,end in [(.52,.675),(-.51,-.563)]:
        line=[side(s,window(y,t)) for t in span(.927,1,7)]
        line+=[side(s,skin(y+(end-y)*u,.72+.28*u)) for u in span(0,1,34)[1:]]
        tube(K,line,.0025)
    path=[(.675,shoulder(.675,1)[2]),(.703,.69),(.725,.621),(.735,.536),(.729,.411),(.72,.291)]
    path+=[(.682+.038*cos(a),.291-.038*sin(a)) for a in span(0,pi/2,9)[1:]]
    path+=[(y,.253) for y in span(.681,-.118,22)]
    path+=[(bez(-.118,-.327,-.36,inlet_edge(.36)+.001,t),bez(.253,.253,.309,.36,t)) for t in span(0,1,24)[1:]]
    path+=[(inlet_edge(z)+.001,z) for z in span(.364,.672,26)]
    path+=[(-.568,.698),(-.563,shoulder(-.563,1)[2])]
    seam=[side(s,bodyside(a+(b-a)*t,c+(d-c)*t),.00024)
          for (a,c),(b,d) in zip(path,path[1:]) for t in span(0,1,3)[:-1]]
    seam.append(side(s,bodyside(*path[-1])))
    tube(K,seam,.00207,8)
    # Flush pull in a tapered recess.
    for m,dx,sz,z in [(B,.002,.018,.699),(P,.007,.015,.705)]:
        oval(m,side(s,bodyside(-.402,z),dx),(.011,.109,sz),28,10,.78)
    # Swept mirror housings, with a planar rear-facing reflector inside
    # a stepped rim. A tapered socket carries the glass at the door belt.
    def mirror(a,y,r):
        x=.882+.115*r*cos(a)
        h=sin(a)*r
        return s*x,y+.022*r*cos(a),.943+(.064 if h>0 else .043)*h
    pod=[(.351,.871),(.354,.957),(.371,.997),(.409,1),(.45,.927),
         (.481,.775),(.507,.534),(.523,.251),(.526,.003)]
    for lo,hi,m in [(0,pi,P),(pi,2*pi,B)]:
        surface(m,[[mirror(a,y,r) for a in span(lo,hi,28)] for y,r in pod],(s*cos(lo),0,0))
    for m,cross in [(K,[(.351,.871),(.349,.806),(.356,.773)]),
                    (A,[(.356,.773),(.353,.53),(.351,.001)])]:
        surface(m,[[mirror(a,y,r) for a in span(0,2*pi,56)[:-1]]
                   for y,r in cross],(0,-1,0),True,True)
    socket=[(.787,.428,.802,.066,.028),(.808,.43,.847,.057,.024),
            (.837,.426,.886,.041,.016),(.862,.419,.913,.046,.017)]
    surface(B,[[(s*(x+w*cos(a)),y+l*sin(a),z-w*.52*cos(a)) for a in span(0,2*pi,20)[:-1]]
               for x,y,z,l,w in socket],(s,0,0),True,True)

    # Two parked wipers on the curved windscreen with offset hinge arms.
    def wiper(u,travel,depth):
        p=Vector(side(s,crown(.576-.035*travel+.024*u,u)))
        return p+Vector((0,.63*depth,.78*depth))
    tube(B,[wiper(u,0,.009) for u in span(.047,.906,26)],.005,8)
    tube(C,[wiper(.806,-1,.012),wiper(.734,-.77,.017),wiper(.424,0,.016)],.007,8)
    oval(B,wiper(.424,0,.014),(.03,.012,.009),14,6,.68)

flush('Shell')
for s in (-1,1):
    # Headliner and pillar backs keep the bright reverse of the roof
    # and the opposite quarter from reflecting through the backlight.
    def lining(p):
        return s*(p[0]*.987),p[1],p[2]-.012
    surface(L,[[lining(crown(y,u)) for u in span(0,1,16)]
               for y in span(-.584,.108,23)],(0,0,-1))
    for a,b in [(-1.39,-.924),(.56,.677)]:
        surface(K,[[lining(window(y,u)) for u in span(0,1,9)]
                   for y in span(a,b,13)],(-s,0,0))
    surface(L,[[lining(window(y,u)) for u in [.942,1]]
               for y in span(-.924,.56,36)],(-s,0,0))
    # bucket seat with harness slots, bolster and piping
    oval(L,(s*.36,-.347,.877),(.213,.081,.204),20,10,.56)
    oval(C,(s*.36,-.381,1.106),(.121,.065,.09),16,8,.64)
    for k in (-1,1):
        oval(K,(s*.36+k*.082,-.418,1.004),(.048,.019,.026))
        oval(B,(s*.36+k*.2,-.282,.829),(.061,.108,.178))
# Lined cockpit tub and rear parcel shelf
surface(K,[[(.737*t,y,.817-.032*t*t) for t in span(-1,1,24)] for y in span(-1.215,.63,28)],(0,0,1))
# Sweep the engine cover into the parcel shelf beneath the backlight.
shelf=[(-1.33,.931),(-1.278,.972),(-1.165,.991),(-.863,1.005),
       (-.697,1.041),(-.619,1.033),(-.594,.998),(-.584,.814)]
surface(C,[[(u*.579,y,z-.076*u**4) for u in span(-1,1,36)]
           for y,z in shelf],(0,0,1))
for s in (-1,1):
    surface(K,[[(s*.579,y,h) for h in (.777,z-.076)] for y,z in shelf[:-1]],(s,0,0))
    for i in range(5):
        y=-.884-i*.051
        tube(B,[(s*.574*u,y,1.009+i*-.0024-.076*u**4) for u in span(.245,.826,12)],.004)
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
        roll=clamp((h-z)/(.122 if e>0 else .158))
        bow=(.021 if e>0 else .033)*roll*(2-roll)-(.057 if e>0 else .069)*lower
        if e<0:
            # Raised impact beam around the recessed number plate.
            bow+=.029*eased((.594-z)/.079)*eased((z-.27)/.079)
            notch=.46-.485*(z-.33)-.019*eased((z-.477)/.052)
            bow-=.032*eased((notch-x)/.062)*eased((.539-z)/.05)*eased((z-.314)/.049)
            bow-=.017*eased((z-.55)/.06)*eased((.757-z)/.037)
        return s*(x+inset*t**4),v+e*(bow*(1-t**4)+d*(1-.82*t**8)),z
    for s in (-1,1):
        if e<0:
            # Finer transverse stations through the number plate emboss.
            # Separate the ledge and bumper shoulder with aligned rings.
            across=span(0,.558,51)[:-1]+span(.558,.857,19)[:-1]+span(.857,1,15)
            lower=span(.135,.309,10)[:-1]+span(.309,.545,32)[:-1]
            rows=[[fascia(t,z) for t in across] for z in lower]
            rows+=[[fascia(t,.545+(skin(end,t)[2]-.545)*f) for t in across] for f in span(0,1,17)]
            surface(P,rows,(0,-1,0))
        def splitter(t,z,d):
            x,v,h=fascia(t,.135)
            return x+s*t*d*.348,v+e*d*(1-t**4),z
        if e>0:
            lip=[(.151,0),(.137,.065),(.113,.0747),(.108,-.14)]
            surface(C,[[splitter(t,z,d) for t in ts] for z,d in lip],(0,e,0))
            surface(C,[[side(s,bodyside(y,.135),d*.348)[:2]+(z,) for z,d in lip]
                       for y in span(1.618,2.19,40)],(s,0,0))
        else:
            # Close the bottom of the rear valance continuously into both quarters.
            hem=[(.135,0),(.121,-.003),(.112,-.017),(.11,-.13)]
            surface(P,[[fascia(t,z,d) for t in ts] for z,d in hem],(0,-1,0))
            surface(P,[[side(s,bodyside(y,.135),d)[:2]+(z,) for z,d in hem]
                       for y in span(-2.14,-1.618,29)],(s,0,-1))
        if e==1:
            # Draw the entire nose as contiguous sections. Concave returns
            # around the radiator and brake ducts continue into the bumper.
            def boundaries(z):
                c=.512-.145*clamp((z-.167)/.151)-.027*eased((z-.292)/.025)
                a=.644-.154*eased((z-.156)/.228)+.035*eased((z-.382)/.033)
                b=.901+.037*eased((z-.167)/.101)-.034*eased((z-.355)/.06)
                return c,a,b
            def offset(t,z):
                c,a,b=boundaries(z)
                if t<(a+c)*.5:
                    dist=min((c-t)*.734,z-.144,.314-z)
                else:
                    dist=min((t-a)*.717,(b-t)*.605,z-.164,.411-z)
                lip=.011*eased((dist+.022)/.022)-.068*eased(dist/.032)
                return lip*eased((.419-z)/.008)*eased((z-.135)/.009)*eased((.951-t)/.013)
            def radiators(z):
                c,a,b=boundaries(z)
                strips=[(0,c-.054,21),(c-.054,c,6),
                        (c,a,10),(a,a+.058,6),(a+.058,b-.06,22),
                        (b-.06,b,6),(b,.951,5)]
                return [t for a0,b0,n in strips for t in span(a0,b0,n)[:-1]]+[.951]
            heights=[.135,.14,.144,.147,.152,.158,.164,.17,.176,.182,.188,.196]
            heights+=span(.203,.279,8)+span(.282,.314,6)+span(.32,.373,6)+span(.379,.411,7)+[.415,.419]
            first=len(ids)
            stations=[radiators(z) for z in heights]
            surface(P,[[fascia(t,z,offset(t,z)) for t in row] for row,z in zip(stations,heights)],(0,1,0))
            count=len(stations[0])-1
            for i,z in enumerate(heights[:-1]):
                for j in range(count):
                    central=j<27 and .144<=z<.314
                    side_duct=37<=j<71 and .164<=z<.411
                    if central or side_duct:
                        rim=(central and (j>21 or z<.17 or z>=.288)) or (
                            side_duct and (j<43 or j>=65 or z<.188 or z>=.384))
                        ids[first+i*count+j]=C if rim else K
            surface(P,[[fascia(t,.419+f*(skin(end,t)[2]-.419))
                       for t in stations[-1]] for f in span(0,1,9)],(0,1,0))
            surface(P,[[fascia(t,.135+f*(skin(end,t)[2]-.135))
                       for t in span(.951,1,9)] for f in span(0,1,27)],(0,1,0))
            for j in range(6):
                z=.173+j*.022
                c,_,_=boundaries(z)
                tube(C,[fascia(t,z,-.038) for t in span(0,c-.026,24)],.003)
            for j in range(9):
                z=.192+j*.019
                _,a,b=boundaries(z)
                tube(C,[fascia(t,z,-.038) for t in span(a+.026,b-.036,24)],.0024)
            for j in range(13):
                tube(C,[fascia(.654+.019*j,z,-.042) for z in span(.191,.35,9)],.0019)
            # Narrow DRLs are supported inside the upper lips of the ducts.
            surface(B,[[fascia(t,z-.009*t*t,d) for t in span(.544,.882,33)]
                       for z,d in [(.355,-.065),(.358,-.013),(.384,-.012),(.402,-.026)]],(0,1,0))
            for m,r,d in [(B,.015,-.012),(H,.005,.003)]:
                tube(m,[fascia(t,.375-.009*t*t,d) for t in span(.548,.881,30)],r,12)
        else:
            if s==1:
                oval(C,(0,-2.178,.432),(.276,.015,.076),36,12,.24)
                oval(K,(0,-2.19,.432),(.265,.013,.067),36,12,.24)
            oval(A,(s*.238,-2.204,.432),(.006,.004,.006),8,4)
            # Smoked lens caps wrap around the quarters. Keep both red
            # guides separate to retain the low-intensity rear signature.
            surface(B,[[fascia(t,z+.009*t*t,.016) for t in span(0,.558,41)] for z in span(.643,.697,7)],(0,-1,0))
            surface(P,[[fascia(t,z-.012*t*t,d*(1-eased((t-.413)/.118))) for t in span(0,.531,38)] for z,d in [
                (.698,.003),(.713,.025),(.733,.028),(.743,.022),(.756,-.005)]],(0,-1,0))
            tube(K,[fascia(t,.559+.035*t**5,.002) for t in span(0,.963,64)],.0021)
            tube(K,[fascia(.622,z,.003) for z in span(.753,.722,9)],.0022)
            def tail(a,r,d):
                u=cos(a)*r
                v=sin(a)*r
                u*=max(.0001,abs(u))**(-.32)
                v*=max(.0001,abs(v))**(-.299)
                t=.735+.242*u+.021*v
                z=.659+.009*u+.069*v*(1+.093*u)
                return fascia(t,z,(d+.009*(1-r*r))*(1-.4*t**4))
            for m,cross in [(K,[(1,.001),(.985,.008),(.936,.009)]),
                            (B,[(.936,.009),(.881,.012),(.824,.013)]),
                            (D,[(r,.014) for r in span(.824,.001,14)])]:
                surface(m,[[tail(a,r,d) for a in span(0,2*pi,84)[:-1]] for r,d in cross],(0,e,0),True,True)
            def tail_strip(t,f,d):
                z=.659+.013*eased((t-.549)/.375)
                return fascia(t,z+f,(d-.006*((t-.739)/.199)**2)*(1-.4*t**4))
            for m,lo,hi,d in [(B,-.022,.021,.027),(R,-.006,.005,.031),(R,.009,.013,.031)]:
                surface(m,[[tail_strip(t,f,d) for t in span(.548,.922,48)]
                           for f in span(lo,hi,4)],(0,-1,0))
            for j in range(12):
                a=.597+.024*j
                tube(D,[tail_strip(t,-.028,.026) for t in span(a,a+.018,3)],.004,6)
            # Low reflectors above the diffuser.
            for m,w,d in [(B,.011,.008),(D,.007,.017)]:
                tube(m,[fascia(t,.337+.004*t*t,d) for t in span(.613,.923,38)],w,10)
            # Moulded diffuser follows the rising rear corners. Recess each
            # exhaust into a shallow carbon surround between the vertical vanes.
            def valance(t,z,d):
                cut=eased((t-.666)/.216)
                height=z-(.122*cut-.011*t*t)*eased((z-.116)/.182)
                # Central tunnel has a recessed throat behind a rolled lip.
                tunnel=eased((.282-t)/.088)
                reach=eased((z-.133)/.061)*eased((.279-z)/.041)
                return fascia(t,height,d*(1-.68*cut)-.059*tunnel*reach)
            cross=[(.107,-.173),(.109,.092),(.13,.095),(.176,.081),(.235,.062),
                   (.276,.052),(.293,.043),(.301,.031),(.306,-.003)]
            surface(C,[[valance(t,z,d) for t in span(0,.859,92)] for z,d in cross],(0,e,0))
            surface(C,[[valance(.859+q*.029,z,d+(-.042-d)*q)
                       for q in span(0,1,6)] for z,d in cross[1:]],(s,-1,0))
            tube(B,[valance(t,.295,.042) for t in span(0,.856,75)],.004,9)
            # A recessed horizontal slot and paired strakes interrupt the
            # flat centre section between the exhaust exits.
            surface(K,[[valance(t,z,d) for t in span(0,.227,26)] for z,d in [
                (.195,.080),(.218,.075),(.239,.066),(.255,.062)]],(0,-1,0))
            for z,d in [(.197,.082),(.225,.079),(.254,.066)]:
                tube(F,[valance(t,z,d) for t in span(0,.224,21)],.004,8)
            for x in [.069,.133]:
                blade_sections=[(.099,-2.208,-2.125),(.108,-2.211,-2.109),
                                (.158,-2.208,-2.142),(.193,-2.175,-2.164)]
                surface(F,[[(s*x+dx,y,z) for dx,y in [(-.004,a),(.004,a),(.004,b),(-.004,b)]]
                           for z,a,b in blade_sections],(0,-1,0),False,True)
            # Vertical blades continue below the floor behind the centre section.
            for x in [.192,.478]:
                shift=.021*eased((x-.192)/.286)
                path=[(-2.218,.09),(-2.227,.129),(-2.21,.19),(-2.164,.266),
                      (-2.083,.22),(-1.868,.151),(-1.868,.089)]
                surface(C,[[(s*x+dx,y+shift,z) for y,z in path] for dx in (-.005,.005)],(0,-1,0),False,True)
                for dx in (-.005,.005):
                    surface(C,[[(s*x+dx,y+shift,z) for y in (a,b)] for z,a,b in [
                        (.09,-2.218,-1.868),(.129,-2.227,-1.868),(.19,-2.21,-1.978),
                        (.22,-2.192,-2.083),(.266,-2.164,-2.163)]],(dx,0,0))
            for t in (.637,.679,.716):
                surface(B,[[valance(t+dt,z,d) for dt,d in [(-.008,.035),(-.003,.087),(.003,.087),(.008,.035)]]
                           for z in span(.118,.268,9)],(0,-1,0))
            def tip(a,r,y):
                return s*(.334+r*cos(a)),y+.015*r*cos(a),.198+.955*r*sin(a)
            for m,cross in [(C,[(.076,-2.094),(.074,-2.18),(.071,-2.211)]),
                            (A,[(.071,-2.211),(.068,-2.216),(.064,-2.216),(.061,-2.21)]),
                            (K,[(.061,-2.21),(.059,-2.198),(.001,-2.198)])]:
                surface(m,[[tip(a,r,y) for a in span(0,2*pi,48)[:-1]]
                           for r,y in cross],(0,-1,0),True,True)
            # U-shaped return above each opening.
            path=[(.236,-2.209,.109),(.244,-2.193,.229),(.256,-2.191,.264),
                  (.272,-2.192,.278),(.41,-2.181,.278),(.427,-2.181,.267),
                  (.442,-2.183,.222),(.454,-2.195,.106)]
            surface(B,[[(s*x,y+d,z) for d in (.003,.048)] for x,y,z in path],(0,-1,0))
            tube(C,[(s*x,y,z) for x,y,z in path],.008,10)

# custom lettering on plate
for x,paths in [(-.094,[[(0,0),(0,1),(.85,1),(1,.83),(1,.61),(.85,.47),(0,.47)],[(.46,.47),(1,0)]]),(.002,[[(1,1),(.16,1),(0,.85),(0,.59),(.14,.51),(.85,.51),(1,.38),(1,.14),(.86,0),(0,0)]])]:
    for path in paths:
        tube(S,[(x+.078*u+.018*v,-2.205,.399+.066*v) for u,v in path],.007)
# Low, swept wing on triangular twin supports. End caps curl down from
# the painted upper surface rather than standing above the aerofoil.
for s in (-1,1):
    for path in [[(-2.011,.823),(-2.031,.917),(-2.088,1.036)],
                 [(-1.865,.826),(-1.932,.928),(-1.981,1.034)],
                 [(-1.977,.826),(-2.003,.927),(-1.992,1.037)]]:
        tube(C,[(s*.451,y,z) for y,z in path],.011,10)
    oval(B,(s*.451,-1.935,.823),(.038,.112,.013),18,6,.45)
    oval(C,(s*.451,-2.035,1.036),(.026,.106,.012),20,6,.51)
    outline=[(-2.194,1.085),(-2.157,1.042),(-2.108,.995),
             (-2.008,.991),(-1.966,1.007),(-1.904,1.051),(-1.899,1.068),
             (-1.949,1.079),(-2.067,1.086)]
    surface(P,[[(s*x,-2.033+(y+2.033)*r,1.041+(z-1.041)*r) for y,z in outline]
               for x,r in [(.777,.001),(.777,.905),(.784,1),(.794,.956),(.797,.864),(.797,.001)]],
            (-s,0,0),True,True)
section_wing=[(-2.215,1.081),(-2.196,1.078),(-2.069,1.063),(-1.962,1.061),
              (-1.926,1.055),(-1.916,1.049),(-1.931,1.041),(-1.987,1.037),
              (-2.056,1.041),(-2.205,1.069),(-2.215,1.071)]
surface(P,[[(x,y+.039*x*x,z+.011*x*x) for y,z in section_wing]
           for x in span(-.785,.785,40)],(0,0,1),True,True)
flush('Vortex')

for s,lr in [(-1,'L'),(1,'R')]:
    for y,fr in [(1.27,'F'),(-1.27,'R')]:
        pivot=(s*.809,y,.345)
        def hub(r,d,a):
            return s*(.809+d),y+r*cos(a),.345+r*sin(a)
        def lathe(m,points,out,n=56):
            surface(m,[[hub(r,d,a) for a in span(0,2*pi,n)[:-1]] for r,d in points],out,True,True)
        # Rounded shoulder and sidewall bead on a staggered pair of tyres.
        lathe(T,[(.248,.132),(.256,.139),(.269,.145),(.284,.1475),
                 (.302,.146),(.317,.141),(.329,.134),(.337,.125),
                 (.343,.113),(.345,.099),(.345,-.099),(.342,-.116),
                 (.333,-.127),(.316,-.136),(.27,-.139),(.24,-.125),
                 (.24,.124),(.248,.132)],(s,0,0),76)
        for d in [-.073,-.025,.025,.073]:
            lathe(K,[(.3455,d-.005),(.3455,d+.005)],(0,1,0),76)
        for r,d in [(.265,.145),(.284,.1475),(.308,.144)]:
            lathe(T,[(r-.0016,d-.001),(r,d+.0016),(r+.0016,d-.001)],(s,0,0),76)
        lathe(F,[(.231,.123),(.24,.143),(.248,.147),(.257,.143),(.258,-.124),(.235,-.127),(.231,.123)],(s,0,0),72)
        lathe(A,[(.247,.147),(.251,.148),(.253,.146)],(s,0,0),72)
        # Recessed rotor, vanes, hub and wheel bolts.
        lathe(C,[(.001,.051),(.197,.051),(.203,.047),(.203,.03),(.001,.03)],(s,0,0),68)
        lathe(A,[(.105,.052),(.193,.052)],(s,0,0),68)
        lathe(B,[(.001,.087),(.069,.087),(.088,.063),(.088,.052)],(s,0,0))
        lathe(F,[(.001,.11),(.035,.111),(.062,.103),(.073,.092),(.076,.067)],(s,0,0))
        lathe(A,[(.027,.112),(.03,.113),(.032,.111)],(s,0,0))
        # Five paired forged spokes. Section thickness falls toward the
        # lip and the two machined facets converge at the hub.
        for a in span(0,2*pi,5)[:-1]:
            for k in (-1,1):
                def spoke(t,u,depth):
                    r=.055+.19*t
                    offset=.118+.129*eased(t/.83)-.036*eased((t-.81)/.19)
                    width=.0103+.0038*eased((.3-t)/.3)+.004*eased((t-.84)/.16)
                    h=.1+.045*(1-(1-t)**3)+.008*sin(pi*t)
                    return hub(r,h-depth,a+k*offset+u*width/r)
                cross=[(-1,.035),(-1,.007),(-.78,.001),(-.27,0),
                       (.27,0),(.78,.001),(1,.007),(1,.035)]
                surface(F,[[spoke(t,u,d) for u,d in cross] for t in span(0,1,13)],(s,0,0),True,True)
                surface(A,[[spoke(t,u,-.0006) for u in (-.62,.62)] for t in span(.074,.978,13)],(s,0,0))
            oval(K,hub(.047,.107,a+.628),(.006,.013,.013),12,5)
            oval(A,hub(.047,.111,a+.628),(.007,.009,.009),8,5,.75)
        for a in span(0,2*pi,17)[:-1]:
            for j in range(4):
                p=Vector(hub(.181-j*.018,.0535,a+.088*j))
                surface(K,[[p+Vector((0,r*cos(u),r*sin(u))) for u in span(0,2*pi,7)[:-1]]
                           for r in (.004,.00001)],(s,0,0),True,True)
        oval(F,hub(0,.111,0),(.005,.026,.026))
        flush('Wheel'+fr+lr,pivot)
        oval(Y,hub(.159,.066,pi),(.025,.038,.099),20,8,.64)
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
            fender=eased((y-1.21)/.489)*(1-eased((y-1.91)/.235))
            p.z+=.038*fender*exp(-((x-.538)/.127)**2)*eased((z-.451)/.105)
            p.z+=.018*exp(-((y-1.355)/.439)**2)*eased((x-.459)/.247)*eased((z-.708)/.145)
            # Give the rear valance a rising lower edge behind the tyre.
            p.z+=.124*eased((-y-1.631)/.423)*eased((x-.459)/.315)*(1-eased((z-.125)/.303))
            ducktail=eased((-y-1.991)/.147)*(1-eased((x-.362)/.171))*eased((z-.696)/.064)*(1-eased((z-.832)/.09))
            p.z+=.023*ducktail
            p.y-=.028*ducktail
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
            p.x*=.822 if obj.location.y>0 else .907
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
folder=root/'builds/models-0.17'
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
