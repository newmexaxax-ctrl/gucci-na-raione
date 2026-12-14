# Deciduous Trees Implementation Plan

> **For agentic workers:** Use executing-plans inline; checklist below is the ledger.

**Goal:** Add three bare trees and three tall dense birches, preserving the previous asset set.

**Architecture:** Generate tapered tubes for trunk/branches and textured two-triangle foliage cards. Keep new objects/materials in separate named collections, with independent meshes and packed new textures.

**Tech Stack:** Blender bpy/mathutils; installed Pillow for PNG authoring; no new dependencies.

**Spec:** `assets/deciduous-trees/design.md`

## Global Constraints
- Existing thirty-two objects, geometry, UVs, materials and all earlier saved files remain untouched.
- Three bare and three leafy variants; muted broad leaves and recognizable white birch bark.
- Ground trunk bases at Z=0; separate XY bounds; independently editable meshes.
- Save to a previously absent path; refuse existing generated names.

## Review Focus
- Existing scene preservation: compare current object/material fingerprints to a new baseline and run the prior scene suite.
- Trunk/branch usability: finite nonzero triangles, correct face winding, branch attachments and grounded bases.
- Foliage: whole planar cards with UVs, alpha coverage, outward foliage normals and dense non-conifer silhouette.
- Texture portability: image data packed, readable after reopening, and previous files unmodified.
- Visual quality: tall different silhouettes from front and three-quarter directions, muted colors, no giant visible rectangular cards.

### Task 1: Create and verify six new assets
**Files:** `make_textures.py`, `build_deciduous.py`, `check_deciduous.py`, `baseline.json`, two PNG files, `forest_expanded.blend` in this folder.
**Interfaces:** Consumes the existing `../tree-variants/check_scene.py` checks and current Blender scene; produces `Bare_Trees`/`Birch_Trees` with six empty roots, six bark meshes and three foliage meshes.
- [x] Capture all original scene objects/materials and write a check; observe missing collections fail.
- [x] Author broadleaf and birch-bark textures with the installed Pillow; inspect them.
- [ ] Build six new trees and run assertions plus the existing scene suite.
- [ ] Inspect front and three-quarter screenshots and address visible defects.
- [ ] Obtain a fresh read-only review; save a new file and reopen it with the complete checks.

## Rulings
- Continue inline creative execution from the user's “на твой вкус” delegation; silhouette and count choices are ours, so subjective appearance may need adjustment.
- Collection isolation replaces Git worktrees: no repository exists and existing website files are unrelated; only Blender asset tests apply.
- Prefer dense broadleaf cards over keeping the earlier conifer triangle ceiling; birches may cost roughly 2–5 times a conifer, but no geometry is spent on individual leaves.

## Progress
- Baseline: all thirty-two prior objects and packed-image bytes captured. RED: missing Bare_Trees collection; initial new-tree suite GREEN.
- Visual iteration: first foliage pass was too open near the trunk for the requested dense crowns. Increased density criterion to 700 cards; observed RED, then added inner branch sprays and seven cards per twig. Added a substantial second leader to Forked; moved only new roots rightward to avoid older trees behind the comparison view.
