# Clothing, footwear and equipment likeness

Use for any source-visible wearable, regardless of character, era, gender or
body plan. Derive the inventory from the actual source. Do not impose a vest,
boots or armor on designs that do not have them. Placement/anatomical validity
and source likeness are separate obligations: well-attached wrong clothing fails.

## Analyze independent design parts

Give each garment and defining subpart its own source constraints and review.
This does not require one mesh per feature. A single garment cannot inherit
acceptance from its outer bounding box, correct color or the rest of the body.
Keep paired sides explicit and preserve intentional design asymmetry.

For each part record its parent, source views/crops, visible contour, plane/fold
structure, cut, thickness, overlap, color regions/material character, attachment
and neighboring parts. Label observed boundaries, occluded continuations and
ambiguous paint/shadow separately. Choose per-feature authority when views
conflict; do not silently replace a recognizable design with a generic item.

| Part when present | Independent source requirements |
| --- | --- |
| Collar, lapel, hood | Neck opening, stand height, fold/roll line, leaf lengths/widths, tips and angles, separation from chest, back/side coverage, thickness and inner/outer colors. Review both sides, not only the triangle beside the face. |
| Sleeve and cuff | Shoulder seam and cap, length, front/back volume, opening shape/tilt, exposed arm, hem/return thickness, fold directions and cuff structure. The sleeve must reflect the source build without substituting cloth bulk for missing anatomy. |
| Front opening and fastening | Opening path and width, endpoints, V/U/straight shape, underlayer exposure, overlap/placket and its side. Identify supported zipper, buttons, snaps, ties or other closure; match spacing, size and contrasting regions where readable. Separate the opening from piping and cast shadow. Do not invent teeth/buttons when unresolved, or paint a seam to conceal the wrong physical opening. |
| Torso/pelvis garment | Panel shape, seams, armholes, hem position, side/back volume, characteristic folds, split tails and layer order. A flat box with a sampled texture does not establish the cut. |
| Pocket, pouch, flap, strap | Body/flap dimensions and corners, thickness/projection, opening, hinge/closure, strap route and buckle scale, mounting edge and source orientation. Review the visible front independently from its hidden seating return. |
| Footwear | Shaft/cuff height and width, ankle seat, tongue, laces/fastening, heel/toe/instep, sole stack and outline, tread when visible, colors/material breaks. Fit both shoe design and pose; inspect front, profile, three-quarter and rear. |
| Protective equipment | Plate/cup silhouette, bevel width, curvature/depth, edge return, readable fasteners, strap count/width/route, layered colors and finish. Anatomically relocating protection does not waive its source shape and design. |

Include equally defining parts of other costumes using the same questions;
the table is guidance, not a closed list. Resolve unavailable back details with
minimal plausible construction consistent with observed seams and material.

## Fit form, then appearance

1. Establish the corrected parent body and versioned interfaces. Independent
   garment design can be modeled in parallel; refit after body changes. Preserve
   coherent cloth allowance/thickness and source body mass. Reopen the parent
   if fitting requires shrinking anatomy or inventing an oversized spacer.
2. Build the main cut and visible contour/plane changes in gray. Keep sharp
   source turns; enough surface structure to carry the garment, not arbitrary
   facets or smooth sculpting. Compare each independent subpart at native
   registration, in close-up and on the full figure. Review opening/overlap and
   first-visible surfaces as well as outer silhouettes. Correct the largest
   design discrepancy before adding small stitching or hardware.
   If successive repairs overshoot in opposite directions (for example a
   blocky toe becomes a thin wedge), stop verbal shape guessing. Trace a few
   decisive source contour/turn stations with uncertainty and overlay the
   actual candidate edge in the unchanged registration. Solve the connected
   section against those supports and compatible views; preserve the failed
   controls. A smoother slope or cleaner mesh alone does not prove likeness.
3. Fix the color-region layout and material character on accepted forms.
   Compare relative hue, value and saturation between adjoining source regions
   under consistent neutral presentation, plus representative light. Separate
   pigmentation from illumination; a shadow is not automatically dark fabric.
   Use an unlit/base-color diagnostic when needed, while retaining lit checks
   for volume. Diagnostic lights must leave the planes readable: if highlights
   clip, correct the common exposure for the complete light set, retain the
   rejected controls and rerender all directions. Never tune one view to conceal
   a material mismatch.
   Check inner/outer collar, sleeve hem, placket, lining, soles, straps and plates
   separately when the source differentiates them. Do not fabricate exact PBR
   values from a painted reference; retain a supported qualitative finish.
4. Check source pattern/marking proportions, UV scale/orientation, seams and
   material assignments on the actual updated geometry. Reusing a material or
   palette is not proof of preserved appearance. Broad material regions must
   not break into accidental triangles from bad UVs or per-face sampling.
5. Refit contacts, thickness, clearance and anatomical orientation using
   [interfaces](interfaces-and-conflicts.md) and [whole-body fitting](whole-body-fit.md).
   Preserve visible design while adjusting hidden backing. A justified gear
   relocation must retain plate proportions, straps and color layout unless
   the source conflict explicitly affects them too. Check a child detail against
   its actual parent surface and edges in every supported view: a flap that
   matches its own front silhouette may still project past its pocket like a
   handle in profile. Derive its frame, hinge and supported margin from the
   parent; clearance alone cannot establish correct seating.
6. Compare source / before / current in registered views and inspect the whole
   outfit. A good face, compliant anatomy, clean export or many completed parts
   cannot compensate for an incorrect collar, opening, sleeve or boot. Return
   every failed item to its owner until all mandatory in-scope checks pass.

## Review evidence and completion

Use named per-part requirements in the existing evidence contract: form/cut,
color-region/material appearance, placement/orientation and parent fit. Track
defining subparts independently even when one worker/mesh owns several.
A collar, sleeve, closure or shoe cannot hide under one garment-wide pass.
Keep a compact table of source cue, actual candidate evidence, discrepancy,
next correction and independent reviewer decision. Curves need real visible
surface bindings and uncertainty; appearance needs actual source/render crops.

Inspect gray and color close-ups, source-matched full views and a complete orbit.
Use three light directions for disputed folds, plate turns or attachment planes.
Report source conflicts and inferred hidden construction without declaring them
exact source matches. Accept all decisions on the same final assembly; recheck
dependents after proportion, pose, material or export changes. Preserve rejected
controls. A new guideline is not validated until it improves the actual asset.

For a cutout, cuff or partly buried attachment, identify the entire visible outer wall on the isolated piece. Compare it with the same wall after dressing the character, from both sides and in each agreed pose. A well-seated back panel may contact the body while trousers can still cut through the outer panel of the same pocket. A sleeve can have the correct outline while skin breaks through the middle. Use a surface-owner view before deciding which mesh to repair. Preserve visible skin in the deliberate openings; record exactly which neighboring volumes must continue to fit when the garment changes.
