from kit import *
CH=json.load(open(HERE+'/chain.json')); N=7; H=.62; GAP=.1; Z0=.62; W=2.9; BAD=4
def z(i): return Z0+i*(H+GAP)+H/2
def plate(i,parent=None,rot=0,off=(0,0)):
    """One signed record. Its label carries the event and the start of its real SHA-256 hash."""
    g=grp((off[0],off[1],z(i)),(0,0,rot),parent=parent); e,h=CH[i]
    box((W,W,H),(0,0,0),cream() if i%2==0 else shell(),r=.07,parent=g); slab(W-.35,H-.2,.05,.07,(0,-W/2-.01,0),char(),r=.015,parent=g)
    txt(h[:8],'vt',.36,(-W/2+.32,-W/2-.045,-.005),m=mat('print','#EFE6D2',.6),ax='LEFT',parent=g)
    slab(W-.5,H-.26,.04,.06,(W/2+.005,0,0),slate(),r=.01,rot=RIGHT,parent=g)
    for k in range(5): box((.02,.05,H-.34),(W/2+.03,-.8+k*.4,0),ink(),r=0,parent=g)
    return g
def base(parent=None):
    slab(3.9,3.9,.42,.4,(0,0,.21),walnut(),r=.06,rot=TOP,parent=parent)
    for x in(-1.62,1.62):
        for y in(-1.62,1.62): cyl(.075,Z0+N*(H+GAP)+.55,(x,y,(Z0+N*(H+GAP)+.55)/2+.3),steel(),parent=parent,r=.02,n=32)
    slab(3.7,3.7,.2,.36,(0,0,Z0+N*(H+GAP)+.55),char(),r=.05,rot=TOP,parent=parent); cyl(.2,.16,(-1.0,-1.0,Z0+N*(H+GAP)+.7),amber(),parent=parent,r=.04)
def ring(zc,parent=None):
    """The scanner: a square ring that rides up the posts."""
    o=slab(4.5,4.5,.34,.62,(0,0,zc),amber(),r=.07,rot=TOP,parent=parent); c=slab(3.5,3.5,2,.3,(0,0,zc),None,r=0,rot=TOP,parent=parent); cut(o,c)
    l=slab(3.54,3.54,.09,.3,(0,0,zc),lamp('#FFD694',9),r=0,rot=TOP,parent=parent); c2=slab(3.44,3.44,2,.28,(0,0,zc),None,r=0,rot=TOP,parent=parent); cut(l,c2); return [o,l]
def console(loc,parent=None):
    g,sc=monitor(HERE+'/tex/aura.webp',5.4,loc,(math.radians(-8),0,math.radians(4)),ratio=.624,parent=parent,body=cream()); return g
