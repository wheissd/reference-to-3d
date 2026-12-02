# Style and construction choices

Build a source-specific style card before assigning geometry. It should guide
choices without locking a particular identity or construction algorithm.

## Separate the variables

**Style invariants:** how large forms are simplified, which breaks are sharp,
how secondary planes turn, how cloth folds and hair masses are grouped, what
marks are painted, and how edges/materials read at game scale.

**Identity variables:** cranial/facial proportions, feature spacing, nose and
lip shapes, cheek/jaw mass, stature, body composition, silhouette, age cues,
hairstyle, costume and designed asymmetry. Derive them from the current source.
Never define the style as one person's slim nose, narrow chin or large eyes.

**Presentation variables:** camera, expression, pose, gaze, light and palette.
Separate these from neutral anatomy. Use the requested presentation, rather
than forcing every reference into one expression or treating posing as skew.

**Uncertain variables:** hidden construction and contradictory auxiliary views.
Preserve visible observations and make the smallest coherent reconstruction.
Record alternative depth/attachment hypotheses when they could change identity.

A style card names a few decisive source examples and counterexamples. For an
angular cartoon/game style, typical invariants are readable broad masses,
intentional directional corners and restrained secondary facets. They do not
imply that every surface is a flat plate or every triangle is a visible crease.

## Choose a representation per component

There is no mandated universal face mesh or numerical head ratio. Choose by
what must be matched and by whether the representation can preserve the source.

| Source component | Useful starting representation | Reject when |
|---|---|---|
| Connected stylized face | A coherent low-resolution surface patch with feature openings and a small set of explicit major planes; compatible transverse/longitudinal sections | Local patches make holes/steps; ring levels replace the actual cheek, chin or orbital structure |
| Skull/hidden anatomy | Coarse volumetric envelope constrained by visible forehead, jaw and ear roots | Hair outline is mistaken for skull; a facial mask is mistaken for the full head |
| Eyelids/nose/lips | Source-defined ordered boundaries attached to their supporting skin volumes | Generic almond/triangle/oval overrides the depicted form; details float on the face |
| Hair | Connected main masses plus a limited number of supported locks, with root and overlap roles | Independent strips become blades, shingles or a cap; broad source waves disappear |
| Soft garment | Garment panels around body, shaping seams, compression folds and deliberate broad planes | A uniform tube or slab remains as the final silhouette |
| Rigid garment/gear | Boxes, wedges and shells with actual thickness, attachment and edge treatment | Generic cuboids erase characteristic taper, lid, strap or seat |
| Hand/foot | Anatomical mass and joint axes with source-specific pose, then individual digits/footwear layers | Digit count or closed topology substitutes for natural posture |

Reusable primitives and topology strategies are useful. A previous character's
saved geometry is a distinct dependency, requiring an explicit repair/reuse
mode, donor preflight and proof of the new source fit. In clean evaluation,
no old character mesh or character-specific construction script is allowed.

## Face: model the relationships

Start from the largest coherent face evidence. Establish forehead, cranial
width, cheekbone reach, orbital support, mouth support, jaw and chin together.
Inspect the near/far cheek relationship and depth of the anterior shell. Use
a connected convex sequence of planes where supported; preserve the actual
sharp jaw/chin boundary. A sharp edge needs the correct neighboring volumes
and signed turn. A darker groove is not a substitute.

Treat landmarks as anchors for full boundaries and volumes, not the final
objective. Several vertices can project correctly while the intervening face
is wrong. Match the complete lid opening, mouth contours, nose construction
and cheek-to-chin flow. Trace exterior and internal boundaries separately.
Resolve a conflicting feature by source authority, anatomy and a documented
hypothesis; don't let a low-resolution auxiliary image shrink all features.

Do not impose gender/age averages, universal nose taper, lip fullness, ear
angle or digit count against a deliberate stylized design. Use healthy human
anatomy where the source is human and evidence is missing, while preserving
intentional stylization. Name any departure and its source basis.

## Clothing: finish the construction

For each garment describe the body it covers, cloth weight or rigidity,
openings, overlap, silhouette corners, compression/tension locations and major
fold directions. A fold must have a construction reason; random triangulation
and decorative dents do not provide it. Fit the outer silhouette and the main
material planes before adding pockets, buttons or stitching. Verify cuffs,
collar, hem, waist and trouser/boot junctions in source views and orbit.

Flat color cannot restore missing cloth volume. Conversely, not every painted
facet needs extra geometry. Separate form silhouette, face normals and pigment.
The same distinction applies to hair locks and anatomical tone transitions.

## When the construction fails

After repeated failures with the same representation, change the hypothesis,
not just many small vertices. Coordinator chooses one bounded experiment:
whole shell vs detached patches, common volume vs stacked rings, physical form
vs normals, or a source-backed camera alternative. Keep inputs, source authority
and comparison conditions fixed; record the difference tested. No universal
iteration count guarantees quality. Use each failed candidate to expose a
specific missing requirement in the next test.

## Keep feature topology local

A local opening or contour must not impose accidental ridges on an unrelated
broad surface. For example, tightly spaced lip rows must return into mouth
support instead of running as stacked bands through the whole cheek; a sleeve
fold need not subdivide the entire torso. Plan a small connected surface graph
of semantic regions and their real boundaries before dense tessellation. Check
the coarse surface without accents. If the parameterization couples incompatible
forms, change its patch layout rather than stretching more global rows. This
criterion is about the resulting surface, not a mandated mesh topology.

Automatic triangulation of named points does not establish that surface graph.
Confirm which regions touch, their intended convex/concave turns and their
connection into the parent mass. Constrain tessellation to those relationships;
reject unintended hollow cheeks or isolated nose/mouth wedges before details.
For an experimental alternative, compare the same broad surfaces and cameras
before claiming that a particular topology is better.
