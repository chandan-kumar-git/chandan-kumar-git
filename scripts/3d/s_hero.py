"""The room: every machine on one desk at night, a flip-dot board with the name on a plaster wall, one lamp. Rendered twice: lamp on and lamp off."""
from kit import *
import s_tunnel as T, s_forensics as F, s_aura as A, s_raksha as K, s_small as Z
WALL=5.2; CAMY=-52; CAMZ=15.0
def board(cx,cz,cols,rows,pitch,y=WALL-.42):
    w=cols*pitch+.9; h=rows*pitch+.9
    slab(w,h,.5,.28,(cx,y+.12,cz),char(),r=.07); slab(w-.42,h-.42,.05,.12,(cx,y-.14,cz),mat('boardbg','#151617',.9,spec=.1),r=.015)
    bm=bmesh.new(); r=pitch*.37
    for c in range(cols):
        for q in range(rows):
            x=cx+(c-(cols-1)/2)*pitch; z=cz+((rows-1)/2-q)*pitch; vs=[bm.verts.new((x+r*math.cos(a*math.pi/8),y-.172,z+r*math.sin(a*math.pi/8))) for a in range(16)]; bm.faces.new(vs)
    me=bpy.data.meshes.new('dots'); bm.to_mesh(me); bm.free(); me.materials.append(mat('dotoff','#23241F',.8,spec=.2)); link(bpy.data.objects.new('dots',me))
    for s in(-1,1): cyl(.13,.1,(cx+s*(w/2-.24),y-.17,cz+h/2-.24),steel(),axis='Y',n=24,r=.02)
def lamp_obj(x,y,flip=1,on=True,power=46000,tilt=22):
    B=mat('lblack','#161718',.35,coat=.5); g=grp((x,y,0))
    cyl(1.7,.34,(0,0,.17),B,parent=g,r=.1); cyl(1.32,.12,(0,0,.38),B,parent=g,r=.04); cyl(.3,.5,(0,0,.6),brass(),parent=g)
    a=(0,0,.7); b=(-1.5*flip,0,5.6); c=(1.5*flip,-.4,10.1); tube([a,b],.13,B,parent=g,smooth=False); tube([b,c],.13,B,parent=g,smooth=False)
    for p in(b,c): cyl(.27,.5,p,brass(),axis='Y',parent=g)
    ang=math.radians(32)*flip; h=grp(c,(math.radians(-14),-ang,0),parent=g)
    cyl(.62,1.1,(0,0,.1),B,parent=h,r=.1); cyl(.66,.2,(0,0,-.32),brass(),parent=h,r=.03); s=cyl(1.75,2.1,(0,0,-1.45),B,parent=h,rad2=.62,r=0); 
    k=cyl(1.67,2.1,(0,0,-1.52),None,parent=h,rad2=.54,r=0); cut(s,k); cyl(1.77,.18,(0,0,-2.45),brass(),parent=h,r=.02); k2=cyl(1.66,1,(0,0,-2.45),None,parent=h,r=0); cut(bpy.context.scene.collection.objects[-2],k2)
    ball(.62,(0,0,-1.6),mat('bulbon','#FFF6E0',.3,emit=9) if on else mat('bulboff','#D8D2C6',.3),parent=h)
    if on:
        l=bpy.data.lights.new('bulb','SPOT'); l.energy=power; l.color=lin('#FFC68C'); l.spot_size=math.radians(150); l.spot_blend=1; l.shadow_soft_size=.7; o=bpy.data.objects.new('bulb',l); o.location=(0,0,-2.9); o.rotation_euler=(math.radians(tilt),0,0); link(o,h)
    return h
def mug(x,y):
    S=mat('stone','#2E3133',.55,coat=.15,bump=.12,bscale=26); g=grp((x,y,0)); m=cyl(.62,1.35,(0,0,.68),S,parent=g,r=.05); c=cyl(.55,1.35,(0,0,.82),None,parent=g,r=.03); cut(m,c); cyl(.54,.02,(0,0,1.16),mat('coffee','#1A0E09',.12,coat=1),parent=g,r=0)
    tube([(.55,0,1.1),(1.05,0,1.1),(1.1,0,.45),(.55,0,.35)],.08,S,parent=g); return g
def worn(name,hexc,rough,metal=0,coat=0,dark=.72,scale=1.6):
    """paint or metal that has been handled: uneven colour and shine, and a fine grain"""
    m=mat(name,hexc,rough,metal=metal,coat=coat); nt=m.node_tree; b=next(n for n in nt.nodes if n.type=='BSDF_PRINCIPLED'); tc=nt.nodes.new('ShaderNodeTexCoord'); L=nt.links.new
    def noise(s,d): n=nt.nodes.new('ShaderNodeTexNoise'); n.inputs['Scale'].default_value=s; n.inputs['Detail'].default_value=d; L(tc.outputs['Object'],n.inputs['Vector']); return n
    big=noise(scale,9); fine=noise(70,4); c=lin(hexc)
    r=nt.nodes.new('ShaderNodeValToRGB'); r.color_ramp.elements[0].position=.33; r.color_ramp.elements[0].color=(*[v*dark for v in c],1); r.color_ramp.elements[1].position=.62; r.color_ramp.elements[1].color=(*c,1); L(big.outputs[0],r.inputs['Fac']); L(r.outputs['Color'],b.inputs['Base Color'])
    q=nt.nodes.new('ShaderNodeMapRange'); q.inputs['From Min'].default_value=.3; q.inputs['From Max'].default_value=.7; q.inputs['To Min'].default_value=max(.05,rough-.1); q.inputs['To Max'].default_value=min(1,rough+.14); L(big.outputs[0],q.inputs['Value']); L(q.outputs[0],b.inputs['Roughness'])
    u=nt.nodes.new('ShaderNodeBump'); u.inputs['Strength'].default_value=.1; u.inputs['Distance'].default_value=.02; L(fine.outputs[0],u.inputs['Height']); L(u.outputs['Normal'],b.inputs['Normal']); return m
def materials():
    """mat() returns a material that already exists, so making these first swaps the studio plastics for real ones, in this scene only"""
    worn('cream','#B9B3A7',.4,metal=.25,dark=.9,scale=.9); worn('shell','#9A9488',.45,metal=.25,dark=.9,scale=.9); worn('char','#1B1C1E',.42,coat=.1); worn('slate','#3A3D40',.45); worn('card','#8A6641',.85,scale=3)
    worn('amber','#B8762B',.34,metal=.6); mat('red','#9E2B1D',.35,coat=.3); mat('green','#2F6B42',.45); mat('paper','#CFC8B8',.8); worn('lblack','#0E0F10',.3,coat=.4)
def plaster():
    m=worn('plaster','#4A565D',.86,dark=.84,scale=.16); nt=m.node_tree; b=next(n for n in nt.nodes if n.type=='BSDF_PRINCIPLED'); tc=nt.nodes.new('ShaderNodeTexCoord'); n=nt.nodes.new('ShaderNodeTexNoise'); n.inputs['Scale'].default_value=1.1; n.inputs['Detail'].default_value=10; n.inputs['Roughness'].default_value=.62
    u=nt.nodes.new('ShaderNodeBump'); u.inputs['Strength'].default_value=.35; u.inputs['Distance'].default_value=.12; nt.links.new(tc.outputs['Object'],n.inputs['Vector']); nt.links.new(n.outputs[0],u.inputs['Height']); nt.links.new(u.outputs['Normal'],b.inputs['Normal']); return m
def spokes(g):
    """three-arm hubs for the tape reels; the SVG cuts each reel out of the picture and turns it"""
    for s in(-1,1):
        for a in(90,210,330): w=math.radians(a); box((.5,.06,.2),(s*3.05+.5*math.cos(w),-1.69,1.5+.5*math.sin(w)),steel(),r=.02,rot=(0,-w,0),parent=g)
        cyl(.34,.08,(s*3.05,-1.7,1.5),steel(),axis='Y',parent=g,r=.02); cyl(.1,.1,(s*3.05,-1.74,1.5),ink(),axis='Y',parent=g,r=.01)
def place(fn,x,y,s,rz=0,**k):
    g=grp((x,y,0),(0,0,math.radians(rz))); g.scale=(s,s,s); fn(g,**k) if k else fn(g); return g
def room(on=True):
    """evening: a dim cool window from the right, a weak warm fill, and the desk lamp does the rest"""
    sc=bpy.context.scene; sc.view_settings.view_transform='AgX'; sc.view_settings.look='AgX - Medium High Contrast'; sc.view_settings.exposure=.55; materials()
    w=bpy.data.worlds.new('w'); sc.world=w
    if not w.node_tree: w.use_nodes=True
    bg=next(n for n in w.node_tree.nodes if n.type=='BACKGROUND'); bg.inputs[0].default_value=(*lin('#A9BCCB'),1); bg.inputs[1].default_value=.15 if on else .09
    def area(loc,tgt,size,e,hexc):
        l=bpy.data.lights.new('a','AREA'); l.shape='DISK'; l.size=size; l.energy=e; l.color=lin(hexc); o=bpy.data.objects.new('a',l); o.location=loc; o.rotation_euler=(Vector(tgt)-Vector(loc)).to_track_quat('-Z','Y').to_euler(); return link(o)
    k=1 if on else .5
    area((-12,-24,20),(0,0,3),8,5200*k,'#FFE2BE'); area((27,-13,15),(4,0,4),7,6000*k,'#9FC3E6'); area((3,1.5,27),(3,0,2),5,2200*k,'#CFE0EE')
    m=worn('walnutdark','#4A2C1C',.34,coat=.2,dark=.45,scale=2.2); nt=m.node_tree; tc=next(n for n in nt.nodes if n.type=='TEX_COORD'); mp=nt.nodes.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value=(.16,2.6,2.6)
    big=next(n for n in nt.nodes if n.type=='TEX_NOISE' and n.inputs['Scale'].default_value<5); nt.links.new(tc.outputs['Object'],mp.inputs['Vector']); nt.links.new(mp.outputs['Vector'],big.inputs['Vector'])
    box((120,15.5,1.0),(0,-2.4,-.5),m,r=.06,seg=4); box((120,.6,40),(0,-3,-21),mat('under','#0E0C0A',.9),r=0); box((140,.4,60),(0,WALL+.2,10),plaster(),r=0)
if __name__=='__main__': pass
def desk(phone=False,on=True):
    r={}
    if not phone:
        r['lamp']=lamp_obj(-15.5,.6,1,on)
        place(K.machine,-10.0,-1.9,.76,10); r['nf_g']=place(F.machine,-1.9,-.3,.92,0); r['nf']=r['nf_g']; place(lambda p: F.slip(p,2.2),-1.9,-.3,.92,0)
        def aura(p): A.base(p); [A.plate(i,p,rot=(math.radians(13) if i==A.BAD else 0)) for i in range(A.N)]; A.ring(A.z(3),p)
        place(aura,5.6,-.6,.8,-14)
        def ts(p): T.machine(p,belt=(-4.4,4.6)); T.parcel(-3.2,p); T.parcel(3.4,p)
        place(ts,12.9,-.2,.78,-6)
        r['mug']=mug(8.6,-3.9)
    else:
        r['lamp']=lamp_obj(-6.9,2.2,1,on,15000,6)   # nearer the wall, and the headline hangs right above the light
        r['nf_g']=place(F.machine,.9,-.4,.98,0); r['nf']=r['nf_g']; place(lambda p: F.slip(p,2.2),.9,-.4,.98,0)
        def aura(p): A.base(p); [A.plate(i,p,rot=(math.radians(13) if i==A.BAD else 0)) for i in range(A.N)]; A.ring(A.z(3),p)
        place(aura,-5.3,-5.1,.62,16); r['mug']=mug(5.6,-5.4)
    spokes(r['nf_g'])
    for m in bpy.data.materials:   # screens sit in the exposure of the room instead of glaring
        if m.name.startswith('scr_'): next(n for n in m.node_tree.nodes if n.type=='BSDF_PRINCIPLED').inputs['Emission Strength'].default_value=.42
    return r
def hcam(vis_w,cz,W,H,lens=70):
    """vis_w = world units across the frame at the wall; cz = height shown at the middle of the frame."""
    sc=bpy.context.scene; d=bpy.data.cameras.new('hc'); c=link(bpy.data.objects.new('hc',d)); sc.camera=c; dist=WALL-CAMY; d.sensor_fit='HORIZONTAL'; d.sensor_width=36; d.lens=36*dist/vis_w; d.clip_end=500
    c.location=(0,CAMY,CAMZ); c.rotation_euler=(math.pi/2,0,0); d.shift_y=(cz-CAMZ)/vis_w; return c
def snap(path,W,H,ss,spp):
    sc=bpy.context.scene; r=sc.render; r.resolution_x=round(W*ss); r.resolution_y=round(H*ss); sc.cycles.samples=spp; r.filepath=path; r.use_border=False; r.film_transparent=False; go()
VIEW={'d':dict(W=846,H=500,vis=37.6,cz=7.75,board=(0,14.15,81,11,.40)),'p':dict(W=600,H=780,vis=18.6,cz=8.3,board=(0,15.6,45,19,.37))}
