"""Make atlas_land.json, the coastlines the `atlas` device draws, from Natural Earth's 1:50m land (public domain).

  uv run --no-project python studio/atlas_land.py ne_50m_land.geojson

The source is ne_50m_land.geojson (naturalearthdata.com, public domain). Each outer ring becomes one flat list of
whole numbers in hundredths of a degree: the first longitude and latitude, then the step to each next point. Land
only: no country borders are in it, so a film never has to take a side on one.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path


def main(source: str) -> None:
    rings = []
    for feature in json.loads(Path(source).read_text(encoding="utf-8"))["features"]:
        shape = feature["geometry"]
        polygons = (
            [shape["coordinates"]]
            if shape["type"] == "Polygon"
            else shape["coordinates"]
        )
        for polygon in polygons:
            points: list[tuple[int, int]] = []
            for lon, lat, *_ in polygon[0]:
                point = (round(lon * 100), round(lat * 100))
                if not points or point != points[-1]:
                    points.append(point)
            if len(points) < 4:
                continue
            flat = [*points[0]]
            for before, after in zip(points, points[1:]):
                flat += [after[0] - before[0], after[1] - before[1]]
            rings.append(flat)
    rings.sort(key=len, reverse=True)
    out = Path(__file__).resolve().parent / "atlas_land.json"
    text = json.dumps(
        {
            "source": "Natural Earth 1:50m land, public domain",
            "unit": "0.01 degree",
            "rings": rings,
        },
        separators=(",", ":"),
    )
    out.write_bytes((text + "\n").encode("utf-8"))
    print(f"{out.name}: {len(rings)} rings, {len(text) // 1024} KB")


if __name__ == "__main__":
    main(sys.argv[1])
