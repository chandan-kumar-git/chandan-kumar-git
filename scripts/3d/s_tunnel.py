from kit import *
GRADES={'A':'#4E9B57','B':'#8DB049','C':'#E3B23C','E':'#E07A35','F':'#D9412F'}
def machine(parent=None,belt=(-13,13),mon=True):
    """Airport style scanner: sealed parcels go in, a grade comes out, nothing is opened."""
    L=belt[1]-belt[0]; mx=(belt[0]+belt[1])/2; o={}
    # conveyor
    for y in(-1.42,1.42): box((L,.2,.62),(mx,y,1.02),cream(),r=.06,parent=parent)
    box((L,2.66,.14),(mx,0,1.13),rubber(),r=.02,parent=parent)
    box((L,.05,.09),(mx,-1.535,1.06),amber(),r=.01,parent=parent)
    for x in(-10.6,-7.2,-3.9,3.9,7.2,10.6):
        if belt[0]<x<belt[1]:
            for y in(-1.1,1.1): box((.26,.26,.8),(x,y,.4),char(),r=.05,parent=parent); 
            box((.5,2.7,.1),(x,0,.05),char(),r=.03,parent=parent)
    # housing with a real tunnel through it
    h=box((3.9,3.7,3.5),(0,0,1.95),cream(),r=.16,seg=6,parent=parent); c=box((6,2.55,1.85),(0,0,2.125),None,r=.12,parent=parent); cut(h,c)
    inn=mat('inner','#151617',.7)
    for y in(-1.36,1.36): box((3.6,.1,1.9),(0,y,2.12),inn,r=0,parent=parent)
    box((3.6,2.6,.1),(0,0,3.1),inn,r=0,parent=parent)
    # exit frame and rubber curtain
    slab(3.05,2.2,.1,.16,(1.97,0,2.16),char(),r=.03,rot=RIGHT,parent=parent); f=bpy.context.scene.collection.objects[-1]
    c2=box((1,2.5,1.8),(1.97,0,2.1),None,r=.1,parent=parent); cut(f,c2)
    import random; rnd=random.Random(4)
    for i in range(8): box((.035,.29,1.72),(1.9+rnd.uniform(-.03,.03),-1.085+i*.31,2.15),mat('strip','#3C4A44',.55),r=.012,rot=(0,rnd.uniform(-.05,.03),0),parent=parent)
    # front panel: window, name, controls
    slab(3.3,2.5,.08,.16,(0,-1.87,2.25),char(),r=.025,parent=parent)
    slab(2.72,1.32,.05,.1,(-.12,-1.92,2.62),glass(),r=.02,parent=parent)
    txt('TUNNELSCOPE','pixel',.27,(-1.47,-1.92,1.34),m=mat('print','#EFE6D2',.6),ax='LEFT',parent=parent)
    for i,m in enumerate((amber(),slate(),slate())): cyl(.085,.1,(.72+i*.27,-1.94,1.36),m,axis='Y',parent=parent,n=40)
    # emergency stop on the roof edge
    box((.62,.62,.12),(1.3,-1.25,3.75),amber(),r=.04,parent=parent); cyl(.2,.16,(1.3,-1.25,3.88),red(),parent=parent,r=.05)
    if mon:
        box((.7,.7,.16),(-.35,.35,3.76),char(),r=.04,parent=parent); cyl(.14,.7,(-.35,.35,4.0),char(),parent=parent)
        g,sc=monitor(HERE+'/tex/ts.webp',4.5,(-.35,.35,4.15),(math.radians(-7),0,math.radians(14)),parent=parent); o['mon']=g
    return o
def parcel(x,parent=None):
    g=grp((x,0,1.2),parent=parent); s=1.45; z=1.12
    box((s,s,z),(0,0,z/2),card(),r=.035,parent=g); box((s+.012,.3,z+.012),(0,0,z/2),mat('tape','#E8D9B8',.35,coat=.3),r=.035,parent=g)
    slab(.74,.46,.016,.03,(.26,-s/2-.005,.38),paper(),r=.005,parent=g); txt('ESP',size=.34,font='pixel',loc=(.26,-s/2-.013,.38),parent=g)
    return g
def tag(letter,x,parent=None):
    g=grp((x,0,1.2+1.12),parent=parent); slab(1.0,1.0,.12,.14,(0,0,.53),mat('tag'+letter,GRADES[letter],.4,coat=.25),r=.03,parent=g)
    txt(letter,'pixel',.86,(0,-.066,.53),m=paper(),ext=.012,parent=g); return g
