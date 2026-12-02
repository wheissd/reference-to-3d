# Preserve the build, part by part

During source analysis, the coordinator fixes the registration, visible layer,
stations, measurement axes and source uncertainty **before** the worker fits the
model. A later correction to a misread source creates a new plan revision with
the reason and reruns every affected comparison. Do not expand a target band
after seeing the candidate. Compare analysis, gray blockout and final assembly
using the same plan; a repair adds a preserved before measurement.

- Use one body scale per view and matched camera, pose and handedness. Normalize
  distances to stature or a documented fixed parent span; never normalize a
  component to its own candidate bounding box. Keep readable original, marked
  source, marked candidate and actual endpoints. In a single view distinguish
  a projected span from a physical diameter. A limb seen obliquely or a pouch
  turned edge-on can be wide in 3D but narrow in projection.
- Challenge both endpoints on an unmarked enlargement: continue the ray a few
  pixels through each end and identify the material/part on **both** sides. A
  line entirely inside skin measures a chord of your choosing. A dark back
  panel behind a similar-colored vest can falsely add to its breadth. Toggle
  a mesh-ID or isolated pass to establish ownership, then recheck visibility in
  the dressed render. Save the corrected endpoints and retire the bad reading;
  never deform the model to compensate for a bad trace. Keep the baseline
  camera transform fixed on repair; verify alignment on unchanged landmarks.
- Name the axis and corresponding anatomical/design station; take sections
  perpendicular to the segment, not through arbitrary image rows. For an
  elongated/tapered part compare ends, maximum fullness, its **position**, and
  at least one intermediate run where taper changes. For small rigid parts
  measure face span, thickness/stand-off and contact. For sheet-like details
  check coverage and relief, not fictitious body mass. Include each side and
  distinct garment/gear subpart that contributes to the silhouette.
- Compare width from one view and depth from a genuinely informative second
  view. Validate turning surfaces, negative spaces and overlaps in an additional
  independent view when available. With only two, reserve landmarks or contour
  runs within those views. A single view leaves unobserved depth provisional. Track landmarks for displacement and roll **separately** from
  signed width/depth error. Use the same layer on both sides: skin/skin,
  sleeve/sleeve, garment/garment, armor/armor. If one edge is occluded, measure
  the exposed edge relative to its support or give an independently defensible
  bound. Store which part is inferred and why. A rendered section is evidence
  about the model, never an observation of hidden source anatomy. Do not infer
  exact cubic volume from width × depth, matching projected area or pixels.
- Assembly has its own profile: mass by height (head/neck, shoulders, trunk,
  pelvis, limbs/feet as applicable), width and depth, occupied silhouette
  versus gaps, and the distribution of projecting equipment. A pass on overall
  height, maximum breadth or isolated parts can still miss a systematic build
  error. Check gray exposed and dressed color views; across layers, preserve
  the parent first and then refit cuffs, straps, pockets and armor.
- At a failure change the smallest responsible cause: pose/registration, axis,
  local cross-section or actual bulk of a layer. Avoid global inflation, filling
  a loose cuff with skin, or padding a torso to match a pouch. Repeat actual
  measurements on the saved result. A narrower width cannot be offset by an
  excessive depth, by the other side, or by an improved anatomy score.
- Recheck near neighbours even when they are on different branches of the
  component tree. A wider relaxed hand may now pass through a thigh pocket;
  a deeper vest can cross the **front** of a pouch even when its back is seated.
  For ambiguous overlaps inspect the other view and test the evaluated surfaces
  in 3D. Distinguish intended attachment from intersection with a visible face.
  Rebind render and measurement evidence after any resulting edit.

Use the [evidence contract](evidence-contract.md#source-volume-plan-schema-v2)
to block omissions and out-of-band values. The coordinator must still inspect
the traced surfaces and unmeasured intervals. Mark hidden depth as a limitation
even when its fit hypothesis is acceptable; no numeric likeness score follows.
