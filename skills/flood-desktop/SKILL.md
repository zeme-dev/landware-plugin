---
name: flood-desktop
description: "Desktop flood readout for a New Zealand property from Landware: each published flood layer with its event, depth or level and datum, flood across the lot, other flood and coastal hazards, ground level and a flood map. Use when asked for a flood check, flood assessment, flood risk, flood depth or flood level for an NZ address."
---

Read RULES.md in this folder first. Its rules override anything below.

Report only what the tools return. Never compute, estimate or recommend a depth, flood level, freeboard or floor level. Give no risk rating and no opinion.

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
| `landware_flood_assess` | `lon`, `lat` |
| `landware_hazards_assess` | `lon`, `lat` |
| `landware_elevation_sample` | `lon`, `lat` |

| Result | Do |
|---|---|
| no `assessment` (or no `elevation`) | Refused or failed: Status `not checked`; its `message` goes under Not checked. |
| `error` with an `assessment` (for example `no_flood_mapped`) | An answer: use its `status`, and still list its `layers_checked` rows. |

### 3. Draw the map

Call `landware_map` once with `topic` `flood`, and `lon`, `lat`. The image comes back attached to the result. Never invent an image URL.

### 4. Only when asked

| Ask | Call | Inputs |
|---|---|---|
| A line, or a ground profile | `landware_profile` | `line`: at least two `[lon, lat]` points, the user's own |
| Design rainfall | `landware_rainfall_ddf` | `lat`, `lon`; `duration_h` with `ari`, or `delta_t`, only as the user gives them |

`landware_rainfall_ddf` returns HIRDS v4 design rainfall: "Always an ESTIMATE from the 2 km grids, not the official DataHub CSV". Say so once. Never choose a line, duration or ARI.

### 5. Write the readout

Status column: the result's `status` word, plus `partial` where `partial` is `true`. Never soften it. Source column: `provenance.layer`, `provenance.council`, `provenance.retrieved_at`; a result with no `provenance` has none to give: name the tool.

Where `landware_flood_assess` gives a `message`, quote it unchanged on its own line above the Flood layers table.

Every row is the tool's own text, shortened only by leaving rows out. Never reword, split, merge or reconcile.

**Flood layers.** One row per row of `readout.rows`, then one per row of `layers_checked`.

| Column | `readout.rows` row (`label`, `value`, `sub`) | `layers_checked` row |
|---|---|---|
| Layer | `label`, e.g. Flood depth, Freeboard, Flood hazard, Flood level, Top Water Level, Spill elevation, Required building level. The readout names no layer. | `name` |
| Event | `sub`, as given: the event and the publisher (`source_full_name`) joined by " · ". Never split it. | `—` |
| Depth or level | `value`, as given. A level carries its datum in `value`. | `—`; `presence-only` where `in_readout` is `false` |
| Status | result `status`, plus `partial` where `readout.partial` is `true` | row `status` (`ok`, `no_intersection`, `failed`, `unqueried`) and `reason`, if given |
| Source | per the Source column rule | `source`, then the Source column rule |

The `Ground level` row goes under Ground, not here. `Freeboard` rows (`value`: `Included`, `Not included`, `Not stated`, `n/a`) and `Flood hazard` rows (`value`: the class label) are listed like any other.

**Across the lot.** One row per row of `lot.rows`, unchanged.

| Column | From |
|---|---|
| Row | `label` (`Deepest`, `Shallowest`, `Lot in flood extent`) |
| Value | `value` |
| Layer | `sub` |
| Status | `lot.status` (`ok`, `partial`, `unavailable`) |
| Source | `layer`, and `share_method` where given, then the Source column rule |

Where `lot.status` is `unavailable` there are no rows: write that status and `message`.

**Other flood and coastal hazards.** From `landware_hazards_assess`, only the categories in `FLOOD_COASTAL_CATEGORIES` (`site_assess.py`): Overland flow path (`overland_flow`), Coastal inundation (`coastal_inundation`), Coastal erosion (`coastal_erosion`), Tsunami (`tsunami`). Leave out every other category.

| Column | From `assessment.layers_checked` rows whose `category` is one of those keys |
|---|---|
| Hazard | `name` |
| Finding | `detail` where `status` is `present`, else `reason`, if given, else `—` |
| Status | row `status` (`present`, `clear`, `failed`, `incomplete`, `not_published`), plus `partial` where `partial` is `true` |
| Source | `layer`, `source`, then the Source column rule |

**Ground.** One row each, never reconciled: if they differ, show both.

| Row | Value | Datum | Source |
|---|---|---|---|
| Elevation sample | `elevation.elevation_m` | `elevation.datum` | `elevation.source`, then the Source column rule |
| Flood readout | `value` of the `Ground level` row (its datum is inside `value`) | in `value` | `assessment.property_ground.publisher` where the value is a council range; else `assessment.ground_level_source`; and `sub`, if given |

Show the Flood readout row only when the readout has a `Ground level` row. A null `elevation_m` is `not checked`.

**Profile** (only when run). Table `Chainage (m) | Ground level (m)` from `profile.stations`: `chainage_m`, `ground_rl_m`. Give `profile.datum`, `interval_m`, `length_m`. A null `ground_rl_m` is `no value`, never zero.

**Rainfall** (only when run). The `rainfall` data, `band`, `flags`, `note` and `credit`, unchanged, with the estimate line.

**An empty section.** Write the tool's `message` where it gives one. Write `none mapped in the layers checked` only where `status` is `no_intersection` and not `partial`; for a `layers_checked` row, `no_intersection` or `clear`. Otherwise write the status word.

**Not checked.** List each tool or layer that returned an `error`, a `status` of `query_failed` or `not_published`, `partial` or `truncated` `true`, or a refusal. Include:

| Tool | List |
|---|---|
| `landware_flood_assess` | `layers_checked` and `lot.layers_checked` rows whose `status` is `failed` or `unqueried`, with `reason`; `assessment.failures`, `assessment.unqueried`; `lot.status` when not `ok`; `message` |
| `landware_hazards_assess` | `assessment.unavailable`, `failed`, `degraded` for the four categories; their `layers_checked` rows whose `status` is `failed`, `incomplete` or `not_published` |
| `landware_flood_assess` readout | a `readout.rows` row whose `value` is `Not published`, `Couldn't check` or `No flood data` (`flood_readout.py:12-14`): not answered. `Not mapped` (`flood_readout.py:15`, `:170`) means layers were queried and nothing was found: never list it. |
| `landware_elevation_sample`, `landware_map`, `landware_profile`, `landware_rainfall_ddf` | `message`, if `error` |

Write `Nothing` when the list is empty.

## Output

Markdown, these headings exactly, in this order:
```
# Flood readout: {address}

## Flood layers

| Layer | Event | Depth or level | Status | Source |
|---|---|---|---|---|
| {layer} | {event} | {depth or level} | {status} | {source} |

## Across the lot

| Row | Value | Layer | Status | Source |
|---|---|---|---|---|
| {row} | {value} | {layer} | {status} | {source} |

## Other flood and coastal hazards

| Hazard | Finding | Status | Source |
|---|---|---|---|
| {hazard} | {finding} | {status} | {source} |

## Ground

{ground table}

## Map

{map image}

## Not checked

{list}
```

`## Profile` and `## Rainfall` follow `## Ground` only when step 4 ran. End with the closing line from RULES.md rule 8.
