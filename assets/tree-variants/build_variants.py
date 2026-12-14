"""Add six independent low-poly conifers to the connected Blender scene."""
import math
import random
from pathlib import Path

import bmesh
import bpy
from mathutils import Matrix, Vector

SPECS = (
    ("Tree_03_Tall", "Tree_0", "Высокая узкая", 1.40, 0.70, 0.22, (0.04, 0.0), 0.02, 0.0, 1.0, 0),
    ("Tree_04_Full", "Tree-1_1", "Широкая густая", 0.97, 1.24, -0.20, (0.01, 0.02), 0.18, 0.0, 1.08, 0),
    ("Tree_05_Young", "Tree-2_2", "Молодая компактная", 0.66, 0.62, 0.15, (0.0, 0.0), 0.06, 0.0, 1.0, 0),
    ("Tree_06_Sparse", "Tree-1_1", "Высокая редкая", 1.18, 0.91, -0.28, (-0.05, 0.02), 0.03, 0.0, 0.85, 55),
    ("Tree_07_Wind", "Tree-2_2", "Изогнутая ветром", 1.13, 0.91, 0.30, (0.32, 0.07), 0.04, 0.0, 1.0, 0),
    ("Tree_08_Wild", "Tree_0", "Асимметричная широкая", 1.03, 1.17, -0.42, (-0.10, -0.03), 0.10, 0.28, 0.97, 0),
)


def card_vertices(mesh):
    adjacency = [set() for _ in mesh.vertices]
    for edge in mesh.edges:
        a, b = edge.vertices
        adjacency[a].add(b)
        adjacency[b].add(a)
    unseen, cards = set(range(len(mesh.vertices))), []
    while unseen:
        stack, card = [min(unseen)], []
        unseen.remove(stack[0])
        while stack:
            index = stack.pop()
            card.append(index)
            neighbors = adjacency[index] & unseen
            unseen.difference_update(neighbors)
            stack.extend(sorted(neighbors))
        assert len(card) == 4, "Source foliage must consist of four-vertex cards"
        cards.append(card)
    return cards


def build_variants():
    assert bpy.context.mode == "OBJECT", "Switch to Object mode before building"
    assert bpy.data.collections.get("Tree_Variants") is None, "Variants already exist; nothing overwritten"
    assert not Path(__file__).with_name("tree_variants.blend").exists(), "Output already exists"
    for name, source_name, *_ in SPECS:
        assert all(bpy.data.objects.get(n) is None for n in (name, name + "_Bark", name + "_Leaf"))
        assert len(bpy.data.objects[source_name].children) == 2
    collection = bpy.data.collections.new("Tree_Variants")
    bpy.context.scene.collection.children.link(collection)
    created = []
    for index, spec in enumerate(SPECS):
        name, source_name, description, height, width, twist, bend, fullness, asymmetry, card_scale, remove = spec
        source_root = bpy.data.objects[source_name]
        sources = sorted(source_root.children, key=lambda obj: obj.name)
        origin = source_root.matrix_world.translation
        source_height = max((obj.matrix_world @ v.co).z for obj in sources for v in obj.data.vertices)
        root = bpy.data.objects.new(name, None)
        collection.objects.link(root)
        root.empty_display_type = "PLAIN_AXES"
        root.empty_display_size = 0.08
        root.location = (4.0 + index * 1.65, 0.0, 0.0)
        root["variant"] = description
        root["source_tree"] = source_name
        rng = random.Random(2700 + index)

        def shape(point):
            t = point.z / source_height
            angle = twist * t
            radial = width * (1 + fullness * math.sin(math.pi * t)
                              + 0.035 * math.sin(5 * math.pi * t + index))
            radial *= 1 + asymmetry * math.cos(math.atan2(point.y, point.x) + 0.6) * (1 - t)
            x, y = point.x * radial, point.y * radial
            return Vector((x * math.cos(angle) - y * math.sin(angle) + bend[0] * t * t,
                           x * math.sin(angle) + y * math.cos(angle) + bend[1] * t * t,
                           point.z * height))

        for source in sources:
            material_name = source.data.materials[0].name
            obj = source.copy()
            obj.data = source.data.copy()
            obj.name = name + "_" + material_name
            obj.data.name = obj.name + "_Mesh"
            obj.parent = root
            obj.matrix_parent_inverse = Matrix.Identity(4)
            obj.matrix_basis = Matrix.Identity(4)
            obj["source_object"] = source.name
            collection.objects.link(obj)
            mesh = obj.data
            if material_name == "Leaf" and remove:
                cards = card_vertices(mesh)
                chosen = rng.sample(cards, remove)
                bm = bmesh.new()
                bm.from_mesh(mesh)
                bm.verts.ensure_lookup_table()
                bmesh.ops.delete(bm, geom=[bm.verts[i] for card in chosen for i in card], context="VERTS")
                bm.to_mesh(mesh)
                bm.free()
                mesh.update()
            transform = Matrix.Translation(-origin) @ source.matrix_world
            source_normals = [(transform.to_3x3().inverted().transposed() @ n.vector).normalized()
                              for n in mesh.corner_normals]
            mesh.transform(transform)
            points = [v.co.copy() for v in mesh.vertices]
            rotations = [Matrix.Identity(3) for _ in mesh.vertices]
            if material_name == "Leaf":
                for card in card_vertices(mesh):
                    center = sum((points[i] for i in card), Vector()) / 4
                    rotation = Matrix.Rotation(rng.uniform(-0.18, 0.18), 3, "Z")
                    scale = card_scale * rng.uniform(0.95, 1.05)
                    for i in card:
                        points[i] = rotation @ (center + (points[i] - center) * scale)
                        rotations[i] = rotation
            normal_matrices = []
            for vertex, point in zip(mesh.vertices, points):
                shaped = shape(point)
                vertex.co = shaped
                # Preserve authored foliage shading through the nonlinear bend/taper.
                step = 0.0001
                columns = [(shape(point + Vector(axis)) - shaped) / step
                           for axis in ((step, 0, 0), (0, step, 0), (0, 0, step))]
                normal_matrices.append(Matrix(columns).transposed().inverted().transposed())
            mesh.update()
            mesh.normals_split_custom_set([
                (normal_matrices[loop.vertex_index] @ rotations[loop.vertex_index] @ normal).normalized()
                for loop, normal in zip(mesh.loops, source_normals)
            ])
            created.append(obj)
        ground = min(v.co.z for obj in root.children if obj.data.materials[0].name == "Bark"
                     for v in obj.data.vertices)
        for obj in root.children:
            for vertex in obj.data.vertices:
                vertex.co.z -= ground
            obj.data.update()
        root["triangles"] = sum(len(obj.data.polygons) for obj in root.children)
    bpy.context.view_layer.update()
    bpy.ops.object.select_all(action="DESELECT")
    for obj in created:
        obj.select_set(True)
    bpy.context.view_layer.objects.active = created[0]
    for area in bpy.context.screen.areas:
        if area.type != "VIEW_3D":
            continue
        space = area.spaces.active
        space.shading.type = "MATERIAL"
        space.shading.use_scene_world = False
        space.shading.use_scene_lights = False
        space.overlay.show_relationship_lines = False
        space.overlay.show_stats = True
        space.region_3d.view_rotation = Vector((0, 1, -0.18)).to_track_quat("-Z", "Y")
        space.region_3d.view_perspective = "ORTHO"
        region = next(r for r in area.regions if r.type == "WINDOW")
        with bpy.context.temp_override(area=area, region=region):
            bpy.ops.view3d.view_selected(use_all_regions=False)
    return {"collection": collection.name, "trees": [spec[0] for spec in SPECS], "new_meshes": len(created)}


if __name__ == "__main__":
    result = build_variants()
