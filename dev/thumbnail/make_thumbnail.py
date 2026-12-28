"""Draw the catalog thumbnail, previews and guide images from made-up sightings on MEP-DEV regions.

The mock test case maps the Mara North conservancies that ship with ext-mnc, and those stay out of
published images. So the images are drawn here instead: the regions are the eight 2005-2010
"Mara Census Blocks" of the MEP-DEV test EarthRanger (recorded by subject-occupancy-roi's
``dev/fixtures/record_mep_dev_regions.py`` into ``mara-census-blocks.parquet``), and the sightings
and incidents are made up (seeded): elephant herds gathered around a few spots in the
"Mara North" block, and incidents scattered over it.

The maps are drawn by the workflow's own steps, read from ``spec.yaml`` (unpacking, herd size
bands, cluster circles, colours, layers, base maps, map), so the images follow the spec's styling.
Writes:

- ``resources/thumbnail.png`` and ``docs/assets/herd-size-map.png``: the elephant herd size map;
- ``resources/preview-incidents.png``: the wildlife incident map;
- ``docs/assets/summary-tables.png`` and ``resources/preview-tables.png``: two tables of the
  ``mock`` case, which has to have been run first
  (``bash dev/pytest-cli.sh mnc_wildlife_report --case mock --mock-only``).

From the repo root, after compiling:

    pixi run --manifest-path ecoscope-workflows-mnc-wildlife-report-workflow/pixi.toml \\
        python dev/thumbnail/make_thumbnail.py
"""

from __future__ import annotations

import importlib
import pkgutil
import re
import tempfile
import uuid
from pathlib import Path

import geopandas as gpd
import numpy as np
import pandas as pd
import yaml
from shapely.geometry import Point

SEED = 20261226
HERE = Path(__file__).resolve().parent
ROOT = HERE.parent.parent
BLOCKS = HERE / "mara-census-blocks.parquet"
MOCK_RESULTS = Path("/tmp/workflow-test-results") / "mnc_wildlife_report" / "mock"
BLOCK = "Mara North"
# Spots (lon, lat) inside the Mara North block where the made-up herds gather.
SPOTS = [
    (35.105, -1.290),
    (35.160, -1.235),
    (35.205, -1.160),
    (35.085, -1.205),
    (35.135, -1.180),
]
MAX_PNG_BYTES = 1_000_000
REF = re.compile(r"^\$\{\{\s*workflow\.(\w+)\.return\s*\}\}$")


# --- made-up events --------------------------------------------------------------------------


def _event(rng, event_type, details, where, day):
    when = pd.Timestamp("2026-08-01", tz="Africa/Nairobi") + pd.Timedelta(
        days=day, hours=8
    )
    return {
        "id": str(uuid.UUID(int=int(rng.integers(0, 2**63)))),
        "time": when,
        "time_date": when.date(),
        "event_type": event_type,
        "event_details": details,
        "geometry": Point(where),
    }


def made_up_events(area) -> gpd.GeoDataFrame:
    rng = np.random.default_rng(SEED)
    rows = []
    for i in range(70):
        spot = np.array(SPOTS[i % len(SPOTS)])
        where = spot + rng.normal(0, 0.012, size=2)
        size = int(rng.choice([1, 2, 3, 4, 6, 8, 10, 14, 18, 25, 40]))
        herd = (
            "Bachelor"
            if size < 3
            else str(rng.choice(["Mixed", "Mixed", "Female + Calf"]))
        )
        rows.append(
            _event(
                rng,
                "elephant_sighting_rep",
                {"Herd size": size, "Herd Demographic": herd},
                where,
                int(rng.integers(0, 30)),
            )
        )
    x0, y0, x1, y1 = area.bounds
    kinds = {
        "snare_rep": 14,
        "fire_rep": 4,
        "wildlife_carcass_rep": 8,
        "wildlife_injury_rep": 5,
        "wildlife_treatment_rep": 2,
    }
    for kind, n in kinds.items():
        placed = 0
        while placed < n:
            p = (rng.uniform(x0, x1), rng.uniform(y0, y1))
            if area.contains(Point(p)):
                rows.append(
                    _event(
                        rng,
                        kind,
                        {"Species": "Zebra- Plains"} if "wildlife" in kind else {},
                        p,
                        int(rng.integers(0, 30)),
                    )
                )
                placed += 1
    return gpd.GeoDataFrame(rows, crs=4326)


# --- the workflow's own steps ----------------------------------------------------------------


def _task_index() -> dict:
    index: dict = {}
    for package in (
        "ecoscope.platform.tasks",
        "ecoscope_workflows_ext_custom.tasks",
        "ecoscope_workflows_ext_mnc.tasks",
    ):
        root = importlib.import_module(package)
        for info in pkgutil.walk_packages(root.__path__, package + "."):
            try:
                module = importlib.import_module(info.name)
            except Exception:
                continue
            for name, value in vars(module).items():
                if callable(value) and getattr(value, "__module__", "").startswith(
                    package
                ):
                    index.setdefault(name, value)
    return index


class Steps:
    def __init__(self) -> None:
        from wt_task import task

        spec = yaml.safe_load((ROOT / "spec.yaml").read_text())
        self.steps = {s["id"]: s for s in spec["workflow"] if "id" in s}
        self.tasks = _task_index()
        self.task = task
        self.results: dict = {}

    def _func(self, name: str):
        if "." in name:
            module, _, attr = name.rpartition(".")
            return getattr(importlib.import_module(module), attr)
        return self.tasks[name]

    def _resolve(self, value):
        if isinstance(value, str) and (m := REF.match(value)):
            return self.results[m.group(1)]
        if isinstance(value, list):
            return [self._resolve(v) for v in value]
        if isinstance(value, dict):
            return {k: self._resolve(v) for k, v in value.items()}
        return value

    def run(self, step_id: str, **override):
        step = self.steps[step_id]
        partial = {
            k: v for k, v in (step.get("partial") or {}).items() if k not in override
        }
        kwargs = {k: self._resolve(v) for k, v in partial.items()} | override
        out = self.task(self._func(step["task"])).validate().call(**kwargs)
        self.results[step_id] = out
        return out

    def chain(self, *step_ids: str, static=None) -> str:
        for step_id in step_ids:
            if step_id.endswith("_map_layers"):
                # No parcels layer: the parcels are Mara North's own shapes.
                self.run(step_id, static_layers=static)
            else:
                self.run(step_id)
        return self.results[step_ids[-1]]


# --- screenshots -----------------------------------------------------------------------------


def shrink(path: Path) -> None:
    """Keep a large map picture at 2560 x 1440 but on 256 colours: about a quarter of the bytes.

    Satellite imagery makes a full-colour PNG 3-4 MB. Small pictures (tables) are left as they are.
    """
    from PIL import Image

    if path.stat().st_size <= MAX_PNG_BYTES:
        return
    with Image.open(path) as src:
        im = src.convert("RGB")
    im.quantize(colors=256, method=Image.Quantize.FASTOCTREE).save(path, optimize=True)


def screenshot(
    html: str, out: Path, width: int = 1600, height: int = 900, wait_ms: int = 20000
) -> None:
    """2560 x 1440 at a scale of 1.6; a page at 1280 x 720 leaves an unloaded strip of tiles."""
    from playwright.sync_api import sync_playwright

    out.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as tmp:
        page_path = Path(tmp) / "page.html"
        page_path.write_text(html)
        with sync_playwright() as p:
            browser = p.chromium.launch()
            page = browser.new_page(
                viewport={"width": width, "height": height}, device_scale_factor=1.6
            )
            page.goto(page_path.as_uri())
            page.wait_for_timeout(wait_ms)
            page.screenshot(path=str(out))
            browser.close()
    shrink(out)
    print(f"wrote {out.relative_to(ROOT)}")


def tables_page() -> str:
    """Two of the mock case's tables side by side."""
    parts = []
    for name, title in [
        ("wildlife_incidents_per_type", "Wildlife Incidents per Type"),
        ("elephant_sightings_per_herd_type", "Elephant Sightings per Herd Type"),
    ]:
        df = pd.read_csv(MOCK_RESULTS / f"{name}.csv")
        parts.append(
            f"<section><h2>{title}</h2>{df.to_html(index=False, border=0, na_rep='')}</section>"
        )
    style = """
      body { font: 15px/1.4 -apple-system, 'Segoe UI', Roboto, sans-serif; color: #1f2933;
             background: #f4f6f3; margin: 0; padding: 40px; display: flex; gap: 40px; }
      section { background: #fff; border-radius: 8px; padding: 20px 24px; flex: 1;
                box-shadow: 0 1px 3px rgba(0,0,0,.08); }
      h2 { font-size: 18px; margin: 0 0 12px; }
      table { border-collapse: collapse; width: 100%; }
      th { text-align: left; font-weight: 600; border-bottom: 2px solid #d9dee3; padding: 8px 10px; }
      td { border-bottom: 1px solid #eceff1; padding: 7px 10px; font-variant-numeric: tabular-nums; }
    """
    return f"<html><head><meta charset='utf-8'><style>{style}</style></head><body>{''.join(parts)}</body></html>"


def main() -> None:
    blocks = gpd.read_parquet(BLOCKS)
    block = blocks[blocks["name"] == BLOCK]
    events = made_up_events(block.union_all())
    print(
        f"{len(events)} made-up events: {events['event_type'].value_counts().to_dict()}"
    )

    steps = Steps()
    steps.run("configure_base_maps")
    steps.results["name_conservancy_boundary"] = blocks.rename(
        columns={"name": "Conservancy"}
    )
    boundary = steps.run("create_conservancy_layer")
    steps.results["filter_mara_north"] = block
    steps.run("zoom_to_envelope", expansion_factor=1.15)
    view = steps.run("gdf_image_extent")
    # The view suits a half-width dashboard widget; a full-size picture is one level closer.
    steps.results["gdf_image_extent"] = view.model_copy(update={"zoom": view.zoom + 1})
    steps.results["extract_event_date"] = events

    herds = steps.chain(
        "elephant_events",
        "elephant_normalized",
        "elephant_fields_named",
        "elephant_unpacked",
        "elephant_columns",
        "elephant_typed",
        "elephant_counts",
        "elephant_banded",
        "elephant_sized",
        "elephant_herds_located",
        "elephant_herd_circles",
        "elephant_herd_size_map_layers",
        "draw_elephant_herd_size_map",
        static=[boundary],
    )
    screenshot(herds, ROOT / "resources" / "thumbnail.png")
    screenshot(herds, ROOT / "docs" / "assets" / "herd-size-map.png")

    incidents = steps.chain(
        "incident_events",
        "incident_normalized",
        "incident_unpacked",
        "incident_named",
        "incident_details",
        "incident_columns",
        "incident_colored",
        "incident_located",
        "incident_points",
        "incident_map_layers",
        "draw_incident_map",
        static=[boundary],
    )
    screenshot(incidents, ROOT / "resources" / "preview-incidents.png")

    if (MOCK_RESULTS / "wildlife_incidents_per_type.csv").exists():
        tables = tables_page()
        screenshot(
            tables,
            ROOT / "docs" / "assets" / "summary-tables.png",
            height=400,
            wait_ms=500,
        )
        screenshot(
            tables, ROOT / "resources" / "preview-tables.png", height=400, wait_ms=500
        )
    else:
        print(
            f"no mock results in {MOCK_RESULTS}: run the mock case first for the table images"
        )


if __name__ == "__main__":
    main()
