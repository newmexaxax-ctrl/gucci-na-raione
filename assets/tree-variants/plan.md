# Tree Variants Implementation Plan

> **For agentic workers:** Use executing-plans inline. Track progress below.

**Goal:** Add six distinct lightweight trees without modifying the three originals.

**Architecture:** Work in the connected Blender scene, isolated in one new collection. Duplicate source meshes with independent datablocks, preserve their UVs/materials and transform vertices to create different silhouettes.

**Tech Stack:** Blender 5.3, bpy, mathutils; Python standard library only.

**Spec:** `assets/tree-variants/design.md`

## Global Constraints
- Six new variants; approximately 450–600 triangles each.
- Preserve all original scene objects, geometry, UVs and materials.
- New file only: `assets/tree-variants/tree_variants.blend`.
- Do not change website files, install dependencies or export assets.

## Review Focus
- Shared mesh edits: original geometry and world transforms must match a pre-change fingerprint.
- Texture damage: UVs, alpha connection, packed images and material references must remain intact.
- Broken cards: preserve whole two-triangle cards and finite nonzero face areas.
- Bad placement: roots sit at ground level; tree bounds do not overlap.
- Saving/repeat execution: refuse name/path collisions rather than overwrite user work.

### Task 1: Create and verify the six-tree collection
**Files:** Create `assets/tree-variants/check_scene.py`, `build_variants.py`, `tree_variants.blend`; use `progress.md` as the ledger.

**Interfaces:** Source objects `Object_4/5`, `Object_7/8`, `Object_10/11`; output collection `Tree_Variants` with six empty roots and twelve independent mesh objects.

- [x] Capture a read-only original-scene fingerprint and write an assertion-based scene check.
- [x] Run the check before creation; expect failure because `Tree_Variants` is absent.
- [x] Duplicate and reshape source geometry; preserve original materials, UV layers and card structure.
- [x] Run the same check; expect six valid variants and unchanged originals.
- [x] Inspect a material-preview screenshot; adjust framing only as needed.
- [x] Review the script and evidence; save to a new file and verify its existence.

## Execution notes
This is a Blender asset task, not a software-repository change. Collection isolation replaces a git worktree; no commits or unrelated website tests apply. The user's creative delegation authorizes inline execution without another planning round.
