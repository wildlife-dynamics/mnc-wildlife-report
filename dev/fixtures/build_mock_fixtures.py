"""Build the synthetic wildlife events that mock-IO test runs use.

With ``mock_io: true``, ``dev/pytest-cli.sh`` serves the parquet file written here in place of both
EarthRanger steps, ``get_events`` and ``process_events_details``, so a run never calls EarthRanger.
The events are written as ``process_events_details`` returns them: ``event_details`` keyed by the
field titles on the EarthRanger forms and choice fields as their names, the way Mara North's forms
send them (checked in December 2026). Numbers typed into the forms are numbers; a few are left
empty, as on the real forms.

Everything in it is made up (seeded, so a rebuild writes the same data), from 1 July to
30 September 2026 in Nairobi time, with made-up pride and animal names. Locations fall around
Mara North; the map layers themselves ship with ext-mnc.

- Elephant and buffalo sightings with herd sizes across every band (one buffalo herd of 2,000),
  herd types (some left empty), and a few with no herd size or no location.
- Lion, leopard and cheetah sightings with prides and named individuals, some "Unknown" or
  "Other (specify in comments)".
- Giraffe and hartebeest counts, and one rhino sighting with an empty form, as on the real site.
- Snares, fires, carcasses, injuries and treatments with their key fields and comments. One
  carcass has no location.

The thumbnail, the preview images and the screenshots in ``docs/assets`` are drawn over a MEP-DEV
feature group, not the Mara North layers. The test cases in ``test-cases.yaml`` cover these dates;
change both together.

From the repo root, after compiling:

    pixi run --manifest-path ecoscope-workflows-mnc-wildlife-report-workflow/pixi.toml \\
        python dev/fixtures/build_mock_fixtures.py
"""

from __future__ import annotations

import uuid
from pathlib import Path

import geopandas as gpd
import numpy as np
import pandas as pd

SEED = 20260703
MOCK_IO = Path(__file__).resolve().parent.parent / "mock-io"
EVENTS = MOCK_IO / "wildlife-events.example-return.parquet"

TZ = "Africa/Nairobi"
FIRST_DAY = pd.Timestamp("2026-07-01")
LAST_DAY = pd.Timestamp("2026-09-30")
DAYS = (LAST_DAY - FIRST_DAY).days + 1

# Rough extent (lon/lat) of Mara North and its edges.
AREA = (35.02, -1.30, 35.24, -1.13)
HERD_TYPES = {"Mixed": 9, "Bachelor": 5, "Female + Calf": 3}
BEHAVIOURS = {"Resting": 8, "Moving": 4, "Feeding": 3, "Hunting": 1, "Playing": 1}
PRIDES = {
    "Pride A": 9,
    "Pride B": 7,
    "Pride C": 3,
    "Pride D": 1,
    "Unknown": 1,
    "Other (specify in comments)": 1,
}
LEOPARDS = {
    "Asha": 6,
    "Baraka": 3,
    "Imani": 2,
    "Unknown": 1,
    "Other (specify in comments)": 1,
}
CHEETAHS = {"Zuri": 6, "Jabari": 3, "Neema": 2, "Tumaini": 2, "Unknown": 1}
CARCASS_SPECIES = {
    "Zebra- Plains": 4,
    "Elephant": 2,
    "Buffalo": 2,
    "Impala": 2,
    "Spotted hyena": 1,
}
INJURY_SPECIES = {"Elephant": 3, "Zebra- Plains": 2, "Giraffe- Masai": 2}


def _pick(rng: np.random.Generator, weights: dict[str, int]) -> str:
    names = list(weights)
    p = np.array(list(weights.values()), dtype=float)
    return str(rng.choice(names, p=p / p.sum()))


def _point(rng: np.random.Generator) -> tuple[float, float]:
    x0, y0, x1, y1 = AREA
    return float(rng.uniform(x0, x1)), float(rng.uniform(y0, y1))


def _when(rng: np.random.Generator) -> pd.Timestamp:
    day = FIRST_DAY + pd.Timedelta(days=int(rng.integers(0, DAYS)))
    # Game drives: mostly mornings and late afternoons.
    hour = int(rng.choice([6, 7, 8, 9, 10, 11, 16, 17, 18]))
    return day + pd.Timedelta(hour * 60 + int(rng.integers(0, 60)), unit="min")


def _event(rng, event_type, details, where="here", category="monitoring"):
    when = _when(rng).tz_localize(TZ).tz_convert("UTC")
    where = _point(rng) if where == "here" else where
    return {
        "id": str(uuid.UUID(int=int(rng.integers(0, 2**63)))),
        "time": when,
        "event_type": event_type,
        "event_category": category,
        "reported_by": {"name": "Wildlife Team"},
        "serial_number": 0,
        "created_at": when + pd.Timedelta(int(rng.integers(1, 90)), unit="min"),
        "event_details": details,
        "patrols": [],
        "lon": where[0] if where else None,
        "lat": where[1] if where else None,
    }


def _elephants(rng) -> list[dict]:
    rows = []
    sizes = (
        [1] * 12
        + [2, 3, 4, 5] * 5
        + [6, 8, 10] * 5
        + [12, 15, 18, 20] * 3
        + [25, 30, 45, 60, 200]
    )
    for i, size in enumerate(rng.permutation(sizes)):
        size = int(size)
        males = int(rng.integers(0, size + 1)) if size < 6 else int(rng.integers(0, 4))
        calves = int(rng.integers(0, max(1, size // 4) + 1)) if size > 2 else 0
        details = {
            "Herd size": size,
            "Herd Demographic": "Bachelor" if size == 1 else _pick(rng, HERD_TYPES),
            "Male": males,
            "Female": max(0, size - males - calves),
            "Subadult": 0,
            "< 1 year": calves,
            "Comments": str(rng.choice(["Feeding", "Resting", "Moving", ""])),
        }
        if i in (5, 17, 33):
            del details["Herd Demographic"]
        if i in (9, 40):
            del details["Herd size"]
        rows.append(
            _event(rng, "elephant_sighting_rep", details, None if i == 21 else "here")
        )
    return rows


def _buffalo(rng) -> list[dict]:
    rows = []
    sizes = (
        [1, 2, 3, 5] * 4
        + [8, 12, 20, 40] * 2
        + [60, 100, 150, 200] * 2
        + [250, 300, 300, 400, 500] * 2
        + [2000]
    )
    for i, size in enumerate(rng.permutation(sizes)):
        details = {
            "Herd Size": int(size),
            "Herd Demographic": "Bachelor" if size < 4 else _pick(rng, HERD_TYPES),
            "Comment": str(rng.choice(["Grazing", "Resting", "Estimate", ""])),
        }
        if i == 7:
            del details["Herd Demographic"]
        rows.append(_event(rng, "buffalo_sighting_rep", details))
    return rows


def _cats(rng, event_type, n, field, names, max_group) -> list[dict]:
    rows = []
    for i in range(n):
        group = int(rng.integers(1, max_group + 1))
        details = {
            field: _pick(rng, names),
            "Group Size": group,
            "Behavior": _pick(rng, BEHAVIOURS),
            "Female": int(rng.integers(0, group + 1)),
            "Male": int(rng.integers(0, 2)),
            "Young": int(rng.integers(0, 3)),
        }
        if i == 4:
            del details[field]
        if i == 6:
            del details["Group Size"]
        rows.append(
            _event(
                rng,
                event_type,
                details,
                None if (event_type == "lion_sighting_rep" and i == 11) else "here",
            )
        )
    return rows


def _counts(rng, event_type, n, total_range) -> list[dict]:
    rows = []
    for _ in range(n):
        total = int(rng.integers(*total_range))
        calves = int(rng.integers(0, max(1, total // 5) + 1))
        juveniles = int(rng.integers(0, max(1, total // 4) + 1))
        details = {
            "Total count": total,
            "Number of adults": max(0, total - calves - juveniles),
            "Number of juveniles": juveniles,
            "Number of calves": calves,
        }
        rows.append(_event(rng, event_type, details))
    return rows


def _incidents(rng) -> list[dict]:
    rows = []
    for i in range(12):
        rows.append(
            _event(
                rng,
                "snare_rep",
                {
                    "Number of Snares Found": int(rng.choice([1, 1, 1, 2, 3, 5])),
                    "Status": "Set" if i % 3 else "Unset",
                    "Planned Action": "Remove" if i % 4 else "Ambushed",
                    "Comments": str(
                        rng.choice(
                            [
                                "Along the river",
                                "Near the eastern road",
                                "Collected and taken to HQ",
                                "",
                            ]
                        )
                    ),
                },
                category="security",
            )
        )
    for cause in ["Fire Break", "Control Burn", "Arson", "Other"]:
        rows.append(
            _event(
                rng,
                "fire_rep",
                {
                    "Status": "Active",
                    "Direction Fire is Moving": str(
                        rng.choice(["West", "Southwest", "North"])
                    ),
                    "Cause": cause,
                },
                category="security",
            )
        )
    for i in range(8):
        rows.append(
            _event(
                rng,
                "wildlife_carcass_rep",
                {
                    "Species": _pick(rng, CARCASS_SPECIES),
                    "Suspected Cause": str(
                        rng.choice(["Natural death", "Unknown", "Predation", "Snare"])
                    ),
                    "Visible Injury": str(rng.choice(["None", "Neck", "Hind leg"])),
                    "Comments": (
                        "Found by the morning patrol near the river crossing; the carcass was several days old "
                        "and had been partly eaten by hyenas and vultures before the team arrived on site"
                        if i == 2
                        else ""
                    ),
                },
                None if i == 5 else "here",
                category="monitoring",
            )
        )
    for _ in range(5):
        rows.append(
            _event(
                rng,
                "wildlife_injury_rep",
                {
                    "Species": _pick(rng, INJURY_SPECIES),
                    "Injury Type": str(rng.choice(["Limbs", "Neck", "Head"])),
                    "Injury Age": str(
                        rng.choice(
                            [
                                "Fresh (within last 2 days)",
                                "Within the last week",
                                "Unknown",
                            ]
                        )
                    ),
                    "Severity": str(rng.choice(["Limping, but mobile", "Minor"])),
                    "Action Taken": "Reported to the management",
                },
            )
        )
    for species, prognosis in [("Elephant", "Good"), ("Zebra- Plains", "Fair")]:
        rows.append(
            _event(
                rng,
                "wildlife_treatment_rep",
                {
                    "Species": species,
                    "Vet Attending": "Vet A",
                    "Vet Prognosis": prognosis,
                    "Comments": "Snare removed and wound treated",
                },
            )
        )
    return rows


def main() -> None:
    rng = np.random.default_rng(SEED)
    rows = (
        _elephants(rng)
        + _buffalo(rng)
        + _cats(rng, "lion_sighting_rep", 70, "Pride", PRIDES, 12)
        + _cats(rng, "leopardsightingrep", 22, "Individuals Present", LEOPARDS, 2)
        + _cats(rng, "cheetah_sighting_rep", 30, "Individuals Present", CHEETAHS, 4)
        + _counts(rng, "giraffe_sighting", 20, (5, 30))
        + _counts(rng, "hartebeest_sighting", 5, (2, 12))
        + [_event(rng, "rhino_sighting_rep", {})]
        + _incidents(rng)
    )
    frame = pd.DataFrame(rows).sort_values("time", ignore_index=True)
    located = frame["lon"].notna()
    geometry = gpd.GeoSeries([None] * len(frame), crs="EPSG:4326")
    geometry[located] = gpd.points_from_xy(
        frame.loc[located, "lon"], frame.loc[located, "lat"]
    )
    events = gpd.GeoDataFrame(
        frame.drop(columns=["lon", "lat"]), geometry=geometry, crs="EPSG:4326"
    )
    MOCK_IO.mkdir(parents=True, exist_ok=True)
    events.to_parquet(EVENTS)

    counts = events.groupby("event_type").size().to_dict()
    print(
        f"Wrote {len(events)} events {counts}, {int((~located).sum())} without a location, "
        f"to {EVENTS} ({EVENTS.stat().st_size / 1e3:.0f} kB)"
    )


if __name__ == "__main__":
    main()
