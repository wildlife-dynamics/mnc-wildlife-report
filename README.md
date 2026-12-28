# MNC Wildlife Report

![Elephant herd sizes from made-up sightings](resources/thumbnail.png)

*Elephant herd sizes from made-up sightings. Every image in this repository is made from synthetic
data, not from Mara North Conservancy's sightings.*

Wildlife sightings and incidents in Mara North Conservancy, from the events recorded in
EarthRanger: snares, fires, carcasses, injuries and treatments; elephant and buffalo herds by size
and type; lion prides; leopard and cheetah individuals; and giraffe, hartebeest and rhino
sightings, on maps and tables on one dashboard.

Documentation: **[wildlife-dynamics.github.io/mnc-wildlife-report](https://wildlife-dynamics.github.io/mnc-wildlife-report/)**
(User Guide and Troubleshooting).

## What it produces

| Widget | What it shows |
|---|---|
| **Wildlife Incident Map** | Snares, fires, carcasses, injured wildlife and veterinary treatments, one colour per type |
| **Wildlife Incidents per Type** | How many of each |
| **Wildlife Incidents** | One row per incident: date, type, species and the key details from its form |
| **Elephant / Buffalo Herd Size Map** | A circle per herd, labelled with its size. Herds whose circles touch merge into one circle labelled with their total, and split again as you zoom in |
| **Elephant / Buffalo Herd Sizes** | Sightings per herd size band, as a bar chart |
| **Elephant / Buffalo Herd Type Map** | Sightings coloured by herd type: Mixed, Bachelor, Female + Calf, Unspecified |
| **Elephant / Buffalo Sightings per Herd Type** | Sightings and average herd size per herd type |
| **Lion Sightings Map**, **Lion Sightings per Pride** | Sightings coloured by pride; sightings and average group size per pride |
| **Leopard / Cheetah Sightings Map**, **… per Individual** | Sightings coloured by the individual seen; sightings and average group size per individual |
| **Giraffe / Hartebeest Sightings Map**, **… per Day** | Sightings, and the animals counted, per day |
| **Rhino Sightings Map**, **Rhino Sightings per Day** | Where and when rhinos were seen |

The herd size bands are fixed, so one month compares with the next:

| Species | Bands |
|---|---|
| Elephant | 1, 2–5, 6–10, 11–20, 21–50, 51+ |
| Buffalo | 1, 2–10, 11–50, 51–200, 201–500, 501+ |

Dates are counted in the time zone chosen on the form (Africa/Nairobi for Mara North). Events
without a location count in the tables and are left off the maps.

**Downloads.** Each table has a download button in its widget, and the dashboard's Files list
offers every table as a CSV and every map and chart as a PNG:

| File | Contents |
|---|---|
| `wildlife_incidents_map.png` | Wildlife Incident Map |
| `wildlife_incidents.csv`, `wildlife_incidents_per_type.csv` | The incident tables |
| `elephant_herd_size_map.png`, `elephant_herd_size_chart.png`, `elephant_herd_type_map.png` | The elephant maps and chart |
| `elephant_sightings_per_herd_type.csv` | Elephant Sightings per Herd Type |
| `buffalo_herd_size_map.png`, `buffalo_herd_size_chart.png`, `buffalo_herd_type_map.png` | The buffalo maps and chart |
| `buffalo_sightings_per_herd_type.csv` | Buffalo Sightings per Herd Type |
| `lion_sightings_map.png`, `lion_sightings_per_pride.csv` | Lion |
| `leopard_sightings_map.png`, `leopard_sightings_per_individual.csv` | Leopard |
| `cheetah_sightings_map.png`, `cheetah_sightings_per_individual.csv` | Cheetah |
| `giraffe_sightings_map.png`, `giraffe_sightings_per_day.csv` | Giraffe |
| `hartebeest_sightings_map.png`, `hartebeest_sightings_per_day.csv` | Hartebeest |
| `rhino_sightings_map.png`, `rhino_sightings_per_day.csv` | Rhino |

The results folder (`ECOSCOPE_WORKFLOWS_RESULTS`) also holds each map, chart and table as HTML. A
species or incident type with nothing recorded in the period leaves its widgets empty; the rest of
the report still runs.

![Wildlife incidents from made-up data](resources/preview-incidents.png)

![Incidents per type and elephant herd types from the mock test case](resources/preview-tables.png)

## Requirements

- An EarthRanger data source for Mara North Conservancy, with read access to these event types:
  `elephant_sighting_rep`, `buffalo_sighting_rep`, `lion_sighting_rep`, `leopardsightingrep`,
  `cheetah_sighting_rep`, `giraffe_sighting`, `hartebeest_sighting`, `rhino_sighting_rep`,
  `snare_rep`, `fire_rep`, `wildlife_carcass_rep`, `wildlife_injury_rep` and
  `wildlife_treatment_rep`.

## Quick start

1. In Ecoscope, add this repository as a workflow template:
   `https://github.com/wildlife-dynamics/mnc-wildlife-report.git`
2. Open **MNC Wildlife Report** and fill in the form:

   | Card | Field | What to enter |
   |---|---|---|
   | Workflow Details | Workflow Name *(required)* | A name for this run, e.g. `Wildlife report, October 2026` |
   | | Workflow Description | Optional notes |
   | Time Range | Since, Until *(required)* | The first and last day to report on |
   | | Timezone | Africa/Nairobi. Dates are counted in this time zone; left empty, in UTC |
   | Connect to EarthRanger | Data Source *(required)* | Your Mara North EarthRanger data source |

3. Click **Submit**.

The [User Guide](https://wildlife-dynamics.github.io/mnc-wildlife-report/user-guide.html) has each
step in detail and explains every map and table.

## How the numbers are worked out

1. Load the Mara North conservancy boundaries and the parcels across the river, which ship with
   `ecoscope-workflows-ext-mnc`.
2. Fetch the thirteen event types in the time range, in every state (new, active, resolved),
   including events without a location. Form fields are named by their titles on the EarthRanger
   form and choices by their names (`process_events_details`).
3. **Incidents:** each incident's key fields go into one Details column
   (`combine_columns_as_text`): snares (number found, status, planned action), fires (status,
   direction, cause), carcasses (suspected cause, visible injury), injuries (type, age, severity,
   action taken), treatments (vet, prognosis), and any comments, cut to 160 characters.
4. **Elephant and buffalo:** a herd type left empty is *Unspecified*. The herd size is put in its
   band (`label_value_bands`); sightings with no herd size count in the herd type table but are
   left out of the herd size chart and map. On the herd size map
   (`create_clustered_labeled_scatterplot_layer`, `draw_cluster_map`), each herd is a circle
   labelled with its size; circles that would touch on screen merge into one labelled with the
   sum, and split again as you zoom in. A herd seen twice adds up twice.
5. **Lion, leopard and cheetah:** a pride or individual left empty, or recorded as "Other
   (specify in comments)", is *Unknown*. Colours go to the prides and individuals in alphabetical
   order, with Unknown always grey.
6. **Giraffe and hartebeest:** sightings per day and the sum of their total counts. A group seen
   twice in a day is counted twice.
7. **Rhino:** Mara North's rhino sightings carry no form fields, so only the date and place are shown.

Counts and group sizes are whole numbers; a number left empty on a form stays blank and is left
out of averages.

## Development

The workflow package (`ecoscope-workflows-mnc-wildlife-report-workflow/`) is generated from
[`spec.yaml`](spec.yaml). After editing the spec, recompile and commit the result:

```bash
pixi run --manifest-path pixi.toml --locked bash -c "./dev/recompile.sh --update"
```

It runs on `ecoscope-platform` 2.52.0, `ecoscope-workflows-ext-custom` 0.4.2 (the bar charts, the
whole numbers and the PNG export) and `ecoscope-workflows-ext-mnc` 2.0.0 (the map layers, the herd
size map, the herd size bands and the incident details). `pydeck` is listed in the spec only so
that ext-custom's copy comes from conda-forge.

### Test cases

[`test-cases.yaml`](test-cases.yaml) has three:

- **`mock`**: offline, no EarthRanger. It replays made-up sightings and incidents from
  `dev/mock-io/`, written by [`dev/fixtures/build_mock_fixtures.py`](dev/fixtures/build_mock_fixtures.py)
  (seeded; July to September 2026, with made-up pride and animal names).
- **`mock-utc`**: the same data with no time zone (UTC dates).
- **`mnc-live`**: the real events, through a data source named `mnc`. For checks on your own
  machine only.

CI runs the two mock cases on Linux, macOS and Windows.

```bash
bash dev/pytest-cli.sh mnc_wildlife_report --all --mock-only
# rebuild the made-up events
pixi run --manifest-path ecoscope-workflows-mnc-wildlife-report-workflow/pixi.toml \
    python dev/fixtures/build_mock_fixtures.py
```

The thumbnail (`resources/thumbnail.png`), the catalog preview images (`resources/preview-*.png`)
and the images in `docs/assets/` are drawn by
[`dev/thumbnail/make_thumbnail.py`](dev/thumbnail/make_thumbnail.py). The maps run the spec's own
steps on made-up herds and incidents over the Mara census blocks of the MEP-DEV test EarthRanger,
so no image shows Mara North's boundaries or sightings; the tables come from the `mock` case, so
run that first:

```bash
bash dev/pytest-cli.sh mnc_wildlife_report --case mock --mock-only
pixi run --manifest-path ecoscope-workflows-mnc-wildlife-report-workflow/pixi.toml \
    python dev/thumbnail/make_thumbnail.py
```

## License

[BSD 3-Clause](LICENSE)
