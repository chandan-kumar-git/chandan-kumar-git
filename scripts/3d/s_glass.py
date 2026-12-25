"""Frosted glass panels, seen straight on. The slab fills the frame, so its bevelled rim is the edge of the picture. 1 unit = 100 px."""
from kit import *
from s_stack import shape,LOGOS
def disc(x,z,r,hexc,y=1.2):
    """a flat colour shape behind the glass"""
    return cyl(r,.02,(x,y,z),mat('disc'+hexc,hexc,1,spec=0,emit=.62),axis='Y',r=0,n=96)
def setup(w,h,rad,discs,flutes=None,thick=.3,rough=.1,back='#4A5056'):
    sc=bpy.context.scene; W=bpy.data.worlds.new('w'); sc.world=W
    if not W.node_tree: W.use_nodes=True
    bg=next(n for n in W.node_tree.nodes if n.type=='BACKGROUND'); bg.inputs[0].default_value=(*lin('#DDE3E5'),1); bg.inputs[1].default_value=.2
    box((w*3,.1,h*3+6),(0,1.6,0),mat('back',back,1,spec=0,emit=.6),r=0)
    for i,g in enumerate(discs): disc(*g,y=1.2-.05*i)
    if flutes:   # reeded glass: a row of clear rods bends the colour into stripes
        x,x1=flutes; m=mat('rod','#FFFFFF',.02,trans=1,ior=1.48)
        while x<x1: cyl(.085,h*1.4,(x,.55,0),m,axis='Z',r=0,n=48); x+=.17
    slab(w,h,thick,rad,(0,0,0),mat('pane','#F2F6F6',rough,trans=1,ior=1.42,spec=.6),r=.09,seg=8,n=20)
    def area(loc,size,e,hexc):
        l=bpy.data.lights.new('a','AREA'); l.shape='DISK'; l.size=size; l.energy=e; l.color=lin(hexc); o=bpy.data.objects.new('a',l); o.location=loc; o.rotation_euler=(-Vector(loc)).to_track_quat('-Z','Y').to_euler(); link(o)
    k=max(w,h*.9,3)/3; b=1.9 if w<3 else 1
    area((-w*.45-1,-3.5*k,h*.5+3.4),1.6*k,210*k*k*b,'#FFF6E8'); area((w*.5+2,-3*k,-h*.4-1),2.4*k,46*k*k,'#E8EEF0')
def fcam(W,H):
    sc=bpy.context.scene; d=bpy.data.cameras.new('fc'); c=link(bpy.data.objects.new('fc',d)); sc.camera=c; d.type='ORTHO'; d.sensor_fit='HORIZONTAL'; d.ortho_scale=W/100; d.clip_end=200; c.location=(0,-40,0); c.rotation_euler=(math.pi/2,0,0)
def sym(name,x,z,size,m=None,back=None,rz=-26,rx=10,depth=.24,y=-.62):
    g=grp((x,y,z),(math.radians(rx),0,math.radians(rz))); cs=LOGOS[name]; shape(cs,size,depth,m or cream(),bev=.018,parent=g)
    if back:
        from s_stack import area; shape([max(cs,key=area)],size*.97,depth*.5,back,parent=g,loc=(0,.03,0))
    return g
