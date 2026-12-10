#!/usr/bin/env python3
"""Build the filtered + 30-degree counter-clockwise rotation-corrected pole set.

Selection (per user request, following Yang et al. in prep. revised manuscript):
  - Cambrian: keep ONLY Yang et al. (2004) pole (SC19, GS/Douposi).
  - Ediacaran: DROP all Zhong et al. poles (SC11, SC12, SC13).
  - Everything else in the 1000-539 Ma compilation is retained.
  The main CSV (south_china_poles_1000_539.csv) is ALREADY filtered to these
  12 poles (full 23-pole compilation kept as ..._full23.csv).  DROP below is
  kept as an idempotent guard, so this script also works on the full table.

Rotation correction:
  The Huangling anticline / Three Gorges area (south of the Wuduhe Fault)
  experienced ~30 deg CLOCKWISE vertical-axis rotation since the Early Triassic
  (Yang et al. in prep.; 25.8+/-6.8 deg & 25.0+/-6.3 deg from Jialingjiang Fm;
  26.1+/-9.7 & 25.2+/-9.4 deg near Wuduhe Fault).  To restore the primary
  direction we rotate the VGP 30 deg COUNTER-CLOCKWISE about a Euler pole at
  the sampling area (Fig. 1c: 30 deg51'16"N, 111 deg33'52"E).

  In pygplates a POSITIVE finite-rotation angle is anti-clockwise seen from
  outside the globe -> math.radians(30).  Verified independently by
  direction<->VGP forward/inverse calculation (site-to-pole angular distance
  is conserved, as required for a vertical-axis rotation).

Outputs:
  data/south_china_poles_rot30.csv
  assets/poles_rot30.json
"""
from __future__ import annotations

import csv
import json
import math
from pathlib import Path

import pygplates

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
DATA = ROOT / "data"
ASSETS = ROOT / "assets"

# Reuse the validated Butler (1998) VGP-confidence-ellipse geometry from the
# main asset builder.  dp/dm are the two semiaxes of ONE 95% confidence ellipse
# (NOT two concentric circles): dp along the site->pole great circle, dm
# perpendicular to it.  Without this, poles that report only dp/dm (KJQ/SC06)
# would have no error figure drawn at all.
from build_assets import SITE_APPROX, vgp_confidence_ellipse  # noqa: E402

SRC_CSV = DATA / "south_china_poles_1000_539.csv"
OUT_CSV = DATA / "south_china_poles_rot30.csv"
OUT_JSON = ASSETS / "poles_rot30.json"

# Poles removed in this version
DROP = {"SC11", "SC12", "SC13",        # Zhong et al. Ediacaran DST3 poles
        "SC14", "SC15", "SC16", "SC17", "SC18", "SC20", "SC21", "SC22"}

# Huangling-anticyline / Three-Gorges poles rotated 30 deg counter-clockwise
ROTATED = {
    "SC02": "Xiaofeng dykes (Li et al. 2004)",
    "SC08": "Lower Liantuo Fm (Jing et al. 2021)",
    "SC09": "Upper Liantuo Fm / LTM2 (Park et al. 2021)",
    "SC10": "Nantuo Fm (Zhang & Piper 1997; Zhang et al. 2013)",
}
EULER_SITE = (30.854, 111.564)   # 30°51'16"N, 111°33'52"E (revised ms, Fig. 1c)
ROT_DEG = 30.0

# Reuse plate-reconstruction settings from build_assets.py
SC_PLATE_ID = 602
GDIR = Path(
    "/Users/sachi/Downloads/"
    "Supplementary Material 10 – GPlates project files for the two alternative "
    "global 2000–540 Ma full-plate animations with associated geotectonic databases")
ROT_FILE = GDIR / "EDRG_90E_2000-540Ma.rot"
SOURCE_GPLATES = (
    "Li, Liu & Ernst (2023) Earth-Science Reviews 238:104336, "
    "doi:10.1016/j.earscirev.2023.104336; 2000-540 Ma full-plate model (90E)."
)


def norm_lon(lon: float) -> float:
    return (lon + 180.0) % 360.0 - 180.0


def rotate_ring(ring, finite):
    """Apply a finite rotation to every [lon,lat] point of a closed ring."""
    out = []
    for lon, lat in ring:
        q = finite * pygplates.PointOnSphere(lat, lon)
        qlat, qlon = q.to_lat_lon()
        out.append([round(norm_lon(qlon), 3), round(qlat, 3)])
    return out


def load_rows():
    with SRC_CSV.open(encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    for r in rows:
        for k, v in r.items():
            if isinstance(v, str):
                r[k] = v.strip()
    return rows


def main():
    rot_finite = pygplates.FiniteRotation(
        pygplates.PointOnSphere(*EULER_SITE), math.radians(ROT_DEG))
    rotation_model = pygplates.RotationModel(str(ROT_FILE))

    rows = [r for r in load_rows() if r["Code"] not in DROP]

    header = ["Code", "Unit", "Age_Ma", "Age_min", "Age_max", "PLAT", "PLONG",
              "PLAT_corr", "PLONG_corr", "IncCorr", "A95", "dp", "dm", "Grade",
              "Source", "DOI", "Source_table", "Notes",
              "ROT30_PLAT", "ROT30_PLONG", "ROT30_applied"]
    out_rows = []
    payload = []
    for r in rows:
        code = r["Code"]
        plat, plon = float(r["PLAT"]), (float(r["PLONG"]) + 180) % 360 - 180
        p = pygplates.PointOnSphere(plat, plon)
        is_rot = code in ROTATED
        if is_rot:
            q = rot_finite * p
            rlat, rlon = q.to_lat_lon()
            rlat, rlon = round(rlat, 3), round(norm_lon(rlon), 3)
        else:
            rlat, rlon = plat, plon

        # plate reconstruction of BOTH versions at the pole age (clamped to 540 Ma)
        recon_age = max(540.0, float(r["Age_Ma"]))
        finite = rotation_model.get_rotation(
            to_time=recon_age, moving_plate_id=SC_PLATE_ID)
        rp = finite * p
        rp_lat, rp_lon = rp.to_lat_lon()
        rqp = finite * pygplates.PointOnSphere(rlat, rlon)
        rqp_lat, rqp_lon = rqp.to_lat_lon()

        has_a95 = bool(r["A95"] and r["A95"] != "-")
        # VGP 95% confidence ellipse for poles reporting only dp/dm (KJQ/SC06).
        # dp = semiaxis along the site->pole great circle, dm = perpendicular.
        # Four rings so the ellipse follows the pole in BOTH display axes:
        #   reported/raw, reported/rot30, recon/raw, recon/rot30.
        ell = None
        if not has_a95 and r["dp"] and r["dm"] and code in SITE_APPROX:
            site = SITE_APPROX[code]
            ell = vgp_confidence_ellipse(
                (plat, (float(r["PLONG"]) + 180) % 360 - 180),
                (site["lat"], site["lon"]),
                float(r["dp"]), float(r["dm"]))
        ell_rot = rotate_ring(ell, rot_finite) if (ell and is_rot) else ell
        ell_recon = rotate_ring(ell, finite) if ell else []
        ell_rot_recon = rotate_ring(ell_rot, finite) if ell_rot else []
        dot = {
            "code": code,
            "unit": r["Unit"],
            "age": float(r["Age_Ma"]),
            "age_min": float(r["Age_min"]) if r["Age_min"] else None,
            "age_max": float(r["Age_max"]) if r["Age_max"] else None,
            "plat": plat, "plon": round(norm_lon(plon), 3),
            "rot_plat": rlat, "rot_plon": rlon,
            "rotated": is_rot,
            "rot_label": ROTATED.get(code),
            "recon_lat": round(rp_lat, 3), "recon_lon": round(norm_lon(rp_lon), 3),
            "recon_rot_lat": round(rqp_lat, 3),
            "recon_rot_lon": round(norm_lon(rqp_lon), 3),
            "plat_corr": float(r["PLAT_corr"]) if r["PLAT_corr"] else None,
            "plon_corr": float(r["PLONG_corr"]) if r["PLONG_corr"] else None,
            "inc_corr": r["IncCorr"],
            "a95": float(r["A95"]) if has_a95 else None,
            "dp": float(r["dp"]) if r["dp"] else None,
            "dm": float(r["dm"]) if r["dm"] else None,
            "err_ellipse": ell,
            "err_ellipse_recon": ell_recon,
            "err_ellipse_rot": ell_rot,
            "err_ellipse_rot_recon": ell_rot_recon,
            "site_note": SITE_APPROX[code]["note"] if ell else None,
            "grade": r["Grade"],
            "reference": r["Source"],
            "doi": r["DOI"],
            "table": r["Source_table"],
            "notes": r["Notes"],
            "recon_age": recon_age,
        }
        payload.append(dot)

        nr = dict(r)
        nr["ROT30_PLAT"] = f"{rlat:g}" if is_rot else ""
        nr["ROT30_PLONG"] = f"{rlon:g}" if is_rot else ""
        nr["ROT30_applied"] = "yes" if is_rot else "no"
        out_rows.append(nr)

    with OUT_CSV.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=header)
        w.writeheader()
        for r in out_rows:
            w.writerow({k: r.get(k, "") for k in header})

    meta_out = {
        "source_gplates": SOURCE_GPLATES,
        "plate_id": SC_PLATE_ID,
        "rotation": {
            "angle_deg": ROT_DEG,
            "sense": "counter-clockwise (restoring ~30 deg clockwise local rotation)",
            "euler_site": {"lat": EULER_SITE[0], "lon": EULER_SITE[1]},
            "reference": ("Yang, Xiao, Yang, Hu & Jing (in prep.), "
                          "'Ediacaran Paleomagnetic Anomaly in the Three Gorges Area "
                          "of South China Induced by ~30 deg Local Rotation and "
                          "Remagnetization', Fig. 1c, Table S6, Fig. S11; "
                          "Zenodo doi:10.5281/zenodo.23415663"),
        },
        "poles": payload,
    }
    OUT_JSON.write_text(
        json.dumps(meta_out, ensure_ascii=False, separators=(",", ":")),
        encoding="utf-8")

    print(f"poles kept: {len(payload)} (dropped {len(DROP)})")
    print(f"rotated 30 deg CCW: {sorted(ROTATED)}")
    for r in payload:
        if r["rotated"]:
            print(f"  {r['code']}: {r['plat']:5.1f}/{r['plon']:8.1f} -> "
                  f"{r['rot_plat']:7.2f}/{r['rot_plon']:8.2f}")
    print("wrote", OUT_CSV)
    print("wrote", OUT_JSON)


if __name__ == "__main__":
    main()
