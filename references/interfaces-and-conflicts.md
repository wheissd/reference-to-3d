# Interfaces and conflicting reference views

## Interface handoff

Build this alongside the component inventory in Stage 1. Give each
shared boundary one ID and one decision owner. Each adjoining worker
gets the same version of the handoff. Mark both sides on matching crops
where supported. Draw hidden attachment as construction, with its
uncertainty and expected range. Keep the landmarks in source pixels and
the fit sections in a shared 3D frame.

A useful handoff specifies:

- Two component IDs, source views and local owner.
- Interface type. A continuous skin joint, a garment opening and an
  intentional hair overlap have different requirements. Identify the
  part that covers the other and the boundary meant to remain visible.
- A 3D center or ordered boundary, section plane and local axes.
  Mark top/bottom or inner/outer landmarks and the loop direction when
  counterpart edges must align. Use section widths and depth where an
  exact curve is unsupported. A screen point alone is a sightline.
- Expected contact, clearance or overlap with units and tolerances.
  For a continuous visible surface, include the tangent or plane
  direction on both sides and distinguish intended hard turns from
  transitions that should read continuously. Matching endpoints alone
  allows a step or a crease between them.
- For anatomical joins, a transition region and neighboring sections on both
  sides, with anatomical correspondence, width/depth progression, centerline
  and local roll. Use the [transition review](whole-body-fit.md#review-anatomical-transition-regions);
  matching the boundary or its normals alone cannot certify natural fit.
- Views and sections for the acceptance check, including visibility,
  intended thickness, and adjacent shapes to protect. Record what is
  observed, inferred or still disputed.

Also list nearby components that can occlude or intersect one another
without sharing a physical joint. Record those pairs explicitly: hair can
pass the head-surface check while covering a separate ear bowl; a sleeve
can fit the arm while hiding the hand. Include both members of anatomical
pairs and all relevant layers, not only the main parent mesh. Define the
observed visible regions and permissible occlusions per view; an inferred
hidden contour is not a requirement to expose the entire part.

Import only the explicit owned-object manifest from each worker. Prefer frozen
handoff scenes containing owned components alone; a full review scene also
contains stale placeholders owned by other workers. Matching names or suffixes
across that scene is not permission to copy them. Before fitting, verify the
active parent geometry, transforms, modifiers and effective materials against
the selected owner/version. Reject ambiguous or duplicate ownership. Recheck
after every replacement; an incorrect parent import invalidates its fit evidence,
not the previously accepted parent design. Keep this check in final assembly too.

Version the handoff before independent edits. Put the interface ID and
version, component names, shared coordinates and acceptance views on both
tickets. Give each worker the same unmodified geometry and camera frame.
When a section moves, update both sides together in a separate fit
candidate and record which surrounding dimensions must stay fixed.
Preserve independent masters during fitting. A common section or
replaceable seating ring can align components without welding. When several
linked limb segments miss in the same direction, compare a coordinated pose
change of the attached components against local reshaping. Keep the parent
seam, move both sides of the affected stations together, and check all
registered views and a diagnostic turn before promoting the new handoff.

On inherited analysis, overlay each critical attachment on the source
at native resolution before using it. If a mark lands on background,
hair or a neighboring part, correct the source trace and keep the old
mark for comparison. When a part fits after alignment at one attachment
but misses in the full camera, report both errors. Change a whole-asset
station only with matching evidence and approval from the interface
owner. A local crop translation is a diagnostic.

For cuffs, label the visible leading edge, return and inferred opening
separately. The midpoint of the drawn edge may project differently from
the center of the 3D section. If paired views imply incompatible
stations, report the residual at native scale and fit within the
supported range. Try shaping the outer turn with the opening and
mounting rings held. Recheck exposure and actual sleeve–cuff–skin
sections after combining a wrist candidate with a garment candidate.

## Component registration before deformation

Run the [registration gate](reference-registration.md) and carry its version,
status and complete transformed guides into the component handoff. Separate
old geometry under old/new alignment from the subsequent geometry change.

A generated turnaround can change head yaw or pitch independently of the
body. Do not inherit a body camera as an exact facial constraint without
checking the component. For approximately orthographic neutral faces,
compare several homologous left/right widths such as mouth corners and
inner/outer canthi. Their foreshortening can bound yaw without solving
individual point depths. Keep scale, pose and landmark uncertainty
explicit. View-dependent silhouette extrema and tone boundaries are not
automatically homologous landmarks. If nose, lips and chin share a
vertical drift in an auxiliary view, test a bounded head-pose or
registration hypothesis before lengthening individual features.

Compare unchanged and revised geometry under each candidate registration.
Keep the previous registration as a labeled control. Reopen the analysis
and explain which independent source evidence supports a change; do not
select a camera only because it flatters the current mesh. Keep one saved
geometry across cameras. Component-only registration does not establish
the assembled body's pose or camera; check that interface separately.
Check the hypothesis feature by feature: an angle supported by mouth
corners can still conflict with a cheek's interpreted tonal boundary.
For a disputed alignment between verified homologous points use [the correspondence probe](../diagnostics/probe-correspondence.py)
to inspect a candidate 3D witness before deformation. A failed least-squares
fit flags unresolved alignment; it does not prove the tolerance regions
have no common point. Supply native-pixel
uncertainty and preserve the semantic status of provisional correspondences.
A compatible least-squares result does not prove that the marks denote the
same feature. A conflicting auxiliary contour can bound depth without
forcing a new asymmetry, chin extension or nasal wedge into the neutral master.

## Resolve inconsistent views

Start with the registered front and profile. Where both permit several shapes, a detailed three-quarter original can distinguish the turn of a cheek or lock. Record that interpretation with its uncertainty. A generated turnaround, a shadow and
an inferred hidden edge require different confidence from a readable
original contour. Preserve these roles in the handoff.

1. Test whether the marks describe the same feature. Inspect both native
   crops. Check occlusion, near/far side, pose, expression, camera
   projection, reflection, scale, registration and exaggeration.
   Confirm left/right using an asymmetric mark shared with front or
   rear. Use that physical side for an asymmetric contour. Use a
   reflected opposite-side view only for explicitly symmetric checks.
   Distinguish that diagnostic from correcting a suspected mirrored drawing:
   compare the original and reflected working view against both real side
   cameras, using asymmetric design cues. Keep the source bytes and coordinates
   unchanged; record the working reflection and its pixel transform. Decide
   orientation per component when a generated sheet mixes incompatible sides.
   A head may support a reflected short-hair-side hypothesis while clothing
   contradicts a whole-image mirror correction. Use unresolved profile depth
   as a bounded check, not a reason to deform neutral paired anatomy.
   If recalibration is needed, test an offset or camera hypothesis
   from an independent anchor. Check whether neighboring landmarks
   shift together and whether protected anchors still align. Keep
   the registered comparison and the diagnostic alignment separately.
   For a stationary landmark that denotes the same point, project the
   location implied by two registered views into the third. Respect
   any locked anatomical axis. Treat viewpoint-dependent extrema and
   first-hit centers separately. If their projection conflicts, compare
   support across the visible region and the containing silhouette.
   A point on an exposed thumb or case in one view can be hidden by
   another surface in the next view. A compatible sightline gives a
   possible depth range, and a fitted form still needs plausible volume,
   clearance and visible ownership. If several anchors move together,
   test a bounded component pose with fixed cameras before changing
   the neutral shape. Keep that pose trial separate from the master.
   Do not reshape the asset to absorb a confirmed placement discrepancy
   in one plate.
2. Protect the accepted large silhouette, neutral anatomy and
   intentional stylization. Derive depth or hidden form from the other
   credible views, cross-sections and plausible anatomy. Prefer one
   coherent form with a clear dominant design over an average of
   incompatible bends. Preserve intentional asymmetry supported by
   the reference; avoid inventing it from pose or perspective.
   Before trying to move an overlapping part, test a section through
   the parent and child. If the parent already protrudes past the
   proposed covering silhouette, choose which evidence to revisit.
   A covering part cannot remove visible parent geometry. Try the
   child within the feasible envelope first. Keep a revision to the
   parent as a separate candidate and recheck every neighbor affected
   by that change, including parts already judged in isolation.
3. Compare alternatives in the same fixed cameras and add a diagnostic
   view if necessary. Record the remaining residual, the governing
   evidence, and why any weaker line became a soft check or remained
   open. When a disputed auxiliary landmark still bounds width or depth,
   record a supported interval before fitting and compare plausible
   forms inside it. Keep compatible evidence active. Check a held-out
   angle between the fitted views when the
   interface can disappear or leak around a turn. Keep that camera
   diagnostic and separate from reference registration. A reclassified
   guide needs a verified rationale. For an unresolved hard constraint,
   keep the item open unless the user accepts a documented exception.

When only one view supports a region, record two results. Judge its
visible lines against the source projection. Judge reconstructed depth
and the hidden fit provisionally using sections, neighboring anatomy or
construction, and diagnostic side and three-quarter views. Mark the
unverified dimensions and alternatives that could change the design.
A projection pass cannot verify those dimensions.

## Garment attachments and shoes

First establish the independent [garment design requirements](garment-likeness.md).
This section validates attachment; correct attachment alone does not accept
cut, collar/sleeve/closure design, footwear/plate shape or material appearance.

For a pocket or belt case, trace the body and flap separately. Mark
the four visible or reconstructed corners, local up/out axes,
width, height and mounting edge relative to a parent seam or belt.
Fit placement and dimensions before shaping the visible front.
Seat the hidden back against the parent and verify intended clearance
or overlap in sections. When one view shows only a slice of the item,
record the covering surface and its visible limit. Compare first-hit
ownership on the fitted parent in that view as well as the open views.
For a thin rigid appendage, check contact at the intended mount and
clearance along its full thickness against every nearby parent. A visible
centerline can still pass through cloth. When a mount and two projections
conflict, compare rigid poses or a separately designed mounting part
with the same camera and contact checks. If the paired marks would put the visible
face inside the parent, record the incompatible sightlines and check
the remaining frontal residual after choosing a feasible shape. Check
the readable flap/body/parent separation at asset scale as well as
their masks. Compare a local lip or stand-off change and a material-only
control under identical lighting if the seam still disappears.
If a traced edge follows a shadow or a low-resolution color boundary,
repeat the local measurement within its declared native-pixel uncertainty.
Keep the nominal result and report a ranking that reverses when the
trace moves inside that range. If a disputed result depends on that edge,
use an independent source-only trace and rerun the same comparison.
For soft fabric, keep the visible face and hinge legible while testing
a separate return that follows the parent. Track attachment coverage
and accidental contact separately. A change to a hidden return may
increase intended overlap while leaving the visible closure intact.

For footwear, record each toe, heel, foot axis, sole and upper.
Start from a paired neutral construction when footwear is symmetric.
Measure the actual lengths and widths in each shoe's local frame and
adjust stance independently. Check whether a length mismatch is still
needed after fitting width, yaw, heel and toe separately. Lock ground
contact and the cuff interface while trying these changes.
Check which foot should remain visible at each turn and inspect a
section through and immediately below the cuff for hidden crossings.

## Resolve attachment conflicts without losing the parent

Give every interface constraint an evidence role. A verified visible cheek
boundary outranks a guessed hidden globe radius or depth. If a globe does
not fit behind the lid, test the provisional radius/depth and local socket
support before moving an already supported cheek plane. Apply the same
order to a hand in a sleeve or anatomy under clothing. Record which
constraint was relaxed and recheck the attachment and parent together.
A local fit operation must not silently translate an entire unrelated plane.

Seat attachments against the evaluated parent surface in the same world
frame used by rendering. An unmodified half mesh is not the assembled
Mirror surface. Test the intended anatomical side and record the parent
version; refit when that surface changes. A visible front rim is not always
a mesh boundary: a lid can have a return wall behind its visible corner.
Declare the front contour, support stations and back return separately.
Attachments must follow the current semantic edge path; fail on a missing
or ambiguous path instead of reusing the previous vertex count or indices.

For a thin layer on a curved parent, vertex clearance alone is insufficient:
a triangle chord can pass inside the parent between its vertices. Sample
triangle interiors and verify the first visible owner in the review views.
If an iris is interrupted by sclera, fix its actual tessellation/seat before
changing roughness or adding highlights. Keep the failing cap as a negative
control, and distinguish occlusion by a lid from a surface leak. Use scale
and thickness appropriate to the parent; no universal offset fits all parts.

## Evaluate the actual fit

Review the gray parts in isolation and together. Use close-ups, a
section through the attachment where useful, and a view where a hidden
part can be inspected. Reserve intermediate stations or angles before
fitting a critical seam. Label any check used to tune geometry as a
regression check. Report it separately from the unused stations and
keep failed areas open even when the fitted checks pass.

On a continuous joint verify section alignment,
surface direction and the visible transition. On an overlap verify
thickness, exposure, edge order and clearance at the intended scale.
If deformation is in scope, test the assembled interface through the
required motion before accepting the final construction. A neutral
fit and a rigid pose probe do not establish deformable topology.
A whole-asset thumbnail can conceal a local hole, a sharp crease or
an anatomical surface hidden by the wrong part.

Technical checks can reject malformed geometry but do not accept its
shape. A BVH overlap can coexist with a visible gap; a nearest outline
can come from a neighboring part. Check ownership of the first visible
surface and the intended segment in both directions where comparable.
Run a separate self-intersection check on each edited mesh as well as
checks between parts. A visible cuff can improve with the same touching
neighbors even if its own triangles cross. Inspect the physical support
of thin visible inserts, such as a layered iris or lip. If an insert
needs seating, hold its visible face and test the concealed thickness.
For a disputed fix compare before, after and a plausible negative
control using the same views, then retain the result that passes both
visual and technical gates. After combining donors, rerun the local
checks that depend on adjacent geometry. If two workers edited one
parent mesh, merge nonoverlapping regions only against the same
baseline coordinates and verify the protected boundaries. Keep working
on failed components before declaring the assembly accepted.

For reproducible checks at specific pixels in fixed orthographic cameras,
use [probe-visible.py](../diagnostics/probe-visible.py). For a joined mesh, object
identity alone cannot distinguish the intended local surface from a rear wall visible through a gap.
Use its optional `expected_surface_groups` to require all vertices of the actual
evaluated hit polygon to belong to an allowed region. Inspect the reported face
and nearby rays, including adjacent camera angles; a single passing sample does
not certify a closed join. The report also includes background misses and
unexpected owners. Make viewport visibility match
the intended render, then inspect the rendered close-up. Record missing
or occluded samples before using depth or normal statistics.
For a disputed landmark, put the other camera names in the probe's
optional `reproject_to` list. The report traces the same surface point
and identifies what covers it in each camera. Repeat with a witness
from each disputed view. This distinguishes a point that is still
visible but misplaced from a point hidden by the palm, hair or garment.
Positive depth can reveal self-occlusion even when the first hit has
the same object name.

When a facial plane or other authored edge reads in a component and vanishes
on assembly, inspect one identical camera and material before and after fitting.
Match unchanged polygons by world coordinates. Compare their per-corner shading
normals and sharp-edge flags outside the contact zone. Limit perimeter normal
blending to the joint and preserve intentional normal splits on adjacent forms.
Retest one worn pose as well as the rest pose. A strong change outside the
contact in identical geometry identifies an assembly regression.

If an exposed joint remains kinked across structural attempts, reconsider its
location and its ownership. One modeler can own the continuous transition on
both sides, or the neighboring owners can replace the old interface together.
A historical loop count is a regression control only when the loop works.
Inspect the profile, the underside, a turned pose and the covering garment.

When stitching two open surfaces, establish the outside of each from an
anatomical landmark or an unambiguous outward ray. An automatic recalculate on
an open shell may choose the opposite winding. Measure incident normals on
both sides before averaging them. Pairs approaching opposite directions can
cancel and create a dark sawtooth even when every vertex coincides. Resolve
winding and the actual section before blending; repeat at the turned pose.

After adding a strap, piping, stitch or other detached detail, check its world
bounds against its supporting part. A detail authored in its parent's local
coordinates can land on the ground after assembly even when the owner's width
and every sampled silhouette still pass. Verify an isolated view and the whole
figure, then repeat on the actual exported node transforms.
