# Explicit form before dense geometry

Use a compact, editable construction description between source analysis and
mesh creation. Its purpose is to reduce independent coordinate guesses while
preserving the specific character. A small description is not evidence of fit.

## Analysis handoff

For each component record four connected layers:
1. Source observations, their view/registration and visibility or uncertainty.
2. Correspondences and depth bounds. A silhouette in two views need not come
   from the same surface points; do not triangulate arbitrary silhouette pairs.
3. Named volumes, curves and surface regions. Describe projection, recession,
   convexity and sections, including the anterior face rather than only its edge.
4. Adjacency and attachment: shared boundaries, intended sharp turns, continuous
   turns and separate seats. Separate pigment and shading from physical edges.

During analysis validate the numeric correspondence graph by projection on the drawings. Clear the [form clarification review](source-analysis.md#clarify-the-forms) across the requested scope before freezing the modeling packet. Stage 2 starts with the first sparse gray draft. The modeling worker executes the frozen plan and the coordinator checks its surfaces and projections before dependent details.
If its shape cannot express the source, change the layout/controls, not hundreds
of downstream vertices. Different anatomy, garments and gear can use different
families of construction; no previous character mesh or fixed proportion is implied.

## First-pass placement

During analysis, register units, axes, crop/reflection and pixel centers. Give each control a stable ID. Solve the same physical point across compatible calibrated views. The [orthographic solver](../modeling/fit_projection.py) supports exact constraints; a rank-deficient view leaves free depth. Resolve conflicts here by recording the governing views, any independently checked residual, and any unsupported dimensions left open. Mark silhouette envelopes and sliding highlights as view-specific. Freeze their constraints, rather than triangulating them as matched anatomical points.

Ship the source marks, cross-view matches and numeric world controls. At the transition to modeling, specify ordered operations (edges, faces or patches, diagonals, derived points, transformations) and document any required depth assumptions separately. Store the version/checksum with the analysis. For patch construction the [compiler](../modeling/compile-shape.py) emits executable Blender code from that spec; other topology can use a frozen builder that consumes the same controls by ID. The executor may change an uncommitted hypothesis only by returning it to analysis for a versioned revision. Never attach IDs retrospectively to the closest vertices of a hand-built shell.

When the analysis used automatic view authority, open the generated working graph identified in the handoff. Import the coordinates of points with `exact_placement: true` by ID. Use `working_controls` for spatial spans and the recomputed equations for supported planes. Secondary estimates remain provisional. Validate the active graph against its sibling source graph before emitting commands. Keep a prior user-approved mark at its selected location and compare other reprojections with the original drawings.

For the first readback, set the object's `group_prefix` to the prefix actually emitted by the builder (e.g. `control:`). In its [projection manifest](../modeling/project-landmarks.py) add `placement.points` mapping each full group name to `{"world":[x,y,z],"pixels":{"F":[u,v],"P":[u,v]}}`, and `placement.edges` listing required pairs along actual sampled surface chains. Use `placement.faces` for prescribed face loops, in winding order. For a fully specified component, include all the loops and `placement.counts` with the planned vertex and face totals to detect extra geometry. Use predictions from the frozen cameras for transfer checks. Keep discrepancies with the original drawings in a separate source-fit record. Run `blender -b model.blend --python-exit-code 1 -P modeling/project-landmarks.py -- placement.json readback.json --require-placement`; named positions must transfer within 0.00001 world units and 0.01 pixels of the plan, and the specified edges must exist. These numerical tolerances cover serialization and projection arithmetic. Uncertain anatomy, visibility, whole curves and shading still need their own comparisons.

### Independent source checks

Keep the coordinator's original-view observations in their own JSON file. During stage 2 the same checker runs on the coarse modeling draft and the reopened worker scene. Example entries for a faceted part follow. Coordinates, tolerance and angle margin are illustrative. Register each original tile at the declared canvas size and keep checks out of the worker's fitting inputs.

```json
{"canvas":[256,256],"images":{"F":{"path":"front.png","sha256":"<digest>"},"P":{"path":"side.png","sha256":"<digest>"}},
 "tests":[
  {"id":"ridge position","kind":"landmark","object":"Part","view":"P","group":"control:peak","pixel":[128,48],"tolerance_px":3,"evidence":"Exposed peak in the independent side view"},
  {"id":"fold dominates flat panel","kind":"turn_order","object":"Part","view":"F","across":[[110,100],[145,100]],"quiet":[[68,100],[90,100]],"margin_deg":10,"evidence":"Visible section supports a fold; adjacent area remains one plane"}
 ]}
```

The landmark check measures named projected geometry. For an independent interior sample inside a straight traced segment use `"kind":"edge_sample","edge":["control:a","control:b"]` in place of the landmark kind and group. This compares the source pixel with the projected segment of a real edge declared in the placement lock. Verify correspondence and any occlusion on the actual image. The turn check ray-casts the first surface under each pixel and compares world-space geometric normals across a defining turn and across an adjacent quiet region. Use it on opaque flat facets with matching viewport/render geometry and visibility; a missed ray or wrong owner fails. A relative angular margin is a construction hypothesis defended by section evidence; 2D brightness alone cannot establish it. For smooth forms, layered materials, visibility boundaries or incompatible views, use an appropriate section, clearance, silhouette or rendered check instead. A passing subset never exempts the remaining defining cues from visual review.

On the first saved coarse modeling draft run the usual placement command with `--source-tests observations.json` and retain the resulting `proof.json`. On the worker's saved scene use the same placement manifest and observations, adding `--analysis-proof proof.json`. This verifies the plan and source-test hashes and requires the matching numerical preflight. A successful command routes to visual review. The coordinator releases only work whose prerequisite passed on that version.

## The sparse head decision

Use the existing anatomy and character-detail notes as construction evidence.
Compare the bare shell with the visible forehead slope, temporal narrowing,
occipital depth, orbital ledge, projecting cheek, jaw hinge, chin shelf and
throat junction. Use the front for relative widths at different heights, the
profile for depth, projection and the angle under the chin, and three-quarter
for the turn from the front mask to the side. Under hair, bound plausible
skull depth and show uncertainty. A hair silhouette cannot certify the skull.

Name each independent control by the silhouette corner, change of section,
attachment or shared plane boundary it explains. Start a form from its large
adjacent planar regions. Merge a corner or edge if removing it leaves the
registered gray silhouette, sections and identifying plane break intact.
Add support only where the simpler form demonstrably fails. Record the change
in authored controls and regions separately from export triangles. Use a flat
normal over a supported plane and split across its defining bend. Use local
interpolation on a continuous surface such as an eyeball when the drawing
supports it. Compare clay before and after assembly for lost hard edges.

## Local facial detail

Keep the approved forehead, cheeks and jaw readable as broad planes. Inspect the gray face at character viewing size and in a close-up. On each delicate feature, first move the existing vertices. If a defining turn still disappears, spend the smallest local addition that makes it legible:

- On the nose, describe the bridge-to-tip turn and the wing around the nostril.
- On the lips, carry the closure into the corners and separate the upper edge from the lower lip pad.
- At the eye, seat the lids around the globe and retain the inner and outer corners.
- At the ear, turn the helix around the concha and seat the tragus at its entrance.

Tie each addition to the reference view that shows it. Preserve the boundary of that region and its neighboring broad planes. Compare the gray before/after at the same angle, framing and light, including side light. Record the polygon change by region. When the entire head has a fixed total, reassign faces from a verified redundant interior if the fit and shading survive; when only the surrounding density is fixed, report the actual local increase.

## Facial plane checkpoint

When the reference defines a faceted cheek and jaw, submit the bare gray primary
head before the lips and eyelids exist. The orbital seat and the mouth support
belong to this first stage. In each reliable drawing mark the malar crest,
the broad cheek from the outer eye toward the mouth, and the mandibular change
of direction between the chin and the ear. Distinguish visible edges from
inferred depth. A blended plane may be correct where the source supports it.

For a named visible facet, frame its full extent and show the neighboring surfaces on the untouched source at the same scale. Render its actual shared break separately from supporting diagonals. Freeze the same ordered edge ID in both adjoining patches and compare its transfer on a held-out drawing. Keep tonal-only traces distinct. A projected area count alone cannot accept a crease. In a formal graph, attach a hashed `feature_guides` receipt with the `shared_edges` entries naming the line and its two adjacent planes.

Freeze the editable scene, one clay override, orthographic front and profile, scale, framing, exposure and a side-light rig. Include the three-quarter comparison when available as an advisory reading of the plane transition.
Render with the ordinary key and the two opposing side keys separately.
All five independent panel members see the three forms together on the same
candidate. Assign different emphases (source likeness, plane continuity, area
and normal direction, cross-view alignment, and editability/shading).
Record an image-backed decision on each form, regressions to protect and any
blocking finding. Hold detail dispatch until the panel and coordinator accept
this specific base. On rejection revise the primary geometry and repeat the
panel. Bound hidden anatomy and conflicting source views in the decision.

Build lips and lids on a copy of that accepted scene, with local boundaries
around the muzzle and orbit. Do not carry rows through the cheek or around
the skull just to support a lip. Preserve the accepted large surfaces and their
shading normals beyond the detail footprint. Save and reopen the detailed
scene, then render it with the identical cameras, gray override and each light
used for the base. Compare the same projected patches outside the lips and
lids, including exposed cheek, jaw corner and underjaw; investigate any new
stripe or lost turn. A full geometry-versus-shading diagnostic can use a
flat-normal override on a disposable copy. Keep the pre-detail scene as the
rollback point and render the source / primary / detailed triptych.

When a machine-readable review is requested, the coordinator can run
`python3 maintenance/check-face-gate.py <round>/gate.json` on the accepted record before dispatching dependent modeling. The record binds the actual scene, rig, images, five raw
reviews and coordinator decision. For the detail comparison also bind the
accepted parent gate. Its pass establishes record consistency only. Visual
acceptance remains with the independent reviewers and the coordinator.

## Reusable construction

Keep independent semantic controls separate from derived geometry. Shared curves
have one definition; adjacent surfaces reuse it. Mirroring and interpolation
are calculated. Give each control a role and source evidence or explicit depth
hypothesis. Count explicit scalar coordinates and shape parameters honestly:
renaming every generated vertex as a control does not reduce independent choices.

Use the bundled `modeling/compile-shape.py` for connected four-sided surface
patches when appropriate. It is a deterministic surface compiler, **not** an
anatomy recognizer, source fitting solver, topology repair or likeness judge.
It compiles a JSON description outside Blender into standalone permitted bpy
code for MCP. It has no character-specific coordinates. For eyes, fingers,
garment thickness or a representation that does not fit patches, use a small
reusable component builder with the same named-control/derived-geometry split.
Do not force every part through this compiler or substitute a smooth lattice
for deliberate angular planes.

Compiler schema `shape-patches-v1`:
- `object`: unique revision name, `mirror_x`: optional neutral symmetry.
- `controls`: name → `{xyz:[x,y,z], role:"...", evidence:"..."}` or a derived
  `{mix:{parent:weight,...}, offset:[x,y,z], role:"...", evidence:"..."}`.
  Mix weights sum to one. Axes/scale come from the shared interface contract.
- `curves`: name → ordered list of control names. They are piecewise linear,
  with their corners retained in sampling. Prefix a reference with `-` to reverse.
- `patches`: list of `{id,bottom,top,left,right,surface,diagonal,...}`. Bottom
  and top both run u=0→1; left and right both run v=0→1. Endpoints must agree.
  `surface` is `plane` (checked) or `turn`; `diagonal` is explicitly `ac` or `bd`.
  Optional `interior_offset:[x,y,z]` bows only the interior, zero at boundaries.
  Optional `flip:true` reverses winding. Inspect triangles and resulting normals.
- For a new faceted blockout set `sampling: "source_corners"`. With no explicit
  resolution the compiler starts with one interval and retains the authored
  corners. Subdivision for sharing a boundary propagates only along the
  connected patch direction. Previously saved specs keep their original sampling.
- `resolution`: 1..16 subdivisions plus required curve corner samples; increase
  only after the sparse surface is sound. `color` is an optional RGBA diagnostic.

Example invocation (paths are worker-owned):
```
python3 modeling/compile-shape.py shape.json --output build.py --manifest build.json
```
Send the generated code through the normal Blender MCP execute tool. Add the
worker's explicit scene selection before it. A duplicate candidate object name
is rejected instead of silently replacing work. Do not disable MCP safeguards
or expect helper functions to persist between Python calls.

The compiler creates actual mesh vertex groups for sampled curves, patches and
control points that coincide with vertices. A control or separate wire is not
a visible-surface fit certificate. Review projected real boundaries and adjacent
volumes, including internal features. The compiler merges coincident boundary
vertices; valid shared-boundary input remains the author's responsibility.

## Change and verification

Change a named control, shared curve or local surface parameter; rebuild with a
new revision name from absolute data. Preserve prior candidates. Rebuilding the
same data must reproduce geometry; a failed Python call may leave partial state,
so inspect it and avoid replaying accumulated relative transforms.

At the first spatial review show source + control graph + actual gray surface
in the same cameras, with front/profile/Q and sections where relevant. If sources
are provisional, label registration and residual ambiguity. Verify no unintended
folds, shelves, holes or disconnected attachments before adding secondary forms.
Patch tessellation, material variation and facet noise do not establish style.

At subsequent reviews retain the construction description, generic builder hash,
actual .blend, control count, dependent vertex count, fixed renders, parameter
diff and remaining misses. Compare a parameter change in all governing views.
These artifacts demonstrate the algorithm was used; artistic acceptance still
requires the source/model review. Keep technical and artistic conclusions separate.

## Verify the representation, not only its vocabulary

A label such as “cheek” or a generic citation to “F/P/Q” does not constrain
its placement. For the few controls that determine identity, carry the actual
source line/landmark, scale and width/height/depth bounds into the construction
description. Keep inferred depth explicitly uncertain. Verify feature extent
as well as attachment: a collision-free eye opening can still be half the
source height. If the form remains wrong, revisit these constraints or the
surface layout before adding samples or changing normals.

Replay the selected declarative construction in a new isolated scene from
specification and builders only. Compare evaluated geometry, component counts
and material assignments with the selected candidate. A list of scripts or a
hash alone is not a tested recipe. State whether repeatability was checked in
the same Blender session/version; it does not prove cross-version determinism.
