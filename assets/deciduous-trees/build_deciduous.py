"""Six new deciduous assets, separate from the imported conifers."""
import math
import random
from pathlib import Path

import bpy
from mathutils import Vector

FOLDER = Path(__file__).parent
SPECS = (
    ("Bare_01_Spread", 2.95, 1.00, 0.10, 11, False, False, 2201),
    ("Bare_02_Forked", 3.30, 0.87, -0.23, 12, False, False, 2219),
    ("Bare_03_WinterBirch", 3.55, 0.73, 0.12, 13, True, False, 2243),
    ("Birch_01_Tall", 4.12, 0.77, 0.09, 14, True, True, 2301),
    ("Birch_02_Full", 3.85, 1.01, -0.12, 15, True, True, 2357),
    ("Birch_03_Weeping", 4.28, 0.91, 0.18, 15, True, True, 2371),
)


def material(name, color, image=None, leaves=False):
    mat = bpy.data.materials.new(name)
    mat.diffuse_color = (*color, 1)
    bsdf = mat.node_tree.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = (*color, 1)
    bsdf.inputs["Roughness"].default_value = 0.86
    bsdf.inputs["Specular IOR Level"].default_value = 0.18
    if image:
        tex = mat.node_tree.nodes.new("ShaderNodeTexImage")
        tex.image = image
        tex.location = (-420, 160)
        mat.node_tree.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
        if leaves:
            mat.node_tree.links.new(tex.outputs["Alpha"], bsdf.inputs["Alpha"])
            mat.surface_render_method = "DITHERED"
            mat.use_backface_culling = False
            bsdf.inputs["Subsurface Weight"].default_value = 0.04
    return mat


def skeleton(height, width, lean, count, rng, weeping):
    def trunk(t):
        return Vector((lean * t * t + 0.035 * math.sin(t * 8),
                       0.045 * math.sin(t * 5), height * t))

    paths, twigs = [], []
    paths.append(([trunk(i / 8) for i in range(9)],
                  [0.055 * (1 - i / 8) ** 1.1 + 0.003 for i in range(9)], 7))
    for index in range(count):
        t = 0.31 + index / count * 0.61
        angle = index * 2.39996 + rng.uniform(-0.25, 0.25)
        radial = Vector((math.cos(angle), math.sin(angle), 0))
        side = Vector((-radial.y, radial.x, 0))
        span = width * math.sin(math.pi * (t - 0.20) / 0.83) ** 0.65 * rng.uniform(0.82, 1.13)
        start = trunk(t)
        rise = height * (0.12 - 0.065 * t)
        branch = [start,
                  start + radial * span * 0.35 + side * 0.03 + Vector((0, 0, rise * 0.6)),
                  start + radial * span * 0.73 + side * rng.uniform(-0.05, 0.05) + Vector((0, 0, rise)),
                  start + radial * span + Vector((0, 0, rise * (0.35 if weeping else 1.15)))]
        radius = 0.019 * (1 - t) + 0.006
        paths.append((branch, [radius, radius * 0.73, radius * 0.40, 0.0025], 4))
        twigs.extend(((branch[0].lerp(branch[1], 0.6), branch[1]), (branch[1], branch[2])))
        for secondary in range(2):
            attach = branch[1 + secondary]
            direction = (radial + side * (-0.78 if secondary == 0 else 0.78)).normalized()
            length = span * rng.uniform(0.43, 0.61) + 0.08
            end = attach + direction * length + Vector((0, 0, -0.08 if weeping else 0.16))
            middle = attach.lerp(end, 0.52) + Vector((0, 0, 0.05))
            paths.append(([attach, middle, end], [radius * 0.55, 0.004, 0.0015], 3))
            for terminal in range(2):
                point = middle if terminal == 0 else end
                tip = point + (direction + side * rng.uniform(-0.8, 0.8)).normalized() * rng.uniform(0.14, 0.24)
                tip.z += rng.uniform(-0.18, -0.06) if weeping else rng.uniform(0.08, 0.19)
                paths.append(([point, tip], [0.0035, 0.0008], 3))
                twigs.append((point, tip))
        twigs.append((branch[2], branch[3]))
    for index in range(7):
        t = 0.84 + index * 0.02
        angle = index * 2.4
        start = trunk(t)
        end = start + Vector((0.18 * math.cos(angle), 0.18 * math.sin(angle), 0.13))
        paths.append(([start, end], [0.0035, 0.0008], 3))
        twigs.append((start, end))
    return paths, twigs


def bark_mesh(paths, name, mat, collection, root):
    vertices, vertex_uv, faces, smooth = [], [], [], []
    for points, radii, sides in paths:
        offset = len(vertices)
        for index, (point, radius) in enumerate(zip(points, radii)):
            tangent = (points[min(index + 1, len(points) - 1)]
                       - points[max(index - 1, 0)]).normalized()
            if index == 0 and point.z == 0:
                tangent = Vector((0, 0, 1))
            axis = Vector((0, 0, 1)) if abs(tangent.z) < 0.96 else Vector((1, 0, 0))
            u = tangent.cross(axis).normalized()
            v = tangent.cross(u).normalized()
            for side in range(sides + 1):
                angle = 2 * math.pi * side / sides
                vertices.append(point + radius * (u * math.cos(angle) + v * math.sin(angle)))
                vertex_uv.append((side / sides, point.z / 1.7))
        for ring in range(len(points) - 1):
            for side in range(sides):
                a = offset + ring * (sides + 1) + side
                b, c, d = a + 1, a + sides + 2, a + sides + 1
                faces.extend(((a, b, c), (a, c, d)))
                smooth.extend((True, True))
        for last in (False, True):
            base = offset + ((len(points) - 1) * (sides + 1) if last else 0)
            for side in range(1, sides - 1):
                faces.append((base, base + side, base + side + 1) if last
                             else (base, base + side + 1, base + side))
                smooth.append(False)
    mesh = bpy.data.meshes.new(name + "_Mesh")
    mesh.from_pydata(vertices, [], faces)
    assert not mesh.validate(), "Generated bark geometry needed repair"
    mesh.materials.append(mat)
    uv = mesh.uv_layers.new(name="UVMap")
    for polygon, use_smooth in zip(mesh.polygons, smooth):
        polygon.use_smooth = use_smooth
        for loop in polygon.loop_indices:
            uv.data[loop].uv = vertex_uv[mesh.loops[loop].vertex_index]
    mesh.update()
    obj = bpy.data.objects.new(name, mesh)
    collection.objects.link(obj)
    obj.parent = root
    return obj


def foliage_mesh(twigs, name, height, rng, mat, collection, root, weeping):
    vertices, vertex_uv, faces, normals = [], [], [], []
    for start, end in twigs:
        for index in range(7):
            center = start.lerp(end, rng.uniform(0.10, 1.15))
            center += Vector((rng.uniform(-0.16, 0.16), rng.uniform(-0.16, 0.16), rng.uniform(-0.12, 0.16)))
            angle = rng.uniform(0, 2 * math.pi)
            direction = Vector((math.cos(angle) * 0.6, math.sin(angle) * 0.6,
                                -1 if weeping else rng.choice((-1, 1)))).normalized()
            reference = Vector((math.cos(angle + 1.2), math.sin(angle + 1.2), 0.2))
            u = direction.cross(reference).normalized()
            card_height = rng.uniform(0.28, 0.40)
            card_width = card_height * rng.uniform(0.83, 1.08)
            normal = Vector((center.x, center.y, (center.z - height * 0.66) * 0.55)).normalized()
            if normal.length < 0.5:
                normal = Vector((0, 0, 1))
            offset = len(vertices)
            for x, y in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
                vertices.append(center + u * x * card_width / 2 + direction * y * card_height / 2)
                normals.append(normal)
            tile = rng.randrange(4)
            tx, ty = tile % 2, tile // 2
            vertex_uv.extend(((tx / 2, ty / 2), ((tx + 1) / 2, ty / 2),
                              ((tx + 1) / 2, (ty + 1) / 2), (tx / 2, (ty + 1) / 2)))
            faces.extend(((offset, offset + 1, offset + 2), (offset, offset + 2, offset + 3)))
    mesh = bpy.data.meshes.new(name + "_Mesh")
    mesh.from_pydata(vertices, [], faces)
    assert not mesh.validate(), "Generated foliage needed repair"
    mesh.materials.append(mat)
    uv = mesh.uv_layers.new(name="UVMap")
    for polygon in mesh.polygons:
        polygon.use_smooth = True
        for loop in polygon.loop_indices:
            uv.data[loop].uv = vertex_uv[mesh.loops[loop].vertex_index]
    mesh.update()
    mesh.normals_split_custom_set_from_vertices(normals)
    obj = bpy.data.objects.new(name, mesh)
    collection.objects.link(obj)
    obj.parent = root
    return obj


def build_deciduous():
    assert bpy.context.mode == "OBJECT"
    assert all(bpy.data.collections.get(name) is None for name in ("Bare_Trees", "Birch_Trees"))
    assert all(bpy.data.objects.get(spec[0]) is None for spec in SPECS)
    assert not (FOLDER / "forest_expanded.blend").exists(), "Output already exists"
    for name in ("Birch_Bark", "Birch_Leaves", "Bare_Bark"):
        assert bpy.data.materials.get(name) is None
    for filename in ("birch_bark.png", "birch_leaves.png"):
        assert (FOLDER / filename).is_file()
    bark_image = bpy.data.images.load(str(FOLDER / "birch_bark.png"), check_existing=False)
    bark_image.name = "Birch_Bark_Atlas"
    bark_image.pack()
    leaf_image = bpy.data.images.load(str(FOLDER / "birch_leaves.png"), check_existing=False)
    leaf_image.name = "Birch_Leaf_Atlas"
    leaf_image.pack()
    white = material("Birch_Bark", (0.62, 0.62, 0.56), bark_image)
    leaves = material("Birch_Leaves", (0.13, 0.17, 0.08), leaf_image, leaves=True)
    bare = material("Bare_Bark", (0.105, 0.085, 0.061))
    collections = {}
    for name in ("Bare_Trees", "Birch_Trees"):
        collection = bpy.data.collections.new(name)
        bpy.context.scene.collection.children.link(collection)
        collections[name] = collection
    built = []
    for index, spec in enumerate(SPECS):
        name, height, width, lean, branches, birch, leafy, seed = spec
        collection = collections["Birch_Trees" if leafy else "Bare_Trees"]
        rng = random.Random(seed)
        paths, twigs = skeleton(height, width, lean, branches, rng, "Weeping" in name)
        if name == "Bare_02_Forked":
            attach = paths[0][0][4]
            leader = [attach, attach + Vector((0.25, 0.04, 0.43)),
                      Vector((0.46, 0.09, 2.8)), Vector((0.51, 0.12, 3.43))]
            paths.append((leader, [0.025, 0.018, 0.009, 0.0015], 5))
            for point, sign in ((leader[1], -1), (leader[2], 1), (leader[2], -1)):
                end = point + Vector((sign * 0.35, sign * 0.24, 0.25))
                paths.append(([point, point.lerp(end, 0.6), end], [0.008, 0.004, 0.0008], 3))
        root = bpy.data.objects.new(name, None)
        collection.objects.link(root)
        root.location = (17.0 + index * 3.7, -5.0, 0)
        root.empty_display_size = 0.1
        root["species"] = "Birch" if birch else "Deciduous"
        bark = bark_mesh(paths, name + "_Bark", white if birch else bare, collection, root)
        ground = min(vertex.co.z for vertex in bark.data.vertices)
        if leafy:
            foliage_mesh(twigs, name + "_Leaf", height, rng, leaves, collection, root, "Weeping" in name)
        for obj in root.children:
            for vertex in obj.data.vertices:
                vertex.co.z -= ground
            obj.data.update()
            built.append(obj)
        root["triangles"] = sum(len(obj.data.polygons) for obj in root.children)
    bpy.context.view_layer.update()
    bpy.ops.object.select_all(action="DESELECT")
    for obj in built:
        obj.select_set(True)
    bpy.context.view_layer.objects.active = built[3]
    points = [obj.matrix_world @ v.co for obj in built for v in obj.data.vertices]
    low = Vector([min(p[i] for p in points) for i in range(3)])
    high = Vector([max(p[i] for p in points) for i in range(3)])
    for area in bpy.context.screen.areas:
        if area.type == "VIEW_3D":
            space = area.spaces.active
            space.shading.type = "MATERIAL"
            space.overlay.show_extras = False
            space.overlay.show_outline_selected = False
            space.region_3d.view_rotation = Vector((0, 1, -0.12)).to_track_quat("-Z", "Y")
            space.region_3d.view_perspective = "ORTHO"
            space.region_3d.view_location = (low + high) / 2
            space.region_3d.view_distance = 16.5
            area.tag_redraw()
    return {"created": [spec[0] for spec in SPECS], "new_meshes": len(built)}


if __name__ == "__main__":
    result = build_deciduous()
