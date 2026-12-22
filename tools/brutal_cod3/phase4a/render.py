"""Render the complete stock and private outfits with identical Blender framing."""
import bpy
import math
import struct
import json
from pathlib import Path
import sys
from mathutils import Matrix, Vector

args=sys.argv[sys.argv.index("--")+1:]
assets=Path(args[0])
palette=Path(args[1]).read_bytes() if len(args)==2 else None
out=assets.parent/("posed-renders" if palette else "renders")
out.mkdir(exist_ok=True)
manifest=json.loads((assets/"manifest.json").read_text())
reference={}
if palette:
    assert len(palette)==92*64
    names_path=assets/"bones.json"
    names=json.loads(names_path.read_text())
    scale=Matrix.Diagonal((.0254,.0254,.0254,1))
    pose={}
    for name,data in zip(names,struct.iter_unpack(">16f",palette),strict=True):
        assert all(map(math.isfinite,data))
        m=Matrix([data[i:i+4] for i in range(0,16,4)]).transposed()
        assert max(abs(m[3][i]-(i==3)) for i in range(4))<.01
        pose[name]=scale @ m @ scale.inverted()

def pose_meshes(mesh_objects):
    graph=bpy.context.evaluated_depsgraph_get()
    coords=[]
    for obj in mesh_objects:
        posed=obj.evaluated_get(graph)
        vertices={i for poly in posed.data.polygons for i in poly.vertices}
        coords.extend(posed.matrix_world @ posed.data.vertices[i].co for i in vertices)
    return Vector([(min(v[i] for v in coords)+max(v[i] for v in coords))/2 for i in range(3)])

def load_part(path):
    before=set(bpy.context.scene.objects)
    bpy.ops.import_scene.gltf(filepath=str(path),merge_vertices=False)
    if not palette:return
    rig,=[obj for obj in bpy.context.scene.objects if obj not in before and obj.type=="ARMATURE"]
    content=path.read_bytes()
    size=struct.unpack_from("<I",content,12)[0]
    gltf=json.loads(content[20:20+size])
    skin,=gltf["skins"]
    a=gltf["accessors"][skin["inverseBindMatrices"]]
    v=gltf["bufferViews"][a["bufferView"]]
    offset=28+size+v.get("byteOffset",0)+a.get("byteOffset",0)
    conv=Matrix(((1,0,0,0),(0,0,-1,0),(0,1,0,0),(0,0,0,1)))
    inv={}
    for i,joint in enumerate(skin["joints"]):
        data=struct.unpack_from("<16f",content,offset+i*v.get("byteStride",64))
        native=Matrix([data[k:k+4] for k in range(0,16,4)]).transposed()
        inv[gltf["nodes"][joint]["name"]]=conv @ native @ conv.inverted()
    goals={}
    for bone in rig.pose.bones:
        bind=rig.matrix_world @ bone.bone.matrix_local
        assert (inv[bone.name].inverted().translation-bind.translation).length<.0002
        goals[bone.name]=rig.matrix_world.inverted() @ pose[bone.name] @ inv[bone.name] @ bind
    for bone in rig.pose.bones:
        parent=bone.parent
        parents=dict(parent_matrix=goals[parent.name],parent_matrix_local=parent.bone.matrix_local) if parent else {}
        bone.matrix_basis=bone.bone.convert_local_to_pose(goals[bone.name],bone.bone.matrix_local,invert=True,**parents)
    bpy.context.view_layer.update()
    assert all((rig.matrix_world @ bone.head-pose[bone.name].translation).length<.0015 for bone in rig.pose.bones)

for region,lods in manifest.items():
    for lod,records in lods.items():
        result=out/f"{region}-lod{lod}.png"
        bpy.ops.wm.read_factory_settings(use_empty=True)
        for record in records:
            if record["mode"]=="suppress":continue
            kind="stock" if record["mode"]=="stock" else region
            name=f'{record["part"]}-{record["surface"]}'
            path=assets/kind/f"LOD{lod}"/name/"body.glb"
            load_part(path)
        for obj in list(bpy.context.scene.objects):
            if obj.type=="MESH" and obj.name.startswith("Icosphere") and not obj.modifiers:
                bpy.data.objects.remove(obj,do_unlink=True)
        mesh=[o for o in bpy.context.scene.objects if o.type=="MESH"]
        rigs=[o for o in bpy.context.scene.objects if o.type=="ARMATURE"]
        assert len(mesh)==len(rigs)==sum(r["mode"]!="suppress" for r in records), (region,lod,len(mesh),len(rigs),[(o.name,o.type) for o in bpy.context.scene.objects])
        assert all(len(o.data.bones)==92 for o in rigs)
        assert all(any(m.type=="ARMATURE" for m in o.modifiers) for o in mesh)
        scene=bpy.context.scene
        camera_data=bpy.data.cameras.new("Review camera")
        camera=bpy.data.objects.new("Review camera",camera_data)
        scene.collection.objects.link(camera)
        if palette:
            if region=="stock": reference[lod]=pose_meshes(mesh)
            center=reference[lod]
            camera.location=center+Vector((1.1,-3.2,4.2))
        else:
            center=Vector((0,0,.94))
            camera.location=(.2,-4.8,2.0)
        camera.rotation_euler=(center-camera.location).to_track_quat("-Z","Y").to_euler()
        camera_data.type="ORTHO"
        camera_data.ortho_scale=2.28
        scene.camera=camera
        scene.render.engine="BLENDER_WORKBENCH"
        shade=scene.display.shading
        shade.light="STUDIO"
        shade.color_type="TEXTURE"
        shade.show_cavity=True
        shade.cavity_type="WORLD"
        shade.show_shadows=False
        shade.background_type="WORLD"
        scene.world=bpy.data.worlds.new("Review gray")
        scene.world.color=(.085,.087,.09)
        scene.view_settings.view_transform="Standard"
        scene.render.resolution_x=510
        scene.render.resolution_y=558
        scene.render.resolution_percentage=100
        scene.render.image_settings.file_format="PNG"
        scene.render.filepath=str(result)
        bpy.ops.render.render(write_still=True)
        print(f"PASS {region} LOD{lod}, {len(mesh)} mesh objects, 92 bones in each rig",flush=True)
