"""Mute only the six new trees; retain the source material and packed images."""
import bpy
from pathlib import Path

assert bpy.context.mode == "OBJECT"
assert bpy.data.materials.get("Leaf_Muted") is None, "Muted material already exists"
assert not Path(__file__).with_name("tree_variants_muted.blend").exists()
source = bpy.data.materials["Leaf"]
targets = [obj for obj in bpy.data.collections["Tree_Variants"].objects
           if obj.type == "MESH" and list(obj.data.materials) == [source]]
assert len(targets) == 6 and all(obj.data.users == 1 for obj in targets)
material = source.copy()
material.name = "Leaf_Muted"
tree = material.node_tree
bsdf = tree.nodes["Principled BSDF"]
tone = tree.nodes.new("ShaderNodeHueSaturation")
tone.name = "Foliage_Tone"
tone.label = "Приглушённая хвоя"
tone.location = (bsdf.location.x - 240, bsdf.location.y + 100)
tone.inputs["Saturation"].default_value = 0.68
tone.inputs["Value"].default_value = 0.72
tree.links.new(tree.nodes["Image Texture"].outputs["Color"], tone.inputs["Color"])
tree.links.new(tone.outputs["Color"], bsdf.inputs["Base Color"])
for obj in targets:
    obj.data.materials[0] = material
bpy.context.view_layer.update()
result = {"material": material.name, "trees_updated": len(targets),
          "saturation": 0.68, "value": 0.72}
