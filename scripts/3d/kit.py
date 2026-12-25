"""Shared 3D kit: one camera, one light rig, one set of materials for every machine."""
import bpy, bmesh, math, json, os
from mathutils import Vector, Matrix
HERE=os.path.dirname(os.path.abspath(__file__))
AZ,EL=math.radians(30),math.radians(25)
R=Vector((math.cos(AZ),math.sin(AZ),0))
U=Vector((-math.sin(EL)*math.sin(AZ),math.sin(EL)*math.cos(AZ),math.cos(EL)))
D=Vector((math.cos(EL)*math.sin(AZ),-math.cos(EL)*math.cos(AZ),math.sin(EL)))
FONT={'shr':HERE+'/fonts/Shrikhand-Regular.ttf','geist':HERE+'/fonts/Geist-Bold.ttf','pixel':HERE+'/fonts/SpecialGothicExpandedOne.ttf','vt':HERE+'/fonts/SpecialGothicCondensedOne.ttf','sat':HERE+'/fonts/SpecialGothic-Bold.ttf','satm':HERE+'/fonts/SpecialGothic-Medium.ttf'}
FRONT=(math.pi/2,0,0); RIGHT=(math.pi/2,0,math.pi/2); TOP=(0,0,0)
def lin(h):
    h=h.lstrip('#'); c=[int(h[i:i+2],16)/255 for i in (0,2,4)]
    return [x/12.92 if x<=.04045 else ((x+.055)/1.055)**2.4 for x in c]
def P(p): p=Vector(p); return (p.dot(R),-p.dot(U))
def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True); sc=bpy.context.scene; sc.render.engine='CYCLES'
    p=bpy.context.preferences.addons['cycles'].preferences; dt=os.environ.get('CY_DEV','OPTIX'); p.compute_device_type=dt; p.get_devices()
    for d in p.devices: d.use=(d.type==dt)
    c=sc.cycles; c.device='GPU'; c.use_denoising=True; c.max_bounces=8; c.diffuse_bounces=4; c.glossy_bounces=4; c.transmission_bounces=8; c.sample_clamp_indirect=6; c.use_adaptive_sampling=True; c.adaptive_threshold=.012
    try: c.denoiser='OPENIMAGEDENOISE'; c.denoising_use_gpu=True
    except Exception as e: print('denoiser',e)
    sc.view_settings.view_transform='Khronos PBR Neutral'; sc.view_settings.look='None'; sc.view_settings.exposure=0
    sc.render.film_transparent=False; sc.render.image_settings.file_format='PNG'; sc.render.image_settings.color_mode='RGBA'; sc.render.image_settings.color_depth='8'
    return sc
def link(o,parent=None):
    bpy.context.scene.collection.objects.link(o)
    if parent: o.parent=parent
    return o
def _set(b,k,v):
    if k in b.inputs: b.inputs[k].default_value=v
def mat(name,hexc='#888888',rough=.45,metal=0,coat=0,bump=0,bscale=300,emit=0,trans=0,ior=1.45,spec=.5,alpha=1):
    m=bpy.data.materials.get(name)
    if m: return m
    m=bpy.data.materials.new(name)
    if not m.node_tree: m.use_nodes=True
    nt=m.node_tree; b=next(n for n in nt.nodes if n.type=='BSDF_PRINCIPLED'); c=(*lin(hexc),1)
    _set(b,'Base Color',c); _set(b,'Roughness',rough); _set(b,'Metallic',metal); _set(b,'Coat Weight',coat); _set(b,'Coat Roughness',.12); _set(b,'IOR',ior); _set(b,'Transmission Weight',trans); _set(b,'Specular IOR Level',spec)
    if emit: _set(b,'Emission Color',c); _set(b,'Emission Strength',emit)
    if bump:
        tc=nt.nodes.new('ShaderNodeTexCoord'); n=nt.nodes.new('ShaderNodeTexNoise'); n.inputs['Scale'].default_value=bscale; n.inputs['Detail'].default_value=3
        bp=nt.nodes.new('ShaderNodeBump'); bp.inputs['Strength'].default_value=bump; bp.inputs['Distance'].default_value=.02
        nt.links.new(tc.outputs['Object'],n.inputs['Vector']); nt.links.new(n.outputs[0],bp.inputs['Height']); nt.links.new(bp.outputs['Normal'],b.inputs['Normal'])
    return m
# ---- palette: the violet wall, cream plastic, charcoal and lamp amber of the user's own 3D room
def cream():  return mat('cream','#E9DFCB',.42,coat=.12,bump=.05,bscale=90)
def shell():  return mat('shell','#D8CDB8',.5,bump=.05,bscale=90)
def ink():    return mat('ink','#1A1B1D',.5,coat=.1)
def char():   return mat('char','#28292C',.48,coat=.15,bump=.04,bscale=90)
def slate():  return mat('slate','#4C4F52',.5,bump=.04,bscale=90)
def amber():  return mat('amber','#F2A03A',.38,coat=.25)
def red():    return mat('red','#D9412F',.35,coat=.3)
def green():  return mat('green','#4E9B57',.4,coat=.2)
def rubber(): return mat('rubber','#222325',.78,bump=.12,bscale=60)
def steel():  return mat('steel','#BABBBC',.28,metal=1)
def brass():  return mat('brass','#C99A4B',.3,metal=1)
def glass():  return mat('glassk','#0C0D0E',.08,coat=1)
def card():   return mat('card','#C89A66',.72,bump=.1,bscale=40)
def paper():  return mat('paper','#F4EEDF',.7)
def lamp(h='#FFC56B',s=6): return mat('lamp'+h+str(s),h,.4,emit=s)
def walnut():
    m=bpy.data.materials.get('walnut')
    if m: return m
    m=mat('walnut','#6B4028',.42,coat=.15); nt=m.node_tree; b=next(n for n in nt.nodes if n.type=='BSDF_PRINCIPLED')
    tc=nt.nodes.new('ShaderNodeTexCoord'); mp=nt.nodes.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value=(.35,3.2,3.2)
    n=nt.nodes.new('ShaderNodeTexNoise'); n.inputs['Scale'].default_value=2.2; n.inputs['Detail'].default_value=8; n.inputs['Distortion'].default_value=1.2
    r=nt.nodes.new('ShaderNodeValToRGB'); r.color_ramp.elements[0].position=.32; r.color_ramp.elements[0].color=(*lin('#3E2216'),1); r.color_ramp.elements[1].position=.7; r.color_ramp.elements[1].color=(*lin('#8A5535'),1)
    nt.links.new(tc.outputs['Object'],mp.inputs['Vector']); nt.links.new(mp.outputs['Vector'],n.inputs['Vector']); nt.links.new(n.outputs[0],r.inputs['Fac']); nt.links.new(r.outputs['Color'],b.inputs['Base Color'])
    return m
def _finish(o,m,r,seg,ang=35):
    for p in o.data.polygons: p.use_smooth=True
    if m: o.data.materials.append(m)
    if r:
        b=o.modifiers.new('bev','BEVEL'); b.width=r; b.segments=seg; b.limit_method='ANGLE'; b.angle_limit=math.radians(ang); b.harden_normals=True
    return o
def box(size,loc=(0,0,0),m=None,r=.06,seg=4,rot=(0,0,0),parent=None,name='box'):
    me=bpy.data.meshes.new(name); bm=bmesh.new(); bmesh.ops.create_cube(bm,size=1); bmesh.ops.scale(bm,vec=size,verts=bm.verts); bm.to_mesh(me); bm.free()
    o=bpy.data.objects.new(name,me); o.location=loc; o.rotation_euler=rot; return _finish(link(o,parent),m,r,seg)
def slab(w,h,d,rad,loc=(0,0,0),m=None,r=.04,rot=FRONT,parent=None,name='slab',n=10,seg=4):
    """Rounded rectangle w x h extruded by d. Local XY is the face; +Z local is the outward normal. loc = centre of the solid."""
    pts=[]
    for cx,cy,a0 in ((w/2-rad,h/2-rad,0),(-w/2+rad,h/2-rad,90),(-w/2+rad,-h/2+rad,180),(w/2-rad,-h/2+rad,270)):
        for i in range(n+1): a=math.radians(a0+90*i/n); pts.append((cx+rad*math.cos(a),cy+rad*math.sin(a)))
    me=bpy.data.meshes.new(name); bm=bmesh.new(); vs=[bm.verts.new((x,y,-d/2)) for x,y in pts]; f=bm.faces.new(vs[::-1])
    ex=bmesh.ops.extrude_face_region(bm,geom=[f]); up=[v for v in ex['geom'] if isinstance(v,bmesh.types.BMVert)]; bmesh.ops.translate(bm,vec=(0,0,d),verts=up); bmesh.ops.recalc_face_normals(bm,faces=bm.faces); bm.to_mesh(me); bm.free()
    o=bpy.data.objects.new(name,me); o.location=loc; o.rotation_euler=rot; return _finish(link(o,parent),m,r,seg)
def cyl(rad,h,loc=(0,0,0),m=None,axis='Z',r=.03,n=72,parent=None,rad2=None,name='cyl',seg=3,rot=None):
    me=bpy.data.meshes.new(name); bm=bmesh.new(); bmesh.ops.create_cone(bm,cap_ends=True,segments=n,radius1=rad,radius2=rad if rad2 is None else rad2,depth=h); bm.to_mesh(me); bm.free()
    o=bpy.data.objects.new(name,me); o.location=loc; o.rotation_euler=rot or {'Z':(0,0,0),'Y':FRONT,'X':(0,math.pi/2,0)}[axis]; return _finish(link(o,parent),m,r,seg)
def ball(rad,loc,m,parent=None,scale=(1,1,1)):
    me=bpy.data.meshes.new('ball'); bm=bmesh.new(); bmesh.ops.create_uvsphere(bm,u_segments=48,v_segments=24,radius=rad); bm.to_mesh(me); bm.free()
    o=bpy.data.objects.new('ball',me); o.location=loc; o.scale=scale; return _finish(link(o,parent),m,0,0)
def tube(pts,rad,m,cyclic=False,parent=None,smooth=True):
    c=bpy.data.curves.new('tube','CURVE'); c.dimensions='3D'; c.bevel_depth=rad; c.bevel_resolution=6; c.resolution_u=16
    if smooth:
        s=c.splines.new('NURBS'); s.points.add(len(pts)-1); s.order_u=4; s.use_endpoint_u=not cyclic; s.use_cyclic_u=cyclic
        for q,p in zip(s.points,pts): q.co=(*p,1)
    else:
        s=c.splines.new('POLY'); s.points.add(len(pts)-1); s.use_cyclic_u=cyclic
        for q,p in zip(s.points,pts): q.co=(*p,1)
    o=bpy.data.objects.new('tube',c); o.data.materials.append(m); return link(o,parent)
def cut(o,cutter):
    b=o.modifiers.new('cut','BOOLEAN'); b.object=cutter; b.operation='DIFFERENCE'; b.solver='EXACT'; cutter.hide_render=True; cutter.hide_viewport=True; cutter['tool']=1
    n=len(o.modifiers)-1; o.modifiers.move(n,0); return o
_f={}
def txt(s,font='vt',size=.3,loc=(0,0,0),rot=FRONT,m=None,ext=.004,ax='CENTER',ay='CENTER',track=1,parent=None,lead=1):
    if font not in _f or _f[font] not in bpy.data.fonts.values(): _f[font]=bpy.data.fonts.load(FONT[font])
    c=bpy.data.curves.new('txt','FONT'); c.body=s; c.font=_f[font]; c.size=size; c.extrude=ext; c.align_x=ax; c.align_y=ay; c.space_character=track; c.space_line=lead
    o=bpy.data.objects.new('txt',c); o.location=loc; o.rotation_euler=rot; o.data.materials.append(m or ink()); return link(o,parent)
def grp(loc=(0,0,0),rot=(0,0,0),parent=None):
    o=bpy.data.objects.new('grp',None); o.location=loc; o.rotation_euler=rot; return link(o,parent)
def screen(img,w,h,loc=(0,0,0),rot=FRONT,parent=None,s=1.0,rad=.08):
    """The app's real screenshot as an emissive panel behind glass."""
    pts=[]
    for cx,cy,a0 in ((w/2-rad,h/2-rad,0),(-w/2+rad,h/2-rad,90),(-w/2+rad,-h/2+rad,180),(w/2-rad,-h/2+rad,270)):
        for i in range(9): a=math.radians(a0+90*i/8); pts.append((cx+rad*math.cos(a),cy+rad*math.sin(a)))
    me=bpy.data.meshes.new('screen'); bm=bmesh.new(); vs=[bm.verts.new((x,y,0)) for x,y in pts]; f=bm.faces.new(vs); uv=bm.loops.layers.uv.new('UVMap')
    for l in f.loops: l[uv].uv=(l.vert.co.x/w+.5,l.vert.co.y/h+.5)
    bm.to_mesh(me); bm.free(); o=bpy.data.objects.new('screen',me); o.location=loc; o.rotation_euler=rot
    m=bpy.data.materials.new('scr_'+os.path.basename(img)); 
    if not m.node_tree: m.use_nodes=True
    nt=m.node_tree; b=next(n for n in nt.nodes if n.type=='BSDF_PRINCIPLED'); t=nt.nodes.new('ShaderNodeTexImage'); t.image=bpy.data.images.load(img); t.interpolation='Cubic'; t.extension='EXTEND'
    _set(b,'Base Color',(0,0,0,1)); _set(b,'Roughness',.25); _set(b,'Specular IOR Level',.25); nt.links.new(t.outputs['Color'],b.inputs['Emission Color']); _set(b,'Emission Strength',s)
    me.materials.append(m); return link(o,parent)
def monitor(img,w,loc,rot=(0,0,0),ratio=.625,parent=None,body=None,bez=.16,depth=.34,s=1.0,led=True):
    """Screen in a rounded shell. loc = bottom centre; rot turns the whole unit."""
    h=w*ratio; g=grp(loc,rot,parent); B=body or cream()
    slab(w+2*bez+.1,h+2*bez+.22,depth,.2,(0,0,(h+2*bez+.22)/2),B,r=.05,parent=g); cz=(h+2*bez+.22)/2+.06
    slab(w+.12,h+.12,.05,.12,(0,-depth/2-.004,cz),glass(),r=.015,parent=g); sc=screen(img,w,h,(0,-depth/2-.034,cz),parent=g,s=s)
    if led: cyl(.035,.03,(w/2,-depth/2-.01,.13),lamp('#FFC56B',5),axis='Y',r=.008,n=24,parent=g)
    g['sw']=w; g['sh']=h; g['sy']=-depth/2-.034; g['sz']=cz; return g,sc
SET={'floor':'#23566B'}
def paint(h):
    """the paint that photographs as this colour: undoes the toe of the Khronos neutral tone curve"""
    t=lin(h); m=min(t); x=math.sqrt(m/6.25) if m<.04 else m+.04; return [min(.95,v+x-m) for v in t]
def rig(key=1.0,amb=1.0,center=(0,0,1.5),ground=True,**_):
    """A studio sweep: one flat colour from edge to edge, a hard-ish key from the front left for graphic shadows, a cool fill and a rim."""
    sc=bpy.context.scene; w=bpy.data.worlds.new('w'); sc.world=w
    if not w.node_tree: w.use_nodes=True
    bg=next(n for n in w.node_tree.nodes if n.type=='BACKGROUND'); bg.inputs[0].default_value=(*lin('#EEF0F0'),1); bg.inputs[1].default_value=.62*amb
    if ground:
        f=mat('floor','#808080',.95,spec=0); b=next(n for n in f.node_tree.nodes if n.type=='BSDF_PRINCIPLED'); b.inputs['Base Color'].default_value=(*paint(SET['floor']),1)
        me=bpy.data.meshes.new('floor'); me.from_pydata([(-90,-90,0),(90,-90,0),(90,90,0),(-90,90,0)],[],[(0,1,2,3)]); fo=bpy.data.objects.new('floor',me); me.materials.append(f); link(fo); fo['floor']=1
    l=bpy.data.lights.new('sun','SUN'); l.energy=2.5*key; l.angle=math.radians(7); l.color=lin('#FFF3E2'); o=bpy.data.objects.new('sun',l); o.rotation_euler=(-Vector((-5.5,-8.5,11))).to_track_quat('-Z','Y').to_euler(); link(o)
    def area(loc,tgt,size,e,hexc):
        l=bpy.data.lights.new('a','AREA'); l.shape='DISK'; l.size=size; l.energy=e; l.color=lin(hexc); o=bpy.data.objects.new('a',l); o.location=loc; o.rotation_euler=(Vector(tgt)-Vector(loc)).to_track_quat('-Z','Y').to_euler(); return link(o)
    c=Vector(center); area(c+Vector((4,11,9)),c,5,500*key,'#FFF1DC')
def go():
    """render; if the driver refuses OptiX kernels, carry on with CUDA on the same card"""
    try: bpy.ops.render.render(write_still=True)
    except RuntimeError as ex:
        pr=bpy.context.preferences.addons['cycles'].preferences; print('OptiX failed, using CUDA'); pr.compute_device_type='CUDA'; pr.get_devices()
        for d in pr.devices: d.use=(d.type=='CUDA')
        bpy.ops.render.render(write_still=True)
def camera(k,W,H,cx,cy):
    """k css px per world unit; (cx,cy) = centre of frame in projected units."""
    sc=bpy.context.scene; c=sc.camera
    if not c:
        d=bpy.data.cameras.new('cam'); c=link(bpy.data.objects.new('cam',d)); sc.camera=c; d.type='ORTHO'; d.sensor_fit='HORIZONTAL'; d.clip_end=500
    c.data.ortho_scale=W/k; tgt=R*cx+U*(-cy); c.matrix_world=Matrix.Translation(tgt+D*80)@Matrix((R,U,D)).transposed().to_4x4(); return c
def shoot(path,k,W,H,cx,cy,ss=1,spp=64,film=False,border=None):
    sc=bpy.context.scene; camera(k,W,H,cx,cy); r=sc.render; r.resolution_x=round(W*ss); r.resolution_y=round(H*ss); r.resolution_percentage=100; sc.cycles.samples=spp; r.film_transparent=film; r.filepath=path; r.use_border=False
    if border: r.use_border=True; r.use_crop_to_border=False; r.border_min_x,r.border_max_x,r.border_min_y,r.border_max_y=border
    go()
def sprite(objs,path,k,W,H,cx,cy,ss=2,spp=96,shadows=True,border=None):
    """Render only objs (plus the shadow they cast on everything else) on a transparent film."""
    keep=set()
    def walk(o):
        keep.add(o.name); [walk(c) for c in o.children]
    for o in objs: walk(o)
    st=[]
    for o in bpy.data.objects:
        if o.type in('MESH','CURVE','FONT') and o.name not in keep and not o.get('tool'):
            st.append((o,o.is_shadow_catcher,o.hide_render))
            if shadows and not o.get('nocatch'): o.is_shadow_catcher=True
            else: o.hide_render=True
    shoot(path,k,W,H,cx,cy,ss,spp,True,border)
    for o,a,b in st: o.is_shadow_catcher=a; o.hide_render=b
