# Whole-body proportions, placement and fitting

Read for full characters and repairs to body, pose, clothing or equipment.
Adapt the anatomical chains to the actual creature; do not impose human ratios
or a universal body type on a deliberate design.

Apply the [regional anatomy gate](anatomy-review.md) to the complete character.
A good seam or source silhouette cannot close anatomy; every region needs
its declared diagnostic views and independent decisions.

## Analyze the hierarchy, not separate floating parts

Distinguish local shape, size relative to its parent, and pose in the complete
figure. A portrait may govern facial features while a body view governs head/body
scale. An accepted head or hand retains its identity; its assembly transform is
still reviewed. Record source authority for each question.

Use one body registration per view with original coordinates, uncertainty and
held-out checks. Record a compact proportion table from the actual references:
head height/width relative to stature and shoulders; ribcage/pelvis width and
depth; shoulder/elbow/wrist and hip/knee/ankle stations; segment lengths and
widths; hand/foot size; garment and gear envelopes. Choose stations explaining
this design. Separate skin, cloth, armor and hair boundaries. An outer sleeve
is not a measured shoulder joint. Hidden joints/depths remain hypotheses.

Review entire contour runs, plane turns and negative spaces (arm/torso, legs,
neck/collar, gear/body), not only bounding boxes and joint endpoints. Measure
both sides and profile depth as well as frontal width. Reserve visible checks
not used in registration. Report source-pixel intervals where edge semantics,
pose or perspective are uncertain. Do not independently resize comparison crops
or move a camera to hide proportion errors.

Build a parent/attachment graph. Each component records its parent, local
center, primary axis, outward normal, a second axis fixing roll, dimensions,
contact/clearance and adjacent dependents. These are anatomical/design frames,
not merely object origins or world-axis rotations. A matrix is useful evidence
only when its axes correspond to the actual visible part and parent.

## Preserve the source build

Use the [source-volume plan](volume-fit.md) for each individual element and
for the assembled character; do not reserve numeric evidence for disputed limbs.

Before construction, record a source-supported build profile in the shared
registration: lengths, widths, depths and where the mass sits. For a humanoid,
cover cranial/face width at corresponding heights, jaw width, neck top/base,
shoulder span/slope and deltoid volume, chest/waist/pelvis, upper arms, forearms,
wrists/palms, thighs/calves/ankles and feet. Adapt the stations to the design.
Separate skull from hair, shoulder structure from sleeve edges, and anatomy
from garment/armor bulk. An ear-to-ear span or the widest sleeve silhouette
cannot accept head width, neck thickness, shoulder fullness or the arms.

Use a compact source interval / baseline / candidate table with view, station
and boundary meaning. Give hidden depths uncertainty; establish intervals
before fitting and do not widen them to excuse the candidate. Compare contour
runs between stations as well as widths at them. A correct height can coexist
with a consistently narrow build. Check local width-to-length ratios and mass
distribution, not just head-to-stature or total bounding box.

The reference, not the previous generated mesh or a generic attractive body,
defines the intended build. A stocky, broad or heavy design must retain those
qualities. Reject systematic thinning of head, neck, shoulders or limbs even
if one outer contour or an average score improves. Do not compensate a narrow
head by merely making it taller, or a thin shoulder/arm with bulky clothes.
Choose coherent regional width/depth changes and propagate their interfaces.

Local acceptance protects identity and good details; it does not freeze a
source-mismatched aspect ratio or attachment. If matching build requires
changing an accepted region, reopen that scoped shape requirement, preserve
unaffected features, and review the new whole head/limb and assembly. This is
an internal review, not a request for repeated user permission. Conflicting
portraits require a reasoned source decision; they are not blanket permission
to keep visibly incorrect full-character proportions.

## Review anatomical transition regions

For every modeled anatomical connection, assign one fit owner and a shared
transition region spanning both components. Examples include head–neck,
neck–shoulders/chest, shoulder–upper arm, elbow, forearm–hand, pelvis–thigh,
knee and lower leg–foot. Distinguish continuous skin from an intentional gap,
a garment seam or layered equipment. Review all present connections even when
they belong to one mesh; splitting or welding does not determine naturalness.

Record corresponding anatomical directions on each side: inner/outer,
front/back, thumb/little-finger side where relevant, segment axes and local
roll. Match anatomy labels before vertex indices. Check handedness after
mirroring. Inspect the actual skin, not only object rotations or rig guides.

Compare the shared section and neighboring sections on both sides, extending
to stable parent/child masses. Check section width/depth, centerline, taper,
plane flow and rotation through that region. Zero gap and matching normals
can coexist with a pinched neck, a cylindrical wrist plug, a shelf, collapsed
volume or an abrupt palm rotation. Each of these blocks anatomical fit.
A visible roll mismatch must be diagnosed and corrected coherently along the
limb; do not twist a narrow seam ring or reorder it to force a connection.
Do not require zero twist for every pose: preserve source-supported articulation
and explain how the volume carries it without a local corkscrew.

For human wrists, review distal forearm, both sides of the wrist and the heel
of the palm as one construction. Align palm/back and thumb/little-finger sides,
retain supported wrist width/depth and palm-base masses, and separate wrist
bend from forearm rotation. Inspect palm, back, both sides and oblique close-ups
with enough forearm and palm visible, plus the full posed arm. Finger quality
and an exact boundary match cannot accept this transition.

Keep low-poly transitions anatomical through a small number of purposeful
planes. Natural flow does not require rounded sculpting, subdivision or erasing
a source-defined corner. Test gray geometry under three light directions when
a plane or seam is disputed. Never hide a bad join with a cuff, gear, dark
material, averaged normals or a favorable angle. Refit adjoining regions
before adding detail; keep editable components separate until final assembly.

## Orient bodies and gear in anatomical frames

For a limb, establish joint centers, segment axis and flexion direction before
placing guards or straps. Check paired chains in front, profile and oblique
views; an outward-facing plate is not automatically over the joint.
An elbow cup covers the posterior/lateral elbow prominence, leaves the inner
flexion crease usable, and follows the protected segment's longitudinal axis.
Keep source design and intended coverage. Knee protection follows the patellar
region and knee/leg axis; wrist equipment follows forearm rotation without
twisting the hand independently. These are healthy-human defaults when that
is the source anatomy, not rules for arbitrary creatures.

Straps wrap their supporting segment with finite width and a plausible tension
path; their cross-section follows that segment, not a global horizontal plane.
A tensioned band bridges small cloth folds; copying every local dent can turn it
into a flared skirt. Check actual outer faces between supports, not only clear
vertices: long chords can cross a convex parent despite positive endpoint gaps.
A holster/pouch attaches to belt or cloth with its back seated, an accessible
opening and a coherent hanging direction. Chest pouches follow the chest
surface; thigh pockets follow thigh orientation. Back-mounted objects need a
plausible load path and spacers/contact, not hovering on thin connector edges.
Inspect undersides and rear mounts in orbit.

When a drawing puts equipment in an implausible position, distinguish intended
stylization from a turnaround inconsistency. Preserve identity, silhouette and
visual role while choosing the smallest anatomically coherent relocation or
rotation. Record source placement, selected departure and reason. Do not deform
a healthy limb to reproduce an impossible mount, or use anatomy to excuse
unrelated likeness failures.

## Assembly loop

1. Render baseline and current full figure in the same registered front/profile/
   three-quarter cameras, gray and color. Inspect mass and posture at viewing
   scale before close-ups. Open a specific requirement for every conspicuous
   mismatch; face quality does not lower body standards.
2. Fix highest-level errors first: relative size, mass distribution, segment
   placement, then local orientation and fit. Change named controls or coherent
   groups, not unrelated vertices. Preserve approved local features using
   rigid/uniform transforms where possible. Anisotropic changes to an accepted
   face or individual digits require a new local review.
3. Propagate changes through the attachment graph. Head size affects neck/collar;
   torso volume affects shoulders, vest, harness and bags; limb pose affects
   cuffs, hands, guards and straps. Refit both interface sides from one version.
   Preserve editable masters and explicit source-to-assembly mappings. Check
   preserved geometry and material/UV/normal transfer.
   New meshes using inherited atlas materials need the required UV layers and
   meaningful coordinates. Verify color and normal-map appearance on the new
   surface; otherwise use a suitable independent material. Matching slot names
   alone does not preserve appearance.
   If a correctly placed child has no supporting parent surface, reopen the
   parent volume. Do not invent an oversized spacer, collar flap or strap
   thickness merely to reach a screen-space target. Shared-source evidence
   determines whether parent shape, child placement or registration is wrong.
4. Review each changed part at face-review rigor: actual visible contours,
   volumes, pose, source comparison and anatomy. Use three lights for disputed
   planes. Inspect fit sections, actual contact/clearance, intersections, paired
   placement and a full orbit. Missing supporting surfaces, detached straps and
   implausible rotations cannot pass because a front crop fits.
5. Return to the entire figure after each local correction. Accept only when
   silhouette, source build, proportion hierarchy, pose, negative spaces and
   anatomical transition regions read coherently together. Coincident seams
   and collision-free geometry do not substitute for this visual decision.
   Otherwise assign the next correction and continue within the authorized task. Component passes, exports and iteration counts do not
   terminate work before whole-assembly acceptance.

Record separate proportion, placement, orientation and connection decisions.
Distinguish supported departures from unfinished misses. All final evidence
names the same saved assembly; verify export after fitting, not before it.
