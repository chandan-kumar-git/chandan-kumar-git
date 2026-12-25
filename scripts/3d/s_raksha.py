from kit import *
RC=(-1.75,-.35); RAD=1.22; TOPZ=1.42
def olive(): return mat('olive','#4E5343',.55,bump=.12,bscale=60)
def machine(parent=None,img=True):
    """Rugged field case: the lid is the incident dashboard, the base has a radar scope."""
    w,d=6.6,4.3; O=olive()
    box((w,d,1.3),(0,0,.72),O,r=.2,seg=6,parent=parent)
    for x in(-2.2,0,2.2): box((.42,d+.16,1.36),(x,0,.72),O,r=.08,parent=parent)
    slab(w-.55,d-.55,.12,.18,(0,0,1.36),char(),r=.03,rot=TOP,parent=parent)
    for x in(-1.35,1.35):    # latches
        box((.62,.2,.52),(x,-d/2-.1,1.02),steel(),r=.04,parent=parent); box((.4,.14,.2),(x,-d/2-.2,.94),char(),r=.03,parent=parent)
    tube([(-.62,-d/2-.05,.62),(-.62,-d/2-.42,.62),(.62,-d/2-.42,.62),(.62,-d/2-.05,.62)],.085,char(),parent=parent,smooth=False)
    # radar scope (the sweep is drawn on top in the SVG)
    cyl(RAD+.2,.16,(*RC,TOPZ+.04),steel(),parent=parent,r=.04,n=96); cyl(RAD,.18,(*RC,TOPZ+.05),mat('scope','#0E2A22',.25,coat=.8),parent=parent,r=.01,n=96)
    # keypad, switches, dial
    for i in range(4):
        for j in range(3): slab(.36,.36,.16,.07,(.28+i*.46,-1.42+j*.46,TOPZ+.06),(amber() if (i,j)==(3,0) else cream()),r=.04,rot=TOP,parent=parent)
    for i in range(3):
        cyl(.13,.08,(.32+i*.52,.32,TOPZ+.03),steel(),parent=parent,n=32); cyl(.045,.4,(.32+i*.52,.26,TOPZ+.2),steel(),parent=parent,rot=(math.radians(28 if i!=1 else -28),0,0),n=20,r=.015)
    cyl(.36,.24,(2.55,-1.0,TOPZ+.1),char(),parent=parent,r=.05); box((.05,.3,.05),(2.55,-1.14,TOPZ+.24),amber(),r=.01,parent=parent)
    slab(.9,.3,.05,.05,(2.45,.3,TOPZ+.02),glass(),r=.01,rot=TOP,parent=parent)
    # beacon and antenna
    cyl(.3,.12,(2.6,1.35,TOPZ+.05),char(),parent=parent); cyl(.21,.42,(2.6,1.35,TOPZ+.3),mat('beacon','#E0452F',.25,coat=.6,emit=1.2),parent=parent,r=.1)
    # lid
    g=grp((0,d/2-.1,1.42),(math.radians(-10),0,0),parent=parent); lh=4.35
    slab(w,lh,.62,.22,(0,.28,lh/2),O,r=.1,parent=g)
    for x in(-2.2,2.2): slab(.42,lh+.12,.7,.1,(x,.3,lh/2),O,r=.05,parent=g)
    slab(w-.4,lh-.36,.08,.18,(0,-.05,lh/2),char(),r=.03,parent=g)
    if img: screen(HERE+'/tex/rn.webp',5.62,3.51,(0,-.1,lh/2+.02),parent=g,s=.92)
    g['sw']=5.62; g['sh']=3.51; g['sy']=-.1; g['sz']=lh/2+.02
    tube([(3.5,2.05,1.2),(3.5,2.05,6.7)],.045,steel(),parent=parent,smooth=False); ball(.12,(3.5,2.05,6.75),amber(),parent=parent); box((.3,.3,.4),(3.38,2.05,1.25),char(),r=.05,parent=parent)
    return g
