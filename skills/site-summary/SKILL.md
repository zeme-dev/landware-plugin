---
name: site-summary
description: "One-page summary of a New Zealand property from Landware: parcel, title, zone and overlays, flood, hazards, ground level and a site map. Use when asked for a site summary, site check, property overview, due diligence or what is on a site, for an NZ address."
---

Read RULES.md in this folder first. Its rules override anything below.

Report only what the tools return. Define no flood or hazard term, threshold or rating. Give no opinion, recommendation or risk rating.

## Method

### 1. Resolve the site

Call `landware_site_context` with `address`.

| Result | Do |
|---|---|
| `error` is `address_not_found` | Say the address was not found. Offer each of `matches`, if any. Stop. |
| any other `error` | Say its `message`. Stop. |
| no `error` | Keep `site.address`, `site.parcel.parcel_id`, and `site.centroid_wgs84` (lon, then lat). |

Use that parcel and point for every later call.

### 2. Read the site

Call these together where the client allows. Leave `map` at its default.

| Tool | Inputs |
|---|---|
| `landware_planning_assess` | `lon`, `lat` |
| `landware_flood_assess` | `lon`, `lat` |
| `landware_hazards_assess` | `lon`, `lat` |
| `landware_title` | `parcel_id` |
| `landware_elevation_sample` | `lon`, `lat` |

### 3. Draw the map

Call `landware_map` once with `topic` `site`, and `lon`, `lat`. The image comes back attached to the result. Never invent an image URL.

### 4. Write the summary

Each Finding is the tool's own rows and wording, shortened only by leaving rows out, never by rewording.

| Row | Take from |
|---|---|
| Parcel | `site.parcel`: `legal_description`, `appellation`, `parcel_id`, `area_m2` with `area_basis`, `parcel_status`, `titles` |
| Parcel note | `site.parcel.note`, when present, quoted unchanged |
| Title | `title.records`: each `kind`, `label` and `attributes`. On `title_check_incomplete`, `title.sources` and their `status` |
| Zone | `assessment.zoning`: `at_point`, `adjoining`, `items`. Where `plan` is `proposed`, also `operative`; otherwise `proposed` |
| Overlays | `assessment.designations.items`, `assessment.overlays.items`, `assessment.pc120`, `assessment.ecology_significant_areas.items`, `assessment.ecology_wetlands.items`, `assessment.ecology_waterbodies.items`, `assessment.ecology_trees.items`, `assessment.ecology_landscape.items`, `assessment.water_protection.items`, `assessment.protected_land.items` where present |
| Flood | Every row of `readout.rows` and `lot.rows`: `label`, `value`, `sub`. Each flood layer with its event, depth or level and datum, and the lot-wide share (`Lot in flood extent`) |
| Hazards | `assessment.present`: `name`, `detail` |
| Ground level | `elevation.elevation_m` with `elevation.datum`, and `elevation.source` |

Planning `message`, when present, is quoted unchanged on a line under the Planning rows (Zone, Overlays).

Status column: the result's `status` word, plus `partial` where `partial` is `true`. Never soften it.

Source column: `provenance.layer`, `provenance.council`, `provenance.retrieved_at`. A result with no `provenance` has none to give: name the tool.

Not checked: list each tool or layer that returned an `error`, a `status` of `query_failed` or `not_published`, `partial` or `truncated` `true`, or a refusal. Include:

| Tool | List |
|---|---|
| `landware_planning_assess` | `assessment.unavailable`; rows with `loaded` `false`, `incomplete` `true` or `has_unlabeled_hit` `true` |
| `landware_flood_assess` | `layers_checked` rows whose `status` is not `ok` or `no_intersection`; `message` |
| `landware_hazards_assess` | `assessment.unavailable`, `failed`, `degraded` |
| `landware_map` | `message`, if `error` |

Write `Nothing` when the list is empty.

Output, in these headings exactly:

```
# Site summary: {address}

| Topic | Finding | Status | Source |
|---|---|---|---|
| Parcel | {finding} | {status} | {source} |
| Parcel note | {finding} | {status} | {source} |
| Title | {finding} | {status} | {source} |
| Zone | {finding} | {status} | {source} |
| Overlays | {finding} | {status} | {source} |
| Flood | {finding} | {status} | {source} |
| Hazards | {finding} | {status} | {source} |
| Ground level | {finding} | {status} | {source} |

## Map

{map image}

## Not checked

{list}
```

End with the closing line from RULES.md rule 8.

### 5. Full PDF

Only when the user asks for the full PDF. Call `landware_report` with `address` and `parcel_id`. It takes about a minute. Do not call it unasked.

| `report_kind` | |
|---|---|
| `facts` | Default |
| `due-diligence` | |

If the tool returns a `job_id` without the PDF, call it again with `job_id` to collect it. If a kind is refused, say the tool's message once and carry on.
