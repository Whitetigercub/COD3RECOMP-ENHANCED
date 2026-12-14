"""Run in Blender background with --python ... -- stock|damaged."""
import bpy,sys,math,json
import os
from pathlib import Path
from mathutils import Vector
if not os.environ.get("COD3_BRUTAL_ASSETS"):
    raise SystemExit("Set COD3_BRUTAL_ASSETS to a private directory outside the checkout.")
root = Path(os.environ["COD3_BRUTAL_ASSETS"]).resolve()
if root.is_relative_to(Path(__file__).resolve().parents[2]):
    raise SystemExit("COD3_BRUTAL_ASSETS must be outside the checkout.")
state=sys.argv[-1]
for lod in [2,3,4]:
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=str(root/state/f'LOD{lod}'/'body.glb'),merge_vertices=False)
    mesh=next(o for o in bpy.context.scene.objects if o.type=='MESH')
    rig=next(o for o in bpy.context.scene.objects if o.type=='ARMATURE')
    assert len(rig.data.bones)==92 and mesh.find_armature()==rig
    print('IMPORTED',state,lod,len(mesh.data.vertices),len(mesh.data.polygons),flush=True)
    sc=bpy.context.scene
    sc.render.engine='BLENDER_WORKBENCH'
    sh=sc.display.shading
    sh.light='STUDIO'
    sh.color_type='TEXTURE'
    sh.show_shadows=True
    sh.show_cavity=False
    sh.show_specular_highlight=False
    sh.background_type='WORLD'
    sc.world=bpy.data.worlds.new("Review backdrop")
    sc.world.color=(0.12,0.14,0.16)
    sc.view_settings.view_transform='Standard'
    sc.render.resolution_x=680
    sc.render.resolution_y=720
    sc.render.resolution_percentage=100
    camdata=bpy.data.cameras.new('Review')
    cam=bpy.data.objects.new('Review',camdata)
    sc.collection.objects.link(cam)
    camdata.type='ORTHO'
    camdata.clip_start=.01
    sc.camera=cam
    elbow=rig.matrix_world@rig.data.bones['bip01 l forearm'].head_local
    def render(label,direction,target=(0,0,.84),scale=1.95):
        target=Vector(target)
        cam.location=target+Vector(direction).normalized()*4
        cam.rotation_euler=(target-cam.location).to_track_quat('-Z','Y').to_euler()
        camdata.ortho_scale=scale
        sc.render.filepath=str(root/'renders'/f'{state}-LOD{lod}-{label}.png')
        bpy.ops.render.render(write_still=True)
    render('front',(0,-1,.04))
    if lod==2:
        render('side',(1,0,.04))
        render('rear',(0,1,.04))
        render('elbow',(1,-1,.10),elbow,.43 if state=='damaged' else .76)
        # Workbench final renders omit viewport wire overlays. Render native triangle edges as curves.
        curves=bpy.data.curves.new('Triangle edges','CURVE')
        curves.dimensions='3D'
        curves.bevel_depth=.00046
        curves.bevel_resolution=0
        for edge in mesh.data.edges:
            points=[mesh.matrix_world@mesh.data.vertices[i].co for i in edge.vertices]
            if min((p-elbow).length for p in points)>.35:continue
            line=curves.splines.new('POLY')
            line.points.add(1)
            for point,co in zip(line.points,points):point.co=(*co,1)
        wires=bpy.data.objects.new('Native topology',curves)
        sc.collection.objects.link(wires)
        wiremat=bpy.data.materials.new('Topology lines')
        wiremat.diffuse_color=(.1,.8,.67,1)
        curves.materials.append(wiremat)
        sh.color_type='MATERIAL'
        mesh.data.materials[0].diffuse_color=(.12,.15,.17,1)
        mesh.show_wire=True
        mesh.show_all_edges=True
        render('wire',(1,-1,.10),elbow,.39 if state=='damaged' else .66)
        mesh.show_wire=False
        wires.hide_render=True
        sh.color_type='TEXTURE'
    # Export projected armature guides and skinned positions for review overlays.
    bones={b.name:[list(rig.matrix_world@b.head_local), b.parent.name if b.parent else None] for b in rig.data.bones}
    (root/state/f'LOD{lod}'/'inspection.json').write_text(json.dumps(dict(bones=bones,vertices=len(mesh.data.vertices),faces=len(mesh.data.polygons))))
    if state=='damaged':
        for name,angles in [('raised',(0.55,-0.45,0.15)),('folded',(-.4,.65,-.3))]:
            arm=rig.pose.bones['bip01 l upperarm']
            arm.rotation_mode='XYZ'
            arm.rotation_euler=angles
            fore=rig.pose.bones['bip01 l forearm']
            fore.rotation_mode='XYZ'
            fore.rotation_euler=(0,.85 if name=='raised' else -1.05,.25)
            bpy.context.view_layer.update()
            render(name,(.38,-1,.09))


    for bone in rig.pose.bones:
        bone.matrix_basis.identity()
        if bone.rotation_mode=='XYZ':bone.rotation_euler=(0,0,0)
    bpy.context.view_layer.update()
    if state=='stock' and lod==2:
        # Assign actual subtree influence sums to a temporary inspection color layer.
        groups={g.index:g.name for g in mesh.vertex_groups}
        target=rig.data.bones['bip01 l forearm']
        names={target.name,*[b.name for b in target.children_recursive]}
        layer=mesh.data.color_attributes.new(name='Forearm weights',type='FLOAT_COLOR',domain='POINT')
        mesh.data.color_attributes.active_color=layer
        for v in mesh.data.vertices:
            w=sum(g.weight for g in v.groups if groups[g.group] in names)
            layer.data[v.index].color=(.09+.88*w,.17+.18*w,.21-.18*w,1)
        sh.color_type='VERTEX'
        render('weights',(0,-1,.04))
        from bpy_extras.object_utils import world_to_camera_view
        def pixel(point):
            xy=world_to_camera_view(sc,cam,point)
            return [xy.x*680,(1-xy.y)*720]
        guides={b.name:[pixel(rig.matrix_world@b.head_local), b.parent.name if b.parent else None] for b in rig.data.bones}
        (root/state/f'LOD{lod}'/'skeleton-projection.json').write_text(json.dumps(guides))
        sh.color_type='TEXTURE'
    for asset in sorted((root.parent/'work'/'outfit'/state/f'LOD{lod}').glob('*/body.glb')):
        bpy.ops.import_scene.gltf(filepath=str(asset),merge_vertices=False)
    render('outfit-front',(0,-1,.04),(0,0,.96),2.16)
    if lod==2:
        render('outfit-side',(1,0,.04),(0,0,.96),2.16)
        render('outfit-rear',(0,1,.04),(0,0,.96),2.16)

    if state=='stock' and lod==2:
        mesh.data.color_attributes.remove(layer)
    bpy.ops.object.select_all(action='DESELECT')
    for obj in sc.objects:
        if obj.type in ('MESH','ARMATURE'):obj.select_set(True)
    bpy.ops.export_scene.gltf(filepath=str(root/state/f'LOD{lod}'/'outfit.glb'),use_selection=True,export_animations=False)
