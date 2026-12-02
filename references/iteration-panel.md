# Review a submitted modeling iteration

Freeze the editable candidate and its fixed-camera renders. Include the original source, scope, relevant views, what changed, and features to protect. For a repair include the strongest earlier version, especially one the user preferred. On a clean first attempt use the source alone. Each submitted change of geometry gets a panel, including the final one. A local preview while a worker builds is part of the same iteration.

## Five independent readings

Dispatch five read-only critics with fresh context, independent of the builders and of each other's verdicts. If slots are limited, queue them against the same frozen candidate. Give each the shared images and its own question:

| Role | Question |
| --- | --- |
| Identity | Does the whole face or defining form still read like the reference at its intended size? Which earlier qualities survived? |
| Joins | Do neighboring volumes meet naturally, including both sides, concealed roots and exposed skin? |
| Style | Do the silhouette, sharp edges and broad planes read under the gray light controls? |
| Fit | Do proportions, placement, pose and clearances work in the surrounding assembly? |
| Delivery | Can the candidate be reopened and edited for this milestone? At game delivery, does the actual export work in the target engine? |

Each critic identifies the version and view inspected, what to keep, any visible defect, a proposed local correction and how to retest it. A justified pass may have no proposed edit.

Each reviewer names the affected view. A source discrepancy confined to three quarters is an advisory observation and can accompany a pass. Show it in the report. Request a revision for a failed front or profile comparison, or for a physical defect independently demonstrated on the asset, such as an open wrist seam in a section. Keep original responses. For a disputed cause, request a discriminating check such as a section or a second light before moving vertices.

For a whole character with hands, or a repair affecting a hand, include labeled hand-scale views alongside the whole figure. The fit critic gives a separate verdict for each in-scope hand on palm volume, thumb opposition, knuckle/web arc and finger flexion, taper and pads. The joins critic reads the wrist seat, shared finger roots and clearances on both sides. Each cites the corresponding close-up of the saved candidate. The coordinator returns any missing view or unresolved anatomical defect to the hand owner before accepting the character. For a later unrelated change, prior hand evidence carries forward when the evaluated geometry, pose and contacts are verified unchanged.

## Decide and iterate

Group duplicate findings by cause, keeping the source observations and any disagreement. Assign each confirmed defect one correction and a retest. Recheck it and its affected neighbors on the next saved version. A new assembly can descend from a stronger earlier candidate. Compare the whole form with the source and that anchor before promoting a local gain. Change the construction if repeated tweaks reproduce the same failure.

The coordinator inspects the images. Acceptance needs five passing reviews on the same candidate, confirmed defects closed, and a final whole-form comparison. Keep the actual votes and unresolved findings visible. For a report, one set of comparisons plus these decisions is enough. For a machine-audited delivery use the [review ledger fields](evidence-contract.md#review-ledger).

Before issuing a dependent packet, bind the five decisions to the prerequisite scene and retain the coordinator's whole-form comparison. For a numeric preflight, run `python3 maintenance/panel_review.py history.json worker-readback.json proof.json` from the skill root. Use the existing review history (a `rounds` array with bound scene, images, builders, individual reports and dispositions); its relative paths resolve beside the history. This component check reuses the panel rules and binds the approved source-test run to that candidate. A zero exit allows dependent dispatch. On failure keep the next packet with the coordinator, correct the responsible stage, and retest. If the evidence is purely visual, apply the same five decisions to the frozen candidate and record the discriminating source comparison with them.
