# Form preflight and regression gates

Use this before revising an inherited anatomical component and before
promoting its replacement. A previous selection is not proof that its
neutral anatomy or surfaces passed. Keep that file as the control.

Before numerical checks, verify that every claimed visible subpart contains
nonzero-area evaluated faces with the intended winding and semantic coverage.
A missing/empty cap or an empty sample set cannot pass a clearance, symmetry or
intersection test. Recheck face-selection predicates after parent/topology edits;
a part name or a successful earlier probe does not prove current geometry exists.

Before export, run Blender's native mesh validation on independent disposable
copies of the actual evaluated deliverable meshes and compare the result. Any
repair, removed face or lost data is a failure to diagnose, not automatic cleanup
of the accepted asset. Coincident faces may have opposite winding or different
materials: establish whether they are an internal contact or a required return
before deleting or separating them. Fix the owner component, retain the rejected
control, rerun visual/technical checks and deliver the same corrected surfaces
in the editable scene and export. Never let exporter sanitization silently define
the final shape.

1. Establish the component's neutral local frame and intended symmetry.
   Separate pose, gaze, hair, costume and documented asymmetry. For a
   symmetric face keep one editable half or paired semantic parameters;
   fit both sides together. A change along one camera ray can alter both
   width and depth and must not silently bypass that construction.
2. Run [the form probe](../diagnostics/probe-forms.py) on the saved scene.
   Supply the reflection plane and only the anatomical objects/regions
   expected to be symmetric. For a posed component transform its neutral
   plane into world space; the world X plane can report the pose as a defect.
   Include both objects of a paired assembly.
   Use evaluated surfaces rather than matching vertex IDs after retopology.
   Report both directions and the largest local residual with its location.
   A sampled distance is a diagnostic, not a proof of continuous symmetry
   or likeness. Mirrored vertices can still produce different surfaces when
   paired warped quads choose different diagonals. Where this occurs,
   triangulate the master half before mirroring or explicitly mirror its
   triangles, then rerun the evaluated-surface check. Choose and record
   construction tolerances before selection.
3. Name the surfaces intended to be planar in mesh vertex groups. The
   probe checks full-weight vertices, actual evaluated triangles and
   internal polygon bends. Use this only for genuine planar patches.
   Curved orbital support is a different form. For a continuous curved
   region compare newly introduced folds with the accepted parent and
   inspect their actual visibility. An undeclared diagonal inside a warped
   quad is not an intentional stylistic edge. A closed mesh can still fail
   this check. For a concave replacement patch, triangulate inside its complete
   ordered boundary; a blind fan can cross the recess and neighboring anatomy
   while the polygon cage remains closed. Check the actual triangles, winding
   and intersections after the split. Reuse this check for facial returns,
   hair locks and other inset or notched boundaries. Plane supports must span an area, not lie along one ridge. Perturb the
   independent supports within their construction uncertainty when a plane
   depends on nearly collinear points; compare the resulting normal range
   before generating the patch. After projection, recheck adjacent
   surfaces and self-intersections: a planar patch may cross its neighbor.
4. Render the bare component with a single symmetric light in its neutral
   frontal/local-axis camera. Disable old fill/rim lights and pigment for
   this diagnostic. Inspect effective object material slots and shader
   switches; changing mesh data materials alone may leave object overrides
   or a face accent texture active. This separates geometric asymmetry from illumination,
   hair and markings. Then use the required three-angle gray review to
   check broad planes, corners, shelves, dents and attachments. A sharp
   transition needs a small radius; its dihedral angle is an independent
   choice. Do not deepen a groove just to make a line darker.
5. Compare the complete face/component with the source before reading the
   scores. Check the major masses and connected transitions at use scale.
   Symmetrizing a malformed half can duplicate the defect. If both halves
   are wrong, rebuild the large form from the reference handoff. Define the
   semantic boundary of a replacement plane first; flattening an arbitrary
   subset of inherited ring vertices can create a visible patch or new seam. Keep a
   rejected candidate as a negative control for the new check.

Record the input scene hash, reference/registration version, probe manifest
and output, exact rendered scene, visual decision and open requirements
in the component's acceptance record. Missing evidence leaves the relevant
gate open. Promote only the same saved candidate that passes construction,
style and fit together; a contour gain cannot override a failed form gate.
Carry the parent’s accepted form/contour manifest into each component task.
Keep each guard's evidence status: an observed source boundary and a provisional
planar construction are different constraints. If new source evidence or user
correction disproves the construction, explicitly retire that guard and replace
it with the revised volume/section checks while preserving the source evidence.
Do not freeze a wrong flat surface merely because its planarity passed earlier.
Derive affected checks from all semantic memberships of the changed vertices,
not only the worker’s component name: an orbital support can also belong to
a broad cheek plane. Recheck those inherited surfaces on the saved candidate;
holding a few named anchors does not preserve the plane between them.
Rerun the affected gates after integration, including adjacent attachments.
An accepted local repair does not close remaining whole-asset requirements.

For geometry transfers preserve each effective material slot's binding
(`OBJECT`/`DATA`) and material, polygon material indices, sharp-edge and
face-smoothing flags, plus visibility and UVs that the render uses. Retain
the same normal-fan boundaries before setting transferred corner vectors;
otherwise averaging can alter their decoded directions on an extracted patch. Rebuilding material slots can reset polygon indices;
restore and verify both, not just the slot names.
When extracting an evaluated subregion, verify its face coverage against
the source region. Mirror can blend paired group weights on the centerline;
a full-weight filter alone can omit real central surfaces. Keep source-face
and evaluated-face correspondence, and explicitly reconstruct affected
semantic memberships rather than weakening all landmark checks.
After a topology change, transfer semantic regions through retained IDs or
explicit mappings, not stale vertex-index ranges. Preserve the complete
ordered vertex-group schema, including empty mirrored counterparts; copying
only groups with weights can assign both evaluated sides to one name.
Refresh the mesh/object evaluation and verify active point groups on both
sides, then reopen the saved result. Retired points may remain explicitly
empty in the schema; declare them separately rather than silently skipping
any missing landmark. Restore the same color
render contract on control and candidate: exposure, view transform, world,
lights and actual materials. A gray study's exposure is not necessarily the
color preview's exposure. Check the reopened integrated file rather than
assuming that a successful data-block copy preserved appearance.

## Reopen a selected construction when the visual evidence disagrees

Distinguish a verified source edge from an interface chosen in a previous
modeling attempt. Compare old and new projections against the same source
band before calling a contour change a regression. Freezing an interface
protects parallel work; it does not make its position or interpretation correct. Record which protected
parameters are source-backed and which remain provisional depth, radius,
transition width or occlusion hypotheses.

If several clean local controls are indistinguishable on the complete
component, retain the simpler control and revisit the governing analysis
before expanding that parameter search. For an eye, compare the physical
aperture, iris exposure and upper-lid accent separately; preserving an old
aperture can preserve the original mistake. For a mouth, compare its whole
support volume relative to the nose and chin before adding local lip relief.
Do not darken a material merely to hide a wrongly exposed surface.

Propose a bounded replacement contract from the observed lines and their
uncertainty, notify adjacent component owners, and test that revision on a
copy. Keep reliable projections protected while reopening disputed depth
or inferred interfaces. Recompute shared surfaces and repeat fit checks;
never silently invalidate another worker's boundary. An unsuccessful
local branch changes the next experiment, not the overall completion gate.

## Separate construction edges from shading edges

Support tessellation must not automatically introduce new artistic creases.
Protect intentional broad planes and their verified corner-normal field.
On disputed inherited patches, inspect geometry and decoded corner normals
separately: a planarity pass does not certify continuous shading. For an
unwanted transition crease, compare a normals-only control on unchanged
geometry against the baseline in gray under the three required lights.
Limit any averaging to named transition regions and their declared shared
interfaces; inspect the evaluated result after Mirror as well as the raw
mesh. Keep physical silhouette, section and planarity gates independent:
cleaner shading cannot certify a corrected volume.

After rebuilding a physical region, compare its default/new construction
normals against any previously selected correction. A workaround for the
old topology may create a new crease; do not automatically reapply it.

Transfer authored normal regions explicitly. A numeric difference can include
encoding drift on unrelated faces; leave those vectors from the receiving
component intact, especially when it has newer geometry.

Recompute normal vectors after geometry or smoothing-boundary changes.
Packed custom-normal values depend on their local encoding frame; copying
old packed values can change the decoded directions. Verify the vectors,
protected regions and adjoining interfaces on the reopened result.

For a paired neutral component, test evaluated shading symmetry separately
from reflected surface distance. Mirror or copied custom normals can shade
otherwise identical surfaces differently. `diagnostics/probe-shading-symmetry.py`
compares reflected corner vectors only when the actual triangle geometry
corresponds; unmatched tessellation yields `not_comparable`, never an
implicit pass. Reopen the file, check both sides and inspect the symmetric
gray render. Preserve intentional expression/pose asymmetry separately.

Gray and color reviews must retain usable tonal range. Check channel
clipping within the component, excluding the background; warm skin can lose
red-channel variation before it looks white. If the diagnostic clips useful
variation, correct its documented light/exposure setup and rerender both
control and candidate under that same setup before deciding. Keep appearance
corrections separate from shape gains. Keep earlier lights disabled for the
neutral check; do not infer symmetry from unilateral illumination or
asymmetrical hair shadows.

## Detect and repair stepped transitions

When a broad surface shows a staircase, locate the visible run in the saved
render before editing. Separate raster aliasing, pigment/shadow edges, a
physical terrace or fold, and a discontinuous corner-normal field. Check
both endpoints of adjacent evaluated triangle edges and actual sections
through the run. Include internal diagonals of warped polygons. A gray
render can still hide a physical fold after its normals are averaged.

Use [probe-transition-edges.py](../diagnostics/probe-transition-edges.py) to locate
normal jumps and physical turns within declared semantic regions. Bind the
polygon mapping to the exact scene hash; refresh it after any topology change.
The report includes cross-region and unmapped boundaries, evaluated modifier
output, candidate chains and camera projections. These projections are not
visibility evidence: inspect the first visible owner at the reported location.
Record construction-specific diagnostic limits before comparing candidates.
A zero internal-jump count cannot accept the boundaries or physical volume.
Do not subdivide a failed surface into one-triangle regions to silence it.

For a shading defect, compute one consistent normal per vertex within each
connected intended normal fan. Split fans only at supported form boundaries.
Do not select a different averaging neighborhood independently for each
triangle, or switch flat/smooth by a triangle's facing threshold: this can
create visible stepped seams on unchanged geometry. Preserve sharp silhouette,
underside and source-supported plane breaks; do not globally round the model.
Recompute on changed topology and inspect decoded normals after saving.

Compare a normals-only control with a physical correction when the cause is
mixed. For genuine terraces, rebuild the connected support from coherent
sections or broad planes; do not merely move the fold to its next row.
Keep the simpler candidate only when the observed defect disappears and
neighboring silhouette, anatomy and fit survive the fixed gray/color views,
three light angles and orbit. Apply the same review to cloth, hair locks,
accessories and hands, not just the face.

## Cover the visible region, not just selected planes

Composite transparent review renders over a contrasting light background
as well as inspecting gray shape. A black preview can conceal a real background
hole as a dark material or shadow. Check alpha and first-visible ownership at
suspect gaps, including between hair locks, behind ears and at garment joins.
Distinguish observed negative spaces from missing supporting surfaces; retain
intentional openings instead of automatically filling every transparent region.

A passing set of named planes does not certify the surfaces between them.
For a disputed identity-defining region, inspect actual first-visible model
faces inside the source feature window. Map every visible patch to a source
plane, a supported boundary, or an explicitly inferred transition. Inspect
unnamed triangles and broad transition strips first: they may introduce
extra pockets or strong normal changes while all checked planes pass.

For each identity-defining source cue, keep three linked records: its evidence
type and ordered turns with source-derived uncertainty; the two neighboring
surface roles and actual mesh edge-chain or transition zone; and that chain's
first-visible projection in the applicable camera. A nearby named point does
not implement a turn unless it belongs to the boundary that produces it.
Check intermediate turns and segment directions as well as endpoints. After
retopology, rebuild this correspondence rather than inheriting old point names.
A tonal cue alone does not require a hard edge: record the geometric hypothesis
separately, or assign a material/transition explanation when supported.

Review the organization of the planes separately from their flatness. Two
coplanar named regions count as one physical plane. Inspect the actual angles,
widths and facing directions of adjoining large surfaces; a clean plane may
still create the wrong wedge or shelf. Do not choose new tolerances to make
the current construction pass, or derive a required 3D angle from a 2D tone
boundary without a supported volume hypothesis.

For each transition, state its parent surfaces, intended width and function.
Review its physical normals and section together with its neighbors under
the three lights. A broad strip cannot be exempted as a technical join.
Rebuild a noisy strip as one coherent volume or a few justified planes,
solving their shared intersections while preserving accepted interfaces.
Do not create a new micro-region for every triangle merely to obtain a
planarity PASS; one triangle is always planar and says nothing about the
style or complexity of the whole feature. Keep source-backed artistic
breaks distinct from tessellation and compare the complete face again.
