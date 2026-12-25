"""The bio: eight plinths, one real result on each. The four wins stand at the back. A ball hops round all of them and ends in an infinite loop."""
from kit import *
from s_tokens import poly,crest
W_,D_=2.95,2.1; A_=1.12
# (x, y, height) in the order: flag, 9, 16+, loop, cup, cup, cup, medal
ROW=[(-4.8+i*3.2,0,1.85) for i in range(4)]+[(-4.8+i*3.2,3.3,5.0) for i in range(4)]
QUAD=[(-1.6,3.3,5.0),(1.6,3.3,5.0),(-1.6,0,1.85),(1.6,0,1.85),(-1.6,9.9,11.3),(1.6,9.9,11.3),(-1.6,6.6,8.15),(1.6,6.6,8.15)]
TOPS=[2.35,2.05,2.05,None,2.05,2.05,2.05,2.15]   # where the ball lands above each plinth
def loop(t): d=1+math.sin(t)**2; return A_*math.cos(t)/d,1.35*A_*math.sin(t)*math.cos(t)/d
def number(s,x,y,z,size=2.75,m=None):
    o=txt(s,'vt',size,(x,y,z),FRONT,m or cream(),ext=.2,ay='BOTTOM_BASELINE'); o.data.bevel_depth=.025; o.data.bevel_resolution=2; return o
def gold(): return mat('gold','#F4C04A',.24,metal=.55,coat=.5)
def cup(x,y,z,m,ribbon):
    g=grp((x,y,z)); cyl(.62,.3,(0,0,.15),ink(),r=.05,parent=g); cyl(.4,.14,(0,0,.36),m,r=.04,parent=g); cyl(.12,.42,(0,0,.58),m,r=0,parent=g)
    prof=[(.12,.7),(.42,.86),(.62,1.12),(.7,1.45),(.74,1.86),(.8,1.9),(.8,1.98),(.7,1.98),(.64,1.5),(.5,1.2),(.0,1.05)]; n=64; me=bpy.data.meshes.new('cup'); vs=[(r*math.cos(i*math.tau/n),r*math.sin(i*math.tau/n),h) for r,h in prof for i in range(n)]
    me.from_pydata(vs,[],[(j*n+i,j*n+(i+1)%n,(j+1)*n+(i+1)%n,(j+1)*n+i) for j in range(len(prof)-1) for i in range(n)]); o=bpy.data.objects.new('cup',me); me.materials.append(m); link(o,g)
    bm=bmesh.new(); bm.from_mesh(me); bmesh.ops.recalc_face_normals(bm,faces=bm.faces); bm.to_mesh(me); bm.free()
    for p in me.polygons: p.use_smooth=True
    for s in(-1,1): tube([(s*.66,0,1.72),(s*1.02,0,1.76),(s*1.06,0,1.3),(s*.56,0,1.08)],.065,m,False,g)
    star=[((.27 if i%2==0 else .115)*math.sin(i*math.pi/5),(.27 if i%2==0 else .115)*math.cos(i*math.pi/5)) for i in range(10)]; poly(star,.08,ribbon,g,(0,-.72,1.5)); return [g]
def medal(x,y,z):
    g=grp((x,y,z)); m=mat('silver','#D9DEE2',.25,metal=.6,coat=.4); box((1.3,.7,.2),(0,0,.1),ink(),r=.05,parent=g); cyl(.88,.26,(0,0,1.05),m,axis='Y',r=.06,parent=g); cyl(.7,.3,(0,0,1.05),cream(),axis='Y',r=.02,parent=g)
    o=number('2',0,-.18,.52,1.45,mat('tkt','#D8482C',.38,coat=.3)); o.parent=g; o.data.extrude=.08; return [g]
def flag(x,y,z):
    g=grp((x,y,z)); cyl(.42,.16,(0,0,.08),ink(),r=.04,parent=g); cyl(.06,2.3,(-.3,0,1.2),steel(),r=0,parent=g); ball(.12,(-.3,0,2.35),gold(),g); n=24; me=bpy.data.meshes.new('flag'); vs=[]
    for i in range(n+1):
        u=i/n; vs+=[(-.25+1.45*u,.16*math.sin(u*6.2),h-.06*math.sin(u*3)) for h in(1.3,2.22)]
    me.from_pydata(vs,[],[(2*i,2*i+2,2*i+3,2*i+1) for i in range(n)]); o=bpy.data.objects.new('flag',me); me.materials.append(mat('tkt','#D8482C',.38,coat=.3)); link(o,g); s=o.modifiers.new('s','SOLIDIFY'); s.thickness=.05
    for p in me.polygons: p.use_smooth=True
    return [g]
def build(spots):
    """plinths stay in the picture; everything on them is returned as separate parts"""
    for x,y,h in spots: box((W_,D_,h),(x,y,h/2),char(),r=.07,seg=5)
    return {}
def things(spots):
    G=lambda i:(spots[i][0],spots[i][1]+.1,spots[i][2]+.03); r={'n%d'%i:[number(s,*G(i))] for i,s in ((1,'9'),(2,'16+'))}
    x,y,z=G(3); r['n3']=[tube([(x+a,y,z+.99+b) for a,b in (loop(k*math.tau/72) for k in range(72))],.17,cream(),cyclic=True)]
    r['n4']=cup(*G(4),mat('cupr','#D23B22',.22,coat=.7),cream()); r['n5']=cup(*G(5),mat('cupb','#1F6E92',.22,coat=.7),cream()); r['n6']=cup(*G(6),mat('cupg','#2C7A55',.22,coat=.7),cream()); r['n7']=medal(*G(7)); r['n0']=flag(*G(0)); return r
def ball_(x,y,h): a,b=loop(0); return ball(.27,(x+a,y-.12,h+1.02+b),red())
