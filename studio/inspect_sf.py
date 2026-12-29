import sys,os; sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
import bpy,kit,math
s=kit.reset(); names=sorted(os.listdir(kit.SF)); r=s.render; r.engine='CYCLES'; r.resolution_x=360;r.resolution_y=360;s.cycles.samples=48;s.cycles.use_denoising=True;s.cycles.device='GPU'
p=bpy.context.preferences.addons['cycles'].preferences;p.compute_device_type='OPTIX';p.refresh_devices()
for d in p.devices:d.use=d.type=='OPTIX'
kit.b2('f',-50,50,-50,50,-.1,0,kit.plain('g',(.4,.4,.4),.8)); 
l=bpy.data.lights.new('s','SUN');l.energy=2;l.angle=.3;o=bpy.data.objects.new('s',l);s.collection.objects.link(o);o.rotation_euler=(.6,.3,.4)
s.view_settings.view_transform='AgX';out=sys.argv[-1]
c=bpy.data.cameras.new('c');co=bpy.data.objects.new('c',c);s.collection.objects.link(co);s.camera=co;c.lens=50
for n in names:
    try:
        col,d=kit._load('sf',n); m=max(d); e=kit.put(n,(0,0,0),0,1/m)
        print('DIM',n,'%.3f %.3f %.3f'%tuple(d),len(col.objects),[ (o.name,tuple(round(x,2) for x in o.dimensions)) for o in list(col.objects)[:12]] if len(col.objects)<16 else '', [m.name for m in {q.material for o in col.objects for q in o.material_slots if q.material}])
        h=d.z/m/2; co.location=(.55,-2.3,h+.5); co.rotation_euler=(kit.Vector((0,0,h))-co.location).to_track_quat('-Z','Y').to_euler(); r.filepath=os.path.join(out,n+'.png'); bpy.ops.render.render(write_still=True); bpy.data.objects.remove(e)
    except Exception as x: print('DIM ERR',n,x)
