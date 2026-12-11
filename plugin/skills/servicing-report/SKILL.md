---
name: servicing-report
description: "Three waters servicing summary for a New Zealand property from Landware: the water supply, wastewater and stormwater pipes and structures councils publish on and around the lot, with sizes, materials and levels where published, and a services map. Use when asked about servicing, three waters, infrastructure, pipes, connections or services for an NZ address."
---

Read RULES.md in this folder first. Its rules override anything below.

Report only what the tools return. Never state capacity, a connection point, a distance, a grade or whether a site can be serviced. Give no opinion.

## Method

### 1. Resolve the site

Call `landware_site_context` with `address`.

| Result | Do |
|---|---|
| `error` is `address_not_found` | Say the address was not found. Offer each of `matches`, if any. Stop. |
| any other `error` | Say its `message`. Stop. |
| no `error` | Keep `site.address`, `site.parcel` (`parcel_id`, `bbox_nztm`), `site.centroid_nztm`, the `name` in `site.ta` and `site.categories` (each `category`, `sources`, `primary_source`). |

### 2. Pull each service

Services, in this order, with the `category` each is published under:

| Section | `category` |
|---|---|
| Water supply | `water_supply`, and `water_supply_bulk` if listed |
| Wastewater | `wastewater` |
| Stormwater | `stormwater` |

For each `category` not in `site.categories`: the section says `Not published by {council}` (the `name` in `site.ta`) and the service goes under Not checked. For each listed, call `landware_source_data`:

| Input | Value |
|---|---|
| `short_code` | the category's `primary_source` |
| `layer` | the `category` |
| `bbox` | `"minx,miny,maxx,maxy"`: `site.parcel.bbox_nztm` with each edge grown 100 m |
| `srid` | `2193` (NZTM metres) |
| `max_features` | `200` |
| `fields` | `"engineering"` |

- A side over 5,000 m is refused. Cut the box to 5,000 m or less, centred on `site.centroid_nztm`, and list the cut under Not checked.
- No `bbox_nztm` on the parcel (see `geometry_note`): use `site.centroid_nztm` plus or minus 100 m.
- Error `source_bbox_span` or `raster_layer_sampling_span`: shrink the box once and retry. Any other error: its `error` and `message`, under Not checked.
- Never raise `max_features` or the box to get more rows.
- Water supply with both categories: one call each, one table, a `Layer` column.

### 3. Draw the map

Call `landware_map` once with `topic` `services`, and `lon`, `lat` from `site.centroid_wgs84`. The image comes back attached to the result. Never invent an image.

### 4. Rainfall

Only when the user asks for design rainfall: call `landware_rainfall_ddf` with `lat`, `lon`. Quote its depths and intensities unchanged and say it is a HIRDS estimate from the 2 km grids, not the official HIRDS tables, with the error band and flags it returns.

### 5. Write the output

Each service section opens with one line: `{n} features in the lot's bounding box plus 100 m · {council} · {retrieved date}`.

| Part | Content |
|---|---|
| `{n}` | features returned, from `data.features` |
| `{council}`, `{retrieved date}` | `provenance.council`, date of `provenance.retrieved_at`; add `data_age` when present |
| Table | at most 15 rows, in the order returned; state the total and how many are not shown |
| `Source` line | `provenance.layer`, `provenance.council`, `provenance.licence` |

Columns. A value the feature does not carry is `not published`. Never fill, convert or infer one.

| Column | Property |
|---|---|
| Feature | `_landware.asset_type` and `id` |
| Diameter | `_lw_dia`, mm |
| Material | `_lw_mat` |
| Invert up, down | `_lw_inv_us`, `_lw_inv_ds`, m RL; with `_lw_inv_us_src`, `_lw_inv_ds_src` unchanged (`pub`, `calc`, `mh`) |
| Invert | `_lw_il`, m RL; with `_lw_il_src` unchanged (`published`, `depth`, `pipe`) |
| Lid | `_lw_ll`, m RL |
| Depth | `_lw_depth_us`, `_lw_depth_ds` or `_lw_depth`, m below ground |
| Status | `_lw_lifecycle` and `_lw_owner_name` when present |

- A source marker of `pub` or `published` is the council's value. Any other marker means Landware derived it: write `derived` beside the value.
- Do not report `_lw_grade`.
- Levels carry no datum. Take it from `legend.vertical_datum`, or `legend.sub_layer_vertical_datums` for the sub-layer in `_landware.sub_layer_id`. Neither present: write `datum not returned`.
- `engineering` drops raw council fields. Never read a size or material from anywhere else.
- Status per RULES.md rule 2. `no_intersection` is `None mapped in the layers checked`; with no `provenance` take layer and council from the call and write `date not returned`.
- `partial`, `truncated` or `is_degraded` true: say so above the table (with `held_back`) and list it under Not checked. `query_failed`: its `message`, under Not checked.

## Output

Markdown, these headings exactly, in this order:

```
# Servicing summary: {address}
## Water supply
## Wastewater
## Stormwater
## Map
## Not checked
```

`## Rainfall` follows `## Stormwater` only when step 4 ran. Each service section ends with its `Source` line.

Close with the line from RULES.md rule 8.
