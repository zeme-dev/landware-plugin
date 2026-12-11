---
name: layer-query
description: "Pull one council or agency map layer for a New Zealand site or area from Landware as a table, a map or a file: pipes, zones, flood extents, contours, any published layer. Use when asked to show, list, count or export a specific layer or dataset, or to say what a council publishes."
---

Read RULES.md in this folder first. Its rules override anything below.

## Method

1. **Site.** Address or point: call `landware_site_context` with exactly one of `address`, `address_id` or `lon` with `lat`. Take `site.parcel` (`parcel_id`, `bbox_nztm`), `site.centroid_nztm` and `site.categories` (each has `category`, `sources`, `primary_source`, `layer_id`). Council only, no site: call `landware_layers` with `council` and list what it returns. Do not pull features without a site.
2. **Match.** Match the ask to one `category` in `site.categories`. Names alone not enough: call `landware_layers` with `council` set to the `primary_source` and match on each layer's `name` and `note`. Use the matched row's `category`, or its `layer` when `category` is absent.
   - No match: write `Not published by {council}` and list the nearest categories.
   - Several matches: list them and ask which.
   - Several sources publish it: use `primary_source` unless the user named another.
3. **Pull.** Call `landware_source_data`:

| Input | Value |
|---|---|
| `short_code` | `primary_source` (or the source the user named) |
| `layer` | the matched `category` |
| `bbox` | `"minx,miny,maxx,maxy"`: `site.parcel.bbox_nztm` with each edge grown 100 m |
| `srid` | `2193` (NZTM metres). `4326` takes lon/lat degrees in the same order |
| `max_features` | `200` |
| `fields` | `"full"`. `"engineering"` for `stormwater`, `wastewater`, `water_supply` and `water_supply_bulk` (pipes, manholes): it drops raw council fields and keeps geometry, id and Landware-derived (`_lw_`) properties. Say which was used |

   - A side over 5,000 m is refused. Cut the box to 5,000 m or less, centred on `site.centroid_nztm`, and list the cut under Not checked.
   - No `bbox_nztm` on the parcel (see `geometry_note`): use `site.centroid_nztm` plus or minus 100 m.
   - Error `source_bbox_span` or `raster_layer_sampling_span`: shrink the box once and retry. Any other error: report its `error` and `message` under Not checked.
   - Never raise `max_features` or the box to get more rows.
4. **Answer.** Use the output below. Show at most 25 rows, nearest the box centre first (the tool's order). State the total returned and how many are not shown. If `partial` or `truncated` is true, or `is_degraded` is true, say so above the table (with `held_back` when present) and list it under Not checked.
   - `ok`: the table.
   - `no_intersection`: `None mapped in the layers checked`. No provenance comes back: take layer and council from the call, and write `date not returned`.
   - `query_failed`: the result's `message`, under Not checked. Never read it as empty.
5. **Map.** Map asked for: call `landware_map` with `address`, `address_id` or `lon` with `lat` from step 1, and `topic` one of `site`, `flood`, `planning`, `hazards`, `water`, `wastewater`, `stormwater`, `services`, `transport`, `ecology`. Pass `categories` with the matched `category` to isolate the layer; on `invalid_categories` repeat without it and say the map shows the whole topic. No matching topic: say so and offer the table or a file.
6. **File.** File asked for: call `landware_export` with `format` one of `dxf` (zip), `pdf` or `marks_csv` (survey marks only), `layers` as `[{"short_code": ..., "layer_id": ...}]` from `site.categories`, and `terrain_mode: "contours"` for contours. Never paste raw GeoJSON into the answer.
7. **Many sites.** One site at a time, steps 1 to 4, one combined table with a `Site` column. Stop at 10 sites and ask before going on.

## Output

Markdown, these headings exactly:

```
# {layer name}: {address or place}
{n} features · {council} · {retrieved date}
{table}
## Source
## Not checked
```

| Part | Content |
|---|---|
| `{layer name}` | the layer's `name` from `landware_layers`, else the `category` |
| `{n}` | features returned, from `data.features` |
| `{retrieved date}` | date of `provenance.retrieved_at`; add `data_age` when present |
| Table | the layer's own key fields from `properties`, at most 6 columns, values unchanged |
| `## Source` | `provenance.layer`, `provenance.source`, `provenance.council`, `provenance.licence`, `provenance.deep_link`; one block per site when many |
| `## Not checked` | per RULES.md rule 4 |

Close with the line from RULES.md rule 8.
