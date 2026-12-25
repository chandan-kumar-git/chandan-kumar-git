from kit import *
RX=3.05; RZ=1.5; RR=1.0; SY=-1.62   # reel centre, radius, front plane of the deck
def machine(parent=None):
    """Packet tape reader: a strip of packets runs past a head, the screen shows the case, a sealed evidence slip prints out."""
    slab(9.0,2.7,3.0,.34,(0,0,1.6),cream(),r=.09,parent=parent)
    for x in(-3.7,3.7):
        for y in(-1.0,1.0): cyl(.24,.3,(x,y,.15),char(),parent=parent)
    slab(8.5,2.24,.08,.26,(0,-1.52,1.6),char(),r=.025,parent=parent)
    for s in(-1,1):   # reels: plain discs here, the turning spokes are drawn on top in the SVG
        cyl(RR,.12,(s*RX,-1.6,RZ),steel(),axis='Y',parent=parent,r=.02,n=96); cyl(RR*.8,.14,(s*RX,-1.6,RZ),mat('tapewind','#333538',.6),axis='Y',parent=parent,r=.01,n=96)
        cyl(.3,.2,(s*RX,-1.62,RZ),cream(),axis='Y',parent=parent,r=.04); cyl(.08,.26,(s*RX,-1.62,RZ),amber(),axis='Y',parent=parent,r=.02)
        cyl(.13,.24,(s*1.78,-1.62,RZ-.42),steel(),axis='Y',parent=parent,r=.02,n=40); cyl(.13,.24,(s*1.78,-1.62,RZ+.42),steel(),axis='Y',parent=parent,r=.02,n=40)
    slab(3.5,.72,.03,.05,(0,-1.575,RZ),paper(),r=.008,parent=parent)                      # the strip bed
    # read head
    slab(.62,1.5,.34,.12,(0,-1.72,RZ),cream(),r=.045,parent=parent); slab(.3,.9,.06,.06,(0,-1.905,RZ),glass(),r=.015,parent=parent); cyl(.07,.06,(0,-1.9,RZ+.6),lamp('#FFC56B',5),axis='Y',parent=parent,r=.01,n=24)
    txt('NET FORENSICS','pixel',.25,(-1.62,-1.565,2.52),m=mat('print','#EFE6D2',.6),ax='LEFT',parent=parent)
    for i,m in enumerate((amber(),slate(),slate(),slate())): slab(.26,.16,.1,.04,(-1.5+i*.34,-1.58,.72),m,r=.02,parent=parent)
    cyl(.2,.2,(1.35,-1.6,.74),cream(),axis='Y',parent=parent,r=.03); box((.03,.05,.16),(1.35,-1.71,.8),ink(),r=0,parent=parent)
    # monitor and evidence printer on the deck
    box((1.9,1.3,.18),(-.95,.25,3.03),char(),r=.05,parent=parent); g,sc=monitor(HERE+'/tex/nf.webp',6.0,(-.95,.25,3.12),(math.radians(-6),0,math.radians(7)),ratio=.595,parent=parent,body=char())
    box((1.75,1.5,.85),(3.35,-.35,3.36),cream(),r=.1,parent=parent); box((1.4,.16,.05),(3.35,-.55,3.79),ink(),r=.01,parent=parent); cyl(.07,.05,(2.72,-1.1,3.45),lamp('#7BE08A',4),axis='Y',parent=parent,r=.01,n=24)
    return g
def slip(parent=None,h=2.55):
    """The evidence slip that comes out of the printer (separate sprite)."""
    s=slab(1.24,h,.018,.02,(3.35,-.55,3.8+h/2),paper(),r=0,parent=parent); return s
