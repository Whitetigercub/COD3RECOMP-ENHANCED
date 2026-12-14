# Santa hat asset generator (Blender 2.79, headless).
# Usage: blender --background --factory-startup --python tools/jolly/make_hat.py -- <outdir>
# Builds one lathe hat (fur brim, red crown, drooping tip, pom-pom) at three
# resolutions, exports OBJ per LOD, renders preview angles, prints tri counts.
import bpy
import math
import os
import sys

OUT = os.path.abspath(sys.argv[sys.argv.index("--") + 1] if "--" in sys.argv else os.path.join(os.getcwd(), "tools", "jolly"))
os.makedirs(os.path.join(OUT, "preview"), exist_ok=True)

# Lathe profile: (radius, z, centre_x_offset). Brim rings first (white fur),
# then the red crown bending forward (+x) to the drooping tip.
PROFILE_FULL = [
    (0.148, 0.000, 0.000), (0.154, 0.018, 0.000), (0.146, 0.036, 0.000),  # fur brim band
    (0.130, 0.050, 0.000), (0.122, 0.066, 0.000),                          # brim top / crown base
    (0.119, 0.100, 0.002), (0.108, 0.145, 0.006), (0.094, 0.182, 0.014),   # crown
    (0.074, 0.208, 0.028), (0.050, 0.224, 0.048), (0.026, 0.226, 0.068),   # tip bends forward
    (0.004, 0.214, 0.082),                                                 # tip point
]
BRIM_RINGS = 4  # profile rows whose faces take the fur material


def build_hat(name, segments, profile, pom_subdiv):
    verts, faces, mats = [], [], []
    rings = len(profile)
    for (r, z, cx) in profile:
        for s in range(segments):
            a = 2.0 * math.pi * s / segments
            verts.append((cx + r * math.cos(a), r * math.sin(a), z))
    for i in range(rings - 1):
        for s in range(segments):
            s2 = (s + 1) % segments
            a = i * segments + s
            b = i * segments + s2
            c = (i + 1) * segments + s2
            d = (i + 1) * segments + s
            faces.append((a, b, c, d))
            mats.append(0 if i < BRIM_RINGS - 1 else 1)
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata(verts, [], faces)
    mesh.update()
    for poly, mi in zip(mesh.polygons, mats):
        poly.material_index = mi
        poly.use_smooth = True
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(obj) if hasattr(bpy.context, "collection") else bpy.context.scene.objects.link(obj)
    return obj


def tri_count(obj):
    return sum(len(p.vertices) - 2 for p in obj.data.polygons)


def write_obj(path, objects):
    # Manual OBJ writer (2.79's obj exporter addon is not enabled headless):
    # world-space verts, triangulated faces, one usemtl run per material.
    bpy.context.scene.update()  # refresh matrix_world (scale/location) first
    with open(path, "w") as f:
        f.write("# Santa hat (original asset, see make_hat.py)\n")
        offset = 0
        for obj, _name in objects:
            mw = obj.matrix_world
            for v in obj.data.vertices:
                w = mw * v.co
                f.write("v %.6f %.6f %.6f\n" % (w.x, w.y, w.z))
            f.write("o %s\n" % obj.name)
            current = None
            for poly in obj.data.polygons:
                mat = obj.data.materials[poly.material_index].name if obj.data.materials else "default"
                if mat != current:
                    f.write("usemtl %s\n" % mat)
                    current = mat
                idx = [offset + vi + 1 for vi in poly.vertices]
                f.write("f " + " ".join(str(i) for i in idx[:3]) + "\n")
                for k in range(2, len(idx) - 1):
                    f.write("f %d %d %d\n" % (idx[0], idx[k], idx[k + 1]))
            offset += len(obj.data.vertices)
    print("wrote", path)


def principled(mat):
    mat.use_nodes = True
    tree = mat.node_tree
    node = next((n for n in tree.nodes if n.type == "BSDF_PRINCIPLED"), None)
    if node is None:
        node = tree.nodes.new("ShaderNodeBsdfPrincipled")
    out = next((n for n in tree.nodes if n.type == "OUTPUT_MATERIAL"), None)
    if out is None:
        out = tree.nodes.new("ShaderNodeOutputMaterial")
        out.location = (300, 0)
    if not out.inputs["Surface"].links:
        tree.links.new(node.outputs["BSDF"], out.inputs["Surface"])
    return node


def make_materials():
    red = bpy.data.materials.new("SantaRed")
    bsdf = principled(red)
    bsdf.inputs["Base Color"].default_value = (0.72, 0.05, 0.05, 1.0)
    bsdf.inputs["Roughness"].default_value = 0.85
    fur = bpy.data.materials.new("WhiteFur")
    bsdf = principled(fur)
    bsdf.inputs["Base Color"].default_value = (0.92, 0.90, 0.86, 1.0)
    bsdf.inputs["Roughness"].default_value = 1.0
    return red, fur


def clear_scene():
    bpy.ops.object.select_all(action="SELECT")
    bpy.ops.object.delete(use_global=False)
    for attr in ("meshes", "materials", "cameras", "lamps", "lights"):
        coll = getattr(bpy.data, attr, None)
        if coll is None:
            continue
        for item in list(coll):
            coll.remove(item)


def main():
    clear_scene()
    red, fur = make_materials()

    variants = []
    # (suffix, radial segments, profile rows to keep, pompom icosphere subdivisions)
    specs = [
        ("lod2", 24, PROFILE_FULL, 2),
        ("lod3", 14, [PROFILE_FULL[i] for i in (0, 1, 3, 4, 6, 8, 10, 11)], 1),
        ("lod4", 9, [PROFILE_FULL[i] for i in (0, 2, 4, 7, 10, 11)], 0),
    ]
    tip = PROFILE_FULL[-1]
    pom_center = (tip[2] + 0.010, 0.0, tip[1] - 0.012)
    for suffix, segs, profile, subdiv in specs:
        hat = build_hat("SantaHat_" + suffix, segs, profile, subdiv)
        hat.data.materials.append(fur)
        hat.data.materials.append(red)
        # Pom-pom: icosphere at the drooping tip.
        bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=subdiv + 1, location=pom_center)
        bpy.context.active_object.scale = (0.042, 0.042, 0.042)
        pom = bpy.context.active_object
        pom.name = "Pompom_" + suffix
        pom.data.materials.append(fur)
        for poly in pom.data.polygons:
            poly.use_smooth = True
        pom.select_set(False) if hasattr(pom, "select_set") else None
        hat.select_set(False) if hasattr(hat, "select_set") else None
        print("LOD %s: hat tris %d, pompom tris %d, total %d" % (suffix, tri_count(hat), tri_count(pom), tri_count(hat) + tri_count(pom)))
        write_obj(os.path.join(OUT, "santa_hat_%s.obj" % suffix), [(hat, "SantaHat"), (pom, "Pompom")])
        variants.append((suffix, hat, pom))

    # ---- preview renders of the LOD2 pair, then hide others ----
    for suffix, hat, pom in variants:
        hat.hide_render = suffix != "lod2"
        pom.hide_render = suffix != "lod2"

    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    scene.cycles.samples = 32
    if hasattr(scene.cycles, "use_denoising"):
        scene.cycles.use_denoising = True
    scene.render.resolution_x = 640
    scene.render.resolution_y = 640
    world = bpy.data.worlds.new("PreviewWorld") if not bpy.data.worlds else bpy.data.worlds[0]
    scene.world = world
    world.use_nodes = True
    bg = next((n for n in world.node_tree.nodes if n.type == "BACKGROUND"), None)
    if bg:
        bg.inputs[0].default_value = (0.05, 0.05, 0.07, 1.0)
        bg.inputs[1].default_value = 0.6

    cam_data = bpy.data.cameras.new("Cam")
    cam = bpy.data.objects.new("Cam", cam_data)
    scene.objects.link(cam)
    scene.camera = cam
    cam_data.lens = 50

    lights = getattr(bpy.data, "lights", None) or bpy.data.lamps
    sun_data = lights.new("Sun", type="SUN")
    sun_data.energy = 3.0
    sun = bpy.data.objects.new("Sun", sun_data)
    scene.objects.link(sun)
    sun.rotation_euler = (math.radians(50), 0, math.radians(35))

    views = {
        "front": (0.55, 0.0, 0.16),
        "side": (0.03, 0.55, 0.16),
        "back": (-0.55, 0.0, 0.16),
        "three_quarter": (0.42, 0.42, 0.30),
    }
    from mathutils import Vector
    target = Vector((0.03, 0.0, 0.11))
    for name, loc in views.items():
        cam.location = loc
        direction = target - Vector(loc)
        cam.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()
        scene.render.filepath = os.path.join(OUT, "preview", "hat_%s.png" % name)
        bpy.ops.render.render(write_still=True)
        print("rendered", name)

    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, "santa_hat.blend"))
    print("DONE out=", OUT)


main()
