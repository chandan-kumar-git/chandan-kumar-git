"""Small objects that stand in front of the reeded glass and act out one idea each. 1 unit = 100 px of a note, seen straight on.
Every function returns {part: object}; each part becomes its own sprite, so the SVG can move it."""
from kit import *
from s_stack import shape,LOGOS,area
rad=math.radians
def root(rx=14,rz=-24,loc=(0,0,0)): return grp(loc,(rad(rx),0,rad(rz)))
def m_(n,h,r=.38): return mat('tk'+n,h,r,coat=.3)
def tomato(): return m_('t','#D8482C')
def petrol(): return m_('p','#2C7C98')
def leaf(): return m_('g','#3F9562')
def lights(k=1.0):
    sc=bpy.context.scene; W=bpy.data.worlds.new('w'); sc.world=W
    if not W.node_tree: W.use_nodes=True
    bg=next(n for n in W.node_tree.nodes if n.type=='BACKGROUND'); bg.inputs[0].default_value=(*lin('#E6EAEA'),1); bg.inputs[1].default_value=.42
    for loc,size,e,c in (((-2.2,-3.6,3.4),1.5,175,'#FFF6E8'),((3,-3,-.6),2.4,34,'#E8EEF0'),((1.6,2.4,2.6),1.4,90,'#FFFFFF')):
        l=bpy.data.lights.new('a','AREA'); l.shape='DISK'; l.size=size*k; l.energy=e*k*k; l.color=lin(c); o=bpy.data.objects.new('a',l); o.location=[v*k for v in loc]; o.rotation_euler=(-Vector(loc)).to_track_quat('-Z','Y').to_euler(); link(o)
    sc.cycles.film_transparent_glass=True
def poly(pts,d,m,parent=None,loc=(0,0,0),bev=.018): return shape([pts],1,d,m,bev=bev,parent=parent,loc=loc)
def stroke(pts,r,m,parent=None,cyc=False,smooth=False):
    """a round bar along the points; straight pieces are true cylinders so the joints do not bulge"""
    if smooth or cyc: o=tube(pts,r,m,cyc,parent,smooth); o.data.use_fill_caps=True; return o
    for p in pts: ball(r,p,m,parent)
    for p,q in zip(pts,pts[1:]):
        v=Vector(q)-Vector(p); o=cyl(r,v.length,(Vector(p)+Vector(q))/2,m,r=0,n=48,parent=parent); o.rotation_euler=v.to_track_quat('Z','Y').to_euler()
# ---- one per project note
def about():
    g=root(8,-16); star=[((.2 if i%2==0 else .085)*math.sin(i*math.pi/5),(.2 if i%2==0 else .085)*math.cos(i*math.pi/5)) for i in range(10)]
    for s,m in((-1,tomato()),(1,petrol())): slab(.19,.62,.05,.02,(s*.1,.05,.3),m,r=.012,rot=(math.pi/2,rad(s*17),0),parent=g)
    cyl(.35,.12,(0,0,-.2),amber(),axis='Y',r=.035,parent=g); cyl(.275,.14,(0,0,-.2),cream(),axis='Y',r=.012,parent=g); poly(star,.06,tomato(),g,(0,-.09,-.2)); return dict(medal=g)
def nf():
    a=root(10,-14); b=root(10,-14); c=root(10,-14)
    for x in(-.36,.36): slab(.28,.42,.18,.05,(x,0,0),cream(),r=.03,parent=a); slab(.16,.05,.02,.02,(x,-.1,.08),ink(),r=.006,parent=a); slab(.16,.05,.02,.02,(x,-.1,-.04),ink(),r=.006,parent=a)
    slab(.28,.42,.18,.05,(0,0,0),amber(),r=.03,parent=b); slab(.05,.18,.02,.02,(0,-.1,.06),ink(),r=.006,parent=b); cyl(.032,.02,(0,-.1,-.1),ink(),axis='Y',r=.004,parent=b)
    n=48; tube([(.29*math.cos(i*math.tau/n),-.3,.29*math.sin(i*math.tau/n)) for i in range(n)],.045,char(),True,c)
    stroke([(.24,-.3,-.24),(.5,-.3,-.5)],.062,tomato(),c); return dict(pk=a,bad=b,lens=c)
def ts():
    a=root(12,-20); n=24; stroke([(-.2,0,.06)]+[(-.2*math.cos(i*math.pi/n),0,.24+.2*math.sin(i*math.pi/n)) for i in range(n+1)]+[(.2,0,.06)],.052,steel(),a,smooth=True)
    slab(.66,.52,.26,.09,(0,0,-.12),cream(),r=.04,parent=a); cyl(.065,.03,(0,-.14,-.08),ink(),axis='Y',r=.005,parent=a); slab(.05,.17,.03,.02,(0,-.14,-.17),ink(),r=.005,parent=a); r=dict(lock=a)
    for k,m in(('F',tomato()),('A',leaf())): g=root(8,-10); slab(.4,.4,.12,.07,(0,0,0),m,r=.03,parent=g); txt(k,'pixel',.33,(0,-.065,0),FRONT,cream(),ext=.012,parent=g); r[k]=g
    return r
def link_(g,x,y,m,rot,gap=0):
    n=40; L=.15; R_=.135; p=[]
    for i in range(n):
        t=i*math.tau/n; u=R_*math.cos(t)+(L if math.cos(t)>0 else -L); w=R_*math.sin(t); p.append((x+u,0+y,w) if not rot else (x+u,w*.94+y,w*.34))
    if gap: p=p[gap:]+p[:1] if gap<0 else p[3:n-2]
    return tube(p,.054,m,not gap,g)
def au():
    r={}
    for k in('ok','bad'):
        g=grp((0,0,0),(rad(12),rad(38),rad(-14))); link_(g,-.36,0,cream(),0); link_(g,.36,0,cream(),0); link_(g,0,0,cream() if k=='ok' else tomato(),1,0 if k=='ok' else 1); r[k]=g
    return r
def rn():
    a=root(6,-10); b=root(6,-10); W=.52; H=.3; n=30; e=[(W*(-1+2*i/n),H*math.sin(math.pi*i/n)**.85) for i in range(n+1)]; lens=e+[(x,-y) for x,y in e[-2:0:-1]]
    poly(lens,.12,cream(),a); tube([(x,-.05,y) for x,y in lens],.045,char(),True,a,smooth=False)
    cyl(.215,.07,(0,-.09,0),petrol(),axis='Y',r=.02,parent=b); cyl(.115,.05,(0,-.135,0),ink(),axis='Y',r=.012,parent=b); ball(.045,(-.075,-.17,.08),cream(),b); return dict(eye=a,iris=b)
def cv():
    a=grp((0,0,0),(rad(-30),rad(24),0)); ball(.3,(0,0,-.05),tomato(),a,(.86,.62,1.12)); ball(.17,(0,-.02,.33),ink(),a,(1,.8,.75)); stroke([(0,-.187,.26),(0,-.198,-.05),(0,-.1,-.34)],.012,ink(),a,smooth=True)
    for x,z,s in((.13,.12,.055),(-.13,.12,.055),(.12,-.14,.05),(-.12,-.14,.05)): ball(s,(x,-.155,z),ink(),a,(1,.35,1))
    for s in(-1,1):
        for z,dz in((.16,.16),(-.03,0),(-.2,-.16)): stroke([(s*.2,0,z),(s*.36,-.04,z+dz*.5+.03),(s*.46,.03,z+dz-.02)],.022,ink(),a)
        stroke([(s*.06,-.03,.43),(s*.12,-.05,.53),(s*.2,-.04,.56)],.013,ink(),a,smooth=True)
    b=grp((0,0,0),(rad(10),rad(16),0)); stroke([(0,-.3,0),(0,-.3,.5)],.02,steel(),b); ball(.095,(0,-.3,.55),amber(),b); return dict(bug=a,pin=b)
def crest(s): 
    q=[(0,.5),(.2,.43),(.42,.4),(.42,.02),(.37,-.18),(.23,-.36),(0,-.5)]; q=q+[(-x,y) for x,y in q[-2:0:-1]]; return [(x*s,y*s) for x,y in q[::-1]]
def ur():
    a=root(8,-18); poly(crest(.92),.16,cream(),a,bev=.03); poly(crest(.7),.05,petrol(),a,(0,-.1,0)); stroke([(-.13,-.15,.02),(-.03,-.15,-.09),(.15,-.15,.13)],.036,cream(),a)
    b=grp((0,0,0),(rad(6),0,rad(-30))); n=20; hk=[(0,-.2,.7),(0,-.2,.05)]+[(-.13+.13*math.cos(i*math.pi*1.05/n),-.2,.02-.13*math.sin(i*math.pi*1.05/n)) for i in range(n+1)]
    stroke(hk,.026,steel(),b); cyl(.0,.12,(-.262,-.2,.09),steel(),r=0,rad2=None,parent=b) if 0 else stroke([(-.262,-.2,.03),(-.2,-.2,.0)],.02,steel(),b); ball(.055,(0,-.2,.2),tomato(),b); return dict(shield=a,hook=b)
def vi():
    a=root(-38,0); g=grp((0,0,0),(0,rad(-9),0),a); slab(.98,.78,.06,.04,(0,0,0),cream(),r=.012,parent=g); slab(.82,.54,.02,.02,(0,-.035,.05),petrol(),r=.004,parent=g); poly([(-.41,-.22),(.41,-.22),(.41,-.02),(.2,.12),(0,-.05),(-.17,.05),(-.41,-.1)],.012,leaf(),g,(0,-.052,.05),bev=.003); cyl(.07,.012,(-.24,-.05,.2),amber(),axis='Y',r=.003,parent=g)
    b=root(8,-20); ball(.18,(0,-.3,.36),tomato(),b); cyl(.012,.36,(0,-.3,.13),tomato(),rad2=.155,r=0,parent=b); cyl(.07,.04,(0,-.475,.37),cream(),axis='Y',r=.012,parent=b); return dict(photo=a,pin=b)
def ar():
    r={}
    for k,s in(('e','\u20ac'),('d','$'),('y','\u00a5')): g=root(8,-22); cyl(.31,.11,(0,0,0),amber(),axis='Y',r=.03,parent=g); cyl(.24,.13,(0,0,0),m_('gold','#F7BE5C'),axis='Y',r=.01,parent=g); txt(s,'geist',.34,(0,-.068,0),FRONT,ink(),ext=.01,parent=g); r[k]=g
    g=root(26,0); cyl(.3,.1,(0,0,0),amber(),r=.025,parent=g); r['flat']=g; return r
def cr():
    r={}
    for k,m,c in(('?',char(),cream()),('!',cream(),tomato())): g=root(10,-20); slab(.86,.86,.2,.13,(0,0,0),m,r=.045,parent=g); txt(k,'pixel',.78,(0,-.11,0),FRONT,c,ext=.035,parent=g); r['q' if k=='?' else 'x']=g
    return r
def gr():
    a=root(12,-18); slab(.84,.44,.3,.08,(0,0,-.2),char(),r=.04,parent=a); slab(.1,.2,.18,.03,(.46,0,-.2),steel(),r=.02,parent=a); slab(.7,.3,.02,.04,(0,-.155,-.2),ink(),r=.006,parent=a); r=dict(batt=a)
    for i in range(3): g=root(12,-18); slab(.19,.23,.05,.03,(-.225+.225*i,-.18,-.2),leaf(),r=.015,parent=g); r['c%d'%i]=g
    g=grp((0,0,0),(0,0,0)); cyl(.135,.1,(0,0,0),amber(),axis='Y',r=.03,parent=g)
    for i in range(8): t=i*math.tau/8; stroke([(.2*math.cos(t),0,.2*math.sin(t)),(.265*math.cos(t),0,.265*math.sin(t))],.027,amber(),g)
    r['sun']=g; return r
# ---- buttons
def demo(): g=grp((0,0,0),(rad(8),0,rad(-22))); shape(LOGOS['ph-play'],.98,.26,cream(),bev=.03,parent=g); return dict(play=g)
def code():
    r={}
    for k,p,m in(('lt',[(-.24,0,.25),(-.52,0,0),(-.24,0,-.25)],cream()),('sl',[(.11,0,.33),(-.11,0,-.33)],amber()),('gt',[(.24,0,.25),(.52,0,0),(.24,0,-.25)],cream())): g=root(10,-16); stroke(p,.075,m,g); r[k]=g
    return r
def cube(f,n):
    g=grp((0,0,0),(rad(30),0,0)); h=grp((0,0,0),(0,0,rad(45+90*f/n)),g); box((.76,.76,.76),(0,0,0),cream(),r=.07,seg=5,parent=h); slab(.5,.5,.03,.07,(0,0,.375),amber(),r=.01,rot=TOP,parent=h)
    for i in range(4): t=i*math.pi/2; slab(.5,.5,.03,.07,(.375*math.sin(t),-.375*math.cos(t),0),ink(),r=.01,rot=(math.pi/2,0,t),parent=h)
    return g
# ---- contact keys
def linkedin():
    a=grp((0,0,0),(rad(10),0,rad(-24))); cs=LOGOS['ph-linkedin-logo']; shape(cs,1.22,.24,cream(),bev=.018,parent=a); shape([max(cs,key=area)],1.18,.12,ink(),parent=a,loc=(0,.03,0)); r={'in':a}
    for k,m,p in(('add',amber(),[[(-.13,-.1,0),(.13,-.1,0)],[(0,-.1,-.13),(0,-.1,.13)]]),('yes',leaf(),[[(-.14,-.1,.0),(-.04,-.1,-.1),(.15,-.1,.11)]])):
        g=grp((0,0,0),(rad(10),0,rad(-20))); cyl(.3,.16,(0,0,0),m,axis='Y',r=.04,parent=g); [stroke(q,.04,cream() if k=='yes' else ink(),g) for q in p]; r[k]=g
    return r
def resume():
    a=grp((0,0,0),(rad(8),0,rad(-18))); w,h=.5,.66; poly([(-w,-h),(w,-h),(w,h-.3),(w-.3,h),(-w,h)][::1],.1,cream(),a,bev=.025); poly([(w-.3,h-.3),(w,h-.3),(w-.3,h)],.05,shell(),a,(0,-.075,0),bev=.012); r=dict(page=a)
    for i,(l,z) in enumerate(((.42,.33),(.72,.08),(.72,-.14),(.5,-.36))): g=grp((0,0,0),(rad(8),0,rad(-18))); slab(l,.085,.04,.04,(-.36+l/2,-.075,z),tomato() if i==0 else ink(),r=.012,parent=g); r['l%d'%i]=g
    g=grp((0,0,0),(rad(-24),rad(38),0)); cyl(.085,.72,(0,0,.6),amber(),r=.02,parent=g); cyl(.012,.2,(0,0,.14),char(),rad2=.08,r=0,parent=g); cyl(.09,.1,(0,0,.98),char(),r=.02,parent=g); r['pen']=g; return r
def room(f,n):
    """an open corner of the real room: desk, screen, lamp. It turns from one wall to the other"""
    g=grp((0,0,-.12),(rad(27),0,0)); h=grp((0,0,0),(0,0,rad(25+40*f/(n-1))),g); wall=m_('wall','#3C8463',.8); s=1.3
    box((s,s,.09),(0,0,-.5),walnut(),r=.02,parent=h); box((s,.09,1.15),(0,s/2,.03),wall,r=.02,parent=h); box((.09,s,1.15),(s/2,0,.03),wall,r=.02,parent=h)
    box((.95,.4,.06),(.0,.38,-.12),cream(),r=.015,parent=h); [box((.05,.34,.32),(x,.38,-.3),char(),r=.01,parent=h) for x in(-.42,.42)]
    box((.5,.05,.32),(-.08,.46,.14),ink(),r=.015,parent=h); box((.43,.02,.25),(-.08,.43,.14),mat('scr','#7FD6EC',.4,emit=.75),r=.005,parent=h)
    tube([(.33,.42,-.1),(.33,.44,.2),(.24,.36,.33)],.018,char(),False,h); ball(.075,(.22,.34,.3),lamp('#FFC56B',2.2),h)
    box((.62,.62,.015),(-.12,-.2,-.448),m_('rug','#D8482C',.9),r=.005,parent=h); box((.03,.4,.3),(s/2-.06,-.18,.22),amber(),r=.008,parent=h); return g
NOTES=dict(about=about,nf=nf,ts=ts,au=au,rn=rn,cv=cv,ur=ur,vi=vi,ar=ar,cr=cr,gr=gr)
OTHER=dict(demo=demo,code=code,linkedin=linkedin,resume=resume)
SPIN=dict(cube=(cube,12,1.5),room=(room,14,2.3))
