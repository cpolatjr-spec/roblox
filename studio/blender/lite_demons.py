import bpy,sys
# light copies of the demons for the crowds
for n in ['ember','gale','volt','noctis','chronos']:
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=f'assets/kd_{n}.glb')
    t=0
    for o in list(bpy.data.objects):
        if o.type!='MESH': continue
        k=len(o.data.polygons)
        r=min(1,max(0.03, 900/max(1,k))) if k>900 else 1
        if r<1:
            m=o.modifiers.new('d','DECIMATE'); m.ratio=r if k<60000 else 0.05
        t+=k
    bpy.ops.export_scene.gltf(filepath=f'assets/kl_{n}.glb',export_format='GLB',export_apply=True,export_vertex_color='ACTIVE',export_all_vertex_colors=True)
    print('lite',n,t)
