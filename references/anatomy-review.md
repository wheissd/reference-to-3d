# Whole-character anatomy and construction review

Use for every new character and for reopened anatomy/pose review. This is a
construction gate for the entire character, not an extra wrist checklist.
Apply the actual body plan and documented stylization; do not impose human
anatomy or an ideal body ratio on a deliberate nonhuman design.

## Declare the structure before fitting surfaces

Create a regional inventory covering the whole character and its wearables.
For a humanoid this normally includes head/face, neck/shoulder girdle, ribcage/
waist/pelvis, each complete arm, each hand, each complete leg and each foot.
Include real interfaces and source asymmetries. Clothing/gear retain their
independent [design checks](garment-likeness.md), plus their parent-region fit.
No region inherits anatomical approval from a good neighboring component.

For each anatomical region record:
- source landmarks and their observed/inferred/occluded status;
- a plausible supporting structure: joint centers, bone/segment directions,
  articulation axes, major masses and their attachments;
- local anterior/posterior, medial/lateral and paired handedness; thumb and
  little-finger directions for hands, heel/forefoot directions for feet;
- source-supported lengths, width/depth profiles and pose, with uncertainty;
- actual surface bindings and transition sections spanning the entire region.

Landmarks must explain the surface; mesh centroids, rig names, a sleeve edge or
the knee guard center are not automatically anatomical joints. A garment-only
region may lack a skin mesh: label that fact and review its supported anatomical
envelope and pose as inference. Do not show invented hidden skin as evidence,
and do not require unseen full-body anatomy without a delivery need.

Review a coarse spatial construction before detail. Keep full connected chains
under one anatomical owner even if meshes stay separate. If repeated local
adjustments preserve the same crooked parent volume, reopen its joint layout,
mass distribution and representation; do not add more seam rings or smooth it.

## Regional construction tests

| Region | What must remain coherent across views |
| --- | --- |
| Head and face | Cranial volume behind the face, facial projection, paired orbits/globes/lids, ear roots, nose/lip support, jaw/chin and underside. Distinguish expression and pigment from neutral anatomy. Use the existing facial and ear guides for detailed checks. |
| Neck and shoulders | Skull seat, throat/nape, neck base into chest/back, shoulder girdle and shoulder-to-upper-arm volume. No neck plug, detached deltoid or clothing-only shoulder mass. |
| Trunk and pelvis | Ribcage and pelvis axes/depth, waist transition, front/back mass and hip attachment. A torso is not a flat slab or one uniform tube; preserve source build and supported spinal/postural turns. |
| Each arm, shoulder to fingertips | Shoulder, elbow hinge/landmarks, forearm bone envelope, proximal muscle mass, distal taper, wrist seat and palm orientation. Separate shoulder rotation, forearm pronation/supination and wrist bend. No extra hinge or sharp axis reversal between actual joints. |
| Each hand | Palm arch/thickness, thumb base/opposition, staggered finger roots, articulated digits, relaxed or purposeful pose. Apply all [hand views](character-details.md#hands-and-wrists); a good wrist cannot approve digits. |
| Each leg, hip to toes | Hip/knee/ankle alignment, thigh and calf distribution, knee direction, ankle seat and foot orientation. Distinguish normal pose/stance from accidental torsion; do not force every knee and toe into a single world axis. |
| Each foot and support | Heel, ankle, arch/instep, forefoot and toes or their shoe envelope. Inspect sole contact and load-bearing stance; a flat shoe bottom does not establish a coherent ankle/leg. Dynamic poses require their intended support, not a forced static balance. |
| Wearables | Source design, layer order, clearance, finite thickness and coherent orientation on the current anatomical parent. Hide and restore them diagnostically; they cannot cover a failed body region. |

For a human forearm, retain a credible elbow-to-wrist radius/ulna envelope.
Pronation/supination changes their relationship and carries the hand; it is not
a twist confined to the seam at the wrist. Large forearm masses belong mainly
proximally, with a narrower distal structure, adapted to the character's build.
Track flexor/extensor and thumb-side mass as a few deliberate planes rather
than a random swollen tube. Muscle asymmetry can offset skin-section centers:
do not straighten all centroids or erase the anatomical contour to force a rod.
Instead test whether the bone envelope, joint axes and broad surface masses
can coexist without an unexplained elbow-like bend midway down the forearm.

## Required evidence: each region and the whole figure

Declare the required views during analysis, before selecting a candidate.
For the whole figure use front, back, both profiles, both front obliques and
a rear oblique; add top/low/sole views where needed to expose alignment or support.
For every anatomical region use readable front/back, both meaningful sides
and an oblique, in a consistent local frame. Along-segment views and real
cross-sections are required when rotation, depth or flattening is disputed.
Face regions use matched F/P/Q plus views exposing their hidden attachments;
hand-specific palm/back/thumb/little-finger views remain mandatory.

These are generated diagnostic views even if the source contains only one
image. Distinguish source-matched likeness from anatomical plausibility in
unobserved directions; lack of a rear reference cannot waive rear anatomy.
Keep baseline/candidate cameras, scale and pose comparable. A second label on
the same camera is not another view. Both physical sides need actual evidence.
Capture camera state at each actual render: update the evaluated scene after
changing a transform, then copy the evaluated camera matrix, projection and
visibility. Check matrix translation against camera position and its direction
against the target. Replaying intended settings later can record stale matrices;
that is not evidence of the camera used for an earlier image.

Show complete chains with neighboring masses before local close-ups. Review
plain gray with anatomy-occluding gear removed on a diagnostic copy, then the
assembled dressed figure and source. No cut crop may hide a problematic joint.
Use non-clipping three-direction light for disputed planes; light changes do
not replace camera changes. Use actual evaluated surfaces for section evidence.
Confirm that each control condition actually changes the rendered result.
Different light-angle metadata with identical images is a failed light test:
some viewport setups ignore a nominal studio rotation. Check image differences
and visible highlight/shadow movement, then use an effective light setup (for
example a fixed clay camera with a movable area key and stable exposure/fill).
Do not count three relabeled frames as three lighting conditions.

For each view the independent reviewer records the largest remaining problem,
its surface/region, and a pass/fail decision. For a pass state what was checked
and why the visible support, pose and volume are coherent. Do not batch-fill
all views/components with the same generic acceptance sentence. The reviewer
must challenge at least one view that was not used to fit the disputed shape.

## Hard failure and completion

Reject unsupported extra joints, abrupt local roll/frame flips, collapsed or
inflated sections, disconnected masses, broken articulation, inconsistent
handedness, accidental asymmetry, implausible stance and obscured required
attachments. Style may exaggerate proportions and retain sharp plane breaks;
it does not justify accidental dents or broken healthy anatomy. Distinguish
an intended hard surface edge from a discontinuous anatomical axis or volume.

Proportion and anatomy are separate decisions. Fit source widths/depths without
manufacturing an impossible joint. Source conflict requires a named minimal
departure and supported construction, not a waiver of the whole region.

Reopen failed parent regions and dependent contacts. Recheck the complete
region, its neighboring interfaces and the whole figure after repair. A prior
local approval, correct seam, full orbit, closed mesh, clean export, iteration
count or large acceptance ledger does not certify anatomy. A visible rejected
region blocks whole-character completion. Record the camera-by-region matrix
under `anatomy_review` in the [evidence contract](evidence-contract.md).

## Anatomy sources and scope

Consulted 2026-11-16. Sources inform structural hypotheses, not universal
measurements or a demand for realistic sculpting:
- [OpenStax: types of body movement](https://openstax.org/books/anatomy-and-physiology-2e/pages/9-5-types-of-body-movements)
  — separate joint motion and forearm rotation.
- [OpenStax: vertebral column](https://openstax.org/books/anatomy-and-physiology-2e/pages/7-3-the-vertebral-column)
  — articulated axial support and anatomical curvature.
- [OpenStax: lower limb bones](https://openstax.org/books/anatomy-and-physiology-2e/pages/8-4-bones-of-the-lower-limb)
  — hip/knee/ankle/foot structural relationships.
- [Proko: forearm construction](https://www.proko.com/course-lesson/how-to-draw-forearms-anatomy-for-artists/)
  and [arm bones](https://www.proko.com/course-lesson/how-to-draw-arm-bones-anatomy-for-artists/)
  — simplified mass hierarchy and bone-led construction for artists.
