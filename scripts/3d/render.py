"""Final frames. usage: blender -b --factory-startup -P render.py -- <quality> <scene> [scene...]   quality: draft|full
Writes out/<scene>_<d|p>.png, sprites out/<scene>~<name>.png and out/<scene>.json (projection data for the SVG step)."""
import sys,os,time; sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from kit import *
import s_tunnel as T, s_forensics as F, s_aura as A, s_raksha as K, s_small as Z, s_hero as H, s_glass as G, s_about as B, s_tokens as K_, s_keys as X_K, kit, theme
args=sys.argv[sys.argv.index('--')+1:]; Q=args[0]; names=args[1:]; OUT=HERE+'/out/'
SS={'draft':.5,'full':1.0}[Q]; SPP={'draft':32,'full':150}[Q]; DEN={846:2.0,600:1.5}; t0=time.time()
def ext(objs=None):
    """bounding box of objects in projected units"""
    bpy.context.view_layer.update(); X=[];Y=[]
    for o in objs or bpy.data.objects:
        if o.type in('MESH','CURVE','FONT') and not o.get('floor') and not o.get('tool') and not o.get('noext'):
            for c in o.bound_box: x,y=P(o.matrix_world@Vector(c)); X.append(x);Y.append(y)
    return min(X),min(Y),max(X),max(Y)
def fit(e,rect,W,Hh,ax=.5,ay=.5):
    """scale and centre so box e sits inside rect (css px) of a W x Hh frame"""
    x0,y0,x1,y1=rect; k=min((x1-x0)/(e[2]-e[0]),(y1-y0)/(e[3]-e[1])); fx=x0+((x1-x0)-k*(e[2]-e[0]))*ax; fy=y0+((y1-y0)-k*(e[3]-e[1]))*ay
    return k,e[0]+(W/2-fx)/k,e[1]+(Hh/2-fy)/k
META={}
def base(n,views):
    META[n]={'views':{}}
    for v,(W,Hh,k,cx,cy) in views.items():
        ss=SS*DEN[W]; shoot(OUT+f'{n}_{v}.png',k,W,Hh,cx,cy,ss,SPP); META[n]['views'][v]=dict(W=W,H=Hh,k=k,cx=cx,cy=cy); print('BASE',n,v,round(k,2),round(time.time()-t0,1),flush=True)
def spr(n,name,objs,shadows=True,pad=.7,ppu=None):
    """sprite rendered at a fixed density, cropped later; stores its frame in projected units"""
    e=ext(objs); ppu=ppu or max(q['k']*DEN[q['W']] for q in META[n]['views'].values()); L,T_,R_,B_=(.5,.8,2.6,.6) if shadows else (pad,)*4; e=(e[0]-L,e[1]-T_,e[2]+R_,e[3]+B_); W=(e[2]-e[0])*ppu; Hh=(e[3]-e[1])*ppu; cx=(e[0]+e[2])/2; cy=(e[1]+e[3])/2
    sprite(objs,OUT+f'{n}~{name}.png',ppu,W,Hh,cx,cy,SS,max(48,SPP*2//3),shadows); META[n].setdefault('spr',{})[name]=dict(x=cx-W/2/ppu,y=cy-Hh/2/ppu,w=W/ppu,h=Hh/ppu); print('  spr',name,round(time.time()-t0,1),flush=True)
def flat(*gs):
    r=[]
    def w(o): r.append(o); [w(c) for c in o.children]
    for g in gs: w(g)
    return [o for o in r if o.type!='EMPTY']
def pts(n,d): bpy.context.view_layer.update(); META[n]['pts']={k:P(v) for k,v in d.items()}
def plane(n,d):
    """named planes: origin + projected x and y basis (y basis points up the plane)"""
    bpy.context.view_layer.update(); q=META[n].setdefault('planes',{})
    for k,(m,o,ax,ay) in d.items():
        m=m or Matrix.Identity(4); O=P(m@Vector(o)); X=P(m@(Vector(o)+Vector(ax))); Y=P(m@(Vector(o)+Vector(ay))); q[k]=dict(o=O,x=(X[0]-O[0],X[1]-O[1]),y=(Y[0]-O[0],Y[1]-O[1]))
def done(n): json.dump(META[n],open(OUT+n+'.json','w')); print('DONE',n,round(time.time()-t0,1),flush=True)
X_,Y_,Z_=(1,0,0),(0,1,0),(0,0,1)

def tunnel():
    reset(); rig(center=(0,0,2.2),key=1.05); r=T.machine(belt=(-15,13)); bpy.context.view_layer.update(); body=[o for o in bpy.data.objects if o.type!='EMPTY' and not o.get('floor')]
    core=[o for o in body if abs((o.matrix_world.translation.x))<2.3 and max(o.dimensions)<8]; e=ext(core)
    k,cx,cy=fit(e,(96,22,424,480),846,500,.0,.5); kp,px,py=fit(e,(150,304,520,776),600,800,.5,.5); base('ts',{'d':(846,500,k,cx,cy),'p':(600,800,kp,px,py)})
    x=5.2; p=T.parcel(x); spr('ts','parcel',flat(p)); 
    for l in 'ABCEF':
        g=T.tag(l,x); spr('ts','tag'+l,flat(g),shadows=False,pad=.15); [bpy.data.objects.remove(o,do_unlink=True) for o in flat(g)]
    plane('ts',{'front':(None,(0,-1.95,0),X_,Z_),'top':(None,(0,0,1.2),X_,Y_),'side':(None,(1.95,0,0),Y_,Z_)}); META['ts']['spx']=x; m=r['mon'].matrix_world
    plane('ts',{'mon':(m,(0,r['mon']['sy'],r['mon']['sz']),X_,Z_)}); done('ts')
def forensics():
    reset(); rig(center=(0,0,2.8),key=1.05); g=F.machine(); e=ext()
    k,cx,cy=fit(e,(322,22,834,484),846,500,1,.5); kp,px,py=fit(e,(14,304,586,786),600,800,.5,.4); base('nf',{'d':(846,500,k,cx,cy),'p':(600,800,kp,px,py)})
    s=F.slip(); spr('nf','slip',[s],shadows=False,pad=.1); plane('nf',{'front':(None,(0,-1.6,F.RZ),X_,Z_),'reel':(None,(0,-1.675,F.RZ),X_,Z_),'slip':(None,(3.35,-.562,3.79),X_,Z_),'mon':(g.matrix_world,(0,g['sy'],g['sz']),X_,Z_)}); META['nf']['mon']=[g['sw'],g['sh']]; done('nf')
def aura():
    reset(); rig(center=(1.2,0,2.6),key=1.05); A.base(); P4=None
    for i in range(A.N):
        if i!=A.BAD: A.plate(i)
    g=A.console((5.75,1.3,.1)); e=ext(); rmax=ext([o for o in bpy.data.objects if o.type=='MESH' and o.name.startswith('slab')][:1])
    k,px,py=fit((e[0]-.75,e[1],e[2],e[3]),(12,300,588,784),600,800,.5,.6); base('au',{'p':(600,800,k,px,py)})
    for n,a in(('p0',0),('p1',7),('p2',14)):
        q=A.plate(A.BAD,rot=math.radians(a)); spr('au',n,flat(q),pad=.35); [bpy.data.objects.remove(o,do_unlink=True) for o in flat(q)]
    # the ring in two halves so the tower can stand inside it
    for nm,s in(('ringF',1),('ringB',-1)):
        os_=A.ring(0); d=16; off=d/2-(.0 if s>0 else .12); c=box((d,d,6),(s*off/math.sqrt(2),-s*off/math.sqrt(2),0),None,r=0,rot=(0,0,math.pi/4)); 
        for o in os_: b=o.modifiers.new('half','BOOLEAN'); b.object=c; b.operation='INTERSECT'; b.solver='EXACT'; o.modifiers.move(len(o.modifiers)-1,1)
        c.hide_render=True; c.hide_viewport=True; c['tool']=1; e2=(-3.3,-2.2,3.3,2.2); ppu=k*1.5; W=6.6*ppu; Hh=4.4*ppu
        fl=[o for o in bpy.data.objects if o.get('floor')]; [setattr(o,'hide_render',True) for o in fl]
        sprite(os_,OUT+f'au~{nm}.png',ppu,W,Hh,0,0,SS,max(48,SPP//2),False); META['au']['spr'][nm]=dict(x=-3.3,y=-2.2,w=6.6,h=4.4); print('  spr',nm,flush=True); [bpy.data.objects.remove(o,do_unlink=True) for o in os_+[c]]; [setattr(o,'hide_render',False) for o in fl]
    plane('au',{f'pl{i}':(None,(0,-A.W/2-.04,A.z(i)),X_,Z_) for i in range(A.N)}); META['au']['z']=[A.z(i) for i in range(A.N)]; plane('au',{'pl4r':(Matrix.Translation((0,0,A.z(A.BAD)))@Matrix.Rotation(math.radians(14),4,'Z'),(0,-A.W/2-.04,0),X_,Z_)}); plane('au',{'axis':(None,(0,0,0),X_,Z_),'mon':(g.matrix_world,(0,g['sy'],g['sz']),X_,Z_)}); done('au')
def raksha():
    reset(); rig(center=(0,.6,2.4),key=1.05); g=K.machine(); e=ext()
    k,px,py=fit(e,(16,296,584,782),600,800,.5,.6); base('rn',{'p':(600,800,k,px,py)})
    plane('rn',{'scope':(None,(*K.RC,K.TOPZ+.145),X_,Y_),'beacon':(None,(2.6,1.35,K.TOPZ+.32),X_,Z_),'mon':(g.matrix_world,(0,g['sy'],g['sz']),X_,Z_),'key':(None,(0,0,K.TOPZ+.14),X_,Y_)}); done('rn')
def small(n,build,sprites,planes,extra=None):
    reset(); rig(center=(0,0,1.9),key=1.05); r=build(); e=extra or ext(); k,px,py=fit(e,(34,262,566,652),600,680,.5,.55); base(n,{'p':(600,680,k,px,py)}); sprites(r); planes(r); done(n)
def rm(os_): [bpy.data.objects.remove(o,do_unlink=True) for o in os_]
def cve():
    def b(): g=Z.cve(); return g
    def s(g): o=Z.fader(0,0,g); spr('cv','fader',o,pad=.4); 
    def p(g):
        plane('cv',{'desk':(g.matrix_world,(0,0,.53),X_,Y_),'meter':(None,Z.METER,X_,Z_),'face':(None,(0,1.245,2.74),X_,Z_)}); bpy.context.view_layer.update(); m=g.matrix_world; META['cv']['f0']=P(m@Vector((Z.FX(0),Z.fader_xy(0),.53))); META['cv']['fx']=[P(m@Vector((Z.FX(i),Z.fader_xy(0),.53))) for i in range(4)]; META['cv']['fv']=[P(m@Vector((Z.FX(i),Z.fader_xy(w[1]),.53))) for i,w in enumerate(Z.WORDS)]; META['cv']['words']=Z.WORDS
    small('cv',b,s,p)
def url():
    def s(r):
        for i in range(5): o=Z.weight(i); spr('ur',f'w{i}',o,pad=.25)
    def b():
        Z.url(); return None
    reset(); rig(center=(0,0,1.9)); Z.url(); [Z.weight(i) for i in range(5)]; e=ext(); 
    small('ur',b,s,lambda r: plane('ur',{'dial':(None,(Z.DIAL[0],-1.6,Z.DIAL[2]),X_,Z_)}),extra=e)
def vir():
    im=HERE+'/tex/vir_photo_sq.jpg'
    def b(): Z.virasat(); Z.jar((3.15,-.75,0)); return None
    def s(r):
        g=Z.photo((0,.1,4.15),(math.pi/2,0,0),img=im,pin=False); spr('vi','photo',flat(g),pad=.1,shadows=False); rm(flat(g)); g=Z.photo((0,-2.62,.235),(0,0,0),pin=False,img=im); spr('vi','clean',flat(g),pad=.25); rm(flat(g)); g=Z.pin((0,0,0)); META['vi']['pinat']=P((0,0,0)); spr('vi','pin',flat(g),pad=.1,shadows=False)
    reset(); rig(center=(0,0,1.9)); Z.virasat(); Z.jar((3.15,-.75,0)); Z.photo((0,.1,4.15),(math.pi/2,0,0),img=im); e=ext()
    small('vi',b,s,lambda r: plane('vi',{'slot':(None,(0,.1,2.93),X_,Z_),'photo':(None,(0,.07,4.15),X_,Z_),'out':(None,(0,-2.62,.25),X_,Y_),'jar':(None,(3.15,-.75,.4),X_,Z_),'panel':(None,(0,-1.31,2.0),X_,Z_)}),extra=e)
def arb():
    def s(r): o=Z.coin((0,0,Z.TZ+.3)); spr('ar','coin',o,pad=.4); rm(o)
    small('ar',lambda: Z.arb(),s,lambda r: plane('ar',{'top':(None,(0,0,Z.TZ+.3),X_,Y_),'st':(None,(0,0,Z.TZ+.19),X_,Y_),'front':(None,(0,-3.0,.56),X_,Z_)})); 
def credit():
    small('cr',lambda: Z.credit(),lambda r: None,lambda r: (plane('cr',{'face':(None,(0,-.515,Z.BZ),X_,Z_)}),META['cr'].update(cells=dict(cols=Z.COLS,rows=Z.ROWS,cw=Z.CW,ch=Z.CHH))))
def grid():
    def s(r):
        o=Z.coin((0,-.95,.95),r=.3); spr('gr','coin',o,pad=.2,shadows=False); rm(o)
    small('gr',lambda: Z.grid(),s,lambda r: plane('gr',{'coin':(None,(0,-.95,.95),X_,Y_),'up':(None,(0,-.95,.95),X_,Z_),'winB':(None,(2.35,.55-.99,.42+.85),X_,Z_),'lawn':(None,(0,0,.39),X_,Y_),'winA':(None,(-2.35,.55-.99,.42+.85),X_,Z_)}))
def hero():
    from bpy_extras.object_utils import world_to_camera_view as wc
    M={}
    for v,on in (('d',False),('d',True),('p',False),('p',True)):
        q=dict(H.VIEW[v]); reset(); H.room(on); H.board(*q['board']); g=H.desk(v=='p',on); c=H.hcam(q['vis'],q['cz'],q['W'],q['H']); sc=bpy.context.scene; r=sc.render; ss=SS*DEN[q['W']]
        r.resolution_x=round(q['W']*ss); r.resolution_y=round(q['H']*ss); sc.cycles.samples=SPP; r.film_transparent=False; r.filepath=OUT+f'he_{v}{"" if on else "_off"}.png'; r.use_border=False; go(); bpy.context.view_layer.update()
        def f(p): a=wc(sc,c,Vector(p)); return (a.x*q['W'],(1-a.y)*q['H'])
        bx,bz,nc,nr,pt=q['board']; yy=H.WALL-.42-.172; q['dot0'],q['dot1']=(f((bx+(i-(nc-1)/2)*pt,yy,bz+((nr-1)/2-j)*pt)) for i,j in((0,0),(nc-1,nr-1)))
        L=lambda k,p: f(g[k].matrix_world@Vector(p)); q['reels']=[(*L('nf',(s*3.05,-1.69,1.5)),abs(L('nf',(.71,-1.69,1.5))[0]-L('nf',(0,-1.69,1.5))[0])) for s in(-1,1)]
        q['tape']=[L('nf',(-1.6,-1.62,1.84)),L('nf',(1.6,-1.62,1.16))]; q['bulb']=L('lamp',(0,0,-1.9)); q['cord']=L('lamp',(1.2,-.3,-2.4)); q['mug']=L('mug',(0,0,1.3)); q['screens']=[]
        for o in bpy.data.objects:
            if o.name.startswith('screen') and o.type=='MESH':
                X=[v_.co.x for v_ in o.data.vertices]; Y=[v_.co.y for v_ in o.data.vertices]; q['screens'].append([f(o.matrix_world@Vector((x,y,0))) for x,y in((min(X),max(Y)),(max(X),max(Y)),(min(X),min(Y)))])
        M[v]=q; print('HERO',v,on,round(time.time()-t0,1),flush=True)
    json.dump(M,open(OUT+'he.json','w'))
def keys(n,v,cols,W,Hh,rect):
    reset(); rig(center=(0,0,3)); g=X_K.frame(); yd,w=X_K.board(cols,g); [X_K.key(i,cols,False,g) for i in range(len(X_K.KEYS))]; bpy.context.view_layer.update(); lo=min((o.matrix_world@Vector(c)).z for o in flat(g) for c in o.bound_box); g.location.z-=lo; bpy.context.view_layer.update()
    e=ext(); k,cx,cy=fit(e,rect,W,Hh,.5,1); base(n,{v:(W,Hh,k,cx,cy)}); M=g.matrix_world; META[n]['lcd']=list(M@Vector((0,yd,.29))); META[n]['lw']=w-.94; nr=M.to_3x3()@Vector((0,0,1)); a=P(nr); META[n]['up']=[a[0]*.34,a[1]*.34]; bpy.context.view_layer.update()
    for i in range(len(X_K.KEYS)): o=X_K.key(i,cols,True,g); spr(n,'k%d'%i,flat(o),shadows=False,pad=.05); rm(flat(o))
    done(n)
TINT=dict(t='#6A3B33',p='#2E5A69',m='#80561F',b='#335C4B')   # each note is glass in its project's colour
def glassy(only=None):
    """empty glass panes: contact keys, buttons and project notes. The moving objects come from tokens()"""
    T,P_,M_,B_=theme.TOMATO,theme.PETROL,theme.MUSTARD,theme.BONE; META['gl']={'views':{}}
    def go_(n,W,H,rad,discs,den=2,fl=None,back='#4A5056'):
        reset(); G.setup(W/100,H/100,rad/100,discs,fl,back=back); G.fcam(W,H); sc=bpy.context.scene; r=sc.render; r.resolution_x=round(W*den*SS); r.resolution_y=round(H*den*SS); sc.cycles.samples=SPP; r.filepath=OUT+f'gl_{n}.png'; r.use_border=False; go(); META['gl']['views'][n]=dict(W=W,H=H,r=rad); print('GLASS',n,round(time.time()-t0,1),flush=True)
    for n,c in(('linkedin',P_),('resume',T),('portfolio',M_)): go_(n,546,200,32,[(-1.72,0,1.24,c)],fl=(-2.9,-.8))
    for n,c in(('demo',T),('code',P_),('walk',M_)): go_(n,256,256,32,[(0,.34,.74,c)])
    for n,W,H,rad,den in(('note',563,128,16,2),('note-long',695,128,16,2),('note-full',828,96,16,2),('note-phone-0',600,300,33,1.5),('note-phone-1',600,370,33,1.5),('note-phone-2',600,440,33,1.5)):
        w,h=W/200,H/200
        for c,(a,b) in dict(t=(T,M_),p=(P_,B_),m=(M_,T),b=(theme.BOTTLE,M_)).items():
            if n=='note-full' and c!='m' or n=='note-long' and c in 'mb': continue
            go_(n+'-'+c,W,H,rad,[(w-.25,h*.2,h*1.25,a),(w+.1,-h*.9,h*.9,b)] if den==2 else [(w-.5,h*.25,1.5,a),(w+.3,-h*.9,1.1,b)],den,(w-(.95 if den==2 else 1.5),w+.2),TINT[c])
    json.dump(META['gl'],open(OUT+'gl.json','w')); print('DONE gl',flush=True)
def tokens():
    """every part of every small object, each on its own transparent square of the same size"""
    def shot(path,u,den):
        G.fcam(u*100,u*100); sc=bpy.context.scene; r=sc.render; r.resolution_x=r.resolution_y=round(u*100*den*SS); sc.cycles.samples=SPP; r.film_transparent=True; r.filepath=path; r.use_border=False; go()
    M={}
    for n,f in {**K_.NOTES,**K_.OTHER}.items():
        reset(); u=1.6 if n in K_.NOTES or n=='code' else 2.3; K_.lights(u/1.5); parts=f(); M[n]=dict(u=u,parts=list(parts)); allo={k:flat(g) for k,g in parts.items()}
        for k in parts:
            for q,os_ in allo.items():
                for o in os_: o.hide_render=q!=k
            shot(OUT+f'tk~{n}~{k}.png',u,2.6 if u<2 else 2)
        print('TOKEN',n,round(time.time()-t0,1),flush=True)
    for n,(f,N,u) in K_.SPIN.items():
        for i in range(N): reset(); K_.lights(u/1.5); f(i,N); shot(OUT+f'tk~{n}~{i:02d}.png',u,2)
        M[n]=dict(u=u,n=N); print('TOKEN',n,round(time.time()-t0,1),flush=True)
    json.dump(M,open(OUT+'tk.json','w')); print('DONE tk',flush=True)
def about(n,v,spots,W,Hh,rect):
    reset(); rig(center=(0,0,3)); B.build(spots); th=B.things(spots); e=ext(); al=[o for q in th.values() for o in q]
    vis=[x for o in al for x in flat(o)]; k,cx,cy=fit(e,rect,W,Hh,.5,1)
    for o in vis: o.hide_render=True
    base(n,{v:(W,Hh,k,cx,cy)})
    for o in vis: o.hide_render=False
    for q,os_ in th.items():
        me=[x for o in os_ for x in flat(o)]
        for o in vis: o.hide_render=o not in me; o.is_shadow_catcher=False
        rest=[o for o in vis if o not in me]; [o.__setitem__('nocatch',1) for o in rest]; hid=[(o,o.hide_render) for o in rest]; sprite_only(n,q,me,rest)
    for o in vis: o.hide_render=False
    o=B.ball_(*spots[3]); spr(n,'ball',[o],shadows=False,pad=.15); META[n]['spots']=spots; META[n]['tops']=B.TOPS; done(n)
def sprite_only(n,name,me,rest):
    """a part with the shadow it throws on its plinth, but not on the other parts"""
    for o in rest: o['tool']=1; o.hide_render=True
    spr(n,name,me,shadows=True)
    for o in rest: del o['tool']
FN=dict(kb=lambda: keys('kb','d',9,846,660,(22,96,824,640)),kp=lambda: keys('kp','p',6,600,800,(18,210,582,784)),gl=glassy,tk=tokens,ab=lambda: about('ab','d',B.ROW,846,800,(20,110,826,780)),ap=lambda: about('ap','p',B.QUAD,600,1240,(24,330,576,1215)),ts=tunnel,nf=forensics,au=aura,rn=raksha,cv=cve,ur=url,vi=vir,ar=arb,cr=credit,gr=grid,he=hero)
import traceback
for n in names:
    kit.SET['floor']=theme.BG.get(n,theme.INKY)
    try: FN[n]()
    except Exception: print('FAILED',n); traceback.print_exc()
print('ALLDONE',round(time.time()-t0,1),flush=True)
