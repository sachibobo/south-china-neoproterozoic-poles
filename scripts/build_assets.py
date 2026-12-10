#!/usr/bin/env python3
"""Build GPlates-derived geometry assets for the South China Neoproterozoic pole viewer.

Requires pygplates 1.0+ (local venv: ~/pygplates_venv/bin/python).
Inputs:
  - Li, Liu & Ernst (2023) 2000-540 Ma full-plate GPlates supplementary files
  - data/south_china_poles_1000_539.csv

Outputs (assets/):
  - coastlines_present.json : present-day global continental outlines (0 Ma)
  - south_china_present.json : South China block (plate 602) outline, present day
  - coastlines_recon.json : global outlines reconstructed at each pole age snapshot
  - south_china_recon.json : plate 602 reconstructed at each pole age snapshot
  - poles.json : pole table incl. reported / reconstructed coordinates and correction flags
"""
from __future__ import annotations

import csv
import json
import math
import os
from pathlib import Path

import pygplates

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
ASSETS = ROOT / "assets"
CSV_PATH = ROOT / "data" / "south_china_poles_1000_539.csv"
DEFAULT_GDIR = Path(
    "/Users/sachi/Downloads/"
    "Supplementary Material 10 – GPlates project files for the two alternative "
    "global 2000–540 Ma full-plate animations with associated geotectonic databases"
)
SC_PLATE_ID = 602  # South China (Li et al. 2023 model)
COAST_STEP = 3
COAST_DECIMALS = 2
SOURCE = (
    "Li, Liu & Ernst (2023) Earth-Science Reviews 238:104336, "
    "doi:10.1016/j.earscirev.2023.104336; 2000-540 Ma full-plate GPlates model "
    "(90E scenario). Continental_outlines.shp."
)


def norm_lon(lon: float) -> float:
    return (lon + 180.0) % 360.0 - 180.0


def geom_to_segments(geom, step: int = COAST_STEP):
    """Return antimeridian-safe [lon, lat] line segments from a spherical geometry."""
    try:
        pts = list(geom.get_points())
    except AttributeError:
        try:
            pts = list(geom.get_exterior_ring_points())
        except AttributeError:
            return []
    pts = pts[::step]
    ll = [[round(norm_lon(p.to_lat_lon()[1]), COAST_DECIMALS),
           round(p.to_lat_lon()[0], COAST_DECIMALS)] for p in pts]
    segs, cur = [], []
    for a, b in zip(ll, ll[1:]):
        if abs(b[0] - a[0]) > 180:
            if len(cur) > 1:
                segs.append(cur)
            cur = [b]
        else:
            cur.append(b)
    if len(cur) > 1:
        segs.append(cur)
    return [s for s in segs if len(s) >= 2]


def feature_collection_to_fc(features, name_filter=None):
    out = []
    for f in features:
        name = f.get_name() or ""
        if name_filter and not name_filter(name):
            continue
        geom = f.get_geometry()
        if geom is None:
            continue
        segs = geom_to_segments(geom)
        if not segs:
            continue
        out.append({
            "type": "Feature",
            "properties": {
                "name": name,
                "plate_id": str(f.get_reconstruction_plate_id()),
            },
            "geometry": {"type": "MultiLineString", "coordinates": segs},
        })
    return {"type": "FeatureCollection", "features": out}


def load_poles():
    with CSV_PATH.open(encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    for row in rows:
        for k, v in row.items():
            if isinstance(v, str):
                row[k] = v.strip()
    return rows


def is_south_china(name: str) -> bool:
    n = name.lower()
    return ("south china" in n or "yangtze" in n) and "tarim" not in n


# 95% VGP confidence ellipse (Butler 1998, Paleomagnetism, ch.7 eq.7.8-7.9;
# Van Fossen & Kent 1992): dp is the semiaxis ALONG the site-to-pole great circle,
# dm the semiaxis PERPENDICULAR to it. They are the two axes of ONE ellipse,
# not two concentric circles. Only poles without A95 but with dp/dm need this.
SITE_APPROX = {
    "SC06": {
        "lat": 29.019, "lon": 102.712,
        "note": ("Jing et al. (2025) 正文仅注明采样于四川甘洛县；精确 site 坐标在补充材料。"
                 "椭圆取向按甘洛县城近似坐标 (29.02°N, 102.71°E) 确定 site→pole 大圆方向；"
                 "该近似只影响椭圆朝向，不影响 dp/dm 轴长。"),
    },
    "SC24": {
        "lat": 29.970, "lon": 110.732,
        "note": ("site 坐标为 Tonti-Filippini et al. (2024) Table 1 给出的实测值 "
                 "(29.970°N, 110.732°E；湖南张家坪)。原文未给极的 A95，只给方向 α95=3.1°；"
                 "dp/dm 由 α95 按 Butler (1998) ch.7 换算：dp=5.06°（沿 site→pole 大圆）、"
                 "dm=5.60°（垂直大圆），椭圆取向即由该实测 site 确定。"),
    },
}


def _dot(a, b):
    return sum(x * y for x, y in zip(a, b))


def _cross(a, b):
    return [a[1] * b[2] - a[2] * b[1],
            a[2] * b[0] - a[0] * b[2],
            a[0] * b[1] - a[1] * b[0]]


def _unit(a):
    n = math.sqrt(_dot(a, a))
    return [x / n for x in a]


def vgp_confidence_ellipse(pole, site, dp_deg, dm_deg, n=180):
    """Closed spherical [lon,lat] ring of the VGP 95% confidence ellipse."""
    C = _unit(pygplates.PointOnSphere(pole[0], pole[1]).to_xyz())
    S = _unit(pygplates.PointOnSphere(site[0], site[1]).to_xyz())
    proj = _dot(S, C)
    t1 = _unit([s - proj * c for s, c in zip(S, C)])  # dp: toward site
    t2 = _unit(_cross(C, t1))                                # dm: perpendicular
    a, b = math.radians(dp_deg), math.radians(dm_deg)
    ring = []
    for i in range(n):
        th = 2 * math.pi * i / n
        x, y = a * math.cos(th), b * math.sin(th)
        r = math.hypot(x, y)
        if r < 1e-12:
            P = C
        else:
            P = _unit([math.cos(r) * c + math.sin(r) * (x * t1[k] + y * t2[k]) / r
                       for k, c in enumerate(C)])
        lat, lon = pygplates.PointOnSphere(*P).to_lat_lon()
        ring.append([round(norm_lon(lon), 3), round(lat, 3)])
    ring.append(ring[0])
    return ring


def main():
    gdir = Path(os.environ.get("GPLATES_DIR", str(DEFAULT_GDIR)))
    ASSETS.mkdir(parents=True, exist_ok=True)
    coast_path = gdir / "Continental_outlines.shp"
    rot_path = gdir / "EDRG_90E_2000-540Ma.rot"
    for p in (coast_path, rot_path):
        if not p.exists():
            raise FileNotFoundError(p)

    coast_features = pygplates.FeatureCollection(str(coast_path))
    rotation_model = pygplates.RotationModel(str(rot_path))
    poles = load_poles()

    # --- present-day global coastlines ---
    present = feature_collection_to_fc(coast_features)
    (ASSETS / "coastlines_present.json").write_text(
        json.dumps({"source": SOURCE, "fc": present}, ensure_ascii=False, separators=(",", ":")),
        encoding="utf-8")

    # --- present-day South China block ---
    sc_present = feature_collection_to_fc(coast_features, name_filter=is_south_china)
    (ASSETS / "south_china_present.json").write_text(
        json.dumps({"source": SOURCE, "plate_id": SC_PLATE_ID, "fc": sc_present},
                   ensure_ascii=False, separators=(",", ":")), encoding="utf-8")

    # --- reconstructed coastlines + South China at each pole age (clamped to model 540 Ma) ---
    ages = sorted({max(540.0, float(r["Age_Ma"])) for r in poles}, reverse=True)
    coast_recon, sc_recon = {}, {}
    for age in ages:
        recs = []
        pygplates.reconstruct(coast_features, rotation_model, recs, age)
        feats = [r.get_reconstructed_geometry() for r in recs
                 if r.get_reconstructed_geometry() is not None]
        # ReconstructedFeatureGeometry objects -> wrap geometry features
        class _G:
            def __init__(self, geom, name, pid):
                self._g, self._n, self._p = geom, name, pid
            def get_geometry(self): return self._g
            def get_name(self): return self._n
            def get_reconstruction_plate_id(self): return self._p
        wrap = [_G(r.get_reconstructed_geometry(),
                   r.get_feature().get_name() or "",
                   r.get_feature().get_reconstruction_plate_id()) for r in recs
                if r.get_reconstructed_geometry() is not None]
        coast_recon[f"{age:g}"] = feature_collection_to_fc(wrap)
        sc_recon[f"{age:g}"] = feature_collection_to_fc(wrap, name_filter=is_south_china)

    (ASSETS / "coastlines_recon.json").write_text(
        json.dumps({"source": SOURCE, "ages": coast_recon}, ensure_ascii=False, separators=(",", ":")),
        encoding="utf-8")
    (ASSETS / "south_china_recon.json").write_text(
        json.dumps({"source": SOURCE, "plate_id": SC_PLATE_ID, "ages": sc_recon},
                   ensure_ascii=False, separators=(",", ":")), encoding="utf-8")

    # --- pole payload ---
    payload = []
    for r in poles:
        age = float(r["Age_Ma"])
        recon_age = max(540.0, age)
        finite = rotation_model.get_rotation(to_time=recon_age, moving_plate_id=SC_PLATE_ID)
        # reported
        rp = finite * pygplates.PointOnSphere(float(r["PLAT"]), (float(r["PLONG"]) + 180) % 360 - 180)
        rp_lat, rp_lon = rp.to_lat_lon()
        # corrected version if available
        rec = None
        if r["PLAT_corr"] and r["PLONG_corr"]:
            c = finite * pygplates.PointOnSphere(
                float(r["PLAT_corr"]), (float(r["PLONG_corr"]) + 180) % 360 - 180)
            clat, clon = c.to_lat_lon()
            rec = [round(clat, 3), round(norm_lon(clon), 3)]
        has_a95 = bool(r["A95"] and r["A95"] != "-")
        ell = None
        if not has_a95 and r["dp"] and r["dm"] and r["Code"] in SITE_APPROX:
            site = SITE_APPROX[r["Code"]]
            ell = vgp_confidence_ellipse(
                (float(r["PLAT"]), (float(r["PLONG"]) + 180) % 360 - 180),
                (site["lat"], site["lon"]),
                float(r["dp"]), float(r["dm"]))
        ell_recon = []
        if ell:
            for lon, lat in ell:
                q = finite * pygplates.PointOnSphere(lat, lon)
                qlat, qlon = q.to_lat_lon()
                ell_recon.append([round(norm_lon(qlon), 3), round(qlat, 3)])
        payload.append({
            "code": r["Code"],
            "unit": r["Unit"],
            "age": age,
            "age_min": float(r["Age_min"]) if r["Age_min"] else None,
            "age_max": float(r["Age_max"]) if r["Age_max"] else None,
            "plat": float(r["PLAT"]),
            "plon": float(r["PLONG"]),
            "recon_lat": round(rp_lat, 3),
            "recon_lon": round(norm_lon(rp_lon), 3),
            "plat_corr": float(r["PLAT_corr"]) if r["PLAT_corr"] else None,
            "plon_corr": float(r["PLONG_corr"]) if r["PLONG_corr"] else None,
            "recon_corr": rec,
            "inc_corr": r["IncCorr"],
            "a95": float(r["A95"]) if r["A95"] and r["A95"] != "-" else None,
            "dp": float(r["dp"]) if r["dp"] else None,
            "dm": float(r["dm"]) if r["dm"] else None,
            "err_ellipse": ell,
            "err_ellipse_recon": ell_recon,
            "site_note": SITE_APPROX[r["Code"]]["note"] if ell else None,
            "grade": r["Grade"],
            "reference": r["Source"],
            "doi": r["DOI"],
            "table": r["Source_table"],
            "notes": r["Notes"],
            "recon_age": recon_age,
        })
    (ASSETS / "poles.json").write_text(
        json.dumps({"source": SOURCE, "plate_id": SC_PLATE_ID, "poles": payload},
                   ensure_ascii=False, separators=(",", ":")), encoding="utf-8")

    print(f"poles: {len(payload)}")
    print(f"present coastlines: {len(present['features'])} features")
    print(f"South China present: {len(sc_present['features'])} features")
    print(f"recon snapshots: {len(ages)} -> {sorted(ages, reverse=True)[:5]} ...")
    print("assets written ->", ASSETS)


if __name__ == "__main__":
    main()
