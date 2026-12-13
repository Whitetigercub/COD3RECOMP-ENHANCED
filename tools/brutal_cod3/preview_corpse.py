"""Render the two existing outfit exports with one recorded model-space pose."""

import hashlib
import json
import math
from pathlib import Path
import struct
import sys

import bpy
from mathutils import Matrix, Vector


assets, pose_path, output = map(Path, sys.argv[sys.argv.index("--") + 1:])
output.mkdir(parents=True, exist_ok=True)
native = json.loads((assets / "stock/LOD2/native.json").read_text())
pose_bytes = pose_path.read_bytes()
assert len(pose_bytes) == 92 * 64 == len(native["bones"]) * 64
scale = Matrix.Diagonal((0.0254, 0.0254, 0.0254, 1))
gltf_to_blender = Matrix(((1, 0, 0, 0), (0, 0, -1, 0), (0, 1, 0, 0), (0, 0, 0, 1)))
pose = {}
for name, data in zip(native["bones"], struct.iter_unpack(">16f", pose_bytes), strict=True):
    assert all(map(math.isfinite, data)), name
    native_pose = Matrix([data[index:index + 4] for index in range(0, 16, 4)]).transposed()
    assert max(abs(native_pose[3][i] - (i == 3)) for i in range(4)) < 0.01, name
    pose[name] = scale @ native_pose @ scale.inverted()


def inverse_binds(path):
    content = path.read_bytes()
    size = struct.unpack_from("<I", content, 12)[0]
    model = json.loads(content[20:20 + size])
    rigs = {}
    for skin in model["skins"]:
        accessor = model["accessors"][skin["inverseBindMatrices"]]
        view = model["bufferViews"][accessor["bufferView"]]
        offset = 28 + size + view.get("byteOffset", 0) + accessor.get("byteOffset", 0)
        assert accessor["componentType"] == 5126 and accessor["type"] == "MAT4"
        assert accessor["count"] == len(skin["joints"]) == len(pose)
        bindings = {}
        for index, joint in enumerate(skin["joints"]):
            name = model["nodes"][joint]["name"]
            data = struct.unpack_from("<16f", content, offset + view.get("byteStride", 64) * index)
            matrix = Matrix([data[i:i + 4] for i in range(0, 16, 4)]).transposed()
            bindings[name] = gltf_to_blender @ matrix @ gltf_to_blender.inverted()
        assert bindings.keys() == pose.keys()
        rigs[skin["name"]] = bindings
    return rigs


def load_outfit(path):
    inverse = inverse_binds(path)
    bpy.ops.import_scene.gltf(filepath=str(path), merge_vertices=False)
    outfit = tuple(obj for obj in bpy.context.scene.objects if obj.type in {"MESH", "ARMATURE"})
    meshes = [obj for obj in outfit if obj.type == "MESH" and obj.find_armature()]
    for obj in outfit:
        if obj.type == "MESH" and obj not in meshes:
            obj.hide_render = True
    rigs = [obj for obj in outfit if obj.type == "ARMATURE"]
    assert len(meshes) == len(rigs) == len(inverse) == 6, (
        [(obj.name, obj.find_armature().name if obj.find_armature() else None) for obj in meshes],
        [obj.name for obj in rigs], list(inverse)
    )
    for armature in rigs:
        bones = armature.pose.bones
        assert set(bones.keys()) == pose.keys()
        inverse_world = armature.matrix_world.inverted()
        goals = {}
        for bone in bones:
            name = bone.name
            native_bind_inverse = inverse[armature.name][name]
            bind = armature.matrix_world @ bone.bone.matrix_local
            assert (native_bind_inverse.inverted().translation - bind.translation).length < 0.0002, name
            goals[name] = inverse_world @ pose[name] @ native_bind_inverse @ bind
        for bone in bones:
            parent = bone.parent
            parent_args = ({"parent_matrix": goals[parent.name], "parent_matrix_local": parent.bone.matrix_local}
                           if parent else {})
            bone.matrix_basis = bone.bone.convert_local_to_pose(
                goals[bone.name], bone.bone.matrix_local, invert=True, **parent_args
            )
        bpy.context.view_layer.update()
        for bone in bones:
            error = (armature.matrix_world @ bone.head - pose[bone.name].translation).length
            assert error < 0.0015, (armature.name, bone.name, error)
    return meshes


def bounds(meshes):
    graph = bpy.context.evaluated_depsgraph_get()
    coords = []
    for obj in meshes:
        posed = obj.evaluated_get(graph)
        active = {index for polygon in posed.data.polygons for index in polygon.vertices}
        coords.extend(posed.matrix_world @ posed.data.vertices[index].co for index in active)
    center = Vector([(min(v[i] for v in coords) + max(v[i] for v in coords)) / 2 for i in range(3)])
    assert 0.9 < max((v - center).length for v in coords) * 2 < 2.4
    return center


summary = {"pose_sha256": hashlib.sha256(pose_bytes).hexdigest(), "models": {}, "cameras": {}}
views = None
for state in ("stock", "modified"):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    source = assets / ("stock" if state == "stock" else "damaged") / "LOD2/outfit.glb"
    meshes = load_outfit(source)
    center = bounds(meshes)
    scene = bpy.context.scene
    scene.render.engine = "BLENDER_WORKBENCH"
    shade = scene.display.shading
    shade.light = "STUDIO"
    shade.color_type = "TEXTURE"
    shade.show_shadows = True
    shade.show_cavity = False
    shade.show_specular_highlight = False
    shade.background_type = "WORLD"
    scene.world = bpy.data.worlds.new("Neutral studio")
    scene.world.color = (0.12, 0.14, 0.16)
    scene.view_settings.view_transform = "Standard"
    scene.render.resolution_x = 1280
    scene.render.resolution_y = 840
    scene.render.resolution_percentage = 100

    camera = bpy.data.cameras.new("Fixed comparison camera")
    camera.type = "ORTHO"
    camera.clip_start = 0.01
    scene.camera = bpy.data.objects.new(camera.name, camera)
    scene.collection.objects.link(scene.camera)
    if views is None:
        elbow = pose["bip01 l forearm"].translation
        wrist = pose["bip01 l hand"].translation
        views = {
            "full": (center, Vector((0.15, 0.45, 1)), 2.3),
            "forearm": (elbow.lerp(wrist, 0.30), Vector((-0.15, 0.62, 1)), 0.92),
        }

    summary["models"][state] = {
        "sha256": hashlib.sha256(source.read_bytes()).hexdigest(),
        "parts": {obj.name: len(obj.data.polygons) for obj in meshes},
    }
    for label, (target, direction, size) in views.items():
        scene.camera.location = target + direction.normalized() * 4
        scene.camera.rotation_euler = (target - scene.camera.location).to_track_quat("-Z", "Y").to_euler()
        camera.ortho_scale = size
        frame = {"location": list(scene.camera.location), "rotation": list(scene.camera.rotation_euler), "scale": size}
        assert frame == summary["cameras"].setdefault(label, frame)
        scene.render.filepath = str(output / f"{state}-{label}.png")
        bpy.ops.render.render(write_still=True)

(output / "preview-data.json").write_text(json.dumps(summary, indent=2) + "\n")
