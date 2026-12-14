"""Scene-level asset checks; run inside Blender before and after construction."""
import hashlib
import json
import math
import runpy
from pathlib import Path

import bpy

FOLDER = Path(__file__).parent
BASELINE = FOLDER / "baseline.json"
PRIOR = runpy.run_path(str(FOLDER.parent / "tree-variants" / "check_scene.py"))
NAMES = {
    "Bare_Trees": ("Bare_01_Spread", "Bare_02_Forked", "Bare_03_WinterBirch"),
    "Birch_Trees": ("Birch_01_Tall", "Birch_02_Full", "Birch_03_Weeping"),
}


def material_state():
    state = {}
    for material in bpy.data.materials:
        inputs = {}
        if material.node_tree:
            for node in material.node_tree.nodes:
                for index, socket in enumerate(node.inputs):
                    if not hasattr(socket, "default_value"):
                        continue
                    value = socket.default_value
                    if isinstance(value, (bool, int, float, str)):
                        inputs[f"{node.name}/{index}"] = value
                    elif hasattr(value, "__iter__"):
                        inputs[f"{node.name}/{index}"] = list(value)
        state[material.name] = {
            "inputs": inputs,
            "links": sorted((l.from_node.name, l.from_socket.name, l.to_node.name, l.to_socket.name)
                            for l in material.node_tree.links) if material.node_tree else [],
            "render_method": material.surface_render_method,
        }
    return state


def capture_baseline():
    assert not any(bpy.data.collections.get(name) for name in NAMES)
    PRIOR["check_muted_foliage"]()
    bpy.context.view_layer.update()
    snapshot = {
        "objects": PRIOR["original_state"]([o.name for o in bpy.context.scene.objects]),
        "materials": material_state(),
        "images": {image.name: hashlib.sha256(bytes(image.packed_file.data)).hexdigest()
                   for image in bpy.data.images if image.packed_file},
    }
    with BASELINE.open("x", encoding="utf-8") as output:
        json.dump(snapshot, output)
    return {"original_objects": len(snapshot["objects"])}


def check_deciduous():
    assert bpy.context.mode == "OBJECT"
    bpy.context.view_layer.update()
    baseline = json.loads(BASELINE.read_text(encoding="utf-8"))
    current = json.loads(json.dumps(PRIOR["original_state"](baseline["objects"])))
    assert current == baseline["objects"], "Earlier trees were modified"
    materials = json.loads(json.dumps(material_state()))
    assert all(materials[name] == state for name, state in baseline["materials"].items())
    for name, digest in baseline["images"].items():
        image = bpy.data.images[name]
        assert image.packed_file and hashlib.sha256(bytes(image.packed_file.data)).hexdigest() == digest
    PRIOR["check_muted_foliage"]()
    report, bounds = [], []
    for collection_name, names in NAMES.items():
        collection = bpy.data.collections.get(collection_name)
        assert collection is not None, f"Missing new collection: {collection_name}"
        expected_children = 2 if collection_name == "Birch_Trees" else 1
        assert len(collection.objects) == 3 * (1 + expected_children)
        for name in names:
            root = bpy.data.objects.get(name)
            assert root is not None and root.type == "EMPTY"
            assert len(root.children) == expected_children
            points, bark_points, triangles, cards = [], [], 0, 0
            for obj in root.children:
                assert obj.type == "MESH" and obj.data.users == 1
                mesh = obj.data
                assert mesh.uv_layers.active and len(mesh.polygons) > 0
                assert all(math.isfinite(c) for v in mesh.vertices for c in v.co)
                assert all(len(p.vertices) == 3 and p.area > 1e-12 for p in mesh.polygons)
                assert all(abs(c - 1) < 1e-6 for c in obj.scale)
                world = [obj.matrix_world @ v.co for v in mesh.vertices]
                points.extend(world)
                triangles += len(mesh.polygons)
                if obj.name.endswith("_Bark"):
                    bark_points.extend(world)
                else:
                    assert expected_children == 2
                    assert len(mesh.vertices) % 4 == 0 and len(mesh.polygons) * 2 == len(mesh.vertices)
                    cards = len(mesh.vertices) // 4
                    assert cards >= 700, "Birches need dense foliage"
                    assert all(len({i // 4 for i in p.vertices}) == 1 for p in mesh.polygons)
                    assert all(0 <= c <= 1 for loop in mesh.uv_layers.active.data for c in loop.uv)
                    material = mesh.materials[0]
                    alpha = material.node_tree.nodes["Principled BSDF"].inputs["Alpha"]
                    assert alpha.is_linked and alpha.links[0].from_socket.name == "Alpha"
                    assert not material.use_backface_culling
            low = [min(p[i] for p in points) for i in range(3)]
            high = [max(p[i] for p in points) for i in range(3)]
            assert abs(min(p.z for p in bark_points)) < 1e-5, "Trunk floats"
            assert 2.3 < high[2] < 4.7
            if expected_children == 2:
                assert high[2] > 3.4 and triangles <= 3200
                assert root.children[0].parent == root
            else:
                assert triangles <= 1800 and not cards
            bounds.append((low, high))
            report.append({"name": name, "triangles": triangles, "leaf_cards": cards,
                           "height": round(high[2], 3)})
    for index, (low, high) in enumerate(bounds):
        for other_low, other_high in bounds[index + 1:]:
            assert any(high[i] < other_low[i] or other_high[i] < low[i] for i in (0, 1)), "New trees overlap"
    for name in ("Birch_Bark_Atlas", "Birch_Leaf_Atlas"):
        image = bpy.data.images.get(name)
        assert image and image.packed_file
        assert len(image.pixels[:4]) == 4 and image.has_data
    return {"passed": True, "earlier_objects_unchanged": len(baseline["objects"]),
            "trees": report, "total_new_triangles": sum(row["triangles"] for row in report)}


if __name__ == "__main__":
    result = check_deciduous()
