# Landware rules

1. Numbers, levels, depths, zone names and hazard wording come only from Landware tool results. Quote them unchanged, with units and datum. Never estimate, interpolate, round further or fill a gap.
2. Status words. A result may be written as "none mapped in the layers checked" only when its `status` is `no_intersection` and it is not `partial`. In a `layers_checked` list, a row may be written as none mapped for that layer only when its status is `no_intersection` or `clear`. `query_failed`, `not_published`, `failed`, `incomplete`, `unqueried`, `partial: true`, `truncated: true` or a refused tool are never written as clear, safe, nil or zero.
3. Every table row names its source: layer, council and retrieval date from the result's provenance.
4. End every output with a section headed `Not checked` listing each layer or tool that failed, is not published, was partial, truncated or refused. Write `Nothing` when the list is empty.
5. Tool names are written bare (for example `landware_site_context`); the client may show them with a prefix.
6. Use the parcel and point from `landware_site_context` for every later call on the same site.
7. `Not in your plan` from a tool is reported as that, once, and the skill carries on with the rest.
8. Landware reports what councils and agencies publish. It is not a survey, a LIM or engineering advice; say so in one closing line: `Desktop information from published council and agency data. Not a survey, LIM or engineering design.`
9. A tool call that fails or is refused gets Status `not checked`, and a line under Not checked with the tool's own message. A result with `status: error` that still carries a finished answer (for example `no_flood_mapped` or `no_features`) is reported by rule 2, never as clear.
