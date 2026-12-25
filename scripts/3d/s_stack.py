"""The tech stack: a stepped rack of glass pads. Each pad carries a logo; the ones a project uses light up."""
from kit import *
LOGOS=json.load(open(HERE+'/logos.json')); CP,RP,RISE,S0=1.5,1.3,1.28,1.95
# back row last. (logo, printed name, colour, colour seen through the cut-outs or None)
ROWS=[[('pytorch','PyTorch','#EE5A35',None),('mongodb','MongoDB','#4FA84F',None),('mysql','MySQL','#4C93BD',None),('firebase','Firebase','#F5A32B',None),('ethereum','Ethereum','#9AA6EA',None)],
      [('fastapi','FastAPI','#12A091','#F6EEDC'),('flask','Flask','#EFE6D2',None),('express','Express','#EFE6D2',None),('springboot','Spring Boot','#6DB33F','#F6EEDC'),('docker','Docker','#2F8FE6',None)],
      [('react','React','#4FCBEB',None),('nextdotjs','Next.js','#1A1B1D','#F6EEDC'),('tailwindcss','Tailwind','#2FB9D3',None),('threedotjs','Three.js','#EFE6D2',None),('vite','Vite','#A06BF5',None)],
      [('python','Python','#4A8CC7','#F5CB45'),('typescript','TypeScript','#2F74C0','#F6EEDC'),('javascript','JavaScript','#F2D43B','#1A1B1D'),('java','Java','#E8672C',None),('solidity','Solidity','#8E9194',None)]]
THICK={'mysql':.022,'express':.02,'react':.008,'threedotjs':.012,'firebase':.006,'java':.008}
def area(c): return abs(sum(c[i-1][0]*c[i][1]-c[i][0]*c[i-1][1] for i in range(len(c))))/2
def shape(cs,size,depth,m,bev=.012,offset=0,parent=None,loc=(0,0,0),rot=FRONT):
    """flat outlines as a solid, bevelled 3D symbol; loc = centre, local XY is the face"""
    c=bpy.data.curves.new('logo','CURVE'); c.dimensions='2D'; c.fill_mode='BOTH'; c.extrude=max(depth/2-bev,.001); c.bevel_depth=bev; c.bevel_resolution=2; c.offset=offset-bev*.6
    for q in cs:
        s=c.splines.new('POLY'); s.points.add(len(q)-1); s.use_cyclic_u=True
        for p,(x,y) in zip(s.points,q): p.co=(x*size,y*size,0,1)
    o=bpy.data.objects.new('logo',c); o.location=loc; o.rotation_euler=rot; c.materials.append(m); return link(o,parent)
def logo(name,size,col,back,parent=None,depth=.2,rough=.32):
    m=mat('lg'+col,col,rough,coat=.35); cs=LOGOS[name]
    if name=='python':   # two snakes, two colours
        big=sorted(cs,key=area,reverse=True); a,b=big[:2]; hi=lambda q:sum(y for _,y in q)/len(q)
        if hi(a)<hi(b): a,b=b,a
        return [shape([a]+[q for q in big[2:] if hi(q)>0],size,depth,m,parent=parent),shape([b]+[q for q in big[2:] if hi(q)<=0],size,depth,mat('lg'+back,back,rough,coat=.35),parent=parent)]
    r=[shape(cs,size,depth,m,offset=THICK.get(name,0)*size,parent=parent)]
    if back: r.append(shape([max(cs,key=area)],size*.985,depth*.86,mat('lg'+back,back,.5),parent=parent,loc=(0,.02,0)))
    return r
def at(r,c): return ((c-2)*CP,-2.0+r*RP,S0+r*RISE)
def pad(r,c,lit=False,parent=None):
    x,y,z=at(r,c)
    m=mat('padlit','#FF7E08',.3,emit=.95,coat=.5) if lit else mat('padglass','#E6EAEA',.12,trans=.8,ior=1.46,coat=.6)
    return slab(1.2,.86,.2,.16,(x,y,z+.11),m,r=.05,rot=TOP,parent=parent,name='pad')
def rack():
    W=5*CP+.55; yb=-2.0+3*RP+.75
    for r in range(4):
        x,y,z=at(r,0); y0=y-.62; box((W-.02*r,yb-y0,z),(0,(y0+yb)/2,z/2),mat('rack','#2B2D30',.42,coat=.2,bump=.04,bscale=90),r=.09,seg=5)
        for c in range(5):
            px=at(r,c)[0]; slab(1.3,.96,.03,.18,(px,y,z+.004),ink(),r=.01,rot=TOP); pad(r,c)
            txt(ROWS[r][c][1],'vt',.34,(px,y0-.004,z-.19),FRONT,mat('print','#EFE6D2',.6),ext=.003)
    y0=-2.0-.62
    slab(W-.5,1.14,.07,.14,(0,y0-.02,.86),cream(),r=.025); slab(W-.74,.92,.05,.09,(0,y0-.05,.86),glass(),r=.015)
    for s in(-1,1):
        for y in(-2.1,yb-.5): box((.6,.6,.16),(s*(W/2-.6),y,.02),rubber(),r=.03)
    return y0
def standing(r,c):
    n,_,col,back=ROWS[r][c]; x,y,z=at(r,c); g=grp((x,y,z+.24+.52)); logo(n,1.02 if n not in('mysql','express','tailwindcss') else 1.14,col,back,parent=g); return g
