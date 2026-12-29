import sys,os,json; sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
import look,numpy as np
r,v,t,x,y=sys.argv[sys.argv.index('--')+1:]; x,y=int(x),int(y)
o=f'{look.HERE}/out/{r}'; m=json.load(open(o+'/meta.json')); L=look.read(f'{o}/{v}.exr'); w=o+'/wall_flat.exr'; w=w if os.path.exists(w) else o+'/wall_flat_pv.exr'
c=look.finish(look.compose(L,m,next(q for q in m['views'] if q['id']==v),look.calibrate(m,look.read(w)),t))
look.save(f'{look.HERE}/preview/_full.jpg',c[::2,::2]); look.save(f'{look.HERE}/preview/_crop.jpg',c[y:y+1000,x:x+1700])
