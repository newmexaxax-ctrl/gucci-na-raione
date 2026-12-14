"""Run in Blender: preserve the imported asset and check the six new trees."""
import hashlib
import json
import math
from collections import Counter
from pathlib import Path

import bpy

BASELINE = Path(__file__).with_name("baseline.json")
VARIANTS = (
    "Tree_03_Tall", "Tree_04_Full", "Tree_05_Young",
    "Tree_06_Sparse", "Tree_07_Wind", "Tree_08_Wild",
)


def original_state(names):
    state = {}
    for name in names:
        obj = bpy.data.objects.get(name)
        assert obj is not None, f"Original object removed: {name}"
        entry = {
            "type": obj.type,
            "parent": obj.parent.name if obj.parent else None,
            "matrix": [list(row) for row in obj.matrix_world],
            "collections": sorted(c.name for c in obj.users_collection),
            "hidden": [obj.hide_get(), obj.hide_viewport, obj.hide_render],
            "data": obj.data.name if obj.data else None,
        }
        if obj.type == "MESH":
            mesh = obj.data
            payload = (
                [tuple(v.co) for v in mesh.vertices],
                [tuple(e.vertices) for e in mesh.edges],
                [(tuple(p.vertices), p.material_index, p.use_smooth) for p in mesh.polygons],
                [(uv.name, [tuple(loop.uv) for loop in uv.data]) for uv in mesh.uv_layers],
                [tuple(n.vector) for n in mesh.corner_normals],
            )
            entry["geometry"] = hashlib.sha256(repr(payload).encode()).hexdigest()
            entry["materials"] = [m.name for m in mesh.materials]
        state[name] = entry
    return state


def material_state():
    return {
        name: {
            "render_method": bpy.data.materials[name].surface_render_method,
            "culling": bpy.data.materials[name].use_backface_culling,
            "links": sorted(
                (l.from_node.name, l.from_socket.name, l.to_node.name, l.to_socket.name)
                for l in bpy.data.materials[name].node_tree.links
            ),
            "images": [
                (n.image.name, list(n.image.size), bool(n.image.packed_file))
                for n in bpy.data.materials[name].node_tree.nodes
                if n.type == "TEX_IMAGE" and n.image
            ],
        }
        for name in ("Bark", "Leaf")
    }


def capture_baseline():
    assert bpy.context.mode == "OBJECT"
    assert bpy.data.collections.get("Tree_Variants") is None
    bpy.context.view_layer.update()
    state = {"objects": original_state([o.name for o in bpy.context.scene.objects]),
             "materials": material_state()}
    with BASELINE.open("x", encoding="utf-8") as output:
        json.dump(state, output, ensure_ascii=False)
    return {"original_objects": len(state["objects"]), "baseline": str(BASELINE)}


def check_scene(leaf_material="Leaf"):
    assert bpy.context.mode == "OBJECT"
    bpy.context.view_layer.update()
    baseline = json.loads(BASELINE.read_text(encoding="utf-8"))
    current = {"objects": original_state(baseline["objects"]), "materials": material_state()}
    assert json.loads(json.dumps(current)) == baseline, "Original asset changed"
    collection = bpy.data.collections.get("Tree_Variants")
    assert collection is not None, "Six-tree collection Tree_Variants is missing"
    assert len(collection.objects) == 18, "Expected six roots and twelve meshes"
    source_meshes = {o.data for o in bpy.context.scene.objects
                     if o.name in baseline["objects"] and o.type == "MESH"}
    report, boxes, shapes = [], [], set()
    for name in VARIANTS:
        root = bpy.data.objects.get(name)
        assert root is not None and root.type == "EMPTY", f"Missing tree: {name}"
        children = list(root.children)
        assert len(children) == 2 and all(o.type == "MESH" for o in children)
        points, bark_points, triangles = [], [], 0
        for obj in children:
            mesh = obj.data
            assert mesh not in source_meshes and mesh.users == 1, "Shared mesh would edit originals"
            assert obj in collection.objects.values()
            source = bpy.data.objects[obj["source_object"]].data
            expected = [bpy.data.materials[leaf_material] if m.name == "Leaf" else m
                        for m in source.materials]
            assert list(mesh.materials) == expected
            assert [uv.name for uv in mesh.uv_layers] == [uv.name for uv in source.uv_layers]
            for uv, original_uv in zip(mesh.uv_layers, source.uv_layers):
                assert not (Counter(tuple(v.uv) for v in uv.data)
                            - Counter(tuple(v.uv) for v in original_uv.data)), "UVs changed"
            assert all(len(p.vertices) == 3 and p.area > 1e-12 for p in mesh.polygons)
            assert all(math.isfinite(c) for v in mesh.vertices for c in v.co)
            assert all(abs(c - 1) < 1e-6 for c in obj.scale)
            triangles += len(mesh.polygons)
            world_points = [obj.matrix_world @ v.co for v in mesh.vertices]
            points.extend(world_points)
            if mesh.materials[0].name == "Bark":
                bark_points.extend(world_points)
            if source.materials[0].name == "Leaf":
                adjacency = [set() for _ in mesh.vertices]
                for edge in mesh.edges:
                    a, b = edge.vertices
                    adjacency[a].add(b)
                    adjacency[b].add(a)
                unseen = set(range(len(mesh.vertices)))
                while unseen:
                    stack, card = [unseen.pop()], []
                    while stack:
                        index = stack.pop()
                        card.append(index)
                        neighbors = adjacency[index] & unseen
                        unseen.difference_update(neighbors)
                        stack.extend(neighbors)
                    assert len(card) == 4, "Foliage card was torn"
                assert len(mesh.polygons) * 2 == len(mesh.vertices)
        assert 450 <= triangles <= 600, f"{name}: {triangles} triangles"
        low = [min(p[i] for p in points) for i in range(3)]
        high = [max(p[i] for p in points) for i in range(3)]
        assert abs(min(p.z for p in bark_points)) < 1e-5, f"{name}: trunk does not touch ground"
        boxes.append((low, high))
        dimensions = [round(high[i] - low[i], 3) for i in range(3)]
        shapes.add(tuple(dimensions))
        report.append({"name": name, "triangles": triangles, "dimensions": dimensions})
    assert len(shapes) == 6, "Variants have identical dimensions"
    for index, (low, high) in enumerate(boxes):
        for other_low, other_high in boxes[index + 1:]:
            assert any(high[i] < other_low[i] or other_high[i] < low[i] for i in (0, 1)), "Trees overlap"
    assert len({o.data for o in collection.objects if o.type == "MESH"}) == 12
    return {"passed": True, "original_objects_unchanged": len(baseline["objects"]),
            "variants": report, "total_new_triangles": sum(row["triangles"] for row in report)}


def check_muted_foliage():
    material = bpy.data.materials.get("Leaf_Muted")
    assert material is not None, "Muted foliage material is missing"
    tree = material.node_tree
    tone = tree.nodes.get("Foliage_Tone")
    assert tone is not None and tone.type == "HUE_SAT"
    assert abs(tone.inputs["Hue"].default_value - 0.5) < 1e-6
    assert abs(tone.inputs["Saturation"].default_value - 0.68) < 1e-6
    assert abs(tone.inputs["Value"].default_value - 0.72) < 1e-6
    assert tone.inputs["Fac"].default_value == 1
    assert tone.inputs["Color"].links[0].from_node.name == "Image Texture"
    bsdf = tree.nodes["Principled BSDF"]
    assert bsdf.inputs["Base Color"].links[0].from_node == tone
    alpha = bsdf.inputs["Alpha"].links[0]
    assert alpha.from_socket.name == "Alpha" and alpha.from_node.name == "Image Texture"
    normal = bsdf.inputs["Normal"].links[0]
    assert normal.from_node.name == "Normal Map" and normal.from_socket.name == "Normal"
    assert material.surface_render_method == bpy.data.materials["Leaf"].surface_render_method
    for node in tree.nodes:
        if node.type == "TEX_IMAGE":
            assert node.image == bpy.data.materials["Leaf"].node_tree.nodes[node.name].image
    assert sum(any(slot.material == material for slot in obj.material_slots)
               for obj in bpy.context.scene.objects) == 6
    return check_scene(leaf_material="Leaf_Muted")


if __name__ == "__main__":
    result = check_muted_foliage() if bpy.data.materials.get("Leaf_Muted") else check_scene()
