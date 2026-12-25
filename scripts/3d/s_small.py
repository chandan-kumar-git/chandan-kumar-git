from kit import *
from kit import _finish
PRT=lambda: mat('print','#EFE6D2',.6)
# ---------------------------------------------------------------- CVE Explainer: a mixing desk where each fader is a word
WORDS=[('GAIN ROOT',.66),('ROOT',.38),('PRIVILEGES',.27),('ALLOWS',-.05)]
TILT=math.radians(17); FX=lambda i:-2.28+i*1.52; FY0,FY1=-1.0,.62; DESK=(0,0,1.0)
def fader_xy(v): return FY0+(FY1-FY0)*max(0,min(1,(v+.1)/.8))
def cve(parent=None):
    g=grp((0,-.35,.95),(TILT,0,0),parent=parent)
    box((6.7,4.2,.8),(0,0,-.05),cream(),r=.16,seg=6,parent=g); box((6.2,2.4,1.2),(0,.35,.62),char(),r=.1,parent=parent)
    slab(6.2,3.7,.06,.14,(0,0,.36),char(),r=.02,rot=TOP,parent=g)
    for i,(w,v) in enumerate(WORDS):
        x=FX(i); box((.09,FY1-FY0+.34,.05),(x,(FY0+FY1)/2,.385),ink(),r=.01,parent=g)
        for k in range(9): box((.28 if k%4==0 else .16,.022,.01),(x+.4,FY0+(FY1-FY0)*k/8,.395),PRT(),r=0,parent=g)
        cyl(.17,.2,(x,1.35,.46),(amber() if i==0 else slate()),parent=g,r=.03,n=40); box((.03,.14,.03),(x,1.41,.57),PRT(),r=0,parent=g)
    # the meter
    slab(5.4,2.7,.9,.24,(0,2.15,3.42),cream(),r=.07,parent=parent); slab(4.95,2.25,.06,.16,(0,1.68,3.42),paper(),r=.015,parent=parent)
    for x in(-1.7,1.7): box((.4,.5,2.4),(x,2.2,1.2),char(),r=.06,parent=parent)
    return g
def fader(v,i,g): 
    o=slab(.62,.72,.3,.08,(FX(i),fader_xy(v),.53),cream(),r=.05,rot=TOP,parent=g); l=box((.56,.05,.02),(FX(i),fader_xy(v),.685),amber(),r=0,parent=g); return [o,l]
METER=(0,1.645,2.5); MR=1.62
# ---------------------------------------------------------------- URL Shield: a scale, every warning sign is a weight
WEIGHTS=[(30,'LOOKALIKE BRAND'),(20,'RISKY DOMAIN'),(15,'BAIT WORDS'),(10,'NO HTTPS'),(10,'MANY HYPHENS')]
DIAL=(0,-1.58,2.02); DR=1.36; PANZ=4.3; WH=.58
def url(parent=None):
    slab(4.3,3.7,2.9,.55,(0,0,2.0),cream(),r=.11,parent=parent)
    for x in(-1.5,1.5):
        for y in(-1,1): cyl(.26,.3,(x,y,.12),char(),parent=parent)
    cyl(DR+.17,.14,(DIAL[0],-1.5,DIAL[2]),steel(),axis='Y',parent=parent,r=.05,n=128); cyl(DR,.16,(DIAL[0],-1.51,DIAL[2]),paper(),axis='Y',parent=parent,r=.01,n=128)
    cyl(.3,.4,(0,0,3.98),steel(),parent=parent); cyl(2.05,.13,(0,0,PANZ-.06),steel(),parent=parent,r=.05,n=128); cyl(1.85,.02,(0,0,PANZ+.015),mat('pan','#8E9194',.35,metal=1),parent=parent,r=0,n=128)
def weight(i,parent=None):
    z=PANZ+.03+i*(WH+.03)+WH/2; v,l=WEIGHTS[i]; w=3.5; M=brass() if i%2==0 else steel()
    o=box((w,1.15,WH),(0,0,z),mat('wbody','#333538',.42,coat=.25),r=.07,parent=parent); a=slab(1.02,WH-.1,.03,.06,(-w/2+.61,-.58,z),amber(),r=.01,parent=parent)
    t=txt('+%d'%v,'pixel',.38,(-w/2+.61,-.605,z),m=ink(),parent=parent); t2=txt(l,'vt',.355,(-w/2+1.2,-.585,z),m=PRT(),ax='LEFT',parent=parent); return [o,a,t,t2]
# ---------------------------------------------------------------- Virasat Shield: strips the location out of a photo
def virasat(parent=None):
    slab(3.9,2.7,2.5,.4,(0,0,1.55),cream(),r=.1,parent=parent); slab(3.3,.95,.06,.14,(0,-1.27,2.2),char(),r=.02,parent=parent)
    txt('VIRASAT SHIELD','pixel',.235,(0,-1.31,2.36),m=PRT(),parent=parent)
    box((2.75,.34,.06),(0,.1,2.9),ink(),r=.02,parent=parent); slab(2.75,.3,.08,.05,(0,-1.27,.62),ink(),r=.01,parent=parent)
    for x in(-1.62,1.62): cyl(.17,.12,(x,.1,2.95),amber(),parent=parent,n=40)
    slab(3.2,2.6,.14,.2,(0,-2.55,.12),walnut(),r=.03,rot=TOP,parent=parent)
def photo(loc,rot,parent=None,pin=True,img=None):
    g=grp(loc,rot,parent=parent); slab(2.35,2.65,.03,.05,(0,0,0),paper(),r=.006,rot=TOP,parent=g)
    if img: screen(img,2.05,1.95,(0,.2,.018),TOP,parent=g,s=.75,rad=.02)
    if pin:
        cyl(.018,.5,(.45,.35,.27),steel(),parent=g,n=16,r=0); ball(.2,(.45,.35,.62),red(),parent=g)
    return g
def pin(loc,parent=None,rot=(0,0,0)):
    g=grp(loc,rot,parent=parent); a=cyl(.03,.55,(0,0,.27),steel(),parent=g,n=16,r=0); b=ball(.22,(0,0,.66),red(),parent=g); return g
g0=lambda q,a:(q*1.35*math.cos(a),q*1.35*math.sin(a))
def jar(loc,parent=None,n=8):
    import random; rnd=random.Random(3); g=grp(loc,parent=parent)
    m=mat('jar','#F3F4F3',.03,trans=1,ior=1.3); o=cyl(.95,1.7,(0,0,.87),m,parent=g,r=.08,n=96); c=cyl(.86,1.7,(0,0,.98),None,parent=g,r=.05,n=96); cut(o,c)
    for i in range(n): a=2.4*i; q=.36 if i%3 else .08; pin((q*math.cos(a),q*math.sin(a),.34+(i//3)*.36),g,(math.pi+rnd.uniform(-.25,.25),rnd.uniform(-.25,.25),0) if 0 else (math.radians(90),0,a+math.pi/2+.5)) if False else ball(.22,(g0(q,a)[0],g0(q,a)[1],.32+(i//3)*.36),red(),parent=g)
    return g
# ---------------------------------------------------------------- Arbitrage: a coin runs a loop of currencies and comes back bigger
CUR=[('€','EUR',90),('$','USD',162),('¥','JPY',234),('₹','INR',306),('£','GBP',18)]; TR=1.95; TZ=1.16
def cur(i): a=math.radians(CUR[i][2]); return (TR*math.cos(a),TR*math.sin(a))
def arb(parent=None,mon=True):
    slab(6.0,6.0,1.0,.5,(0,0,.56),cream(),r=.14,rot=TOP,parent=parent); cyl(2.72,.1,(0,0,1.07),char(),parent=parent,r=.03,n=128)
    G=mat('groove','#5E6266',.6); H=lamp('#FFB84D',3.2)
    for i in range(5):
        for j in range(i+1,5):
            hot={i,j}<={0,1,2}; a=Vector((*cur(i),TZ-.03)); b=Vector((*cur(j),TZ-.03)); d=b-a; box((d.length,.12 if hot else .03,.02),(a+b)/2,H if hot else G,r=0,rot=(0,0,math.atan2(d.y,d.x)),parent=parent)
    for i,(s,n,_) in enumerate(CUR):
        x,y=cur(i); hot=i<3; cyl(.52,.24,(x,y,TZ+.06),amber() if hot else slate(),parent=parent,r=.05); txt(s,'geist',.62,(x,y,TZ+.185),TOP,ink() if hot else PRT(),parent=parent)
    if mon:
        box((.9,.7,.14),(.4,3.5,.07),char(),r=.04,parent=parent); cyl(.13,2.0,(.4,3.5,1.0),char(),parent=parent); monitor(HERE+'/tex/arb.webp',5.2,(.4,3.5,1.75),(math.radians(-6),0,math.radians(6)),ratio=.602,parent=parent,body=char())
def coin(loc,parent=None,r=.34):
    a=cyl(r,.11,loc,brass(),parent=parent,r=.03,n=64); b=cyl(r*.76,.12,loc,mat('coin2','#E3B765',.25,metal=1),parent=parent,r=.01,n=64); return [a,b]
# ---------------------------------------------------------------- CreditClarity: a split-flap board that always prints the reason
BW,BH=6.7,3.5; BZ=2.35; COLS=13; ROWS=4; CW=.44; CHH=.62; BY=-.47
def cell(r,c): return (-(COLS-1)/2*CW+c*CW, BZ+((ROWS-1)/2-r)*(CHH+.1))
def credit(parent=None):
    slab(BW,BH,.9,.3,(0,0,BZ),cream(),r=.09,parent=parent); slab(BW-.45,BH-.45,.06,.16,(0,-.45,BZ),ink(),r=.02,parent=parent)
    for x in(-2.4,2.4): box((.55,1.6,.62),(x,0,.33),walnut(),r=.07,parent=parent)
    F=mat('flap','#2C2E31',.55,coat=.1)
    for r in range(ROWS):
        for c in range(COLS): x,z=cell(r,c); box((CW-.045,.05,CHH/2-.012),(x,-.485,z+CHH/4),F,r=.012,seg=2,parent=parent); box((CW-.045,.05,CHH/2-.012),(x,-.485,z-CHH/4),F,r=.012,seg=2,parent=parent)
# ---------------------------------------------------------------- GridMatrix: two neighbours trade power through an escrow box
HA,HB=(-2.35,.55),(2.35,.55)
def house(at,solar,parent=None,wall=None):
    g=grp((*at,.42),parent=parent); W=wall or cream(); box((1.9,1.9,1.45),(0,0,.72),W,r=.05,parent=g)
    me=bpy.data.meshes.new('roof'); me.from_pydata([(-1.12,-1.12,1.45),(1.12,-1.12,1.45),(1.12,1.12,1.45),(-1.12,1.12,1.45),(-1.12,0,2.35),(1.12,0,2.35)],[],[(0,1,5,4),(2,3,4,5),(1,2,5),(3,0,4),(0,3,2,1)]); o=bpy.data.objects.new('roof',me); _finish(link(o,g),mat('roof','#B4553B',.6) if not solar else char(),.04,3,20)
    for x in(-.5,.5): box((.5,.05,.5),(x,-.96,.85),lamp('#FFD08A',3.5),r=.02,parent=g); box((.56,.03,.04),(x,-.985,.85),W,r=0,parent=g); box((.04,.03,.56),(x,-.985,.85),W,r=0,parent=g)
    if solar:
        a=math.atan2(.9,1.12); p=grp((0,-.56,1.955),(a,0,0),parent=g)
        for i in range(3): slab(.62,1.12,.05,.03,(-.68+i*.68,0,.03),mat('pv','#1D3B78',.15,coat=1),r=.01,rot=TOP,parent=p); [box((.62,.012,.01),(-.68+i*.68,-.28+k*.28,.06),steel(),r=0,parent=p) for k in range(3)]
    return g
def grid(parent=None):
    slab(7.6,4.2,.36,.7,(0,0,.2),mat('lawn','#5F7F4E',.8,bump=.4,bscale=30),r=.08,rot=TOP,parent=parent); slab(7.66,4.26,.12,.72,(0,0,.06),walnut(),r=.03,rot=TOP,parent=parent)
    house(HA,True,parent); house(HB,False,parent)
    box((3.2,.24,.05),(0,-.95,.4),mat('path','#D8CDB8',.7),r=.01,parent=parent)
    box((1.05,1.05,.3),(0,-.95,.52),char(),r=.05,parent=parent); box((1.05,1.05,.12),(0,-.95,1.62),char(),r=.04,parent=parent); box((.92,.92,.95),(0,-.95,1.12),mat('vaultglass','#EEF1F2',.02,trans=1,ior=1.12),r=.03,parent=parent)
    txt('ESCROW','pixel',.17,(0,-1.482,.52),m=PRT(),parent=parent)
    for x,y in((-3.3,-1.45),(3.35,-1.4),(-.6,1.55),(.7,1.6)): cyl(.07,.4,(x,y,.55),walnut(),parent=parent,n=20,r=0); ball(.36,(x,y,1.0),mat('tree','#3F6B45',.8,bump=.5,bscale=12),parent=parent,scale=(1,1,1.15))
