# SDD ledger — plan: assets/tree-variants/plan.md

Pre-flight: one task; no inter-task interfaces.

Ruling: use an isolated Blender collection, not a git worktree — the workspace is not a Git repository and the deliverable is live scene data, not website code — the new collection can be removed independently if unwanted.

Ruling: execute inline under the user's “на твой вкус” delegation — avoid another approval round for an agreed six-tree creative task — silhouette choices are mine and may need aesthetic revision.

Ruling: run Blender scene checks, not the unrelated website test suite — no website behavior changes — game-engine export and runtime appearance remain untested.

## Progress
- [x] Scene baseline and RED check: 14 original objects captured; expected assertion `Six-tree collection Tree_Variants is missing` observed before implementation.
- [x] Six variants and GREEN check: triangle counts 452 / 594 / 570 / 484 / 570 / 452; all 14 originals, UV values and materials unchanged; six grounded, non-overlapping, independent variants.
- [x] Visual inspection, review and saved asset verification.

Visual inspection complete: distinct textured silhouettes viewed from front and rear three-quarter directions; 9,366 finite unit custom normals checked. Saved-file verification complete: separate Blender process reopened the new file and all scene checks passed (exit 0). Detailed evidence: `verification.md`. Fresh read-only review complete.

Final review received: no critical defects; reviewer found a minor trunk-ground gap. Re-graded Important because visible floating would violate usable grounded assets. Probe confirmed Tall bark minimum Z=0.039682 m while source bark minimum Z=-0.000312 m. Root cause: ground alignment used lowest foliage corner, not bark. One fix pass: add trunk-contact assertion, watch RED, align using bark, then run the full scene suite and reopen the corrected save.

Final: Ruling: game-engine export/runtime behavior remains out of scope — deliver editable Blender assets only — transparency/performance in a target engine may require adjustments.

Final: Ruling: artistic silhouette choices follow the user's delegation — six visibly different conifers are supplied — subjective appearance may need another pass if the user prefers another style.

Final: fixed trunk-ground gap — trunk-contact assertion RED→GREEN, full scene suite passes, corrected saved file reopened independently; all five packed image buffers loaded successfully. No deferred minors.

Task 1: complete — live and reopened saved-file scene checks PASS; `FINAL_SAVED_FILE_CHECK_PASS`, exit 0. Final asset 7,922,005 bytes. Only the file created by this session was updated; Blender kept the earlier version as `.blend1`.

## Follow-up: less vivid foliage
User wants the foliage slightly less bright. Smallest change: copy the shared Leaf material for the six new trees, add a Hue/Saturation/Value node (Hue 0.5, Saturation 0.68, Value 0.72), preserve alpha/normal links, images and geometry, and save a separate `tree_variants_muted.blend`. Original three trees and the previous file remain untouched. No texture repainting, lighting changes or additional variants.
- [x] Observe missing muted-material check fail: `Muted foliage material is missing` (RED).
- [x] Apply the muted material only to the six variants and run checks (GREEN). Original Leaf/Bark, original fourteen objects, geometry/UVs, alpha and normal links unchanged.
- [x] Inspect muted material preview and verify the new saved file. `tree_variants_muted.blend`, 7,923,194 bytes; original `tree_variants.blend` kept unchanged. Independent reopen and full scene check: `MUTED_SAVED_FILE_CHECK_PASS`, exit 0.
