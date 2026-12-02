# Reference registration before shape changes

Run this as stage 0 before detailed analysis. Reopen it when several features drift together or when a working source changes. A shared
canvas, floor line or body camera does not register an individual head, hand
or accessory. Camera registration and geometry acceptance are separate gates.

## Source observations and candidate transforms

1. Preserve original images. Record source hashes, native pixel dimensions,
   crop offsets, reflection and view/anatomical side. Keep original coordinates
   beside working coordinates. Do not infer a side from the nose direction
   alone when hair or accessories contradict it.
2. Mark homologous visible anchors with uncertainty and semantic roles before
   fitting. Distinguish a canthus from a lid extremum, the lip closure from a
   pigment edge, and a chin silhouette extremum from a fixed surface point.
   For heads cover upper, middle and lower face plus lateral attachment cues
   where supported. Hair is an occluder/design mass, not automatically a skull
   scale anchor. Profile depth and front-view horizontal width are different
   projections; their x coordinates must not simply be aligned to each other.
3. Reserve checks not used in the fit. A nose/lip/chin fit alone cannot validate
   eye level, ear placement or the upper head. Record the chosen anchors and
   checks before selecting the transform. Show both sets on the source.
4. Compare the unchanged registration with the simplest supported alternatives:
   translation, uniform scale and in-plane rotation; then a bounded rigid
   component/camera pose when the projection supports it. Define the pivot.
   Use global or rigid component transforms for registration. A local redraw or warp is a design correction and uses the separate procedure below. Do not solve camera and a freely
   deforming mesh together and present that as independent source calibration.
5. Test all meaningful regions at native resolution. Check whether one global
   hypothesis removes a coherent drift without moving held-out features outside
   their source uncertainty. Report local residuals and sensitivity, not only
   an average. A lower-face shift that displaces the eye or ear fails that
   whole-head hypothesis. A visual improvement on the current mesh is useful
   corroboration, not independent proof of the source transform.

## Repair the working artwork

- If a view already passes, reference its original bytes. For a canvas or camera error, apply a single justified mapping to the working image or working camera and propagate it to the complete guide set. Compare against leaving the source unchanged.
- When a rigid fit fails, identify whether projection, pose, occlusion, illumination, misidentified landmarks or an illustration discrepancy accounts for it. Register the front and profile first and check each against independent anchors. Compare any three-quarter drawing against that pair. Record a three-quarter-only drift, pose difference or missing sheet as advisory and continue with the accepted pair. If a required front or profile is unavailable, mark its measurements unverified. A difference in shading alone cannot justify an anatomical edit.
- For a supported drawing discrepancy, produce a corrected working image before releasing analysis. Mark the edited region, authority and protected neighbors. Preserve silhouette continuity, overlaps, style, colors and attachment, unless the chosen repair explicitly changes them. Record source-to-working correspondence or a changed-area mask for a repaint. An art-directed change defines the target design; it cannot corroborate its own depth.
- Reopen the saved file. Compare independent points or spans in each affected view at the original scale; inspect joins and unaffected regions. A failed governing check returns the correction to stage 0. Keep advisory differences in the comparison notes. If an important design choice lacks evidence, show alternative 2D marks on the same source for user selection, or request the missing view. A clear region may proceed under an explicitly narrower scope; never silently reduce the requested deliverable.

A formal stage-0 packet uses a `reference-set.json` with `scope`, `status: accepted`, `open_defects: []`, `fit_ids`, `checks` and `views`. Each view specifies `original` and `working` records with relative `path` and `sha256`, plus `action` (identity, registration, artwork_repair or replacement) and the mapping/repair provenance. Each check gives its own `id`, applicable `views`, measured nonnegative `error` and `tolerance` in the same units. Record the quantities and domain limits alongside them. Run `python3 maintenance/check-construction-graph.py reference-set.json --for-analysis` **before stage 1**. On a later source change rerun stage 0 and regenerate affected marks; never relabel old observations as fresh measurements.

In an existing form or registration review, identify a drawing-only issue with its view and cause (for example `{"view":"Q","kind":"registration"}`). A mixed front/profile error or a confirmed defect of the asset has its own entry. For a full turnaround retain both governing cameras and their independent observations. A single drawing can be examined as a scoped study with explicitly inferred depth.

## Registration contract and gate

Before passing guides to geometry, save one versioned contract per component:

- Original and working views, roles, anchor/check coordinates and uncertainty.
- Exact image transform and inverse, including crop/reflection order and pixel
  center convention; camera/rigid-pose transforms are recorded separately.
- Accepted, provisional or rejected status, tested alternatives and reasons.
- Transformed **complete** guide sets and overlays. Updating only the fitted
  points leaves the remaining contours in the wrong frame.
- Permitted geometry edits and protected anchors; interface consequences if
  component alignment differs from the assembled body frame.

Accept only a hypothesis supported by the independent checks. A region with
only soft or excluded correspondences remains anatomically unvalidated even
when its approximate residual is small. If no single transform explains all
reliable observations, retain the uncertainty and name which correspondences
or regions remain unresolved. Failed least-squares
residuals alone do not prove that the drawings are incompatible. Define the provisional transform family and permitted edit scope before
modeling, including which cameras, anchors and component interfaces stay fixed.
Label sampled sensitivity ranges as sampled; their minimum and maximum are
not an exhaustive bound or a confidence interval. Separate source-supported
alternatives from deliberately wider stress combinations, using the original
anchor semantics and tolerances rather than a geometry score. Marginal extrema
need not form a jointly valid transform. Keep excluded stress results and their
source-based rejection reasons visible. A provisional registration
may support changes whose direction remains stable across the declared
variation and whose other registered views agree; record that evidence per
proposed change before promotion. It must not turn a disputed
profile line into an exact target or authorize elongating the neutral master
to absorb a placement discrepancy. Missing reference evidence is not repaired
by silently choosing the most flattering camera.

Keep an accepted transform fixed while testing geometry. Reopen registration
explicitly if new evidence changes it, then recompute guide mappings and all
reported residuals. Do not change the transform per candidate or normalize
individual render bounding boxes. Review the head/neck or other parent
interface if a component-only pose is proposed for the assembled asset.

## Review separates alignment from modeling

Show three distinct conditions when registration changes:

1. Previous geometry under the previous registration.
2. The **same** previous geometry under the proposed registration.
3. Revised geometry under that same proposed registration.

Use matching materials, light and framing within each geometry comparison.
Show the original reference and labeled aligned working reference with key
levels. Both before and after must use the same transform. Improvement between
conditions 1 and 2 is alignment, not a modeling gain; condition 2 versus 3 measures
geometry. Raw pixel mismatch under an unresolved registration is not a pure
shape error. Preserve the neutral editable master and label posed diagnostic
renders separately. A reference-derived head alignment does not by itself
certify a full-body camera, anatomy, likeness percentage or game export.
