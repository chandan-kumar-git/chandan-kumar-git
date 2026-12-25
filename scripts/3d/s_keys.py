"""The tech stack as a keyboard: every key is a tool found in the public repos. A project types itself: its keys rise and light up."""
from kit import *
from s_stack import shape,LOGOS,area
C='#F6EEDC'; K_='#1A1B1D'
# logo, printed name, colour, colour seen through the cut-outs
KEYS=[('python','Python','#4A8CC7','#F5CB45'),('typescript','TypeScript','#2F74C0',C),('javascript','JavaScript','#F2D43B',K_),('java','Java','#E8672C',None),('solidity','Solidity','#B9BDC0',None),('html5','HTML','#E65A33',C),('css','CSS','#7B55C7',C),('postgresql','PostgreSQL','#5C93C4',None),('git','Git','#EF5B3C',C),
 ('react','React','#4FCBEB',None),('nextdotjs','Next.js',C,K_),('tailwindcss','Tailwind','#2FB9D3',None),('threedotjs','Three.js',C,None),('vite','Vite','#A06BF5',None),('framer','Motion','#F2D43B',None),('android','Android','#6CC58A',None),('capacitor','Capacitor','#53B9FF',None),('zod','Zod','#5B8DEF',None),
 ('fastapi','FastAPI','#12A091',C),('flask','Flask',C,None),('express','Express',C,None),('nodedotjs','Node.js','#5FA04E',None),('springboot','Spring','#6DB33F',C),('docker','Docker','#2F8FE6',None),('mongodb','MongoDB','#4FA84F',None),('mysql','MySQL','#4C93BD',None),('supabase','Supabase','#3FCF8E',None),
 ('pytorch','PyTorch','#EE5A35',None),('scikitlearn','scikit-learn','#F29A3A',None),('numpy','NumPy','#5BA7D9',None),('pandas','pandas','#E6518C',None),('langchain','LangChain','#59C2A5',None),('googlegemini','Gemini','#6F9BF7',None),('jupyter','Jupyter','#F37A2D',None),('ethereum','Ethereum','#9AA6EA',None),('firebase','Firebase','#F5A32B',None)]
PITCH=1.5; TILT=math.radians(40)
def frame(parent=None): return grp((0,0,.7),(TILT,0,0),parent)
def spot(i,cols):
    rows=len(KEYS)//cols; r,c=divmod(i,cols); return ((c-(cols-1)/2)*PITCH,((rows-1)/2-r)*PITCH,0)
def logo(n,size,col,back,parent,z):
    m=mat('kl'+col,col,.35,coat=.3); cs=LOGOS[n]; kw=dict(rot=TOP,parent=parent)
    if n=='python':
        big=sorted(cs,key=area,reverse=True); a,b=big[:2]; hi=lambda q:sum(y for _,y in q)/len(q)
        if hi(a)<hi(b): a,b=b,a
        shape([a]+[q for q in big[2:] if hi(q)>0],size,.07,m,loc=(0,.12,z),**kw); shape([b]+[q for q in big[2:] if hi(q)<=0],size,.07,mat('kl'+back,back,.35,coat=.3),loc=(0,.12,z),**kw); return
    thin={'mysql':.022,'express':.02,'react':.006,'threedotjs':.01,'postgresql':.004,'langchain':.004}.get(n,0); shape(cs,size,.07,m,bev=.01,offset=thin*size,loc=(0,.12,z),**kw)
    if back: shape([max(cs,key=area)],size*.97,.05,mat('kl'+back,back,.5),loc=(0,.12,z-.012),**kw)
def key(i,cols,lit=False,parent=None):
    """lit = the raised key; its longer skirt hides the resting key behind it"""
    n,l,col,back=KEYS[i]; x,y,_=spot(i,cols); up=.34 if lit else 0; g=grp((x,y,up),parent=parent); m=mat('caplit','#FFA62E',.42,emit=.35,coat=.3) if lit else mat('cap','#33363A',.5,coat=.18,bump=.04,bscale=90)
    slab(1.36,1.36,.5+up,.2,(0,0,.45-up/2),m,r=.09,rot=TOP,parent=g,seg=5); logo(n,.66 if n not in('mysql','express','tailwindcss','capacitor') else .74,col if not(lit and n in('firebase','scikitlearn','java','jupyter','javascript','framer')) else '#B5371D',back,g,.72)
    txt(l,'vt',.31 if len(l)<9 else .27 if len(l)<11 else .25,(0,-.47,.704),TOP,mat('kpr','#EFE6D2',.6) if not lit else ink(),ext=.003,parent=g); return g
def board(cols,parent):
    rows=len(KEYS)//cols; w=cols*PITCH+.7; d=rows*PITCH+2.5; y0=1.0
    slab(w,d,.9,.45,(0,y0,-.25),cream(),r=.14,rot=TOP,parent=parent,seg=6); slab(cols*PITCH+.16,rows*PITCH+.16,.06,.26,(0,0,.2),ink(),r=.02,rot=TOP,parent=parent)
    yd=rows*PITCH/2+1.07; slab(w-.7,1.5,.1,.16,(0,yd,.2),char(),r=.03,rot=TOP,parent=parent); slab(w-.94,1.26,.04,.09,(0,yd,.25),glass(),r=.012,rot=TOP,parent=parent)
    b=math.sin(TILT)*(d/2+y0); 
    for s in(-1,1): box((.5,.7,2.6),(s*(w/2-1.1),d/2+y0-1.4,-1.6),char(),r=.08,parent=parent)
    return yd,w
