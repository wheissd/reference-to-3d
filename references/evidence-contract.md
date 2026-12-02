# Evidence contract

For a machine-readable audit, use one JSON document for the run's inventory and acceptance state.
Paths are relative to that document. It is a ledger, not an image-quality model.
From the skill directory run `python3 maintenance/check-evidence.py CONTRACT.json --stage gray`, or choose `analysis`, `final` or `production` for that milestone. Maintainers can test the package with `python3 -m unittest discover -s maintenance/tests`.

Required top-level fields:
- `schema_version`: 3 for current characters. Archived character contracts (1/2) use `--historical`. Existing object contracts retain their earlier schema.
- `run_id`, `mode`, `skill_version`: nonempty strings.
- `sources`: list of `{id, path, sha256, role}` for immutable original images.
- `style`: `{invariants: [...], identity_variables: [...], evidence: [paths]}`.
- `components`: a nonempty list of the actual in-scope components. Each item
  has a unique `id`, `owner`, `source_ids`, `analysis_evidence` (file paths),
  `interfaces` (descriptions or explicit `none`), and `requirements`.

A requirement is a concrete visual obligation, not "looks good" or a generic
anatomy noun. Each has:
- `id`, `description`, `source_id`, `view`, `semantic_role`;
- `evidence_status`: `observed`, `interpreted` or `occluded`;
- `check`: `curve`, `volume`, `fit`, `appearance` or `technical`;
- `mandatory`: boolean;
- `required_from`: optional, defaults to `gray`. Use `final` only for appearance or technical requirements that first become observable with materials or export. Set this during analysis. Gray-stage shape, style and fit stay due in gray. Final and production require every mandatory item to pass.
- `tolerance`: a source-supported description (numeric values when defensible);
- `status`: `open`, `pass`, `fail` or `not_applicable`. An observed three-quarter curve can carry `advisory` and its measured discrepancy;
- `decision_owner`: coordinator or designated reviewer;
- `evidence`: paths supporting the recorded outcome.

For a passing observed `curve` check, also provide:
- `binding`: actual mesh object/region/chain or projected envelope identity;
- `projection_evidence`: source/guide/actual-visible-surface comparison path;
- `measurement`: method, maximum local deviation, tolerance and native space;
  when exact measurement is not defensible, set method `bounded_visual` and
  record the specific uncertainty and coordinator's visual rationale instead.
  This is an explicitly qualitative decision, never a numerical pass.

For gray/final review, each component adds:
- `candidate`: `{path, sha256}` for the exact saved scene;
- `gates`: `likeness`, `style_anatomy`, `fit`, `technical`; and, at final stage,
  `materials` and authorized `delivery`.
Each gate contains `status`, `scene_sha256`, `reviewer`, `evidence` and
`rationale`. `pass` requires evidence and the current scene hash. Artistic
reviewers cannot be the component's implementation owner. The coordinator may
own several gate reviews but must actually inspect the evidence.

A run may additionally declare `delivery_required: false` when export is out of
scope. Record `scope_exclusions` rather than silently dropping anatomy, clothes
or gear. `not_applicable` requires a reason and coordinator decision; it is not
a way to waive a visible source requirement. The coordinator audits inventory
coverage because no script can infer omitted requirements from a source image.

For characters with hands, give each physical hand its own component entry,
even if geometry is mirrored or the implementation owner is shared. Record
separate mandatory requirements for articulated anatomy, source pose/placement
and wrist/glove fit using the [hand review](character-details.md#hands-and-wrists).
Bind these to actual evaluated surfaces and multi-angle close-ups; a component
count, closed mesh or wrist-only comparison cannot pass hand anatomy.

The ledger drives the next action. An open/failed mandatory requirement or gate
must be assigned a concrete diagnosis/correction and returned to its owner.
Only full in-scope acceptance closes a completion assignment. Saving a failed
report, selecting a candidate or passing export checks does not end that loop.
An explicit user stop or unavoidable interruption records incompleteness and
the next action, without converting failed requirements to pass or waiving them.

For complete characters, include a whole_assembly component with mandatory
requirements for source-relative proportions, coherent pose/mass distribution,
and fitted connections. Each body/gear component also records its parent,
placement, local orientation and contact/clearance requirements as applicable.
Use existing volume and fit check types; no aggregate score replaces these
decisions. Record anatomy-based departures from contradictory reference gear
with evidence and rationale. Local form acceptance may carry over in repair,
but scale/pose/fit must be reviewed on the current assembly. See
[whole-body fitting](whole-body-fit.md).

Make source build and anatomical continuity explicit mandatory obligations.
For each affected body region, add a `volume` requirement backed by its
source/baseline/candidate width-depth profile and actual contours. The whole
assembly has a separate source-build requirement: isolated component passes
cannot waive cumulative thinning or changed mass distribution.
For each anatomical interface, add a `fit` requirement with its interface ID,
both components, transition-region evidence, neighboring sections and annotated
anatomical directions. Distinguish geometric contact from natural volume/pose
continuity; a zero gap, low normal error or successful export passes neither
source build nor anatomical fit by itself. Use existing schema fields and link
the shared evidence; a single seam statistic is insufficient.

A user-reported proportion/attachment defect reopens the affected requirements
and whole-assembly gates. Retain prior review history and valid technical
results, but remove current artistic completion claims from the ledger/report.
New rules are not considered verified on that asset until a corrected model
has been inspected; a documentation-only update does not claim a model repair.

For clothing and equipment, record independent named requirements for each
garment and defining subpart (including collars, sleeves, openings/closures,
footwear and armor when present). Form/cut, color-region/material appearance,
placement and parent fit must each have evidence. Separate requirement IDs
within one component are sufficient; a mesh per subpart is not required. A
garment-wide pass cannot substitute for a failed subpart. See
[garment likeness](garment-likeness.md).

## Separate checks

- Source trace versus original: semantic and sampling correctness.
- Source guide versus projected mesh: geometric placement along the whole chain.
- Source versus rendered appearance: visibility, adjacent mass, normals, pigment.
- Anatomy/volume and interfaces: complete surfaces and depth, not just outlines.
- Whole component/character: the assembled design, at practical viewing scale.
- Technical export: data consistency after the artistic result is accepted.

Do not average these into a single success number. Intermediate failures stay
visible. The consistency script can reject missing/stale/self-approved evidence;
it cannot validate fabricated review claims or judge art. Keep actual images
and coordinator judgment as the decisive evidence.

## Character anatomy matrix

New character and anatomy-repair contracts set `asset_kind: "character"` and
include `anatomy_review`. Older archived contracts without that flag remain
historical records, not evidence of this stronger gate.

`anatomy_review` contains `body_plan`, `required_regions` (unique region IDs)
and `regions`. Each region has:
- `id`, `kind`: `head`, `anatomy`, `hand`, `foot`, `wearable` or `assembly`;
- `component_ids`: nonempty actual component IDs; non-assembly regions together
  cover the component inventory (except `whole_assembly`). Whole-figure views
  cannot substitute for local coverage. Both physical sides have explicit
  region entries where paired;
- `construction_evidence`: source/landmark/volume/pose analysis paths, including
  uncertainty and whether the reviewed surface is skin or a garment envelope;
- `required_views`: unique semantic view IDs, fixed at analysis; minimum 3 for
  head/wearable, 5 for anatomy/hand/foot, 7 for assembly, following anatomy-review;
- for gray/final, `candidate` and `views`. Each view has `id`, `camera`,
  `view_direction` (actual nonzero 3-vector from region toward camera),
  `status`, independent `reviewer`, `scene_sha256`, image `evidence`, and
  `finding` naming the tested feature/worst discrepancy and its resolution.

Every required region and view must pass against the current saved assembly.
A reused angle with a new name, missing view, stale scene, unreviewed evidence
or self-approval blocks completion. Evidence paths must include actual rendered
images, not only a prose report. Camera metadata is a consistency guard;
reviewers still inspect the real view and cannot infer art quality from JSON.
Do not shrink required coverage after failure. A body-plan/scope correction
needs the coordinator's source-based rationale in the review log.

## Source-volume plan (schema v2)

New character runs retain the source-volume plan and set `schema_version: 3` and `asset_kind: "character"`.
Add the [relationship plan, repair decisions and target delivery evidence](production-review.md).

In `volume_review`, `plan: {path, sha256}` refers to a source-only JSON file
with a common `registration`, `units`, `source_hashes` (ID → source SHA256)
and `stations`. The file hash is pinned
when handing the source packet to the modeler. Each station has a unique
`id`, `component_id`, `feature` (side, named station and layer), `axis`
(`width` or `depth`), `source_id`, `view`, `method`, and `basis` (how the
bound/endpoints were derived). `method: observed` or `bounded` requires
`range: [low,high]` in plan units. Use `method: inferred` only when an axis is
unobservable; document the occluder and independent fit/oblique evidence
instead of inventing a range. The literal inventory must cover both axes for
each component and an explicit `whole_assembly`. Use further stations for
subparts, taper, regional mass and paired sides as appropriate. At least one
observable/bounded feature is needed for each visible part. If the entire
component is hidden, add `fully_occluded[component_id]` to the plan, with its
`reason`, `source_id` and a file path `containment_evidence` showing the
available enclosing shape; inferred fit does not establish exact likeness.

Gray/final `volume_review` also has `scene_sha256`, an independent `reviewer`,
and a `results` object keyed by every station ID (no extras). Each result
contains `status`, a specific `finding`, and annotated image `evidence` in
the contract's path space. Non-inferred stations need a finite `value` and,
in repair mode, `before`; the checker tests each current value individually.
Inferred results document fit plausibility only. Preserve source-only ceilings
and visible constraints even when another axis is uncertain. The independent
reviewer checks that views really constrain the declared axes, boundaries are
homologous, and the plan has not omitted the visible subparts.


## Review ledger

For a three-quarter reference discrepancy, a critic may record `severity: advisory`, the `view`, region and observation with a passing verdict. Record technical faults on the asset under their own severity and evidence. Require separate front and profile comparisons.

For audited modeling milestones use the [five-reviewer procedure](iteration-panel.md). Bind the ordered ledger as `iteration_history`; use paths relative to the contract (or an explicitly declared report `evidence_root`). Historical contracts can still be inspected in historical mode.

- In each round bind the saved candidate and its `views` by path and SHA-256. Record the chronological parent separately from the actual working mesh, builders, substantive change and five independent reports. Keep reports immutable; bind their checksums. Mark a rejected starting scene `kind: baseline` and a reopened substantial repair `reopened_artistic_repair: true` on the contract.
- For subsequent candidates set `likeness_anchor_sha256`; pin a user-selected anchor on the contract. Identity and style reports include `whole_form` with `anchor_sha256`, `anchor_view`, `current_view`, `result` (improved, preserved, regressed or uncertain), `keep` and `observation`. Cite distinct anchor and candidate renders in the signed evidence.
- Each report identifies its reviewer, role, scene hash, verdict, image evidence and findings with a local ID, severity, region, observation, suggested fix and repeatable retest. Use fresh critics on each candidate. Give neutral retest regions without disclosing another critic's vote.
- Each `reviewer/local-id` has a disposition, repair group, owner, action, retest and status. Carry open findings forward. For `fixed`, bind the distinct corrected candidate, `verified_by`, and the precise image in that critic's `rechecked` / `recheck_images` evidence on `tested_sha256`. For an adjudicated finding bind counterevidence; a disputed mandatory issue needs another reviewer who independently checked the same candidate and image. A confirmed mandatory defect stays open until independently retested.
- Release requires five passing reports on the same final candidate, the final regression check and the coordinator's artistic decision. See `maintenance/panel_review.py` for the accepted field names and consistency rules.
